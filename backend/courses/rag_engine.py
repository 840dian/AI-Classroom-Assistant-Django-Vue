# @Time    : 2026/12/15 21:48
# @Author  : weiyucheng
# @File    : rag_engine.py
"""
LangChain 编排的 RAG 引擎（v2 重构版）
- LangChain 统一编排（Embeddings + VectorStore + Retriever + LLM Chain）
- 工程化 Prompt（来源引用 / 拒答机制 / 身份隔离）
- 支持同步 invoke 与 SSE 流式 stream
- 与旧版 public API 完全兼容（ask_course 等函数签名不变）
"""

import os
import json
import logging
from typing import List, Optional, Generator, Tuple

logger = logging.getLogger(__name__)

# ---------- 0. HuggingFace 离线模式配置 ----------
# 与旧版保持一致，避免联网下载
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

# ---------- 1. LangChain 组件（延迟导入，避免 import 即加载大模型）----------
_langchain_ready = False
_HuggingFaceEmbeddings = None
_ChromaVectorstore = None
_SentenceTransformersTokenTextSplitter = None
_RunnablePassthrough = None
_ChatPromptTemplate = None
_str_output = None

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_URL = os.environ.get("DEEPSEEK_API_URL", "") or "https://api.deepseek.com/v1/chat/completions"

EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
CHROMA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_data")


def _ensure_langchain():
    """首次调用时才 import LangChain，避免 Django 启动时加载大模型。"""
    global _langchain_ready
    if _langchain_ready:
        return
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        from langchain_chroma import Chroma as ChromaVectorstore
        from langchain_text_splitters import SentenceTransformersTokenTextSplitter
        from langchain_core.runnables import RunnablePassthrough
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser

        globals().update({
            "_HuggingFaceEmbeddings": HuggingFaceEmbeddings,
            "_ChromaVectorstore": ChromaVectorstore,
            "_SentenceTransformersTokenTextSplitter": SentenceTransformersTokenTextSplitter,
            "_RunnablePassthrough": RunnablePassthrough,
            "_ChatPromptTemplate": ChatPromptTemplate,
            "_str_output": StrOutputParser(),
        })
        _langchain_ready = True
        logger.info("LangChain 组件初始化完成")
    except ImportError as e:
        logger.error("LangChain 组件导入失败：%s", e)
        raise


# ---------- 2. 嵌入模型单例 ----------
_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _ensure_langchain()
        _embeddings = _HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


# ---------- 3. 向量化入库 ----------
def embed_course_material(course_id: int, course_name: str, materials: List[Tuple[str, str]]):
    """
    将教材解析文本写入 ChromaDB（使用 LangChain 的 Chroma VectorStore）
    materials: [(file_name, extracted_text), ...]
    """
    _ensure_langchain()
    vectorstore = _ChromaVectorstore(
        collection_name=f"course_{course_id}",
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )

    splitter = _SentenceTransformersTokenTextSplitter(
        model_name=EMBEDDING_MODEL,
        chunk_size=500,
        chunk_overlap=50,
    )

    texts = []
    metadatas = []
    for fname, content in materials:
        if not content or not content.strip():
            continue
        # 使用 LangChain Document 构造
        from langchain_core.documents import Document
        docs = [Document(page_content=content)]
        chunks = splitter.split_documents(docs)
        for chunk in chunks:
            texts.append(chunk.page_content)
            metadatas.append({
                "course_id": course_id,
                "course_name": course_name,
                "source": fname,
            })

    if texts:
        vectorstore.add_texts(texts=texts, metadatas=metadatas)
        logger.info("向量化入库完成：course=%s, chunks=%d", course_id, len(texts))

    return {"status": "ok", "chunks": len(texts)}


# ---------- 4. 构造 Retriever ----------
def _get_retriever(course_id: int, top_k: int = 4):
    _ensure_langchain()
    vectorstore = _ChromaVectorstore(
        collection_name=f"course_{course_id}",
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )
    return vectorstore.as_retriever(search_kwargs={"k": top_k})


# ---------- 5. 工程化 Prompt ----------
RAG_SYSTEM_PROMPT = """你是「智能课堂助手」——只基于提供的教材片段回答问题。

【回答必须遵守的规则】
1. ✅ 所有回答必须严格基于「参考资料」的原文，用自己的话重新组织，不要逐字复制。
2. ❌ 如果参考资料中没有相关内容，必须明确说：「抱歉，我在这门课的教材里没有找到相关内容，不能随意回答。」——不要瞎编！
3. 🔒 只回答与「{course_name}」课程相关的内容，拒绝任何偏离教材主题的问题。
4. 📌 回答末尾标注来源：「（来源：{course_name} 教材片段）」。
5. 🎯 回答要简洁明了，优先结构化（列表/分点），不要啰嗦。

【参考资料】
{context}
"""

RAG_USER_PROMPT = "{question}"

# ---------- 5.1 兜底 Prompt（无教材资料时，基于通用知识回答）----------
FALLBACK_SYSTEM_PROMPT = """你是「智能课堂助手」，正在为课程「{course_name}」答疑。

⚠️ 当前这门课尚未上传任何教材资料，你无法参考教材原文，请基于通用知识和公开的教育素材来回答。

【回答规则】
1. 开头必须礼貌说明：「目前这门课尚未上传教材资料，以下是基于通用知识的解答，仅供参考：」
2. 然后给出专业、准确的回答。概念题、基础题放心答；若涉及非常具体的讲义细节或课程独有的内容，如实告知"教材中暂无对应描述，以下基于通用知识解答"。
3. 风格要像老师，讲解清楚，用通俗语言。
4. 结尾标注：「（基于通用知识，非教材原文）」
5. 简洁明了，优先结构化（分点/列表）。
"""

FALLBACK_USER_PROMPT = "{question}"


def _build_fallback_messages(course_name: str, question: str):
    """构造兜底（无教材）场景下的 prompt messages。"""
    _ensure_langchain()
    return _ChatPromptTemplate.from_messages([
        ("system", FALLBACK_SYSTEM_PROMPT),
        ("human", FALLBACK_USER_PROMPT),
    ]).format_messages(course_name=course_name, question=question)


def _format_context(docs) -> str:
    """把检索到的 LangChain Document 列表格式化为带来源的字符串。"""
    if not docs:
        return "（无参考资料）"
    blocks = []
    for i, d in enumerate(docs, 1):
        src = d.metadata.get("source", "未知")
        blocks.append(f"【片段{i}·来源：{src}】\n{d.page_content}")
    return "\n\n".join(blocks)


def _build_rag_chain(course_id: int, course_name: str, top_k: int = 4):
    """LangChain LCEL 链式：retriever → prompt → LLM → parser（同步版）"""
    _ensure_langchain()
    from langchain_core.runnables import RunnablePassthrough, RunnableLambda
    from langchain_core.output_parsers import StrOutputParser

    retriever = _get_retriever(course_id, top_k=top_k)

    prompt = _ChatPromptTemplate.from_messages([
        ("system", RAG_SYSTEM_PROMPT),
        ("human", RAG_USER_PROMPT),
    ])

    llm = _DeepSeekChatModel()

    def fill_vars(input_dict):
        return {
            "course_name": course_name,
            "context": _format_context(input_dict["context"]),
            "question": input_dict["question"],
        }

    # 用 RunnableLambda 包装自定义 LLM，让 LCEL 能识别为 Runnable
    llm_runnable = RunnableLambda(llm.invoke)

    chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | RunnableLambda(fill_vars)
        | prompt
        | llm_runnable
        | StrOutputParser()
    )
    return chain, retriever


# ---------- 6. 自定义 DeepSeek ChatModel（支持同步 + 流式）----------
import requests


class _DeepSeekChatModel:
    """
    轻量 LLM 封装：
    - invoke(prompt_messages) -> str（同步）
    - stream(prompt_messages) -> Generator[str, None, None]（SSE 流式）
    """

    def __init__(self, model: str = "deepseek-chat", temperature: float = 0.3, max_tokens: int = 1024):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def invoke(self, messages) -> str:
        payload = {
            "model": self.model,
            "messages": self._to_list(messages),
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        resp = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def stream(self, messages) -> Generator[str, None, None]:
        payload = {
            "model": self.model,
            "messages": self._to_list(messages),
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
        }
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        resp = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers, timeout=120, stream=True)
        resp.raise_for_status()
        # SSE 解析
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                data = json.loads(data_str)
                delta = data["choices"][0].get("delta", {})
                chunk = delta.get("content", "")
                if chunk:
                    yield chunk
            except (json.JSONDecodeError, KeyError):
                continue

    @staticmethod
    def _to_list(messages) -> list:
        """把 LangChain BaseMessage 列表转成 OpenAI 兼容的 dicts。"""
        result = []
        for m in messages:
            role = getattr(m, "type", None) or m.get("role", "user")
            # LangChain 的 role 名是 'ai' / 'human' / 'system'，映射一下
            role_map = {"ai": "assistant", "human": "user"}
            role = role_map.get(role, role)
            content = getattr(m, "content", None) or m.get("content", "")
            result.append({"role": role, "content": content})
        return result


# ---------- 7. 对外公开接口（与旧版签名保持一致）----------
def ask_course(course_id: int, course_name: str, question: str, top_k: int = 4) -> Tuple[str, bool]:
    """
    同步 RAG 问答，返回 (answer, has_refs)。
    has_refs=True  表示使用了教材检索结果（主 RAG 流程）
    has_refs=False 表示教材未上传 → 基于通用知识兜底回答
    """
    chain, retriever = _build_rag_chain(course_id, course_name, top_k=top_k)
    docs = retriever.invoke(question)
    if not docs:
        # 兜底：教材未上传 → 基于通用知识回答
        llm = _DeepSeekChatModel()
        msgs = _build_fallback_messages(course_name, question)
        answer = llm.invoke(msgs)
        return answer, False
    answer = chain.invoke(question)
    return answer, True


def ask_course_stream(course_id: int, course_name: str, question: str, top_k: int = 4) -> Generator[str, None, None]:
    """
    流式 RAG 问答（SSE 兼容的 token 级输出）。
    yield 每个文本 chunk（str），调用方直接 yield 给 SSE 即可。
    若教材未上传，自动走兜底 LLM（基于通用知识流式回答）。
    """
    _ensure_langchain()
    from langchain_core.runnables import RunnablePassthrough, RunnableLambda

    retriever = _get_retriever(course_id, top_k=top_k)
    docs = retriever.invoke(question)

    # 1. 没有检索结果 → 兜底 LLM（通用知识流式回答）
    if not docs:
        llm = _DeepSeekChatModel()
        msgs = _build_fallback_messages(course_name, question)
        for chunk in llm.stream(msgs):
            yield chunk
        return

    # 2. 有检索结果 → 走主 RAG 流程（手动构造 prompt + 原生 SSE 流式）
    prompt_msgs = _ChatPromptTemplate.from_messages([
        ("system", RAG_SYSTEM_PROMPT),
        ("human", RAG_USER_PROMPT),
    ]).format_messages(
        course_name=course_name,
        context=_format_context(docs),
        question=question,
    )

    llm = _DeepSeekChatModel()
    for chunk in llm.stream(prompt_msgs):
        yield chunk
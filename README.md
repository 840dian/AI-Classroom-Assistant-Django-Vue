# 🎓 智能课堂助手（AI Classroom Assistant）

> 一个面向高校教师的**AI赋能教学管理系统**，集成了课程管理、教材问答、AI教材摘要、
> 学生互动聊天等功能。核心亮点是**基于 RAG（检索增强生成）架构**的课程问答能力，
> 让大模型真正"读懂"老师上传的教材，而不是凭空回答。

---

## ✨ 核心功能

| 模块 | 功能说明 |
|------|----------|
| 👤 用户系统 | 教师注册/登录、JWT Token 鉴权、个人信息管理 |
| 📚 课程管理 | 创建课程、上传教材（支持 PDF/DOCX/PPTX/TXT/MD）、学生名单导入、课表维护 |
| 🤖 AI 课程问答 | 学生提问教材内容 → 后端从向量库检索知识片段 → 拼接教务上下文 → 调用大模型生成**基于教材**的回答 |
| 📝 AI 教材摘要 | 教师触发 → Celery 异步调用大模型生成整份教材摘要 → Redis 缓存结果 → 避免重复扣费 |
| 💬 智能聊天助手 | 基于当前登录用户身份（教师/学生）+ 课程/学生/课表数据构建系统提示词，提供**情境感知**的自然语言交互 |
| 🧠 RAG 知识底座 | 教材上传自动切分 → 本地嵌入模型向量化 → ChromaDB 持久化存储 → 相似度检索 |

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                         前端（Vue 3 + Element Plus）                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ 登录注册  │ │ 课程管理  │ │ 教材问答  │ │ AI摘要   │ │ 智能聊天  │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │
│       └─────────────┴────────────┴────────────┴────────────┘        │
│                         Axios + Pinia + Vue Router                  │
└────────────────────────────────┬────────────────────────────────────┘
                                 │ HTTP RESTful API
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   后端（Django 5 + Django REST Framework）           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │  users   │  │ courses  │  │ ai_tasks │  │       chat       │   │
│  │  鉴权模块 │  │ 课程+RAG │  │ 异步摘要  │  │ 教务数据+LLM聊天  │   │
│  └──────────┘  └────┬─────┘  └────┬─────┘  └────────┬─────────┘   │
│                     │             │                  │              │
│                     ▼             ▼                  ▼              │
│              ┌──────────────────────────────────────┐             │
│              │           rag_engine.py               │             │
│              │  ChromaDB + SentenceTransformer       │             │
│              │  教材切分 → 向量化 → 相似度检索        │             │
│              └──────────────┬───────────────────────┘             │
│                             │                                      │
│    ┌────────────────────────┼────────────────────────┐             │
│    ▼                        ▼                        ▼             │
│ ┌──────────┐          ┌──────────┐              ┌──────────┐      │
│ │ SQLite3  │          │ Redis    │              │DeepSeek  │      │
│ │ (可换MySQL)│         │ 缓存+MQ  │              │ LLM API  │      │
│ └──────────┘          └──────────┘              └──────────┘      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ 技术栈

### 前端
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | ^3.5 | SPA 框架 |
| Vite | ^8.4 | 构建工具 |
| Element Plus | ^2.14 | UI 组件库 |
| Pinia | ^4.1 | 状态管理 |
| Vue Router | ^4.6 | 路由管理 |
| Axios | ^1.22 | HTTP 请求 |

### 后端（核心 AI 技术标注 ⭐）
| 技术 | 版本 | 用途 |
|------|------|------|
| Django | 5.x | Web 框架 |
| Django REST Framework | - | RESTful API |
| SQLite3 / MySQL 8.x | - | 默认 SQLite 本地运行，生产可切换 MySQL（settings.py 里已留好配置） |
| SimpleJWT | - | Token 鉴权 |
| Redis | 本地 5.x | Django 缓存 + Celery Broker + Celery 结果后端（`redis` Python 客户端已做降级兼容） |
| Celery | - | AI 摘要异步任务队列 |
| django-cors-headers | - | 跨域支持 |
| ⭐ ChromaDB | - | 向量数据库，存储教材知识向量 |
| ⭐ SentenceTransformers | - | 本地中文嵌入模型（离线运行） |
| ⭐ BAAI/bge-small-zh-v1.5 | - | 教材文本向量化模型 |
| ⭐ DeepSeek API | - | 大语言模型（问答/摘要/聊天） |
| pdfplumber | - | PDF 教材解析 |
| python-docx | - | DOCX 教材解析 |
| python-pptx | - | PPTX 教材解析 |

---

## 🔄 核心业务流程

### 流程一：教材上传 → RAG 知识库构建

```
教师上传教材文件
       │
       ▼
parsers.extract_text() ─── 支持 .pdf / .docx / .pptx / .txt / .md
       │
       ▼
rag_engine.split_text() ── 按段落优先切分，块大小 500，重叠 50
       │
       ▼
rag_engine.embed_texts() ── 本地 bge-small-zh 模型向量化（离线）
       │
       ▼
ChromaDB.get_or_create_collection(课程ID) ── 按课程隔离知识集合
       │
       ▼
collection.add(ids, embeddings, documents, metadatas) ── 持久化写入
```

### 流程二：AI 课程问答（RAG 检索增强生成）

```
学生在前端输入问题
       │
       ▼
POST /api/courses/{id}/qa/  ── question 参数
       │
       ▼
后端组装系统提示词 = 教务数据（课程名/学生名单/课表）
                  + ChromaDB 检索到的 4 条教材知识片段（Top-K）
                  + 角色设定（你是 XX 课程的 AI 助教...）
       │
       ▼
DeepSeek API /chat/completions  ── HTTP POST
       │
       ▼
前端流式（SSE）/同步展示回答
（若课程未上传教材，提示词中不包含知识片段，回答改为 LLM 通用知识兜底流式回答，开头标注"尚未上传教材资料"）
```

### 流程三：AI 教材摘要（Celery 异步）

```
教师点击"生成摘要"
       │
       ▼
POST /api/ai/summary/{course_id}/
       │
       ▼
Django Cache 先查 Redis ── 有缓存直接返回
       │ 无缓存
       ▼
celery 任务生成── tasks.generate_summary.delay(course_id)
       │
       ▼
拼接整份教材全文 ── DeepSeek API
       │
       ▼
写入 Django 数据库 + Redis 缓存（TTL 3600s = 1h）
       │
       ▼
前端轮询或刷新获取摘要结果
```

---

## 🧩 RAG 引擎核心设计

<details>
<summary>点击查看 rag_engine.py 的设计亮点</summary>

### 全局懒加载
```python
# Django 启动时不加载重模型，首次使用时才初始化
_embedder = None
_chroma_client = None
_collection_cache = {}

def _get_embedder():
    global _embedder
    if _embedder is None:
        os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'  # 国内镜像
        os.environ['HF_HUB_OFFLINE'] = '1'                    # 强制离线
        _embedder = SentenceTransformer('BAAI/bge-small-zh-v1.5')
    return _embedder
```

### 教材解析容错
```python
# parsers.py
def extract_text(file_path):
    try:
        ...  # 正常解析
    except Exception as e:
        # 解析失败返回空字符串，绝不能返回错误串！
        # 否则错误信息会被当成"教材内容"向量化入库
        import traceback
        traceback.print_exc()
        return ''
```

### 按课程隔离集合
每个课程在 ChromaDB 中有独立 collection（`course_{id}`），
检索时只在当前课程的 collection 内搜索，避免跨课程知识串扰。

</details>

---

## 🐛 踩坑记录与解决方案

### 坑 1：大模型 API Base URL 带不带路径？
**现象**：调 DeepSeek 时 URL 写成 `https://api.deepseek.com/v1/chat/completions` 报 404。
**根因**：DeepSeek 的 SDK 风格是 `base_url = https://api.deepseek.com`，
再由 SDK 自动拼 `/v1/chat/completions`；但手动发 requests 时需要自己拼完整路径，
而且不同模型提供商路径不一致（有的是 `/chat/completions`，有的是 `/v1/chat/completions`）。
**解决**：settings 里只存 base_url，代码中统一拼接：
```python
url = settings.DEEPSEEK_BASE_URL.rstrip('/') + '/chat/completions'
```

---

### 坑 2：嵌入模型首次启动疯狂下载，Django 启动卡 5 分钟
**现象**：本地没有缓存 `bge-small-zh-v1.5`，第一次 `SentenceTransformer()` 
直接从 HuggingFace 拉模型，国内网络不稳定时超时或速度极慢。
**解决**：三重保障
1. `HF_ENDPOINT=https://hf-mirror.com` 用国内镜像
2. `HF_HUB_OFFLINE=1` 启动后强制离线，防止运行时偷偷联网
3. 将模型文件提前下载到本地，`SentenceTransformer('./local_model_path')` 直接加载

---

### 坑 3：Celery 没启动，AI 摘要一直"处理中"
**现象**：前端触发摘要生成，状态永远是 pending，不报错也不出结果。
**根因**：任务虽然成功入队（Redis broker），但没有 Celery Worker 在消费队列。
**解决**：项目文档中明确写出启动顺序要求：
```bash
# 终端 1：Django
python manage.py runserver 0.0.0.0:8000
# 终端 2：Celery Worker
celery -A bakend worker -l info -P solo
# 终端 3（可选）：Redis（Docker 或本地安装）
redis-server
```
`-P solo` 参数在 Windows 下必须使用（Celery 默认 prefork 在 Windows 不兼容）。

---

### 坑 4：教材解析失败 → 错误信息被当成"知识"入库
**现象**：上传一份损坏的 PDF，AI 问答时回答里竟然包含 `pdfplumber.errors.PDFSyntaxError`。
**根因**：解析函数 `except` 里返回了 `str(e)`，这个错误串被当成合法文本切分、向量化、写入向量库。
**解决**：解析失败时**必须返回空字符串**，绝不能返回非空错误串。
在 `parsers.py` 中统一修正为：
```python
except Exception as e:
    import traceback
    traceback.print_exc()   # 打日志方便排查
    return ''               # 关键！返回空串，不让错误污染知识库
```

---

### 坑 5：CORS 跨域拦截，前端调接口 403
**现象**：前端 vite dev server（5173）调后端（8000）接口被浏览器拦截。
**根因**：Django 默认不开 CORS，vite 直接代理也需要后端配合。
**解决**：
1. 安装 `django-cors-headers`
2. settings 的 MIDDLEWARE 里放在 **最前面**（SessionMiddleware 之前）
3. 开发阶段 `CORS_ALLOW_ALL_ORIGINS = True`，生产环境改白名单

---

### 坑 6：JWT Token 过期后前端无感 401
**现象**：用户用着用着突然所有接口报 401，体验很差。
**解决**：Axios 请求拦截器统一处理 401 → 自动用 refresh_token 换新 access_token → 重放原请求。

---

### 坑 7：自定义用户模型后，SimpleJWT 默认按 username 登录，但业务要求"用户名可重复、学号/工号唯一"
**现象**：把 username 改为允许重复后，Django makemigrations 直接报 `auth.E003 — User.username must be unique because it is named as USERNAME_FIELD`；同时 SimpleJWT 默认序列化器只认 username 字段，按学号登录完全走不通。
**根因**：Django 强制 USERNAME_FIELD 指向的字段必须唯一；SimpleJWT 也默认从 username 取登录凭证，不支持自定义登录字段。
**解决**：User 模型将 `USERNAME_FIELD = 'student_no'`、`REQUIRED_FIELDS = ['username']`，让学号/工号成为唯一登录标识；自定义 TokenObtainPair 序列化器用 student_no 查用户并校验密码后直接签发 token；前端登录字段兼容 student_no 与 username，注册时对 student_no 做唯一校验而 username 允许重复。

---

### 坑 8：新增非空唯一字段时迁移被交互提示卡住
**现象**：给 Course 加 code 字段（unique + 非空），执行 makemigrations 后终端停在 "It is impossible to add a non-nullable field ... without specifying a default"，要求手动选择处理方式。即使清库重建数据库，Django 仍然卡住。
**根因**：Django 依据迁移历史文件判断"是否存在旧数据"，而不是依据数据库当前真实状态。数据库可以清空，但各 app migrations/ 目录里的迁移文件不会自动消失。
**解决**：测试阶段快速方案 —— 删掉所有 app 的 `migrations/` 目录下除 `__init__.py` 外的文件，清空数据库后重新 `makemigrations` + `migrate`，一次生成完整的初始迁移，不再出现交互提示。生产环境应使用 migrations.RunPython 写数据迁移函数来处理历史数据。

---

### 坑 9：选课时间冲突校验必须在后端做，不能只靠前端禁用
**现象**：前端可以对"第 10 节开始 + 3 节"做联动限制，但用户直接改请求、或数据库里已存在 start_period + duration - 1 > 10 的脏数据时，后端会全部放过；同时 chat 模块的节次映射表 `PERIOD_START` 被脏数据的 end_period 越界访问，导致 `KeyError: 12`，AI 对话 500。
**解决**：三重防护 —— CourseSchedule 模型的 `clean()` 方法做 1 ≤ start ≤ 10、1 ≤ duration ≤ 3、start + duration - 1 ≤ 10 的硬校验；序列化器 validate 层做同样限制；选课接口调用 `has_schedule_conflict` 按 weekday 相同且节次区间相交判断冲突；`chat/utils_time.py` 中 PERIOD_START 用 `.get()` 容错，避免脏数据触发 500。

---

### 坑 10：Vue 模板不支持 1..7 范围写法，导致周几下拉显示 No data
**现象**：教师新建课程页面的周几下拉框显示 "No data"，没有任何选项。
**根因**：模板里写了 `v-for="d in 1..7"`，这是 JS/Ruby 风格的范围语法，Vue 模板表达式不支持。
**解决**：改用显式数组 `v-for="d in [1,2,3,4,5,6,7]"` 或在 setup 里定义 weekdayOptions 数组；duration 输入框的 `:max` 绑定为 `Math.min(3, 11 - slot.start_period)`，并在 start_period 的 `@change` 里联动修正 duration，防止节次越界。

---

### 坑 11：删除接口返回 204 又带响应体，Vite 代理报 Parse Error: Expected HTTP/
**现象**：教师删除课程后数据实际已删，但前端弹"删除失败"；Vite 终端报 `http proxy error — Error: Parse Error: Expected HTTP/`。
**根因**：HTTP 204 No Content 规范不允许有响应体，而后端写了带 JSON body 的 `Response(..., status=204)`；body 与 204 冲突，Vite 代理解析响应头失败，axios 走 catch。
**解决**：删除/退课接口改为返回 200 + JSON 响应体，或 `HttpResponse(status=204)` 且不带任何 body。本项目当前已统一为 200 + JSON。

---

### 坑 12：私信未读轮询叠加 + 页面重渲染导致"我的消息"卡死
**现象**：进入"我的消息"页面后卡死，终端里 `/api/chat/direct/conversations/` 和 `/unread/` 高频重复请求。
**根因**：App.vue 全局开了 15 秒轮询未读数；Messages.vue 又开了 5 秒轮询会话列表，而 loadConversations 里本身又会刷新未读；多个定时器叠加，加上列表不断重渲染，页面主线程被占满。
**解决**：全局只保留一个低频未读刷新（登录后立即刷新 + 30 秒定时，或暂时关闭全局轮询）；消息页去掉 setInterval，改为进入时加载一次、发送消息/删除会话后手动刷新；组件卸载时必须 `clearInterval`，避免路由切换后定时器泄漏。

---

### 坑 13：学生未选课 / 未上传教材时 RAG 检索没有上下文，回答容易编造
**现象**：课程尚未上传教材或学生未选课时，直接问"这门课讲什么"，模型会凭空编造答案，且因为没有检索到引用片段，前端无法提示"回答可能不准确"。
**解决**：检索前先判断当前课程在 ChromaDB 中是否已有 collection 和文档，没有则走兜底 Prompt（FALLBACK_SYSTEM_PROMPT），明确提示模型"无教材内容，请基于课程简介回答并告知以教师教材为准"；有教材时按课程 ID 隔离 collection，Top-K 检索后再拼入课程简介、教师信息、课表等教务上下文，减少跨课程串扰；教材解析失败时必须返回空字符串，绝不能让错误堆栈文本进入向量库（与坑 4 呼应）。

---

## 🚀 快速启动

```bash
# 1. 克隆项目
git clone <repo-url>
cd studentclass

# 2. 启动 Redis（自行安装或 Docker；项目默认 SQLite 无需 MySQL）
#    Redis: 默认 6379 端口

# 3. 后端
cd bakend
python -m venv venv && venv\Scripts\activate        # Windows
pip install -r requirements.txt
# 配置环境变量（或修改 settings.py）：
#   DEEPSEEK_API_KEY=sk-xxxx
#   （可选）切换 MySQL：MYSQL_NAME / MYSQL_USER / MYSQL_PASSWORD / MYSQL_HOST
python manage.py migrate
python manage.py runserver 0.0.0.0:8000

# 4. Celery（新终端）
celery -A bakend worker -l info -P solo

# 5. 前端（新终端）
cd front
npm install
npm run dev
```

---

## 🔐 权限与核心业务规则

系统有三种角色，部分关键接口的权限边界与校验规则如下（仅列核心，其余均为 `IsAuthenticated`）：

### 角色模型

| 角色 | 关键字段 | 典型能力 |
|------|---------|---------|
| `student`（学生） | `student_no`（学号，唯一） | 选课、课程内提问、查看课程 AI 对话历史、发送私信 |
| `teacher`（教师） | `teacher_no`（工号，唯一） | 建课、上传教材、生成/查看 AI 摘要、移除学生、查看/回复私信 |
| `admin`（管理员） | - | 兜底管理 |

### 课程与选课规则

- **课程邀请码**：教师创建课程时生成 6 位邀请码（可修改），学生凭邀请码加入课程，师生关系自动建立。
- **选课冲突校验**（<mcfile name="utils.py" path="bakend/courses/utils.py"></mcfile> `has_schedule_conflict`）：
  同一用户在同一工作日的同一时间段（按节次）只能选一门课；新建课程的课表也会先校验与已有课程不冲突。
- **课程容量限制**：课程 `max_students` 字段，达到上限后拒绝继续加入。
- **移除学生**（<mcfile name="views.py" path="bakend/courses/views.py"></mcfile> `RemoveStudentView`）：仅**课程归属教师**可调用，路径 `DELETE /courses/{pk}/students/{user_id}/remove/`；会校验该学生是否在课程中，防止误踢。
- **学生自主退课**：`DELETE /courses/{pk}/leave/`，仅限已加入的学生调用。
- **教师专属操作**：创建课程、上传教材、触发 AI 摘要生成、移除学生——均在视图层显式判断 `request.user.role == 'teacher'` 或 `course.teacher == request.user`。

### RAG / AI 问答规则

- **按课程隔离知识集合**：ChromaDB 为每门课单独建 `collection`（名 `course_{id}`），检索只在本课程内做，**不会跨课程串知识**。
- **Top-K = 4 写死**：检索数量在视图层写死，未暴露给前端；兜底（无教材时）不调用检索，直接走通用知识流式回答。
- **同步问答缓存**：命中语义缓存（md5(question)）直接返回，TTL 30 分钟；仅缓存**真正用到教材检索**的回答（兜底回答不缓存）。
- **流式问答缓存**：命中缓存时一次性吐出完整 answer + `done` 事件，未命中则逐 token yield，结束后写入缓存（同样只缓存有教材的回答）。
- **兜底识别方式**：用 `"尚未上传教材资料" not in full_answer` 判断是否为兜底回答——依赖 FALLBACK prompt 里的引导语关键词，改动 prompt 时需同步调整该判断。

### Celery / 摘要规则

- **失败自动重试**：`generate_summary` 任务用 Celery `retry_kwargs` 做指数退避重试，默认 3 次。
- **缓存优先**：前端触发前先查 Redis，命中直接返回，不产生 Celery 任务。
- **TTL 3600 秒**：Redis 缓存 + Django `SummaryTask` 数据库记录统一 1 小时过期（之前 README 里写的 24h 是过时描述）。

---

## 🌊 SSE 流式问答实现

AI 课程问答同时提供**同步**和**流式（SSE）**两种接口，前端默认走同步，可切换到 SSE 获得更好的交互体验。整条链路：

```
浏览器 fetch POST /courses/ask/stream/
        │
        ▼
AskCourseStreamView.post (Django APIView)
  ├── JWT 鉴权 + 课程存在性校验
  ├── Redis 语义缓存命中 → 一次 yield 完整 answer + done
  └── 未命中 → 构造 StreamingHttpResponse(event_stream())
                │
                ▼  generator 逐 token yield
            event_stream()
                │
                ▼
        ask_course_stream(course_id, ...)   ← rag_engine.py
          ├── ChromaDB Retriever(top_k=4)
          │     无结果 → LLM 兜底流式
          └── 有结果 → prompt 拼接 → _DeepSeekChatModel.stream()
                          │
                          ▼  requests.post(stream=True)
                    DeepSeek 上游 SSE 协议
                          │
                    resp.iter_lines() 解析上游 delta.content
                          │
                    yield chunk  ← 一层层冒泡
                          │
                          ▼
                yield f"data: {json.dumps({type:'text', content:chunk})}\n\n"
                          │
                          ▼
                Django StreamingHttpResponse 持续 flush 给浏览器
                          │
                          ▼
                前端 fetch + ReadableStream.getReader() 手动拆 \n\n
```

### 关键设计点

| 点 | 说明 |
|---|---|
| **为什么不是 EventSource？** | EventSource 只支持 GET + query string，而这里要 POST + JSON body（课程 ID、问题），所以前端用原生 `fetch` 手动解析 SSE 协议 |
| **SSE 事件格式** | 统一 `data: {JSON}\n\n`，JSON 中 `type` 字段区分：`text`（token 片段）、`done`（结束，带 `from_cache`）、`error`（异常） |
| **同步流式** | Django + `requests.post(stream=True)`，不是 async/websocket。实现简单，代价是每个请求占一个 Gunicorn worker |
| **无心跳** | 当前未实现 keepalive（`: \n\n`），上游 LLM 长时间不出 token 时有可能被 nginx/LB 超时断开——可作为后续优化 |
| **取消支持** | 前端可用 `AbortController` 取消请求，但后端 generator 未显式捕获 `GeneratorExit` 去关闭上游 HTTP 连接——半支持，建议补上 |

### 相关文件速查

- 后端视图：<mcfile name="views.py" path="bakend/courses/views.py"></mcfile> `AskCourseStreamView`（同步版是相邻的 `AskCourseView`）
- RAG 引擎流式层：<mcfile name="rag_engine.py" path="bakend/courses/rag_engine.py"></mcfile> `ask_course_stream` + `_DeepSeekChatModel.stream`
- 前端 API 封装：<mcfile name="course.js" path="front/src/api/course.js"></mcfile> `askCourseStream`
- 前端调用点：<mcfile name="ALLCourses.vue" path="front/src/views/ALLCourses.vue"></mcfile>

---

## 📊 核心量化参数

以下数值**均从代码直接提取**，与运行行为一致，后续改动时记得同步更新 README：

| 参数 | 当前值 | 代码位置 | 说明 |
|------|-------|---------|------|
| 教材切分块大小 | 500 | `courses/rag_engine.py` `split_text()` | 按段落优先切分，回退到字符切分 |
| 教材切分重叠 | 50 | `courses/rag_engine.py` `split_text()` | 保证语义连贯 |
| RAG 检索 Top-K | **4** | `courses/views.py` `ask_course(..., top_k=4)` | 之前 README 里写的 5 是过时描述 |
| 同步问答缓存 TTL | 1800 秒（30 分钟） | `courses/views.py` `cache.set(..., timeout=1800)` | 仅缓存有教材检索结果的回答 |
| Celery 摘要缓存 TTL | **3600 秒（1 小时）** | `ai_tasks/tasks.py` `cache.set(..., timeout=3600)` + `SummaryTask` 模型 | 之前 README 里写的 24h 是过时描述 |
| LLM 上游 timeout | 120 秒 | `courses/rag_engine.py` `requests.post(..., timeout=120)` | DeepSeek HTTP 调用超时 |
| SimpleJWT access token 有效期 | 由 settings 中 `SIMPLE_JWT.ACCESS_TOKEN_LIFETIME` 控制 | `bakend/settings.py` | 刷新 token 同理 |
| Celery 失败重试次数 | 默认 3 次（指数退避） | `ai_tasks/tasks.py` `@shared_task(retry_kwargs=...)` | 调用 `self.retry()` |

---

## ⚠️ 已知限制与后续优化方向

这些是当前版本明确存在或可预见的短板，按优先级排列：

1. **同步流式占 worker**：Django + requests `stream=True` 是阻塞的，一个长问答会占一个 Gunicorn worker 直到结束。生产并发上来后会成为瓶颈——可考虑换成 Django async view + `httpx.AsyncClient.stream()`。
2. **SSE 无 keepalive 心跳**：上游 LLM 偶发性沉默（比如推理链），中间没有 `: \n\n` 心跳，nginx/CDN 默认 60s 超时可能切断连接。建议在 `event_stream()` 里加定时心跳（`threading.Timer` 或改成 async 后用 `asyncio.sleep`）。
3. **兜底回答判定脆弱**：靠 `"尚未上传教材资料" not in full_answer` 判断是不是兜底回答，完全依赖 prompt 文案。改成一个显式 flag（RAG 引擎返回 `(answer, has_refs)`，流式接口也返回元组）会更稳。
4. **课程隔离靠 collection 名，缺乏 ACL**：ChromaDB 是本地文件存储，没有细粒度权限控制。如果未来变成多实例或向量库独立部署，需要在检索层加显式的 `course_id` 过滤（当前 Chroma 已经是按 collection 隔离，暂时够用，但架构上要注意）。
5. **Redis 缓存与 ChromaDB 双写一致性**：删除教材时，ChromaDB collection 清了，但 Redis 里的旧问答缓存（`course_qa:{id}:{hash}`）不会自动失效，学生可能还能命中旧答案。可在教材删除接口里主动扫 key 清缓存（`SCAN course_qa:{course_id}:*`）。
6. **教师移除学生 / 学生退课后，该学生的 `CourseDialog` + 私信历史**：目前是软删除或保留，未做级联清理。可根据业务需要决定是否清空。
7. **Windows 下 Celery `-P solo`**：开发机必须 `celery -A bakend worker -l info -P solo`（Windows 不支持 prefork），部署到 Linux 后可以改 prefork 提高并发。
8. **前端 fetch 手动解析 SSE 无取消回写**：浏览器端虽然可以 `AbortController` 取消，但后端 generator 没捕获 `GeneratorExit` 关闭上游 HTTP 连接，会留下 zombie 连接。

---

## 📁 项目目录

```
studentclass/
├── README.md
├── front/                          # Vue 3 前端
│   ├── src/
│   │   ├── api/                    # axios 接口封装
│   │   ├── views/                  # 页面组件
│   │   ├── router/                 # 路由
│   │   └── stores/                 # Pinia 状态
│   └── package.json
└── bakend/                         # Django 后端
    ├── bakend/                     # 项目配置
    │   ├── settings.py             # 全局配置（含 AI/Redis/MySQL/SimpleJWT）
    │   ├── celery.py               # Celery 配置
    │   └── urls.py
    ├── users/                      # 用户 + JWT 鉴权（学生/教师/管理员三种角色）
    ├── courses/                    # 课程 + RAG 引擎
    │   ├── rag_engine.py           # ⭐ RAG 核心（切分/向量化/检索/DeepSeek 流式）
    │   ├── parsers.py              # 教材解析（PDF/DOCX/PPTX/TXT/MD）
    │   ├── models.py               # Course / CourseMaterial / 课表 / 邀请码
    │   ├── utils.py                # 选课时间冲突校验
    │   └── views.py                # 同步问答 + SSE 流式问答
    ├── ai_tasks/                   # Celery 异步任务（教材摘要）
    │   ├── tasks.py                # ⭐ generate_summary + Redis 缓存 + 重试
    │   ├── models.py               # SummaryTask 任务状态持久化
    │   └── views.py / urls.py      # 触发 + 轮询接口
    └── chat/                       # 聊天模块（同时包含两类功能）
        ├── models.py               # CourseDialog / AIMessage（课程 AI 对话历史）+ DirectMessage / Conversation（师生点对点私信，含已读/软删除）
        ├── views.py                # 课程 AI 问答入口 + 私信接口
        └── utils_time.py           # 时间工具
```

---

## 📄 License

MIT
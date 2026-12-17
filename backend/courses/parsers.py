import os


def extract_text(file_path):
    """
    从教材文件中提取纯文本。
    支持：.pdf / .docx / .pptx / .txt / .md
    解析失败时返回空字符串（不要返回错误串，否则会被当成教材内容入库向量化！）
    """
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == '.pdf':
            import pdfplumber
            texts = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    texts.append(page.extract_text() or '')
            return '\n'.join(texts)
        elif ext == '.docx':
            from docx import Document
            doc = Document(file_path)
            return '\n'.join(p.text for p in doc.paragraphs)
        elif ext == '.pptx':
            from pptx import Presentation
            prs = Presentation(file_path)
            texts = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, 'text') and shape.text.strip():
                        texts.append(shape.text)
            return '\n'.join(texts)
        elif ext in ('.txt', '.md'):
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        else:
            print(f"[parser] 不支持的文件格式: {ext}")
            return ''
    except Exception as e:
        # 打印日志但不把错误串返回——避免被当成教材内容向量化入库
        import traceback
        print(f"[parser] 解析 {file_path} 失败: {e}")
        traceback.print_exc()
        return ''
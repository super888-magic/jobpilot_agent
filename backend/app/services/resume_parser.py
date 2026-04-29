import re
from pathlib import Path

from pypdf import PdfReader

from app.schemas import ResumeProfile

COMMON_SKILLS = [
    "Python",
    "FastAPI",
    "React",
    "TypeScript",
    "PostgreSQL",
    "Docker",
    "RAG",
    "Agent",
    "LLM",
    "LangChain",
    "SQL",
    "Redis",
    "Kubernetes",
]


def extract_pdf_text(path: Path) -> str:
    try:
        reader = PdfReader(str(path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception as exc:
        raise ValueError("PDF 解析失败，请确认文件不是扫描件或加密 PDF") from exc
    if not text:
        raise ValueError("PDF 未提取到文本，请上传文本型简历")
    return text


def parse_resume_text(text: str) -> ResumeProfile:
    normalized = text.replace("，", ",")
    skills = [skill for skill in COMMON_SKILLS if re.search(re.escape(skill), normalized, re.IGNORECASE)]
    lines = [line.strip() for line in normalized.splitlines() if line.strip()]
    projects = [line for line in lines if any(word in line for word in ["项目", "系统", "平台", "Agent", "RAG"])][:6]
    education = [line for line in lines if any(word in line for word in ["大学", "学院", "本科", "硕士", "学士"])][:4]
    target_keywords = sorted(set(skills + ["AI应用工程师", "大模型应用", "后端服务"]))[:12]
    return ResumeProfile(skills=skills, projects=projects, education=education, target_keywords=target_keywords)

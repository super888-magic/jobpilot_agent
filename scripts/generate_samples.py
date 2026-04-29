import csv
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
RESUME_DIR = SAMPLES / "resumes"

NAMES = [
    "陈一鸣",
    "李若彤",
    "王思远",
    "赵佳宁",
    "周子航",
    "林可欣",
    "吴浩然",
    "郑雨桐",
    "孙明轩",
    "何嘉怡",
    "郭宇辰",
    "马依琳",
    "高俊杰",
    "梁诗涵",
    "罗天宇",
    "宋雨泽",
    "唐芷晴",
    "许晨曦",
    "韩奕凡",
    "邓欣然",
]

PERSONAS = [
    ("AI应用工程师", ["Python", "FastAPI", "RAG", "Agent", "PostgreSQL"], "企业知识库问答系统"),
    ("大模型应用开发工程师", ["Python", "LangChain", "LLM", "Docker", "Redis"], "招聘 JD 智能分析平台"),
    ("后端开发工程师", ["Python", "FastAPI", "SQL", "PostgreSQL", "Docker"], "校园项目管理系统"),
    ("数据分析工程师", ["Python", "Pandas", "SQL", "Tableau", "LLM"], "销售预测分析看板"),
    ("AI产品工程师", ["React", "TypeScript", "Python", "Prompt", "Agent"], "AI 工作流编排工具"),
]

ROLE_SLUGS = {
    "AI应用工程师": "ai_application_engineer",
    "大模型应用开发工程师": "llm_application_engineer",
    "后端开发工程师": "backend_engineer",
    "数据分析工程师": "data_analyst",
    "AI产品工程师": "ai_product_engineer",
}

COMPANIES = [
    "云栖智能",
    "星河科技",
    "启明数据",
    "远景算法",
    "灵犀云",
    "青木智能",
    "北辰AI",
    "海川科技",
    "数翼平台",
    "未来工场",
    "智链互联",
    "蓝鲸云服",
    "光合数据",
    "映山科技",
    "凌云智算",
    "微澜智能",
    "新火科技",
    "墨斗科技",
    "天枢软件",
    "知行云",
]

ROLES = [
    ("AI应用工程师", "Python FastAPI LLM RAG Agent PostgreSQL", "负责大模型应用开发、RAG 检索增强、Agent 工具调用和后端 API 设计"),
    ("大模型应用开发工程师", "Python LangChain Redis Docker", "建设企业知识库问答、提示词工程、结构化输出校验和模型效果评测"),
    ("Agent工程师", "Python React Agent Workflow", "负责自动化 Agent 工作流、任务拆解、工具调用和人机协同界面"),
    ("后端开发工程师", "Python FastAPI PostgreSQL Docker", "负责业务服务、数据库设计、接口性能优化和部署运维"),
    ("数据分析工程师", "Python SQL Pandas BI", "负责数据清洗、指标体系、可视化看板和智能报告生成"),
    ("AI平台工程师", "Python Docker Kubernetes PostgreSQL", "负责模型服务部署、任务队列、监控告警和成本控制"),
    ("前端开发工程师", "React TypeScript Ant Design", "负责工作台界面、数据表格、上传流程和用户体验优化"),
    ("算法工程师", "Python PyTorch NLP LLM", "负责文本匹配、排序模型、召回评测和算法实验"),
]

CITIES = ["上海", "杭州", "北京", "深圳", "广州", "南京", "成都", "武汉", "远程"]


def register_font() -> str:
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for path in candidates:
        if path.exists():
            pdfmetrics.registerFont(TTFont("CJK", str(path)))
            return "CJK"
    return "Helvetica"


def draw_wrapped(c: canvas.Canvas, text: str, x: int, y: int, font: str, size: int = 10, width: int = 72) -> int:
    c.setFont(font, size)
    line = ""
    for char in text:
        if len(line) >= width:
            c.drawString(x, y, line)
            y -= 16
            line = ""
        line += char
    if line:
        c.drawString(x, y, line)
        y -= 16
    return y


def build_resumes(font: str) -> list[dict]:
    RESUME_DIR.mkdir(parents=True, exist_ok=True)
    for old_pdf in RESUME_DIR.glob("*.pdf"):
        old_pdf.unlink()
    rows = []
    profiles = []
    for idx, name in enumerate(NAMES, start=1):
        role, skills, project = PERSONAS[(idx - 1) % len(PERSONAS)]
        city = CITIES[(idx + 1) % len(CITIES)]
        file_name = f"resume_{idx:02d}_{ROLE_SLUGS[role]}.pdf"
        path = RESUME_DIR / file_name
        c = canvas.Canvas(str(path), pagesize=A4)
        y = 800
        c.setFont(font, 18)
        c.drawString(48, y, f"{name} - {role}")
        y -= 34
        for section in [
            f"求职目标：{role}，目标城市：{city}，期望方向：大模型应用、智能工作流、企业级 AI 工具。",
            f"核心技能：{', '.join(skills)}，熟悉 REST API、数据库建模、异步任务、模型调用和效果评测。",
            f"项目经历：{project}。负责需求分析、后端接口、模型提示词、结构化 JSON 输出校验和前端交互联调。",
            "项目成果：完成从文档解析、数据入库、检索排序到生成建议的闭环；支持错误重试、成本记录和演示数据初始化。",
            "教育背景：软件工程本科，应届毕业生，课程包含数据结构、数据库系统、机器学习、Web 开发和云计算基础。",
        ]:
            y = draw_wrapped(c, section, 48, y, font)
            y -= 8
        c.save()
        profile = {
            "id": idx,
            "name": name,
            "target_role": role,
            "city": city,
            "skills": skills,
            "project": project,
            "pdf": f"resumes/{file_name}",
        }
        profiles.append(profile)
        rows.append(profile)
    (SAMPLES / "resume_profiles.json").write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SAMPLES / "resume_index.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "target_role", "city", "skills", "project", "pdf"])
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "skills": " ".join(row["skills"])})
    return profiles


def build_jobs() -> None:
    rows = []
    for idx in range(1, 101):
        company = COMPANIES[(idx - 1) % len(COMPANIES)]
        role, stack, jd = ROLES[(idx - 1) % len(ROLES)]
        city = CITIES[(idx * 2) % len(CITIES)]
        low = 12 + (idx % 10)
        high = low + 8 + (idx % 6)
        rows.append(
            {
                "company": f"{company}{idx:03d}",
                "title": role,
                "city": city,
                "salary": f"{low}k-{high}k",
                "tech_stack": stack,
                "source": ["Boss直聘", "拉勾", "猎聘", "官网", "内推池"][idx % 5],
                "url": f"https://example.com/jobs/{idx:03d}",
                "deadline": f"2026-0{5 + (idx % 2)}-{10 + (idx % 18):02d}",
                "jd": f"{jd}。要求具备工程落地意识，能独立完成需求拆解、接口联调、上线部署和复盘文档。",
            }
        )
    with (SAMPLES / "sample_jobs_100.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["company", "title", "city", "salary", "tech_stack", "source", "url", "deadline", "jd"],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    SAMPLES.mkdir(exist_ok=True)
    font = register_font()
    build_resumes(font)
    build_jobs()


if __name__ == "__main__":
    main()

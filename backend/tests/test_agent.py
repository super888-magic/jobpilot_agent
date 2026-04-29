from app.schemas import AnalyzeRequest, ResumeProfile
from app.services.agent import _heuristic_scores


class Job:
    def __init__(self, id, company, title, city, salary, jd, tech_stack):
        self.id = id
        self.company = company
        self.title = title
        self.city = city
        self.salary = salary
        self.jd = jd
        self.tech_stack = tech_stack


def test_heuristic_prioritizes_ai_job():
    profile = ResumeProfile(skills=["Python", "FastAPI", "Agent"], target_keywords=["AI应用工程师"], projects=["RAG Agent 系统"])
    jobs = [
        Job(1, "A", "后端工程师", "上海", "15k", "Java Spring", "Java"),
        Job(2, "B", "AI应用工程师", "上海", "20k", "Python FastAPI Agent RAG", "Python FastAPI Agent"),
    ]
    scores = _heuristic_scores(profile, jobs, AnalyzeRequest(city="上海", target_role="AI应用工程师", tech_stack=["Python"]))
    assert scores[0].job_id == 2
    assert scores[0].match_score >= scores[1].match_score


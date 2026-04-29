import json
import re
import time
from datetime import date, timedelta
from typing import Any

from openai import OpenAI
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.schemas import AnalyzeRequest, ResumeProfile, ScoreDimensions


class ScoredJob(BaseModel):
    job_id: int
    match_score: int
    priority: str
    reason: str
    risks: list[str]
    suggestions: list[str]
    dimensions: ScoreDimensions


class AgentScores(BaseModel):
    scores: list[ScoredJob]


def _score_sort_key(score: ScoredJob) -> tuple[int, int, int, int, int, int]:
    return (
        score.dimensions.city_match,
        score.dimensions.role_match,
        score.dimensions.salary_match,
        score.match_score,
        score.dimensions.growth_value,
        score.dimensions.skill_match,
    )


def _keywords(text: str) -> set[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+#.\-]*|[\u4e00-\u9fff]{2,}", text)
    return {token.lower() for token in tokens}


def _clamp(value: int) -> int:
    return max(0, min(100, value))


ROLE_TITLE_TERMS: dict[str, list[str]] = {
    "algorithm": ["算法", "机器学习", "深度学习"],
    "data": ["数据分析", "数据工程", "BI"],
    "ai_app": ["AI应用", "大模型应用", "Agent工程", "LLM应用"],
    "backend": ["后端", "服务端"],
    "frontend": ["前端"],
    "platform": ["平台", "DevOps", "云原生"],
}

ROLE_PROFILES: dict[str, list[str]] = {
    "algorithm": ["算法", "机器学习", "深度学习", "pytorch", "tensorflow", "nlp", "cv", "llm", "模型", "召回", "排序", "推荐", "实验", "评测"],
    "data": ["数据分析", "数据", "sql", "pandas", "bi", "指标", "可视化", "数据清洗", "报表"],
    "ai_app": ["ai应用", "大模型应用", "大模型", "llm", "rag", "agent", "fastapi", "应用开发"],
    "backend": ["后端", "api", "fastapi", "django", "flask", "服务端", "接口", "数据库"],
    "frontend": ["前端", "react", "typescript", "vue", "ant", "页面", "交互"],
    "platform": ["平台", "kubernetes", "docker", "devops", "工程化", "基础设施"],
}

ROLE_ALIASES: dict[str, str] = {
    "算法": "algorithm",
    "机器学习": "algorithm",
    "深度学习": "algorithm",
    "数据分析": "data",
    "数据": "data",
    "bi": "data",
    "ai应用": "ai_app",
    "大模型": "ai_app",
    "agent": "ai_app",
    "后端": "backend",
    "服务端": "backend",
    "前端": "frontend",
    "平台": "platform",
}


def _role_key(target_role: str | None) -> str | None:
    text = (target_role or "").lower()
    for keyword, key in ROLE_ALIASES.items():
        if keyword in text:
            return key
    return None


def _salary_range(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    numbers = [int(item) for item in re.findall(r"\d+", text)]
    if not numbers:
        return None
    if len(numbers) == 1:
        return numbers[0], numbers[0]
    low, high = numbers[0], numbers[1]
    return min(low, high), max(low, high)


def _salary_score(expected: str | None, actual: str | None) -> int:
    expected_range = _salary_range(expected)
    actual_range = _salary_range(actual)
    if not expected_range:
        return 75
    if not actual_range:
        return 55
    expected_low, expected_high = expected_range
    actual_low, actual_high = actual_range
    overlap = max(0, min(expected_high, actual_high) - max(expected_low, actual_low))
    expected_width = max(1, expected_high - expected_low)
    if overlap <= 0:
        return 45
    return _clamp(70 + int(30 * overlap / expected_width))


def _role_score(target_role: str | None, job: models.JobPost) -> tuple[int, list[str]]:
    target = (target_role or "").strip().lower()
    title = job.title.lower()
    searchable = " ".join([job.title, job.tech_stack or "", job.jd]).lower()
    role_key = _role_key(target_role)
    risks: list[str] = []

    if not target:
        return 75, risks
    if target in title or title in target:
        return 100, risks
    if role_key:
        title_terms = [term.lower() for term in ROLE_TITLE_TERMS[role_key]]
        related_terms = [term.lower() for term in ROLE_PROFILES[role_key]]
        title_matches = [term for term in title_terms if term in title]
        related_matches = [term for term in related_terms if term in searchable]

        if title_matches:
            return 98, risks
        if len(related_matches) >= 4:
            risks.append(f"同城没有完全命中 {target_role} 时，可作为相关岗位替代")
            return 82, risks
        if len(related_matches) >= 2:
            risks.append(f"岗位与 {target_role} 有部分相关，但方向不是完全一致")
            return 68, risks
        risks.append(f"岗位方向与目标 {target_role} 不匹配")
        return 35, risks

    target_terms = _keywords(target)
    job_terms = _keywords(searchable)
    overlap = target_terms & job_terms
    if overlap:
        return _clamp(70 + len(overlap) * 10), risks
    risks.append(f"岗位标题/JD 未体现目标方向 {target_role}")
    return 45, risks


def normalize_jobs(jobs: list[models.JobPost]) -> list[dict[str, Any]]:
    return [
        {
            "id": job.id,
            "company": job.company,
            "title": job.title,
            "city": job.city,
            "salary": job.salary,
            "tech_stack": job.tech_stack or "",
            "jd": job.jd[:600],
        }
        for job in jobs
    ]


def _heuristic_scores(
    profile: ResumeProfile,
    jobs: list[models.JobPost],
    preferences: AnalyzeRequest,
) -> list[ScoredJob]:
    profile_terms = _keywords(" ".join(profile.skills + profile.target_keywords + profile.projects))
    preferred_stack = {item.lower() for item in preferences.tech_stack}
    city_pref = preferences.city or ""
    results: list[ScoredJob] = []

    for job in jobs:
        searchable = " ".join([job.title, job.jd, job.tech_stack or ""])
        job_terms = _keywords(searchable)
        overlap = profile_terms & job_terms
        skill_score = _clamp(35 + len(overlap) * 8 + len(preferred_stack & job_terms) * 10)
        city_score = 100 if city_pref and city_pref in job.city else (75 if not city_pref else 35)
        role_score, role_risks = _role_score(preferences.target_role, job)
        salary_score = _salary_score(preferences.salary_expectation, job.salary)

        role_key = _role_key(preferences.target_role)
        growth_terms = ROLE_PROFILES.get(role_key or "", ["RAG", "Agent", "大模型", "LLM", "平台"])
        growth_score = 88 if any(term.lower() in searchable.lower() for term in growth_terms) else 62
        success_score = _clamp(int((city_score * 0.42) + (role_score * 0.34) + (salary_score * 0.14) + (skill_score * 0.10)))
        final_score = _clamp(
            int(
                city_score * 0.34
                + role_score * 0.28
                + salary_score * 0.18
                + growth_score * 0.10
                + skill_score * 0.07
                + success_score * 0.03
            )
        )
        priority = "高" if final_score >= 82 else "中" if final_score >= 68 else "低"
        risks = list(role_risks)
        if skill_score < 65:
            risks.append("技能关键词匹配不足，需要补充项目经历表达")
        if city_pref and city_pref not in job.city:
            risks.append("城市偏好不完全匹配")
        if salary_score < 60:
            risks.append("薪资期望与岗位区间重叠较少")
        focus_terms = ", ".join(sorted((preferred_stack & job_terms) or overlap)[:4]) or "目标岗位核心技能"
        suggestions = [
            f"简历摘要优先突出 {focus_terms} 相关经历",
            "投递前准备 2 分钟项目介绍，说明问题、方案、效果和工程取舍",
            f"面试准备：围绕 {job.title} 准备岗位方向、项目细节和业务落地三个追问",
        ]
        reason = (
            f"{job.company} 的 {job.title} 在岗位方向、城市、薪资和技能关键词上的综合匹配度为 {final_score} 分。"
            f"其中岗位方向 {role_score} 分，城市 {city_score} 分，薪资 {salary_score} 分。"
        )
        results.append(
            ScoredJob(
                job_id=job.id,
                match_score=final_score,
                priority=priority,
                reason=reason,
                risks=risks or ["暂无明显风险，建议优先投递"],
                suggestions=suggestions,
                dimensions=ScoreDimensions(
                    skill_match=skill_score,
                    city_match=city_score,
                    role_match=role_score,
                    salary_match=salary_score,
                    growth_value=growth_score,
                    success_probability=success_score,
                ),
            )
        )

    return sorted(results, key=_score_sort_key, reverse=True)

def _extract_json(content: str) -> dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.S)
        if not match:
            raise
        return json.loads(match.group(0))


def _merge_refined_scores(
    baseline_scores: list[ScoredJob],
    refined_scores: list[ScoredJob],
    allowed_job_ids: set[int],
) -> list[ScoredJob]:
    baseline_by_id = {score.job_id: score for score in baseline_scores}
    merged_by_id = dict(baseline_by_id)
    for score in refined_scores:
        if score.job_id in allowed_job_ids and score.job_id in baseline_by_id:
            merged_by_id[score.job_id] = score
    return sorted(merged_by_id.values(), key=_score_sort_key, reverse=True)


def _llm_scores(
    profile: ResumeProfile,
    jobs: list[models.JobPost],
    preferences: AnalyzeRequest,
) -> tuple[list[ScoredJob], dict[str, Any] | None]:
    baseline_scores = _heuristic_scores(profile, jobs, preferences)
    if not settings.zai_api_key:
        return baseline_scores, {"mode": "heuristic", "reason": "ZAI_API_KEY is empty"}

    # The full 100-job payload is too large and can time out. Rank locally first,
    # then let the model refine only the strongest candidates.
    top_k = min(8, len(baseline_scores))
    top_job_ids = {score.job_id for score in baseline_scores[:top_k]}
    top_jobs = [job for job in jobs if job.id in top_job_ids]
    client = OpenAI(api_key=settings.zai_api_key, base_url=settings.zai_base_url)
    payload = {
        "resume_profile": profile.model_dump(),
        "preferences": preferences.model_dump(),
        "jobs": normalize_jobs(top_jobs),
        "baseline_scores": [score.model_dump() for score in baseline_scores[:top_k]],
        "instruction": "只精排 jobs 中的候选岗位，不要新增或遗漏 job_id。",
    }
    expected_json = {
        "scores": [
            {
                "job_id": 1,
                "match_score": 88,
                "priority": "高",
                "reason": "中文推荐理由",
                "risks": ["中文风险"],
                "suggestions": ["中文建议"],
                "dimensions": {
                    "skill_match": 90,
                    "city_match": 100,
                    "role_match": 90,
                    "salary_match": 80,
                    "growth_value": 85,
                    "success_probability": 82,
                },
            }
        ]
    }
    messages = [
        {
            "role": "system",
            "content": (
                "你是中文求职投递规划 Agent。你的任务是根据简历画像、求职偏好、岗位列表和 baseline_scores，"
                "对候选岗位做精排并生成推荐理由、风险和行动建议。只返回严格 JSON，不要 Markdown，"
                "不要复述输入。必须返回顶层字段 scores。"
            ),
        },
        {
            "role": "user",
            "content": (
                "请只评估 input.jobs 中的岗位，返回 output_format 形状的 JSON。"
                "priority 只能是 高、中、低；所有 dimensions 分数必须是 0-100 的整数；"
                "job_id 必须来自 input.jobs。\n\n"
                f"output_format={json.dumps(expected_json, ensure_ascii=False)}\n\n"
                f"input={json.dumps(payload, ensure_ascii=False)}"
            ),
        },
    ]

    last_error: Exception | None = None
    request_variants = [
        {"response_format": {"type": "json_object"}},
    ]
    for index, extra in enumerate(request_variants, start=1):
        try:
            response = client.chat.completions.create(
                model=settings.zai_model,
                messages=messages,
                temperature=0.2,
                timeout=8,
                **extra,
            )
            content = response.choices[0].message.content or "{}"
            parsed = AgentScores.model_validate(_extract_json(content))
            usage = response.usage.model_dump() if response.usage else {}
            usage.update({"mode": "llm_refine", "refined_job_count": top_k, "attempt": index})
            return _merge_refined_scores(baseline_scores, parsed.scores, top_job_ids), usage
        except (ValidationError, json.JSONDecodeError, Exception) as exc:
            last_error = exc

    return baseline_scores, {
        "mode": "heuristic_fallback",
        "refined_job_count": top_k,
        "fallback_reason": str(last_error),
    }


def generate_tasks(scores: list[ScoredJob], jobs_by_id: dict[int, models.JobPost]) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    today = date.today()
    for index, score in enumerate(scores[:8]):
        job = jobs_by_id[score.job_id]
        due = today + timedelta(days=index // 2)
        tasks.append(
            {
                "job_id": job.id,
                "title": f"投递 {job.company} - {job.title}",
                "due_date": due.isoformat(),
                "status": "todo",
                "reason": score.reason,
            }
        )
        tasks.append(
            {
                "job_id": job.id,
                "title": f"定制 {job.title} 简历关键词",
                "due_date": due.isoformat(),
                "status": "todo",
                "reason": "根据岗位 JD 调整项目描述和技能关键词，提高简历筛选通过率",
            }
        )
        if score.priority == "高":
            tasks.append(
                {
                    "job_id": job.id,
                    "title": f"准备 {job.company} 面试追问清单",
                    "due_date": due.isoformat(),
                    "status": "todo",
                    "reason": "高优先级岗位，需要提前准备项目介绍和技术追问",
                }
            )
    return tasks


def run_agent(
    db: Session,
    user_id: int,
    resume: models.Resume,
    jobs: list[models.JobPost],
    preferences: AnalyzeRequest,
) -> tuple[models.AgentRun, list[models.JobScore], list[models.ApplicationTask]]:
    start = time.perf_counter()
    run = models.AgentRun(
        user_id=user_id,
        status="running",
        input_summary={
            "resume_id": resume.id,
            "job_count": len(jobs),
            "preferences": preferences.model_dump(),
            "chain": ["parse_resume", "normalize_jobs", "score_jobs", "generate_tasks"],
        },
        model=settings.zai_model if settings.zai_api_key else "heuristic-demo",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        profile = ResumeProfile.model_validate(resume.profile_json)
        scores, usage = _llm_scores(profile, jobs, preferences)
        jobs_by_id = {job.id: job for job in jobs}

        db.query(models.JobScore).filter(models.JobScore.user_id == user_id).delete()
        db.query(models.ApplicationTask).filter(models.ApplicationTask.user_id == user_id).delete()
        db.commit()

        score_rows: list[models.JobScore] = []
        for score in scores:
            if score.job_id not in jobs_by_id:
                continue
            row = models.JobScore(
                user_id=user_id,
                job_id=score.job_id,
                agent_run_id=run.id,
                match_score=score.match_score,
                priority=score.priority,
                reason=score.reason,
                risks=score.risks,
                suggestions=score.suggestions,
                dimensions=score.dimensions.model_dump(),
            )
            db.add(row)
            score_rows.append(row)

        task_rows: list[models.ApplicationTask] = []
        for task in generate_tasks(scores, jobs_by_id):
            row = models.ApplicationTask(user_id=user_id, agent_run_id=run.id, **task)
            db.add(row)
            task_rows.append(row)

        run.status = "success"
        run.duration_ms = int((time.perf_counter() - start) * 1000)
        run.token_usage = usage
        db.commit()
        for row in score_rows + task_rows:
            db.refresh(row)
        db.refresh(run)
        return run, score_rows, task_rows
    except Exception as exc:
        run.status = "failed"
        run.duration_ms = int((time.perf_counter() - start) * 1000)
        run.error_message = str(exc)
        db.commit()
        db.refresh(run)
        raise

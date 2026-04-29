from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.db import Base, engine, get_db
from app.deps import get_current_user
from app.schemas import (
    AgentRunOut,
    AnalyzeRequest,
    AnalyzeResponse,
    ApplicationTaskOut,
    CsvImportResponse,
    EvalResponse,
    JobOut,
    JobScoreOut,
    LoadDemoRequest,
    LoadDemoResponse,
    LoginRequest,
    ResumeOut,
    SampleCatalog,
    TaskUpdate,
    TokenResponse,
    UserCreate,
    UserOut,
)
from app.security import create_access_token, hash_password, verify_password
from app.services.agent import run_agent
from app.services.csv_importer import import_jobs_csv
from app.services.resume_parser import extract_pdf_text, parse_resume_text
from app.services.sample_library import get_sample_catalog, get_sample_jobs_bytes, get_sample_resume_pdf

Base.metadata.create_all(bind=engine)

app = FastAPI(title="JobPilot Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/auth/register", response_model=TokenResponse)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> TokenResponse:
    exists = db.query(models.User).filter(models.User.email == payload.email).first()
    if exists:
        raise HTTPException(status_code=409, detail="邮箱已注册")
    user = models.User(email=payload.email, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(str(user.id)))


@app.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="邮箱或密码错误")
    return TokenResponse(access_token=create_access_token(str(user.id)))


@app.get("/auth/me", response_model=UserOut)
def me(user: models.User = Depends(get_current_user)) -> models.User:
    return user


@app.post("/resumes/upload", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeOut:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="请上传 PDF 简历")
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    path = upload_dir / f"user-{user.id}-resume.pdf"
    path.write_bytes(await file.read())
    try:
        text = extract_pdf_text(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    profile = parse_resume_text(text)
    db.query(models.Resume).filter(models.Resume.user_id == user.id).delete()
    resume = models.Resume(user_id=user.id, file_path=str(path), raw_text=text, profile_json=profile.model_dump())
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return ResumeOut(id=resume.id, raw_text_preview=text[:500], profile=profile, created_at=resume.created_at)


@app.get("/resumes/current", response_model=ResumeOut)
def get_resume(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeOut:
    resume = (
        db.query(models.Resume)
        .filter(models.Resume.user_id == user.id)
        .order_by(desc(models.Resume.created_at))
        .first()
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="尚未上传简历")
    return ResumeOut(
        id=resume.id,
        raw_text_preview=resume.raw_text[:500],
        profile=resume.profile_json,
        created_at=resume.created_at,
    )


@app.post("/jobs/import-csv", response_model=CsvImportResponse)
async def import_jobs(
    file: UploadFile = File(...),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CsvImportResponse:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="请上传 CSV 文件")
    imported, skipped, invalid_rows = import_jobs_csv(db, user.id, await file.read())
    return CsvImportResponse(imported=imported, skipped_duplicates=skipped, invalid_rows=invalid_rows)


@app.get("/jobs", response_model=list[JobOut])
def list_jobs(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[models.JobPost]:
    return (
        db.query(models.JobPost)
        .filter(models.JobPost.user_id == user.id)
        .order_by(desc(models.JobPost.created_at))
        .all()
    )


@app.get("/samples/catalog", response_model=SampleCatalog)
def sample_catalog(user: models.User = Depends(get_current_user)) -> SampleCatalog:
    return get_sample_catalog()


@app.post("/samples/load-demo", response_model=LoadDemoResponse)
def load_demo_data(
    payload: LoadDemoRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoadDemoResponse:
    try:
        sample_pdf = get_sample_resume_pdf(payload.resume_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    target_pdf = upload_dir / f"user-{user.id}-sample-{payload.resume_id}.pdf"
    target_pdf.write_bytes(sample_pdf.read_bytes())
    text = extract_pdf_text(target_pdf)
    profile = parse_resume_text(text)

    if payload.replace_existing:
        db.query(models.ApplicationTask).filter(models.ApplicationTask.user_id == user.id).delete()
        db.query(models.JobScore).filter(models.JobScore.user_id == user.id).delete()
        db.query(models.AgentRun).filter(models.AgentRun.user_id == user.id).delete()
        db.query(models.JobPost).filter(models.JobPost.user_id == user.id).delete()
        db.query(models.Resume).filter(models.Resume.user_id == user.id).delete()
        db.commit()

    resume = models.Resume(user_id=user.id, file_path=str(target_pdf), raw_text=text, profile_json=profile.model_dump())
    db.add(resume)
    db.commit()
    db.refresh(resume)

    imported, skipped, invalid_rows = import_jobs_csv(db, user.id, get_sample_jobs_bytes())
    resume_out = ResumeOut(id=resume.id, raw_text_preview=text[:500], profile=profile, created_at=resume.created_at)
    return LoadDemoResponse(
        resume=resume_out,
        imported_jobs=imported,
        skipped_duplicates=skipped,
        invalid_rows=invalid_rows,
    )


@app.post("/agent/analyze", response_model=AnalyzeResponse)
def analyze(
    payload: AnalyzeRequest,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    resume = db.query(models.Resume).filter(models.Resume.user_id == user.id).first()
    if resume is None:
        raise HTTPException(status_code=400, detail="请先上传简历")
    jobs = db.query(models.JobPost).filter(models.JobPost.user_id == user.id).all()
    if not jobs:
        raise HTTPException(status_code=400, detail="请先导入岗位 CSV")
    try:
        run, scores, tasks = run_agent(db, user.id, resume, jobs, payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Agent 分析失败: {exc}") from exc
    return AnalyzeResponse(run=run, recommendations=scores, tasks=tasks)


@app.get("/agent/runs/{run_id}", response_model=AgentRunOut)
def get_run(
    run_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> models.AgentRun:
    run = db.get(models.AgentRun, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="运行记录不存在")
    return run


@app.get("/recommendations", response_model=list[JobScoreOut])
def recommendations(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[models.JobScore]:
    return (
        db.query(models.JobScore)
        .filter(models.JobScore.user_id == user.id)
        .order_by(desc(models.JobScore.match_score), desc(models.JobScore.created_at))
        .all()
    )


@app.get("/applications/tasks", response_model=list[ApplicationTaskOut])
def tasks(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[models.ApplicationTask]:
    return (
        db.query(models.ApplicationTask)
        .filter(models.ApplicationTask.user_id == user.id)
        .order_by(models.ApplicationTask.due_date, models.ApplicationTask.id)
        .all()
    )


@app.patch("/applications/tasks/{task_id}", response_model=ApplicationTaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> models.ApplicationTask:
    task = db.get(models.ApplicationTask, task_id)
    if task is None or task.user_id != user.id:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.status = payload.status
    db.commit()
    db.refresh(task)
    return task


@app.get("/dashboard")
def dashboard(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    top_scores = (
        db.query(models.JobScore)
        .filter(models.JobScore.user_id == user.id)
        .order_by(desc(models.JobScore.match_score))
        .limit(5)
        .all()
    )
    task_rows = db.query(models.ApplicationTask).filter(models.ApplicationTask.user_id == user.id).all()
    done_count = sum(1 for task in task_rows if task.status == "done")
    high_count = (
        db.query(func.count(models.JobScore.id))
        .filter(models.JobScore.user_id == user.id, models.JobScore.priority == "高")
        .scalar()
        or 0
    )
    return {
        "job_count": db.query(func.count(models.JobPost.id)).filter(models.JobPost.user_id == user.id).scalar() or 0,
        "recommendation_count": db.query(func.count(models.JobScore.id)).filter(models.JobScore.user_id == user.id).scalar() or 0,
        "task_count": len(task_rows),
        "done_task_count": done_count,
        "todo_task_count": len(task_rows) - done_count,
        "high_priority_count": high_count,
        "run_count": db.query(func.count(models.AgentRun.id)).filter(models.AgentRun.user_id == user.id).scalar() or 0,
        "top_recommendations": [
            {
                "company": score.job.company,
                "title": score.job.title,
                "score": score.match_score,
                "priority": score.priority,
            }
            for score in top_scores
        ],
    }


@app.post("/eval/run-samples", response_model=EvalResponse)
def run_samples(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)) -> EvalResponse:
    scores = (
        db.query(models.JobScore)
        .filter(models.JobScore.user_id == user.id)
        .order_by(desc(models.JobScore.match_score))
        .limit(3)
        .all()
    )
    if len(scores) < 3:
        return EvalResponse(passed=False, message="推荐结果少于 3 条，请先运行 Agent 分析", top_companies=[])
    companies = [score.job.company for score in scores]
    passed = scores[0].match_score >= scores[-1].match_score and any(
        keyword in scores[0].job.title for keyword in ["AI", "大模型", "Agent", "应用"]
    )
    message = "Top 3 排序符合样例预期" if passed else "Top 3 排序需要人工复核"
    return EvalResponse(passed=passed, message=message, top_companies=companies)

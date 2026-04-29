from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=6)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeProfile(BaseModel):
    skills: list[str] = []
    projects: list[str] = []
    education: list[str] = []
    target_keywords: list[str] = []


class ResumeOut(BaseModel):
    id: int
    raw_text_preview: str
    profile: ResumeProfile
    created_at: datetime


class JobOut(BaseModel):
    id: int
    company: str
    title: str
    city: str
    salary: str
    jd: str
    source: str | None = None
    url: str | None = None
    tech_stack: str | None = None
    deadline: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InvalidCsvRow(BaseModel):
    row_number: int
    reason: str


class CsvImportResponse(BaseModel):
    imported: int
    skipped_duplicates: int
    invalid_rows: list[InvalidCsvRow]


class AnalyzeRequest(BaseModel):
    city: str | None = None
    target_role: str | None = None
    salary_expectation: str | None = None
    tech_stack: list[str] = []


class AgentRunOut(BaseModel):
    id: int
    status: str
    input_summary: dict[str, Any]
    model: str
    duration_ms: int | None
    token_usage: dict[str, Any] | None
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ScoreDimensions(BaseModel):
    skill_match: int = Field(ge=0, le=100)
    city_match: int = Field(ge=0, le=100)
    role_match: int = Field(ge=0, le=100)
    salary_match: int = Field(ge=0, le=100)
    growth_value: int = Field(ge=0, le=100)
    success_probability: int = Field(ge=0, le=100)


class JobScoreOut(BaseModel):
    id: int
    job: JobOut
    match_score: int
    priority: str
    reason: str
    risks: list[str]
    suggestions: list[str]
    dimensions: ScoreDimensions
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationTaskOut(BaseModel):
    id: int
    job: JobOut
    title: str
    due_date: str
    status: str
    reason: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskUpdate(BaseModel):
    status: str = Field(pattern="^(todo|doing|done)$")


class AnalyzeResponse(BaseModel):
    run: AgentRunOut
    recommendations: list[JobScoreOut]
    tasks: list[ApplicationTaskOut]


class EvalResponse(BaseModel):
    passed: bool
    message: str
    top_companies: list[str]


class SampleResume(BaseModel):
    id: int
    name: str
    target_role: str
    city: str
    skills: list[str]
    project: str
    pdf: str


class SampleCatalog(BaseModel):
    resumes: list[SampleResume]
    job_count: int
    job_file: str


class LoadDemoRequest(BaseModel):
    resume_id: int = Field(default=1, ge=1, le=20)
    replace_existing: bool = True


class LoadDemoResponse(BaseModel):
    resume: ResumeOut
    imported_jobs: int
    skipped_duplicates: int
    invalid_rows: list[InvalidCsvRow]

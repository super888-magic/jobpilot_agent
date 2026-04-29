import json
from pathlib import Path

from app.schemas import SampleCatalog, SampleResume


ROOT = Path(__file__).resolve().parents[3]
SAMPLES_DIR = ROOT / "samples"
RESUME_PROFILES = SAMPLES_DIR / "resume_profiles.json"
JOBS_CSV = SAMPLES_DIR / "sample_jobs_100.csv"


def get_sample_catalog() -> SampleCatalog:
    resumes = json.loads(RESUME_PROFILES.read_text(encoding="utf-8"))
    job_count = max(0, len(JOBS_CSV.read_text(encoding="utf-8-sig").splitlines()) - 1)
    return SampleCatalog(
        resumes=[SampleResume.model_validate(item) for item in resumes],
        job_count=job_count,
        job_file="samples/sample_jobs_100.csv",
    )


def get_sample_resume_pdf(resume_id: int) -> Path:
    catalog = get_sample_catalog()
    match = next((resume for resume in catalog.resumes if resume.id == resume_id), None)
    if match is None:
        raise ValueError("样例简历不存在")
    path = SAMPLES_DIR / match.pdf
    if not path.exists():
        raise ValueError("样例简历 PDF 文件不存在")
    return path


def get_sample_jobs_bytes() -> bytes:
    return JOBS_CSV.read_bytes()

import csv
import io
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models
from app.schemas import InvalidCsvRow

REQUIRED_COLUMNS = {"company", "title", "city", "salary", "jd"}
OPTIONAL_COLUMNS = {"source", "url", "tech_stack", "deadline"}


def import_jobs_csv(db: Session, user_id: int, content: bytes) -> tuple[int, int, list[InvalidCsvRow]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return 0, 0, [InvalidCsvRow(row_number=1, reason="CSV 缺少表头")]

    missing = REQUIRED_COLUMNS - set(reader.fieldnames)
    if missing:
        return 0, 0, [InvalidCsvRow(row_number=1, reason=f"缺少必填列: {', '.join(sorted(missing))}")]

    batch_id = str(uuid.uuid4())
    imported = 0
    skipped_duplicates = 0
    invalid_rows: list[InvalidCsvRow] = []

    for index, row in enumerate(reader, start=2):
        cleaned = {key: (value or "").strip() for key, value in row.items()}
        empty_required = [column for column in REQUIRED_COLUMNS if not cleaned.get(column)]
        if empty_required:
            invalid_rows.append(InvalidCsvRow(row_number=index, reason=f"必填字段为空: {', '.join(empty_required)}"))
            continue

        job = models.JobPost(
            user_id=user_id,
            company=cleaned["company"],
            title=cleaned["title"],
            city=cleaned["city"],
            salary=cleaned["salary"],
            jd=cleaned["jd"],
            source=cleaned.get("source") or None,
            url=cleaned.get("url") or None,
            tech_stack=cleaned.get("tech_stack") or None,
            deadline=cleaned.get("deadline") or None,
            import_batch=batch_id,
        )
        db.add(job)
        try:
            db.commit()
            imported += 1
        except IntegrityError:
            db.rollback()
            skipped_duplicates += 1

    return imported, skipped_duplicates, invalid_rows


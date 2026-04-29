from app.services.csv_importer import import_jobs_csv


def test_csv_missing_required_columns(db_session=None):
    from app.db import SessionLocal

    db = SessionLocal()
    imported, skipped, invalid = import_jobs_csv(db, 1, b"company,title\nA,B\n")
    db.close()
    assert imported == 0
    assert skipped == 0
    assert "缺少必填列" in invalid[0].reason


def test_import_skips_duplicates(token, client):
    csv_data = "company,title,city,salary,jd\nA,AI应用工程师,上海,20k,Python Agent\nA,AI应用工程师,上海,20k,Python Agent\n"
    files = {"file": ("jobs.csv", csv_data.encode("utf-8"), "text/csv")}
    response = client.post("/jobs/import-csv", headers={"Authorization": f"Bearer {token}"}, files=files)
    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 1
    assert body["skipped_duplicates"] == 1


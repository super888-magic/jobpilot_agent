import io

from reportlab.pdfgen import canvas


def make_pdf() -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    c.drawString(100, 750, "AI应用工程师 简历 Python FastAPI Agent RAG 项目 本科")
    c.save()
    return buffer.getvalue()


def test_full_flow(client, token):
    headers = {"Authorization": f"Bearer {token}"}
    resume = {"file": ("resume.pdf", make_pdf(), "application/pdf")}
    assert client.post("/resumes/upload", headers=headers, files=resume).status_code == 200

    csv_data = "company,title,city,salary,jd,tech_stack\nA,AI应用工程师,上海,20k,Python FastAPI Agent RAG,Python FastAPI Agent\nB,后端工程师,北京,18k,Java Spring,Java\n"
    jobs = {"file": ("jobs.csv", csv_data.encode("utf-8"), "text/csv")}
    assert client.post("/jobs/import-csv", headers=headers, files=jobs).status_code == 200

    response = client.post(
        "/agent/analyze",
        headers=headers,
        json={"city": "上海", "target_role": "AI应用工程师", "salary_expectation": "18k", "tech_stack": ["Python"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "success"
    assert body["recommendations"][0]["job"]["company"] == "A"
    assert body["tasks"]

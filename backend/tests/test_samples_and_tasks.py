def test_load_demo_data_and_update_task(client, token):
    headers = {"Authorization": f"Bearer {token}"}

    catalog = client.get("/samples/catalog", headers=headers)
    assert catalog.status_code == 200
    assert len(catalog.json()["resumes"]) == 20
    assert catalog.json()["job_count"] == 100

    load = client.post("/samples/load-demo", headers=headers, json={"resume_id": 1, "replace_existing": True})
    assert load.status_code == 200
    assert load.json()["imported_jobs"] == 100

    analyze = client.post(
        "/agent/analyze",
        headers=headers,
        json={"city": "上海", "target_role": "AI应用工程师", "salary_expectation": "18k-28k", "tech_stack": ["Python", "FastAPI"]},
    )
    assert analyze.status_code == 200
    tasks = analyze.json()["tasks"]
    assert tasks

    updated = client.patch(f"/applications/tasks/{tasks[0]['id']}", headers=headers, json={"status": "done"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"

    dashboard = client.get("/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["done_task_count"] == 1

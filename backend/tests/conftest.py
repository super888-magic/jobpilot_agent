import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_jobpilot.db"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["ZAI_API_KEY"] = ""

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def token(client):
    response = client.post("/auth/register", json={"email": "demo@example.com", "password": "password123"})
    return response.json()["access_token"]

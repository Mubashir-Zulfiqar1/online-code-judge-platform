import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.seed import seed_all


def make_settings() -> Settings:
    return Settings(
        database_url="sqlite://", secret_key="test-secret",
        secret_is_default=False, token_ttl_hours=1, seed_demo=False,
        admin_email="admin@example.com", admin_password="admin-pass-123",
        admin_name="Test Admin", llm_api_url="", llm_api_key="",
        llm_model="test", cors_origins=("http://localhost:3000",))


@pytest.fixture()
def app(tmp_path):
    url = f"sqlite:///{tmp_path}/test.db"
    application = create_app(make_settings(), database_url=url)
    with application.state.SessionLocal() as db:
        seed_all(db, make_settings(), demo=True)
    return application


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_token(client):
    r = client.post("/api/auth/admin/login", json={
        "email": "admin@example.com", "password": "admin-pass-123"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture()
def teacher_token(client):
    r = client.post("/api/auth/login", json={
        "email": "teacher1@example.com", "password": "demo-password"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture()
def student_token(client):
    r = client.post("/api/auth/login", json={
        "email": "student1@example.com", "password": "demo-password"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]

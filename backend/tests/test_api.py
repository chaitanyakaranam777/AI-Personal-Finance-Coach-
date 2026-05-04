"""
Unit tests for FinCoach AI backend.
Run with: pytest backend/tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..app.main import app
from ..app.core.database import Base, get_db

# ── In-memory SQLite for tests ────────────────────────────────────────────────
TEST_DATABASE_URL = "sqlite:///./test_fincoach.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


# ── Auth Tests ────────────────────────────────────────────────────────────────

def test_register_success():
    res = client.post("/api/auth/register", json={
        "email": "test@example.com",
        "password": "securepass123",
        "full_name": "Test User",
    })
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test@example.com"


def test_register_duplicate_email():
    payload = {"email": "dup@example.com", "password": "pass123"}
    client.post("/api/auth/register", json=payload)
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 400


def test_login_success():
    client.post("/api/auth/register", json={"email": "login@example.com", "password": "mypass"})
    res = client.post("/api/auth/login", json={"email": "login@example.com", "password": "mypass"})
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_login_wrong_password():
    client.post("/api/auth/register", json={"email": "wp@example.com", "password": "correct"})
    res = client.post("/api/auth/login", json={"email": "wp@example.com", "password": "wrong"})
    assert res.status_code == 401


def test_me_endpoint():
    reg = client.post("/api/auth/register", json={"email": "me@example.com", "password": "pass"})
    token = reg.json()["access_token"]
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "me@example.com"


# ── Finance Tests ─────────────────────────────────────────────────────────────

def _auth_headers(email="fin@example.com", password="finpass"):
    client.post("/api/auth/register", json={"email": email, "password": password})
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


SAMPLE_RECORD = {
    "date": "1/1/2024",
    "monthly_income": 5000.0,
    "monthly_expense_total": 3000.0,
    "savings_rate": 0.30,
    "budget_goal": 4000.0,
    "credit_score": 730,
    "debt_to_income_ratio": 0.25,
    "investment_amount": 500.0,
    "emergency_fund": 2000.0,
    "discretionary_spending": 800.0,
    "essential_spending": 2200.0,
    "income_type": "Salary",
    "rent_or_mortgage": 1200.0,
    "category": "Groceries",
    "cash_flow_status": "Positive",
    "financial_advice_score": 72.0,
    "financial_stress_level": "Low",
    "actual_savings": 1500.0,
    "savings_goal_met": True,
}


def test_create_and_list_records():
    headers = _auth_headers()
    res = client.post("/api/finance/records", json=SAMPLE_RECORD, headers=headers)
    assert res.status_code == 201
    lst = client.get("/api/finance/records", headers=headers)
    assert len(lst.json()) == 1


def test_delete_record():
    headers = _auth_headers("del@example.com", "delpass")
    create = client.post("/api/finance/records", json=SAMPLE_RECORD, headers=headers)
    rid = create.json()["id"]
    res = client.delete(f"/api/finance/records/{rid}", headers=headers)
    assert res.status_code == 204


def test_summary_no_records():
    headers = _auth_headers("empty@example.com", "emptypass")
    res = client.get("/api/finance/summary", headers=headers)
    assert res.status_code == 404


def test_summary_with_records():
    headers = _auth_headers("sum@example.com", "sumpass")
    client.post("/api/finance/records", json=SAMPLE_RECORD, headers=headers)
    res = client.get("/api/finance/summary", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_records"] == 1
    assert data["avg_income"] == 5000.0

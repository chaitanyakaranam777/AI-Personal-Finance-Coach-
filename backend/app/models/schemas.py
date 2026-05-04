"""
Pydantic schemas for Auth and Finance endpoints.
"""

from typing import Optional, List
from pydantic import BaseModel, EmailStr


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Financial Records ─────────────────────────────────────────────────────────

class FinancialRecordCreate(BaseModel):
    date: str
    monthly_income: float
    monthly_expense_total: float
    savings_rate: float
    budget_goal: float
    financial_scenario: str = "normal"
    credit_score: int = 700
    debt_to_income_ratio: float = 0.0
    investment_amount: float = 0.0
    subscription_services: int = 0
    emergency_fund: float = 0.0
    discretionary_spending: float = 0.0
    essential_spending: float = 0.0
    income_type: str = "Salary"
    rent_or_mortgage: float = 0.0
    category: str = ""
    cash_flow_status: str = "Neutral"
    financial_advice_score: float = 50.0
    financial_stress_level: str = "Medium"
    actual_savings: float = 0.0
    savings_goal_met: bool = False


class FinancialRecordOut(FinancialRecordCreate):
    id: int
    user_id: int

    class Config:
        from_attributes = True


class FinancialSummary(BaseModel):
    avg_income: float
    avg_expense: float
    avg_savings_rate: float
    avg_credit_score: float
    avg_debt_ratio: float
    avg_investment: float
    avg_emergency_fund: float
    avg_discretionary: float
    positive_cash_flow_pct: float
    goal_met_count: int
    high_stress_pct: float
    total_records: int
    advice_score: float
    top_categories: List[dict]


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str   # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]


class ChatResponse(BaseModel):
    reply: str

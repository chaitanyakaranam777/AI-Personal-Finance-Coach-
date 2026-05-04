"""
ORM models: User and FinancialRecord.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from ..core.database import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name     = Column(String, default="")
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

    records = relationship("FinancialRecord", back_populates="owner", cascade="all, delete-orphan")


class FinancialRecord(Base):
    __tablename__ = "financial_records"

    id                      = Column(Integer, primary_key=True, index=True)
    user_id                 = Column(Integer, ForeignKey("users.id"), nullable=False)
    date                    = Column(String, nullable=False)           # "MM/DD/YYYY"
    monthly_income          = Column(Float, default=0.0)
    monthly_expense_total   = Column(Float, default=0.0)
    savings_rate            = Column(Float, default=0.0)
    budget_goal             = Column(Float, default=0.0)
    financial_scenario      = Column(String, default="normal")        # inflation/recession/normal
    credit_score            = Column(Integer, default=700)
    debt_to_income_ratio    = Column(Float, default=0.0)
    investment_amount       = Column(Float, default=0.0)
    subscription_services   = Column(Integer, default=0)
    emergency_fund          = Column(Float, default=0.0)
    discretionary_spending  = Column(Float, default=0.0)
    essential_spending      = Column(Float, default=0.0)
    income_type             = Column(String, default="Salary")
    rent_or_mortgage        = Column(Float, default=0.0)
    category                = Column(String, default="")
    cash_flow_status        = Column(String, default="Neutral")
    financial_advice_score  = Column(Float, default=50.0)
    financial_stress_level  = Column(String, default="Medium")
    actual_savings          = Column(Float, default=0.0)
    savings_goal_met        = Column(Boolean, default=False)
    created_at              = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="records")

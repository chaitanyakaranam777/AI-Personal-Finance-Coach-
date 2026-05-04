"""
Finance endpoints:
  GET    /api/finance/records        — list user's records
  POST   /api/finance/records        — add a record
  DELETE /api/finance/records/{id}   — delete a record
  GET    /api/finance/summary        — aggregated stats (dashboard metrics)
  POST   /api/finance/import-csv     — bulk import CSV rows
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from collections import Counter

from ..core.database import get_db
from ..api.auth import get_current_user
from ..models.models import User, FinancialRecord
from ..models.schemas import (
    FinancialRecordCreate, FinancialRecordOut, FinancialSummary
)

router = APIRouter()


@router.get("/records", response_model=List[FinancialRecordOut])
def list_records(
    skip: int = 0, limit: int = 200,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return (
        db.query(FinancialRecord)
        .filter(FinancialRecord.user_id == user.id)
        .offset(skip).limit(limit).all()
    )


@router.post("/records", response_model=FinancialRecordOut, status_code=201)
def create_record(
    data: FinancialRecordCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = FinancialRecord(**data.model_dump(), user_id=user.id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.delete("/records/{record_id}", status_code=204)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = db.query(FinancialRecord).filter(
        FinancialRecord.id == record_id,
        FinancialRecord.user_id == user.id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(record)
    db.commit()


@router.post("/import-csv", status_code=201)
def import_csv(
    rows: List[FinancialRecordCreate],
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Bulk insert CSV rows (parsed client-side or via a script)."""
    records = [FinancialRecord(**r.model_dump(), user_id=user.id) for r in rows]
    db.add_all(records)
    db.commit()
    return {"inserted": len(records)}


@router.get("/summary", response_model=FinancialSummary)
def get_summary(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    records = db.query(FinancialRecord).filter(FinancialRecord.user_id == user.id).all()
    if not records:
        raise HTTPException(status_code=404, detail="No financial records found")

    n = len(records)

    def avg(attr):
        return sum(getattr(r, attr) for r in records) / n

    positive = sum(1 for r in records if r.cash_flow_status == "Positive")
    goal_met  = sum(1 for r in records if r.savings_goal_met)
    high_str  = sum(1 for r in records if r.financial_stress_level == "High")

    cat_counts = Counter(r.category for r in records)
    top_cats = [
        {"category": cat, "count": cnt}
        for cat, cnt in cat_counts.most_common(6)
    ]

    return FinancialSummary(
        avg_income=avg("monthly_income"),
        avg_expense=avg("monthly_expense_total"),
        avg_savings_rate=avg("savings_rate"),
        avg_credit_score=avg("credit_score"),
        avg_debt_ratio=avg("debt_to_income_ratio"),
        avg_investment=avg("investment_amount"),
        avg_emergency_fund=avg("emergency_fund"),
        avg_discretionary=avg("discretionary_spending"),
        positive_cash_flow_pct=positive / n * 100,
        goal_met_count=goal_met,
        high_stress_pct=high_str / n * 100,
        total_records=n,
        advice_score=avg("financial_advice_score"),
        top_categories=top_cats,
    )

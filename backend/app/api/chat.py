"""
Chat endpoint:
  POST /api/chat/message — sends user messages to Claude with financial context
"""

import openai
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from collections import Counter

from ..core.database import get_db
from ..core.config import get_settings
from ..api.auth import get_current_user
from ..models.models import User, FinancialRecord
from ..models.schemas import ChatRequest, ChatResponse

router = APIRouter()
settings = get_settings()


def build_system_prompt(records: list[FinancialRecord]) -> str:
    if not records:
        return (
            "You are FinCoach AI, a warm and knowledgeable personal finance advisor. "
            "The user has no financial records yet. Encourage them to add data and "
            "answer general finance questions helpfully. Use Indian Rupee (₹) context."
        )

    n = len(records)

    def avg(attr):
        return sum(getattr(r, attr) for r in records) / n

    positive_pct = round(sum(1 for r in records if r.cash_flow_status == "Positive") / n * 100)
    goal_met     = sum(1 for r in records if r.savings_goal_met)
    high_stress  = round(sum(1 for r in records if r.financial_stress_level == "High") / n * 100)
    top_cats     = [c for c, _ in Counter(r.category for r in records).most_common(5)]

    return f"""You are FinCoach AI, a professional personal finance advisor.
You have access to this user's real financial dataset summary ({n} records):

- Average Monthly Income:       ₹{avg('monthly_income'):,.0f}
- Average Monthly Expenses:     ₹{avg('monthly_expense_total'):,.0f}
- Average Savings Rate:         {avg('savings_rate')*100:.1f}%
- Average Credit Score:         {avg('credit_score'):.0f}
- Average Debt-to-Income Ratio: {avg('debt_to_income_ratio')*100:.0f}%
- Average Investment Amount:    ₹{avg('investment_amount'):,.0f}
- Average Emergency Fund:       ₹{avg('emergency_fund'):,.0f}
- Average Discretionary Spend:  ₹{avg('discretionary_spending'):,.0f}
- Positive Cash Flow Rate:      {positive_pct}%
- Savings Goal Met:             {goal_met} / {n} periods
- High Financial Stress:        {high_stress}%
- Financial Advice Score:       {avg('financial_advice_score'):.1f}/100
- Top Spending Categories:      {', '.join(top_cats)}

Respond as a warm, knowledgeable financial advisor. Give specific, actionable advice \
based on this data. Use Indian Rupee (₹) for currency. Keep responses concise \
(3-5 sentences max) but insightful. Use bullet points for tips when listing multiple items."""


@router.post("/message", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your-openai-api-key-here":
        records = db.query(FinancialRecord).filter(FinancialRecord.user_id == user.id).all()
        n = len(records)
        
        last_msg = body.messages[-1].content.lower() if body.messages else ""
        
        if not records:
            return ChatResponse(reply="(MOCK MODE) It looks like you don't have any financial data yet. Please seed your database!")
            
        avg_income = sum(r.monthly_income for r in records) / n if n else 0
        avg_expense = sum(r.monthly_expense_total for r in records) / n if n else 0
        
        if "save" in last_msg or "saving" in last_msg:
            reply = f"(MOCK MODE) Based on your {n} records, your average monthly income is ₹{avg_income:,.0f} and expenses are ₹{avg_expense:,.0f}. You are saving around ₹{avg_income - avg_expense:,.0f} per month! Keep it up."
        elif "expense" in last_msg or "spend" in last_msg:
            reply = f"(MOCK MODE) Your average monthly expenses are ₹{avg_expense:,.0f}. Consider tracking discretionary spending closely to stay within your budget!"
        elif "invest" in last_msg:
            avg_invest = sum(r.investment_amount for r in records) / n if n else 0
            reply = f"(MOCK MODE) You are currently investing around ₹{avg_invest:,.0f} per month. Consistency is key in building long-term wealth."
        else:
            reply = f"(MOCK MODE) Hello! I'm your AI Finance Coach (running in Offline Mock Mode without an OpenAI API Key). I see you have {n} financial records with an average monthly income of ₹{avg_income:,.0f}. Ask me about your savings, expenses, or investments!"
            
        return ChatResponse(reply=reply)

    try:
        records = db.query(FinancialRecord).filter(FinancialRecord.user_id == user.id).all()
        system  = build_system_prompt(records)

        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

        messages = [{"role": "system", "content": system}]
        for m in body.messages:
            messages.append({"role": m.role, "content": m.content})

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=1000,
        )

        reply = response.choices[0].message.content if response.choices else "I'm unable to respond right now."
        return ChatResponse(reply=reply)
    except Exception as e:
        import traceback
        return ChatResponse(reply=f"ERROR: {str(e)}\n{traceback.format_exc()}")

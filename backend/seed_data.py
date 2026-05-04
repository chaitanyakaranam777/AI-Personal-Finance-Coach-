"""
Seed the database with the dataset CSV for the logged-in user.
Usage: python seed_data.py <email>
"""
import sys, csv, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.app.core.database import SessionLocal, engine
from backend.app.core.security import hash_password
from backend.app.models.models import Base, User, FinancialRecord

Base.metadata.create_all(bind=engine)

email = sys.argv[1] if len(sys.argv) > 1 else "demo@fincoach.ai"
password = sys.argv[2] if len(sys.argv) > 2 else "demo123"

db = SessionLocal()

# Get or create user
user = db.query(User).filter(User.email == email).first()
if not user:
    user = User(email=email, hashed_password=hash_password(password),
                full_name=email.split("@")[0].title())
    db.add(user)
    db.commit()
    db.refresh(user)

# Check if already seeded
existing = db.query(FinancialRecord).filter(FinancialRecord.user_id == user.id).count()
if existing > 0:
    print(f"User {email} already has {existing} records. Skipping seed.")
    db.close()
    sys.exit(0)

# Load CSV
csv_path = os.path.join(os.path.dirname(__file__), "dataset.csv")
records = []
with open(csv_path, newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        def flt(k, d=0.0):
            try: return float(row.get(k, d) or d)
            except: return d
        def intt(k, d=0):
            try: return int(float(row.get(k, d) or d))
            except: return d
        records.append(FinancialRecord(
            user_id=user.id,
            date=row.get("date", ""),
            monthly_income=flt("monthly_income"),
            monthly_expense_total=flt("monthly_expense_total"),
            savings_rate=flt("savings_rate"),
            budget_goal=flt("budget_goal"),
            financial_scenario=row.get("financial_scenario", "normal"),
            credit_score=intt("credit_score", 700),
            debt_to_income_ratio=flt("debt_to_income_ratio"),
            investment_amount=flt("investment_amount"),
            subscription_services=intt("subscription_services"),
            emergency_fund=flt("emergency_fund"),
            discretionary_spending=flt("discretionary_spending"),
            essential_spending=flt("essential_spending"),
            income_type=row.get("income_type", "Salary"),
            rent_or_mortgage=flt("rent_or_mortgage"),
            category=row.get("category", ""),
            cash_flow_status=row.get("cash_flow_status", "Neutral"),
            financial_advice_score=flt("financial_advice_score", 50),
            financial_stress_level=row.get("financial_stress_level", "Medium"),
            actual_savings=flt("actual_savings"),
            savings_goal_met=bool(intt("savings_goal_met")),
        ))

db.add_all(records)
db.commit()
print(f"✅ Seeded {len(records)} records for {email}")
db.close()

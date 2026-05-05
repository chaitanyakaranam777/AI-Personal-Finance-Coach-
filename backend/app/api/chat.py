"""
FinCoach AI Chatbot — Understands actual numbers from user messages.
Two modes:
1. Anthropic Claude API (if API key set in .env)
2. Smart Local Engine — reads numbers FROM the user's message
"""
import re
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from collections import Counter

from ..core.database import get_db
from ..api.auth import get_current_user
from ..models.models import User, FinancialRecord
from ..models.schemas import ChatRequest, ChatResponse
from ..core.config import get_settings

router = APIRouter()
settings = get_settings()


# ─── Number extractor — reads values directly from user message ───────────────
def extract_numbers(msg: str) -> dict:
    """
    Pull specific financial figures out of any user message.
    e.g. "I earn 50000 and spend 30000" → {income: 50000, expense: 30000}
    """
    nums = {}
    m = msg.lower()

    # Income patterns: "salary 50000", "earn 50k", "income is 50,000", "paid 50000"
    income_match = re.search(
        r'(?:salary|income|earn(?:ing)?s?|paid|get(?:ting)?|make|making|ctc|package)\s*(?:is|of|=|about|around|nearly|rs\.?|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?',
        m
    )
    if income_match:
        nums['income'] = parse_amount(income_match.group(1), m[income_match.start():income_match.end()+5])

    # Also catch "50000 per month" / "50k per month"
    per_month_match = re.search(
        r'(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?\s*(?:per month|a month|\/month|monthly|pm\b)',
        m
    )
    if per_month_match and 'income' not in nums:
        nums['income'] = parse_amount(per_month_match.group(1), m[per_month_match.start():per_month_match.end()+5])

    # Savings target: "save 20000", "want to save 20k", "saving target 20000"
    save_match = re.search(
        r'(?:save|saving|savings?|target|goal|want to save|need to save|plan to save)\s*(?:of|is|=|about|around|rs\.?|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?',
        m
    )
    if save_match:
        nums['save_target'] = parse_amount(save_match.group(1), m[save_match.start():save_match.end()+5])

    # Expense / spending
    expense_match = re.search(
        r'(?:spend(?:ing)?|expense|expenses?|expenditure|cost)\s*(?:is|of|=|about|around|rs\.?|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?',
        m
    )
    if expense_match:
        nums['expense'] = parse_amount(expense_match.group(1), m[expense_match.start():expense_match.end()+5])

    # Debt / loan
    debt_match = re.search(
        r'(?:debt|loan|emi|owe|borrowed|liability)\s*(?:is|of|=|about|rs\.?|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?',
        m
    )
    if debt_match:
        nums['debt'] = parse_amount(debt_match.group(1), m[debt_match.start():debt_match.end()+5])

    # Investment amount
    invest_match = re.search(
        r'(?:invest(?:ing)?|sip|mutual fund|put)\s*(?:of|=|about|rs\.?|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:k|thousand|lakh|lakhs|l\b)?',
        m
    )
    if invest_match:
        nums['invest'] = parse_amount(invest_match.group(1), m[invest_match.start():invest_match.end()+5])

    # Credit score
    credit_match = re.search(r'credit\s*score\s*(?:is|of|=)?\s*(\d{3})', m)
    if credit_match:
        nums['credit'] = int(credit_match.group(1))

    # Standalone large number that's probably income if no other context
    if 'income' not in nums and 'save_target' not in nums:
        standalone = re.search(r'\b(\d{4,6})\b', m)
        if standalone:
            val = int(standalone.group(1))
            if 5000 <= val <= 500000:
                nums['standalone'] = val

    return nums


def parse_amount(num_str: str, context: str) -> float:
    """Convert '50k', '50,000', '5 lakh' → float."""
    num_str = num_str.replace(',', '')
    val = float(num_str)
    ctx = context.lower()
    if 'lakh' in ctx or ' l ' in ctx or ctx.endswith('l'):
        val *= 100000
    elif 'k' in ctx or 'thousand' in ctx:
        val *= 1000
    return val


# ─── Build system prompt for Claude API ──────────────────────────────────────
def build_system_prompt(records):
    if not records:
        return (
            "You are FinCoach AI, a warm expert personal finance advisor for Indian users. "
            "ALWAYS read actual numbers from the user's message and respond using THOSE numbers, "
            "not generic advice. Use ₹ for currency. Be concise and actionable."
        )
    n = len(records)
    def avg(a): return sum(getattr(r, a) for r in records) / n
    top_cats = [c for c, _ in Counter(r.category for r in records).most_common(5)]

    return f"""You are FinCoach AI — an expert personal finance coach for Indian users.

CRITICAL RULE: When the user gives you specific numbers (salary, savings goal, expenses, etc.), 
ALWAYS use THOSE numbers in your response. Do NOT default to dataset averages when the user has 
explicitly stated their own figures.

USER'S DATASET AVERAGES (use only if user hasn't given specific numbers):
• Avg Income: ₹{avg('monthly_income'):,.0f}/month
• Avg Expenses: ₹{avg('monthly_expense_total'):,.0f}/month  
• Avg Savings Rate: {avg('savings_rate')*100:.1f}%
• Avg Credit Score: {avg('credit_score'):.0f}
• Avg Investment: ₹{avg('investment_amount'):,.0f}/month
• Avg Emergency Fund: ₹{avg('emergency_fund'):,.0f}
• Financial Health Score: {avg('financial_advice_score'):.1f}/100
• Top Categories: {', '.join(top_cats)}

INSTRUCTIONS:
- If user says "I earn 50,000 and want to save 20,000" → use 50,000 and 20,000
- Give specific, personalized advice with actual ₹ amounts
- Keep responses to 4-6 lines or bullet points
- Be warm, direct, and encouraging
- Always end with 1 actionable next step
"""


# ─── Main local AI engine ─────────────────────────────────────────────────────
def local_ai(user_msg: str, records, history) -> str:
    msg = user_msg.lower().strip()
    raw = user_msg  # preserve original case for display

    # Extract any numbers the user mentioned
    extracted = extract_numbers(raw)

    # ── Greetings ────────────────────────────────────────────────────────────
    if any(re.search(p, msg) for p in [r'^hi\b', r'^hello\b', r'^hey\b', r'^hii', r'^good\s+(morning|afternoon|evening|night)', r'^namaste']):
        if records:
            n = len(records)
            def avg(a): return sum(getattr(r, a) for r in records) / n
            score = avg('financial_advice_score')
            income = avg('monthly_income')
            return (f"Hello! 👋 I'm FinCoach AI, your personal finance coach.\n\n"
                    f"Your snapshot from {n} records:\n"
                    f"• Health Score: {score:.0f}/100\n"
                    f"• Avg Income: ₹{income:,.0f}/month\n"
                    f"• Savings Rate: {avg('savings_rate')*100:.1f}%\n\n"
                    f"Ask me anything — give me YOUR actual numbers for personalized advice! 💰")
        return "Hello! 👋 I'm FinCoach AI. Tell me your income, expenses, or savings goal and I'll give you personalized advice!"

    # ── How are you ──────────────────────────────────────────────────────────
    if re.search(r'how are you|how\'?re you|you okay|you good', msg):
        return ("I'm great, thanks for asking! 😊\n\nShare your income and expenses and I'll instantly tell you your savings rate, budget breakdown, and top tips to improve your finances!")

    # ── What can you do ──────────────────────────────────────────────────────
    if re.search(r'what can you|what do you|your capabilities|who are you|what are you', msg):
        return ("I'm **FinCoach AI** — your smart finance coach! 🤖\n\n"
                "I can help with:\n"
                "• 💰 **Savings rate** — just tell me your income & goal\n"
                "• 💳 **Credit score** — improvement strategies\n"
                "• ⚖ **Debt** — repayment strategy with your numbers\n"
                "• 📈 **Investments** — SIP, mutual funds, PPF\n"
                "• 🏦 **Emergency fund** — how much you need\n"
                "• 🎯 **Budget** — 50/30/20 analysis\n\n"
                "**Tip:** Give me your actual numbers for personalized advice!\n"
                "e.g. *'I earn ₹50,000 and want to save ₹15,000 — what's my savings rate?'*")

    # ── Thank you ────────────────────────────────────────────────────────────
    if re.search(r'^thank|^thanks|thx|appreciate', msg):
        return "You're welcome! 😊 Keep up the great financial habits. Ask me anything anytime!"

    # ── Bye ──────────────────────────────────────────────────────────────────
    if re.search(r'^bye\b|^goodbye|^see you|^later\b', msg):
        return "Goodbye! 👋 Stay financially healthy and keep working toward your goals! 💚"

    # ════════════════════════════════════════════════════════════════════════
    # SMART RESPONSES — use extracted numbers if available, else use dataset
    # ════════════════════════════════════════════════════════════════════════

    # Get dataset averages as fallback
    db_income = db_expense = db_sr = db_credit = db_invest = db_emf = db_score = db_discr = 0
    if records:
        n = len(records)
        def avg(a): return sum(getattr(r, a) for r in records) / n
        db_income  = avg('monthly_income')
        db_expense = avg('monthly_expense_total')
        db_sr      = avg('savings_rate') * 100
        db_credit  = avg('credit_score')
        db_invest  = avg('investment_amount')
        db_emf     = avg('emergency_fund')
        db_score   = avg('financial_advice_score')
        db_discr   = avg('discretionary_spending')

    # ── SAVINGS RATE / SAVING GOAL ────────────────────────────────────────────
    if re.search(r'sav(e|ing|ings)|saving rate|save money|how much.*save|saving goal|saving target', msg):

        # User gave their own income
        if 'income' in extracted:
            user_income = extracted['income']

            # User also gave a savings target
            if 'save_target' in extracted:
                user_save = extracted['save_target']
                rate = (user_save / user_income) * 100
                remaining = user_income - user_save
                return (f"📊 **Your Savings Plan:**\n\n"
                        f"• Your income: ₹{user_income:,.0f}/month\n"
                        f"• Your savings target: ₹{user_save:,.0f}/month\n"
                        f"• **Your savings rate: {rate:.1f}%** {'✅ Excellent!' if rate >= 20 else '👍 Good start!' if rate >= 15 else '⚠ Try to reach 20%'}\n"
                        f"• Money left to spend: ₹{remaining:,.0f}/month\n\n"
                        f"**Budget breakdown of ₹{remaining:,.0f} spending money:**\n"
                        f"• Essentials (rent/food/bills): ₹{remaining*0.65:,.0f}\n"
                        f"• Discretionary (fun/shopping): ₹{remaining*0.25:,.0f}\n"
                        f"• Investments/SIP: ₹{remaining*0.10:,.0f}\n\n"
                        f"💡 **Next step:** Set up an auto-transfer of ₹{user_save:,.0f} on the 1st of every month!")

            # Only income given, no target
            else:
                target_20 = user_income * 0.20
                target_25 = user_income * 0.25
                return (f"📊 **Savings Recommendation for ₹{user_income:,.0f}/month income:**\n\n"
                        f"• Minimum target (20%): ₹{target_20:,.0f}/month\n"
                        f"• Ideal target (25%): ₹{target_25:,.0f}/month\n"
                        f"• After saving ₹{target_20:,.0f}, you have ₹{user_income-target_20:,.0f} for expenses\n\n"
                        f"**50/30/20 Budget for ₹{user_income:,.0f}:**\n"
                        f"• Needs (50%): ₹{user_income*0.50:,.0f} (rent, food, bills)\n"
                        f"• Wants (30%): ₹{user_income*0.30:,.0f} (dining, shopping, fun)\n"
                        f"• Savings (20%): ₹{user_income*0.20:,.0f} ← automate this!\n\n"
                        f"💡 **Next step:** Open a separate savings account and auto-transfer ₹{round(target_20/500)*500:,} on payday!")

        # User gave only a savings target (no income mentioned)
        elif 'save_target' in extracted:
            user_save = extracted['save_target']
            # Infer income if possible, else use dataset
            base_income = extracted.get('standalone', db_income) if db_income == 0 else db_income
            if base_income > 0 and base_income > user_save:
                rate = (user_save / base_income) * 100
                return (f"💰 **Savings Goal Analysis:**\n\n"
                        f"• You want to save: ₹{user_save:,.0f}/month\n"
                        f"• Based on avg income of ₹{base_income:,.0f}, that's a **{rate:.1f}% savings rate**\n"
                        f"  {'✅ Above 20% — great discipline!' if rate >= 20 else '⚠ Below 20% — good start, try to reach 20%'}\n\n"
                        f"**Tell me your actual income** and I'll give you an even more precise plan!\n\n"
                        f"💡 **Tip:** Automate ₹{user_save:,.0f} transfer on salary day — treat savings like a bill!")
            else:
                return (f"💰 Saving ₹{user_save:,.0f}/month is a great goal!\n\n"
                        f"Tell me your monthly income and I'll calculate:\n"
                        f"• Your exact savings rate\n"
                        f"• How much you'll have in 1, 5, and 10 years\n"
                        f"• Your full 50/30/20 budget breakdown\n\n"
                        f"Just say: *'My salary is ₹_____ and I want to save ₹{user_save:,.0f}'*")

        # Only dataset — no user numbers
        else:
            save_amt = db_income * db_sr / 100
            status = "✅ Above 20% — great!" if db_sr >= 20 else f"⚠ Below 20% target — you need ₹{db_income*0.20-save_amt:,.0f} more/month"
            return (f"📊 **Your Savings Analysis (from your records):**\n\n"
                    f"• Your avg savings rate: **{db_sr:.1f}%** (₹{save_amt:,.0f}/month)\n"
                    f"• Status: {status}\n"
                    f"• Target: ₹{db_income*0.20:,.0f}/month (20% of ₹{db_income:,.0f})\n\n"
                    f"**Want a personalized plan?** Tell me:\n"
                    f"*'My salary is ₹_____ and I want to save ₹_____'*\n\n"
                    f"💡 Top tip: Automate savings on payday. What's automatic gets done!")

    # ── BUDGET / SPENDING BREAKDOWN ───────────────────────────────────────────
    if re.search(r'budget|budgeting|budget plan|50.30.20|50/30/20|spending plan|how to manage', msg):
        if 'income' in extracted:
            inc = extracted['income']
            exp = extracted.get('expense', inc * 0.75)
            surplus = inc - exp
            return (f"🎯 **Your Budget Plan (50/30/20 Rule) for ₹{inc:,.0f}/month:**\n\n"
                    f"• Needs/Essentials (50%): ₹{inc*0.50:,.0f} — rent, food, transport, utilities\n"
                    f"• Wants/Lifestyle (30%): ₹{inc*0.30:,.0f} — dining, entertainment, shopping\n"
                    f"• Savings + Invest (20%): ₹{inc*0.20:,.0f} — emergency fund, SIP, PPF\n\n"
                    f"{'✅ You have a ₹'+str(round(surplus))+' surplus — excellent!' if surplus > 0 else '❌ Expenses exceed income — cut discretionary spending first!'}\n\n"
                    f"💡 **Next step:** Set up auto-pay for savings of ₹{round(inc*0.20/500)*500:,} on salary day!")
        else:
            inc = db_income
            exp = db_expense
            surplus = inc - exp
            return (f"🎯 **Budget Analysis (50/30/20 Rule):**\n\n"
                    f"• Your avg income: ₹{inc:,.0f} | Avg expenses: ₹{exp:,.0f}\n"
                    f"• Surplus: ₹{surplus:,.0f}/month {'✅' if surplus > 0 else '❌ deficit!'}\n\n"
                    f"**50/30/20 Targets for ₹{inc:,.0f}:**\n"
                    f"• Needs (50%): ₹{inc*0.50:,.0f}\n"
                    f"• Wants (30%): ₹{inc*0.30:,.0f}\n"
                    f"• Savings (20%): ₹{inc*0.20:,.0f}\n\n"
                    f"💡 Tell me your income: *'My salary is ₹_____'* for a precise plan!")

    # ── CREDIT SCORE ──────────────────────────────────────────────────────────
    if re.search(r'credit score|credit|cibil|credit rating', msg):
        credit = extracted.get('credit', db_credit)
        if credit >= 750:
            status = "🏆 Excellent! Best loan rates available."
        elif credit >= 700:
            status = "👍 Good. Aim for 750+ to unlock best rates."
        elif credit >= 650:
            status = "⚠ Fair. Higher interest rates on loans."
        else:
            status = "❌ Poor. Urgently needs improvement."
        return (f"💳 **Credit Score: {credit:.0f}** — {status}\n\n"
                f"**How to Improve:**\n"
                f"1. Pay ALL bills on time — set reminders or auto-pay\n"
                f"2. Keep credit card usage below 30% of limit\n"
                f"3. Don't apply for multiple loans simultaneously\n"
                f"4. Keep old credit cards open — history matters\n"
                f"5. Check free CIBIL report at cibil.com for errors\n\n"
                f"💡 Consistent on-time payments for 6 months can improve score by 50-80 points!")

    # ── DEBT / LOAN / EMI ────────────────────────────────────────────────────
    if re.search(r'debt|loan|emi|borrow|repay|pay off|installment|liability', msg):
        if 'income' in extracted and 'debt' in extracted:
            inc = extracted['income']
            debt = extracted['debt']
            dti = (debt / inc) * 100
            emi_suggestion = min(debt * 0.05, inc * 0.20)
            return (f"⚖ **Your Debt Analysis:**\n\n"
                    f"• Monthly income: ₹{inc:,.0f}\n"
                    f"• Debt/EMI: ₹{debt:,.0f}/month\n"
                    f"• Debt-to-Income ratio: **{dti:.1f}%** {'✅ Healthy' if dti < 36 else '⚠ High — reduce this' if dti < 43 else '❌ Critical — needs urgent action'}\n\n"
                    f"**Repayment Strategy:**\n"
                    f"• Pay ₹{emi_suggestion:,.0f} extra/month toward principal\n"
                    f"• Avalanche: Attack highest-interest debt first\n"
                    f"• After clearing debt, redirect EMI amount to investments!\n\n"
                    f"💡 Even ₹{round(emi_suggestion/2/500)*500:,} extra/month significantly reduces loan tenure!")
        else:
            dti = db_credit  # use dataset
            return (f"⚖ **Debt Management Strategy:**\n\n"
                    f"• Your avg debt-to-income ratio: {dti if records else 'N/A'}\n"
                    f"• Healthy DTI: below 36% | Danger zone: above 43%\n\n"
                    f"**Best Strategies:**\n"
                    f"• Avalanche: Pay off highest interest rate debt first\n"
                    f"• Snowball: Pay off smallest debt first for motivation\n"
                    f"• Never take new debt while repaying high-interest debt\n\n"
                    f"💡 Tell me your income and EMI: *'I earn ₹50,000 and pay ₹15,000 EMI'* for a personalized plan!")

    # ── INVESTMENT ───────────────────────────────────────────────────────────
    if re.search(r'invest|sip|mutual fund|stock|equity|nifty|ppf|nps|fd|fixed deposit|portfolio', msg):
        inc = extracted.get('income', db_income)
        invest = extracted.get('invest', db_invest)
        if inc > 0:
            inv_rate = (invest / inc) * 100 if invest > 0 else 0
            target_sip = round(inc * 0.12 / 500) * 500
            corpus_10yr = target_sip * 12 * ((1.12**10 - 1) / 0.12)
            return (f"📈 **Investment Plan for ₹{inc:,.0f}/month income:**\n\n"
                    f"• Currently investing: ₹{invest:,.0f}/month ({inv_rate:.1f}% of income)\n"
                    f"• Recommended: ₹{target_sip:,}/month (12% of income)\n"
                    f"• {'✅ On track!' if inv_rate >= 10 else '⬆ Increase by ₹'+str(round((target_sip-invest)/500)*500)+'/month'}\n\n"
                    f"**Recommended Allocation of ₹{target_sip:,}:**\n"
                    f"• 60% Equity Index Funds: ₹{target_sip*0.60:,.0f} (long-term growth)\n"
                    f"• 20% Hybrid/Debt Funds: ₹{target_sip*0.20:,.0f} (stability)\n"
                    f"• 20% PPF/NPS: ₹{target_sip*0.20:,.0f} (tax saving)\n\n"
                    f"💡 ₹{target_sip:,}/month SIP at 12% CAGR = **₹{corpus_10yr:,.0f} in 10 years!**")
        return (f"📈 Start with index fund SIPs — even ₹500/month grows significantly!\n\n"
                f"Tell me your income: *'My salary is ₹_____'* for a personalized investment plan!")

    # ── EMERGENCY FUND ───────────────────────────────────────────────────────
    if re.search(r'emergency fund|emergency|contingency|rainy day|safety net', msg):
        exp = extracted.get('expense', db_expense)
        emf = extracted.get('invest', db_emf)  # reuse invest field if mentioned
        if exp > 0:
            target = exp * 6
            months = emf / exp if emf > 0 else 0
            monthly_save = round(min(target / 12, exp * 0.15) / 500) * 500
            return (f"🏦 **Emergency Fund Calculator:**\n\n"
                    f"• Your monthly expenses: ₹{exp:,.0f}\n"
                    f"• Target (6 months): **₹{target:,.0f}**\n"
                    f"• Current fund: ₹{db_emf:,.0f} ({months:.1f} months)\n"
                    f"• Gap to fill: ₹{max(0,target-db_emf):,.0f}\n\n"
                    f"**Build Plan:**\n"
                    f"• Save ₹{monthly_save:,}/month in a liquid savings account\n"
                    f"• You'll reach the target in {round(max(0,target-db_emf)/max(1,monthly_save))} months\n\n"
                    f"💡 Keep it in a separate high-yield savings account — NOT investments!")
        return (f"🏦 **Emergency Fund Rule:** Save 6 months of expenses.\n\n"
                f"Tell me your monthly expenses: *'I spend ₹30,000/month'* and I'll calculate exactly how much you need!")

    # ── RETIREMENT ────────────────────────────────────────────────────────────
    if re.search(r'retire|retirement|pension|financial independence|financial freedom', msg):
        inc = extracted.get('income', db_income)
        corpus_25yr = inc * 0.20 * 12 * ((1.12**25 - 1) / 0.12)
        corpus_30yr = inc * 0.20 * 12 * ((1.12**30 - 1) / 0.12)
        return (f"🎯 **Retirement Planning for ₹{inc:,.0f}/month income:**\n\n"
                f"• Save 20% (₹{inc*0.20:,.0f}/month) invested at 12% CAGR:\n"
                f"  → 25 years: **₹{corpus_25yr/100000:.1f} lakhs**\n"
                f"  → 30 years: **₹{corpus_30yr/100000:.1f} lakhs**\n\n"
                f"**Best Retirement Instruments:**\n"
                f"• PPF: 7.1% tax-free + 80C deduction\n"
                f"• NPS: Extra ₹50,000 deduction under 80CCD\n"
                f"• Equity SIP: Highest long-term returns\n\n"
                f"💡 Starting at 25 vs 30 can double your corpus. Start NOW!")

    # ── OVERALL HEALTH / SUMMARY ──────────────────────────────────────────────
    if re.search(r'health|overall|summary|how am i doing|my finance|overview|analysis|my situation', msg):
        if records:
            n = len(records)
            def avg(a): return sum(getattr(r, a) for r in records) / n
            income = avg('monthly_income'); expense = avg('monthly_expense_total')
            sr = avg('savings_rate')*100; credit = avg('credit_score')
            dti = avg('debt_to_income_ratio')*100; invest = avg('investment_amount')
            emf = avg('emergency_fund'); score = avg('financial_advice_score')
            goal_met = sum(1 for r in records if r.savings_goal_met)
            pos_pct = round(sum(1 for r in records if r.cash_flow_status=="Positive")/n*100)
            strong, weak = [], []
            if sr >= 20: strong.append(f"Savings {sr:.1f}% ✅")
            else: weak.append(f"Savings {sr:.1f}% (target 20%)")
            if credit >= 700: strong.append(f"Credit {credit:.0f} ✅")
            else: weak.append(f"Credit {credit:.0f} (target 750+)")
            if dti < 36: strong.append(f"DTI {dti:.1f}% ✅")
            else: weak.append(f"DTI {dti:.1f}% (target <36%)")
            if emf >= expense*3: strong.append("Emergency fund ✅")
            else: weak.append(f"Emergency fund only {emf/expense:.1f} months")
            return (f"📊 **Your Financial Health Report:**\n\n"
                    f"**Score: {score:.0f}/100** {'🏆 Excellent' if score>=70 else '👍 Good' if score>=50 else '⚠ Needs Work'}\n\n"
                    f"**Strengths:** {', '.join(strong) if strong else 'Building foundation'}\n"
                    f"**Improve:** {' | '.join(weak) if weak else 'Keep it up!'}\n\n"
                    f"Positive cash flow: {pos_pct}% of months | Goals met: {goal_met}/{n}\n\n"
                    f"💡 **Top priority:** {'Build emergency fund' if emf<expense*3 else 'Boost savings to 20%' if sr<20 else 'Improve credit score' if credit<700 else 'Increase investments'}")
        return "I need your financial data to generate a health report. Make sure the dataset is seeded!"

    # ── TAX ──────────────────────────────────────────────────────────────────
    if re.search(r'tax|income tax|itr|80c|deduction|hra|tds|tax saving', msg):
        inc = extracted.get('income', db_income)
        annual = inc * 12
        return (f"📋 **Tax Saving Plan for ₹{inc:,.0f}/month (₹{annual:,.0f}/year):**\n\n"
                f"**Section 80C — Save ₹{min(annual*0.3, 46800):,.0f} in tax:**\n"
                f"• ELSS Funds: ₹{min(150000, annual*0.15):,.0f} (3-yr lock-in, best returns)\n"
                f"• PPF: Tax-free 7.1% (up to ₹1.5 lakh/year)\n"
                f"• NPS 80CCD: Extra ₹50,000 deduction\n\n"
                f"**Other Deductions:**\n"
                f"• 80D: Health insurance ₹25,000-50,000\n"
                f"• HRA: If paying rent\n"
                f"• Standard deduction: ₹75,000 (New regime)\n\n"
                f"💡 Invest ₹{round(min(12500,inc*0.15)/500)*500:,}/month in ELSS to max out 80C!")

    # ── STRESS / WORRY ───────────────────────────────────────────────────────
    if re.search(r'stress|anxious|worried|worry|scared|panic|struggling|difficult|overwhelm', msg):
        return (f"🧘 **I understand — financial stress is very real!**\n\n"
                f"**5 Immediate Stress Reducers:**\n"
                f"1. Write down ALL debts & expenses — clarity beats uncertainty\n"
                f"2. Automate bill payments — missed payments add stress AND hurt credit\n"
                f"3. Build ₹10,000 buffer fund — even this tiny cushion reduces anxiety\n"
                f"4. Track spending for 30 days — awareness reduces overspending by 15%\n"
                f"5. Focus on ONE goal — trying to fix everything at once is overwhelming\n\n"
                f"💡 Tell me your income and I'll make a simple 3-step plan to improve your situation!")

    # ── GENERIC CATCH-ALL — always useful ────────────────────────────────────
    # If user gave a number, try to use it
    if extracted:
        if 'income' in extracted and 'save_target' in extracted:
            inc = extracted['income']
            save = extracted['save_target']
            rate = save/inc*100
            return (f"💰 **Quick Analysis:**\n\n"
                    f"• Income: ₹{inc:,.0f}/month\n"
                    f"• Savings target: ₹{save:,.0f}/month\n"
                    f"• Savings rate: **{rate:.1f}%** {'✅ Great!' if rate>=20 else '— aim for 20%+'}\n"
                    f"• Spending budget: ₹{inc-save:,.0f}/month\n\n"
                    f"💡 Automate ₹{save:,} transfer on payday. What else would you like to know?")
        elif 'income' in extracted:
            inc = extracted['income']
            return (f"💰 **For ₹{inc:,.0f}/month income:**\n\n"
                    f"• Save minimum (20%): ₹{inc*0.20:,.0f}\n"
                    f"• Invest (12%): ₹{inc*0.12:,.0f}\n"
                    f"• Spending budget (68%): ₹{inc*0.68:,.0f}\n\n"
                    f"**50/30/20 breakdown:**\n"
                    f"• Needs: ₹{inc*0.50:,.0f} | Wants: ₹{inc*0.30:,.0f} | Savings: ₹{inc*0.20:,.0f}\n\n"
                    f"What specific advice do you need? (savings, budget, investment, debt?)")

    # True fallback
    if records:
        n = len(records)
        def avg(a): return sum(getattr(r, a) for r in records) / n
        inc = avg('monthly_income')
        sr  = avg('savings_rate')*100
        score = avg('financial_advice_score')
        return (f"I'd love to help! 😊 Your current profile: ₹{inc:,.0f} income, {sr:.1f}% savings rate, {score:.0f}/100 health score.\n\n"
                f"For personalized advice, tell me your actual numbers:\n"
                f"*'I earn ₹50,000 and want to save ₹15,000'*\n"
                f"*'My credit score is 680 — how to improve it?'*\n"
                f"*'I have ₹2 lakh debt — what's my plan?'*\n\n"
                f"Ask me anything about savings, budget, credit, investments, or debt!")

    return ("Ask me anything about your finances! For best advice, include your numbers:\n"
            "*'My salary is ₹50,000 and I want to save ₹20,000'*\n"
            "*'I spend ₹35,000/month and have ₹1 lakh debt'*\n\n"
            "Topics: savings rate, budget, credit score, investments, EMI, tax, retirement 💰")


# ─── Main endpoint ────────────────────────────────────────────────────────────
@router.post("/message", response_model=ChatResponse)
def chat(body: ChatRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    records = db.query(FinancialRecord).filter(FinancialRecord.user_id == user.id).all()
    user_msg = body.messages[-1].content if body.messages else ""

    # ── Try Anthropic Claude API first ──────────────────────────────────────
    api_key = settings.ANTHROPIC_API_KEY
    if api_key and api_key.startswith("sk-ant-") and len(api_key) > 30:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=api_key)
            system = build_system_prompt(records)
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=700,
                system=system,
                messages=[{"role": m.role, "content": m.content} for m in body.messages],
            )
            reply = response.content[0].text if response.content else None
            if reply:
                return ChatResponse(reply=reply)
        except Exception:
            pass

    # ── Local AI engine — always works ──────────────────────────────────────
    reply = local_ai(user_msg, records, body.messages)
    return ChatResponse(reply=reply)

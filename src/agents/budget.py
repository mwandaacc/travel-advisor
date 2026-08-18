import json
import pandas as pd
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from src.agents.state import AgentState
from src.schemas.models import BudgetSchema

LLM_MODEL = "llama3:8b"


def _get_llm() -> ChatOllama:
    return ChatOllama(model=LLM_MODEL, temperature=0.1)


BUDGET_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a travel budget specialist.
Estimate realistic travel costs based on user preferences.

Return ONLY a valid JSON object with these fields (numbers only, no currency symbols):
- accommodation_per_night: total accommodation cost per night for all travellers
- meals_per_day: total meals cost per day for all travellers
- transport_total: local transport cost for the whole trip
- entry_fees_total: total entry fees for the whole trip
- currency: currency code used at the destination e.g. EUR, GBP, USD

Base estimates on budget_tier: budget / mid-range / luxury.
Return ONLY the JSON object, no explanation."""
    ),
    (
        "human",
        "Destination: {destination}, {days} days, {travellers} traveller(s), {budget_tier} budget."
    ),
])


def build_budget_table(budget: BudgetSchema, days: int) -> pd.DataFrame:
    """Build a Pandas DataFrame with per-day and total cost breakdown."""
    data = {
        "Category": ["Accommodation", "Meals", "Transport", "Entry fees"],
        "Per day": [
            budget.accommodation_per_night,
            budget.meals_per_day,
            round(budget.transport_total / max(days, 1), 2),
            round(budget.entry_fees_total / max(days, 1), 2),
        ],
        "Total": [
            round(budget.accommodation_per_night * days, 2),
            round(budget.meals_per_day * days, 2),
            budget.transport_total,
            budget.entry_fees_total,
        ],
    }

    df = pd.DataFrame(data)

    totals = pd.DataFrame([{
        "Category": "TOTAL",
        "Per day": round(df["Per day"].sum(), 2),
        "Total": round(df["Total"].sum(), 2),
    }])

    return pd.concat([df, totals], ignore_index=True)


def budget(state: AgentState) -> dict:
    prefs = state["preferences"]
    chain = BUDGET_PROMPT | _get_llm()

    raw = chain.invoke({
        "destination": prefs.destination,
        "days": prefs.days,
        "travellers": prefs.travellers,
        "budget_tier": prefs.budget_tier,
    })

    try:
        data = json.loads(raw.content.strip())
        budget_obj = BudgetSchema(**data)
    except Exception as exc:
        return {"error": f"BudgetAgent failed: {exc}"}

    return {"budget": budget_obj}
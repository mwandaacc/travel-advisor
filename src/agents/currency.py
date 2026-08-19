import requests
from src.agents.state import AgentState
from src.schemas.models import CurrencySchema

EXCHANGE_API_URL = "https://api.exchangerate-api.com/v4/latest"


def currency(state: AgentState) -> dict:
    """
    Fetches exchange rate from external API and converts budget to PLN.
    No API key required for basic usage.
    """
    budget_obj = state.get("budget")
    if not budget_obj:
        return {"error": "No budget to convert."}

    from_currency = budget_obj.currency

    if from_currency == "PLN":
        return {}

    try:
        response = requests.get(f"{EXCHANGE_API_URL}/{from_currency}", timeout=5)
        response.raise_for_status()
        data = response.json()
        rate = data["rates"].get("PLN")

        if not rate:
            return {"error": f"Could not get PLN rate for {from_currency}."}

        converted = CurrencySchema(
            from_currency=from_currency,
            to_currency="PLN",
            exchange_rate=rate,
            converted_accommodation_per_night=round(budget_obj.accommodation_per_night * rate, 2),
            converted_meals_per_day=round(budget_obj.meals_per_day * rate, 2),
            converted_transport_total=round(budget_obj.transport_total * rate, 2),
            converted_entry_fees_total=round(budget_obj.entry_fees_total * rate, 2),
        )

        return {"currency_conversion": converted}

    except requests.RequestException as exc:
        return {"error": f"Currency API failed: {exc}"}
from src.agents.state import AgentState
from src.schemas.models import CriticFeedbackSchema


def critic(state: AgentState) -> dict:
    """
    Quality checks on recommendations and budget.
    No LLM call — pure Python, fast and deterministic.
    """
    recommendations = state.get("recommendations", [])
    budget_obj = state.get("budget")
    prefs = state.get("preferences")

    issues: list[str] = []

    # Check 1: minimum number of recommendations
    if len(recommendations) < 3:
        issues.append(f"Only {len(recommendations)} recommendations, expected at least 3.")

    # Check 2: category variety
    categories = {r.category for r in recommendations}
    if len(categories) < 2:
        issues.append("All recommendations are in the same category.")

    # Check 3: description length
    short = [r.name for r in recommendations if len(r.description) < 20]
    if short:
        issues.append(f"Recommendations with too short descriptions: {short}")

    # Check 4: user style is represented
    if prefs and prefs.style:
        style_match = any(r.category in (prefs.style, "mixed") for r in recommendations)
        if not style_match and prefs.style != "mixed":
            issues.append(f"No recommendation matches user style '{prefs.style}'.")

    # Check 5: budget sanity
    if budget_obj is None:
        issues.append("Budget is missing.")
    else:
        if budget_obj.accommodation_per_night <= 0:
            issues.append("Accommodation cost is zero or negative.")
        if budget_obj.meals_per_day <= 0:
            issues.append("Meals cost is zero or negative.")

    approved = len(issues) == 0
    suggestion = (
        "Regenerate ensuring category variety, meaningful descriptions, "
        "and that user style preference is represented."
        if not approved else None
    )

    return {
        "critic_feedback": CriticFeedbackSchema(
            approved=approved,
            issues=issues,
            suggestion=suggestion,
        )
    }
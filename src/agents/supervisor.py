from src.agents.state import AgentState

MAX_ITERATIONS = 3


def supervisor(state: AgentState) -> dict:
    """
    Reads the current state and decides which agent runs next.
    No LLM call here — pure Python routing logic.
    """

    prefs = state.get("preferences")
    recommendations = state.get("recommendations", [])
    budget = state.get("budget")
    critic = state.get("critic_feedback")
    iteration = state.get("iteration", 0)

    if prefs is None or not prefs.is_complete():
        return {"next_agent": "interviewer"}

    if not recommendations:
        return {"next_agent": "recommender"}

    if not budget:
        return {"next_agent": "budget"}

    if critic is None:
        return {"next_agent": "critic"}

    if not critic.approved and iteration < MAX_ITERATIONS:
        return {"next_agent": "recommender"}

    return {"next_agent": "formatter"}
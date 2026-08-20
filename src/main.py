import uuid
from langchain_core.messages import HumanMessage
from src.agents.graph import build_graph
from src.agents.state import AgentState
from src.schemas.models import TravelPreferencesSchema
import os
DEBUG = os.getenv("DEBUG", "false").lower() == "true"


def run_chat() -> None:
    graph = build_graph()
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    print("\n=== Travel Advisor — Multi-Agent Trip Planner ===")
    print("Type 'exit' at any time to quit.\n")

    state: AgentState = {
        "messages": [],
        "preferences": TravelPreferencesSchema(),
        "recommendations": [],
        "budget": None,
        "currency_conversion": None,
        "web_results": [],
        "critic_feedback": None,
        "next_agent": "interviewer",
        "iteration": 0,
        "error": None,
    }

    while True:
        result = graph.invoke(state, config=config)
        if DEBUG and result:
            print(f"[debug] agent: {result.get('next_agent')} | iteration: {result.get('iteration', 0)}")

        if result is None:
            break

        state = result

        if state.get("next_agent") == "formatter":
            break

        if state["preferences"].is_complete():
            continue

        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            print("Goodbye!")
            break

        state["messages"] = state.get("messages", []) + [
            HumanMessage(content=user_input)
        ]

        if state.get("error"):
            print(f"[Warning] {state['error']}")


if __name__ == "__main__":
    run_chat()
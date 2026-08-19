from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.state import AgentState
from src.agents.supervisor import supervisor
from src.agents.interviewer import interviewer
from src.agents.recommender import recommender
from src.agents.budget import budget
from src.agents.currency import currency
from src.agents.critic import critic
from src.agents.formatter import formatter
from src.agents.web_search import web_search, WEB_SEARCH_ENABLED


def route_from_supervisor(state: AgentState) -> str:
    """Reads next_agent from state and returns the next node name."""
    return state.get("next_agent", "interviewer")


def build_graph():
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("supervisor", supervisor)
    graph.add_node("interviewer", interviewer)
    graph.add_node("recommender", recommender)
    graph.add_node("budget", budget)
    graph.add_node("currency", currency)
    graph.add_node("critic", critic)
    graph.add_node("formatter", formatter)
    graph.add_node("web_search", web_search)

    # Entry point
    graph.add_edge(START, "supervisor")

    # Conditional edges from supervisor
    graph.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "interviewer": "interviewer",
            "recommender": "web_search" if WEB_SEARCH_ENABLED else "recommender",
            "budget":      "budget",
            "currency":    "currency",
            "critic":      "critic",
            "formatter":   "formatter",
        },
    )

    # All workers return to supervisor
    graph.add_edge("interviewer", "supervisor")
    graph.add_edge("web_search",  "recommender")
    graph.add_edge("recommender", "supervisor")
    graph.add_edge("budget",      "supervisor")
    graph.add_edge("currency",    "supervisor")
    graph.add_edge("critic",      "supervisor")

    # Formatter is terminal
    graph.add_edge("formatter", END)

    # Compile with MemorySaver
    memory = MemorySaver()
    return graph.compile(
        checkpointer=memory,
        interrupt_after=["interviewer"],
    )
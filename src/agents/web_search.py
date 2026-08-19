from src.agents.state import AgentState
from src.schemas.models import WebResultSchema

WEB_SEARCH_ENABLED = True
MAX_RESULTS = 5


def web_search(state: AgentState) -> dict:
    """
    Optional DuckDuckGo enrichment.
    Skipped entirely if WEB_SEARCH_ENABLED = False.
    No API key required.
    """
    if not WEB_SEARCH_ENABLED:
        return {"web_results": []}

    prefs = state.get("preferences")
    if not prefs or not prefs.destination:
        return {"web_results": []}

    try:
        from ddgs import DDGS

        query = f"{prefs.destination} top attractions things to do {prefs.style or ''}".strip()

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=MAX_RESULTS):
                results.append(WebResultSchema(
                    title=r.get("title", ""),
                    snippet=r.get("body", ""),
                    url=r.get("href", ""),
                ))

        return {"web_results": results}

    except ImportError:
        return {"web_results": [], "error": "ddgs not installed. Run: pip install ddgs"}
    except Exception as exc:
        return {"web_results": [], "error": f"Web search failed: {exc}"}
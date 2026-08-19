import json
import numpy as np
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from src.agents.state import AgentState
from src.schemas.models import RecommendationSchema, TravelPreferencesSchema

LLM_MODEL = "llama3:8b"
TOP_K = 5


def _get_llm() -> ChatOllama:
    return ChatOllama(model=LLM_MODEL, temperature=0.4)


# Dimensions: [nature, culture, food, nightlife, adventure, relaxation]
STYLE_VECTORS = {
    "nature":    np.array([1.0, 0.2, 0.3, 0.1, 0.6, 0.7]),
    "culture":   np.array([0.2, 1.0, 0.5, 0.3, 0.3, 0.5]),
    "adventure": np.array([0.8, 0.3, 0.2, 0.4, 1.0, 0.1]),
    "mixed":     np.array([0.5, 0.5, 0.5, 0.3, 0.5, 0.5]),
}

FOOD_VECTORS = {
    "local":         np.array([0.3, 0.5, 1.0, 0.2, 0.4, 0.4]),
    "international": np.array([0.1, 0.2, 0.6, 0.3, 0.2, 0.6]),
    "mixed":         np.array([0.2, 0.3, 0.8, 0.2, 0.3, 0.5]),
}

BUDGET_VECTORS = {
    "budget":    np.array([0.6, 0.3, 0.5, 0.2, 0.7, 0.3]),
    "mid-range": np.array([0.5, 0.5, 0.5, 0.4, 0.5, 0.5]),
    "luxury":    np.array([0.3, 0.7, 0.6, 0.7, 0.3, 0.8]),
}

CATEGORY_VECTORS = {
    "nature":    np.array([1.0, 0.0, 0.2, 0.0, 0.7, 0.6]),
    "culture":   np.array([0.1, 1.0, 0.3, 0.1, 0.2, 0.5]),
    "food":      np.array([0.1, 0.2, 1.0, 0.2, 0.1, 0.4]),
    "nightlife": np.array([0.0, 0.1, 0.3, 1.0, 0.3, 0.1]),
    "mixed":     np.array([0.4, 0.4, 0.4, 0.2, 0.4, 0.4]),
}


def _compute_match_score(prefs: TravelPreferencesSchema, category: str) -> float:
    """
    Build user preference vector dynamically from all collected preferences,
    then compute cosine similarity against the recommendation category vector.
    """
    style_vec  = STYLE_VECTORS.get(prefs.style or "mixed", STYLE_VECTORS["mixed"])
    food_vec   = FOOD_VECTORS.get(prefs.food_preference or "mixed", FOOD_VECTORS["mixed"])
    budget_vec = BUDGET_VECTORS.get(prefs.budget_tier or "mid-range", BUDGET_VECTORS["mid-range"])

    # Build user vector as weighted average of all preference vectors
    user_vec = (style_vec + food_vec + budget_vec) / 3.0

    cat_vec = CATEGORY_VECTORS.get(category, CATEGORY_VECTORS["mixed"])

    dot  = float(np.dot(user_vec, cat_vec))
    norm = float(np.linalg.norm(user_vec) * np.linalg.norm(cat_vec) + 1e-10)
    return round(min(max(dot / norm, 0.0), 1.0), 2)


RECOMMEND_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an expert travel advisor.
Generate exactly {top_k} recommendations for the destination.

User preferences:
{preferences}

Return ONLY a valid JSON array. Each element must have:
- name: string
- category: one of "nature", "culture", "food", "nightlife", "mixed"
- description: 2-3 sentences why it matches the user preferences
- tips: practical tip or null

Return ONLY the JSON array, no explanation."""
    ),
    ("human", "Generate {top_k} recommendations for {destination}."),
])


def recommender(state: AgentState) -> dict:
    prefs = state["preferences"]
    iteration = state.get("iteration", 0)

    chain = RECOMMEND_PROMPT | _get_llm()
    raw = chain.invoke({
        "top_k": TOP_K,
        "preferences": prefs.model_dump_json(),
        "destination": prefs.destination,
    })

    try:
        raw_list = json.loads(raw.content.strip())
    except json.JSONDecodeError:
        content = raw.content
        start = content.find("[")
        end = content.rfind("]") + 1
        raw_list = json.loads(content[start:end]) if start != -1 else []

    recommendations = []
    for item in raw_list:
        category = item.get("category", "mixed")
        score = _compute_match_score(prefs, category)
        recommendations.append(RecommendationSchema(
            name=item["name"],
            category=category,
            description=item["description"],
            match_score=score,
            tips=item.get("tips"),
        ))

    recommendations.sort(key=lambda r: r.match_score, reverse=True)

    return {
        "recommendations": recommendations,
        "iteration": iteration + 1,
    }
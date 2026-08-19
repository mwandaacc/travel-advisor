from typing import Optional, TypedDict
from langchain_core.messages import BaseMessage
from src.schemas.models import (
    TravelPreferencesSchema,
    RecommendationSchema,
    BudgetSchema,
    CriticFeedbackSchema,
    CurrencySchema,
)


class AgentState(TypedDict):
    """
    Shared state passed between every node in the LangGraph graph.
    Every agent reads from and writes to this dict.
    """

    messages: list[BaseMessage]
    preferences: TravelPreferencesSchema
    recommendations: list[RecommendationSchema]
    budget: Optional[BudgetSchema]
    currency_conversion: Optional[CurrencySchema]
    critic_feedback: Optional[CriticFeedbackSchema]
    next_agent: str
    iteration: int
    error: Optional[str]
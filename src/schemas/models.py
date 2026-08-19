from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class TravelPreferencesSchema(BaseModel):
    """
    Validated user preferences collected during the interview phase.
    All fields are Optional — filled one by one during the conversation loop.
    LLM is responsible for interpreting natural language and mapping it
    to structured values before storing here.
    """

    destination: Optional[str] = Field(None, description="City or country to visit")
    travellers: Optional[int] = Field(None, description="Number of travellers")
    days: Optional[int] = Field(None, description="Trip duration in days")
    style: Optional[str] = Field(None, description="Travel style e.g. nature, culture, adventure")
    food_preference: Optional[str] = Field(None, description="Food preference")
    budget_tier: Optional[str] = Field(None, description="Budget level e.g. budget, mid-range, luxury")

    def is_complete(self) -> bool:
        return all([
            self.destination,
            self.travellers,
            self.days,
            self.style,
            self.food_preference,
            self.budget_tier,
        ])

    def missing_fields(self) -> list[str]:
        fields = {
            "destination": self.destination,
            "travellers": self.travellers,
            "days": self.days,
            "style": self.style,
            "food_preference": self.food_preference,
            "budget_tier": self.budget_tier,
        }
        return [name for name, value in fields.items() if value is None]

class RecommendationSchema(BaseModel):
    """A single sightseeing or activity recommendation."""

    name: str = Field(..., description="Name of the attraction or activity")
    category: str = Field(..., description="Category e.g. nature, culture, food, nightlife")
    description: str = Field(..., description="Why this matches the user's preferences")
    match_score: float = Field(..., description="How well this matches preferences (0-1)")
    tips: Optional[str] = Field(None, description="Practical tip: best time, booking info, etc.")


class BudgetSchema(BaseModel):
    """Full estimated budget breakdown for the trip."""

    accommodation_per_night: float = Field(..., description="Accommodation cost per night")
    meals_per_day: float = Field(..., description="Meals cost per day")
    transport_total: float = Field(..., description="Local transport for the whole trip")
    entry_fees_total: float = Field(..., description="Entry fees for attractions")
    currency: str = Field(default="EUR", description="Currency code")


class CriticFeedbackSchema(BaseModel):
    """Output of the CriticAgent quality check."""

    approved: bool = Field(..., description="True if output passes quality check")
    issues: list[str] = Field(default_factory=list, description="List of issues found")
    suggestion: Optional[str] = Field(None, description="Suggestion if not approved")


class TripReportSchema(BaseModel):
    """The final structured trip report delivered to the user."""

    preferences: TravelPreferencesSchema
    recommendations: list[RecommendationSchema] = Field(default_factory=list)
    budget: Optional[BudgetSchema] = None

class WebResultSchema(BaseModel):
    """A single DuckDuckGo search result snippet."""

    title: str
    snippet: str
    url: str

class CurrencySchema(BaseModel):
    """Exchange rate and converted budget."""

    from_currency: str = Field(..., description="Original currency code")
    to_currency: str = Field(default="PLN", description="Target currency code")
    exchange_rate: float = Field(..., description="Exchange rate from source to target")
    converted_accommodation_per_night: float
    converted_meals_per_day: float
    converted_transport_total: float
    converted_entry_fees_total: float
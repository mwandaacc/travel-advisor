import json
from langchain_core.messages import AIMessage, HumanMessage
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from src.agents.state import AgentState
from src.schemas.models import TravelPreferencesSchema

LLM_MODEL = "llama3:8b"


def _get_llm(temperature: float = 0.1) -> ChatOllama:
    return ChatOllama(model=LLM_MODEL, temperature=temperature)


EXTRACT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a data extraction assistant.
Extract travel preferences from the user's message.

Current preferences (JSON):
{current_prefs}

Missing fields: {missing_fields}

Extract any missing fields from the user's message.
If the user says "two" or "dwa" — extract 2 as an integer.
Return ONLY a valid JSON object with extracted fields.
If a field cannot be determined, do not include it.
Return ONLY the JSON, no explanation."""
    ),
    ("human", "{user_message}"),
])


QUESTION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a friendly travel advisor conducting an interview.

Current preferences:
{current_prefs}

Missing fields: {missing_fields}

Ask for the FIRST missing field in one friendly sentence.
Do not ask for multiple things at once.
Do not repeat what the user already told you."""
    ),
    ("human", "Generate the next question."),
])


def interviewer(state: AgentState) -> dict:
    messages = state.get("messages", [])
    prefs = state.get("preferences") or TravelPreferencesSchema()

    # Step 1: extract preferences from latest human message
    human_messages = [m for m in messages if isinstance(m, HumanMessage)]
    if human_messages:
        latest = human_messages[-1].content
        chain = EXTRACT_PROMPT | _get_llm()
        raw = chain.invoke({
            "current_prefs": prefs.model_dump_json(),
            "missing_fields": prefs.missing_fields(),
            "user_message": latest,
        })
        try:
            extracted = json.loads(raw.content.strip())
            updated = prefs.model_dump()
            # Convert all values to strings except travellers and days (integers)
            for k, v in extracted.items():
                if v is None:
                    continue
                if k in ("travellers", "days"):
                    updated[k] = int(v)
                else:
                    updated[k] = str(v)
            prefs = TravelPreferencesSchema(**updated)
        except (json.JSONDecodeError, ValueError):
            pass

    # Step 2: ask for next missing field
    if not prefs.is_complete():
        chain = QUESTION_PROMPT | _get_llm(temperature=0.7)
        response = chain.invoke({
            "current_prefs": prefs.model_dump_json(),
            "missing_fields": prefs.missing_fields(),
        })
        ai_message = AIMessage(content=response.content)
        print(f"\nAssistant: {response.content}")
        messages = messages + [ai_message]

    return {
        "preferences": prefs,
        "messages": messages,
    }
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.config import settings


def get_llm(temperature: float = 0.2) -> ChatGoogleGenerativeAI:
    """Return configured LangChain chat model (swappable via LLM_PROVIDER in .env)."""
    provider = settings.LLM_PROVIDER.lower()
    if provider == "gemini":
        if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "put_your_gemini_api_key_here":
            raise ValueError("GEMINI_API_KEY is not configured in .env")
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=temperature,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.LLM_PROVIDER}")


def get_structured_llm(schema: type[BaseModel], temperature: float = 0.0):
    """Wrap the configured LLM to enforce a strict Pydantic JSON output schema."""
    return get_llm(temperature=temperature).with_structured_output(schema)

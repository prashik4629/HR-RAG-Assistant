"""LLM configuration using Groq."""

from langchain_groq import ChatGroq
from hr_assistant import config


def get_llm():
    """Initialize the primary Groq chat model."""

    return ChatGroq(
        model=config.LLM_MODEL_NAME,
        api_key=config.GROQ_API_KEY,
        temperature=0,
        max_retries=config.LLM_MAX_RETRIES,
        timeout=config.LLM_TIMEOUT_SECONDS,
    )


def get_fallback_llm():
    """Initialize the fallback Groq chat model."""

    if not config.FALLBACK_ENABLED:
        return None

    return ChatGroq(
        model=config.FALLBACK_MODEL_NAME,
        api_key=config.GROQ_API_KEY,
        temperature=0,
        max_retries=config.LLM_MAX_RETRIES,
        timeout=config.LLM_TIMEOUT_SECONDS,
    )
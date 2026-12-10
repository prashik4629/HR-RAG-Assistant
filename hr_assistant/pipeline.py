"""14 · pipeline — wire the components into one agent, and the ask() flow
that drives it.

    question -> agent (search tool 11 + short-term memory) -> answer

Ingestion (09) is separate — build_hr_assistant() connects to the Qdrant
collection it already built, and bootstraps it once only on a completely
fresh setup.
"""

import logging
import re
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from hr_assistant.cache import SemanticCache, cache_intent
from hr_assistant import config
from hr_assistant.agent import create_hr_agent
from hr_assistant.llm import get_llm
from hr_assistant.tools import create_search_tool
from hr_assistant.vector_store import collection_exists, load_vector_store
from hr_assistant.guardrails import (
    validate_input,
    detect_sensitive_input,
    validate_output,
    validate_citations,
    detect_prompt_injection,
)
from groq import (
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    InternalServerError,
)
from hr_assistant.monitoring import record_event
import time


logger = logging.getLogger(__name__)


def _bootstrap_collection(collection_name: str, ingest_fn) -> None:
    """Automatically ingest local documents if the collection is missing."""

    if collection_exists(collection_name):
        return

    logger.info(
        "Collection '%s' not found. Running local ingestion.",
        collection_name,
    )

    ingest_fn()


def build_hr_assistant(checkpointer=None):

    from hr_assistant.ingestion import ingest_hr_policies

    config.check_api_keys()

    _bootstrap_collection(
        config.QDRANT_COLLECTION_NAME,
        ingest_hr_policies,
    )

    if checkpointer is None:
        checkpointer = InMemorySaver()

    elif checkpointer is False:
        checkpointer = None

    vector_store = load_vector_store(
        config.QDRANT_COLLECTION_NAME
    )

    agent = create_hr_agent(
        get_llm(),
        [create_search_tool(vector_store)],
        checkpointer=checkpointer,
    )

    # Initialize semantic cache
    agent._hr_semantic_cache = (
        SemanticCache()
        if config.CACHE_ENABLED and checkpointer is not None
        else None
    )

    return agent


def ask(agent, question: str, thread_id: str = "default-session") -> str:
    """Run one turn through the protected HR RAG agent."""

    start_time = time.perf_counter()

    record_event("request_started")

    def finish_request(event: str):
        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        record_event(event, duration_ms=duration_ms)

    # 1. Basic input validation
    valid, message = validate_input(question)

    if not valid:
        finish_request("request_blocked")
        return message

    question = message

    # 2. Sensitive information detection
    sensitive, warning = detect_sensitive_input(question)

    if sensitive:
        finish_request("request_blocked")
        return warning

    # 3. Prompt injection detection
    injection, warning = detect_prompt_injection(question)

    if injection:
        finish_request("request_blocked")
        return warning

    # 4. Check cache eligibility
    cache = getattr(agent, "_hr_semantic_cache", None)
    cache_eligible = False
    history = None

    if config.CACHE_ENABLED and isinstance(cache, SemanticCache):

        history = _get_cache_history(agent, thread_id)

        if history is not None:
            cache_eligible = _cache_context_is_safe(
                question,
                history,
            )

    # 5. Attempt semantic cache retrieval
    if cache_eligible and history:

        try:
            cached_answer = cache.get_semantic(
                question,
                thread_id,
            )

        except Exception:
            logger.warning("Cache lookup failed. Using normal RAG.")
            cached_answer = None

        if cached_answer is not None:

            # Collect previously retrieved sources
            historical_sources = set()

            for msg in history:

                if msg.type == "tool" and msg.name == "search_hr_policy":

                    sources = re.findall(
                        r"^\[Source:\s*([\w-]+\.txt)\]",
                        str(msg.content),
                        re.MULTILINE | re.IGNORECASE,
                    )

                    historical_sources.update(sources)

            # Revalidate cached output
            output_valid, _ = validate_output(cached_answer)

            # Revalidate cached citations
            citation_valid, _ = validate_citations(
                cached_answer,
                historical_sources,
                require_citation=True,
            )

            if output_valid and citation_valid:

                # Preserve conversation memory
                _record_cached_turn(
                    agent,
                    question,
                    cached_answer,
                    thread_id,
                )

                logger.info("Semantic cache HIT.")
                record_event("cache_hit")

                finish_request("request_completed")

                return cached_answer

    if cache_eligible:
        logger.info("Semantic cache MISS.")
        record_event("cache_miss")
    else:
        record_event("cache_bypass")

    # 6. Execute the AI agent
    try:
        response = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config={"configurable": {"thread_id": thread_id}},
        )

    except (
        RateLimitError,
        APITimeoutError,
        APIConnectionError,
        InternalServerError,
    ) as error:

        logger.warning(
            "LLM service unavailable: %s",
            type(error).__name__,
        )
        finish_request("request_failed")

        return (
            "The HR assistant is temporarily unavailable. "
            "Please try again shortly."
        )

    except Exception as error:

        logger.error(
            "Unexpected agent failure: %s",
            type(error).__name__,
        )

        finish_request("request_failed")

        return (
            "The HR assistant encountered an unexpected error. "
            "Please try again shortly."
        )

    answer = str(response["messages"][-1].text)

        # 7. Output validation
    valid, message = validate_output(answer)

    if not valid:
        finish_request("request_failed")
        return message

    # 8. Extract retrieved sources
    allowed_sources = set()
    current_sources = set()

    for msg in response["messages"]:

        if msg.type == "human":
            current_sources.clear()

        if msg.type == "tool" and msg.name == "search_hr_policy":

            sources = re.findall(
                r"^\[Source:\s*([\w-]+\.txt)\]",
                str(msg.content),
                re.MULTILINE | re.IGNORECASE,
            )

            allowed_sources.update(sources)
            current_sources.update(sources)

        # 9. Citation validation
    valid, message = validate_citations(
        answer,
        allowed_sources,
        require_citation=bool(current_sources),
    )

    if not valid:
        finish_request("request_failed")
        return message

    if not valid:
        return message

    # 10. Store eligible answers
    if cache_eligible and current_sources:

        cache_valid, _ = validate_citations(
            answer,
            current_sources,
            require_citation=True,
        )

        if cache_valid:

            cache.set(question, answer, thread_id)

            logger.info(
                "Eligible answer stored in semantic cache."
            )

    # 11. Return final answer
    finish_request("request_completed")

    return answer

def _get_cache_history(agent, thread_id: str):
    """Retrieve conversation history safely."""

    try:
        snapshot = agent.get_state(
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

        if snapshot.next:
            return None

        messages = snapshot.values.get("messages", [])

        return messages

    except Exception:
        logger.warning(
            "Conversation history unavailable. Skipping cache."
        )

        return None
    
def _cache_context_is_safe(question: str, messages) -> bool:
    """Check whether the conversation is eligible for caching."""

    intent = cache_intent(question)

    if intent is None:
        return False

    for message in messages:

        if message.type == "human":

            if not isinstance(message.content, str):
                return False

            if cache_intent(message.content) != intent:
                return False

    return True
def _record_cached_turn(
    agent,
    question: str,
    answer: str,
    thread_id: str,
):
    """Record a cached response in conversation memory."""

    agent.update_state(
        config={
            "configurable": {
                "thread_id": thread_id
            }
        },
        values={
            "messages": [
                HumanMessage(content=question),
                AIMessage(content=answer),
            ]
        },
        as_node="model",
    )
"""Automatic LLM fallback middleware."""

import logging

from langchain.agents.middleware import (
    wrap_model_call,
    ModelRequest,
    ModelResponse,
)

from groq import (
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    InternalServerError,
)

from hr_assistant import config
from hr_assistant.llm import get_fallback_llm
from hr_assistant.monitoring import record_event

logger = logging.getLogger(__name__)


def create_fallback_middleware():

    fallback_model = get_fallback_llm()

    @wrap_model_call
    def automatic_fallback(
        request: ModelRequest,
        handler,
    ) -> ModelResponse:

        try:
            return handler(request)

        except (
            RateLimitError,
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
        ) as error:

            if not config.FALLBACK_ENABLED:
                raise

            if fallback_model is None:
                raise

            logger.warning(
                "Primary model failed: %s. Switching to %s.",
                type(error).__name__,
                config.FALLBACK_MODEL_NAME,
            )

            record_event("fallback_attempt")

            try:
                response = handler(
                    request.override(model=fallback_model)
                )

            except Exception:
                record_event("fallback_failure")
                raise

            record_event("fallback_success")

            return response

    return automatic_fallback
"""Create the HR agent with automatic model fallback."""

from langchain.agents import create_agent

from hr_assistant import config, prompts
from hr_assistant.fallback import create_fallback_middleware


def create_hr_agent(llm, tools, checkpointer=None):
    """Create the HR agent with memory and fallback support."""

    kwargs = {}

    if checkpointer is not None:
        kwargs["checkpointer"] = checkpointer

    middleware = []

    if config.FALLBACK_ENABLED:
        middleware.append(create_fallback_middleware())

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=prompts.SYSTEM_PROMPT,
        middleware=middleware,
        **kwargs,
    )
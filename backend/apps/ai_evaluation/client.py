"""The only module that imports Agno (research R4).

A stateless agent per evaluation, always pointed at the TRE's LiteLLM: no memory, sessions,
knowledge, tools or telemetry, and a single call per run, because Celery owns the retries.

`OpenAILike` is the alternative foreseen in research R4: `agno.models.litellm` (3.3.4) cannot be
imported without the `litellm` library, which would be able to call the providers directly.
"""

from typing import Annotated

from agno.agent import Agent
from agno.media import Image
from agno.models.openai.like import OpenAILike
from django.conf import settings
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from apps.ai_evaluation.prompts import build_instructions

Score = Annotated[int, Field(ge=0, le=5)]
TIMEOUT_STATUSES = (408, 504)  # how the gateway reports that the model took too long


class AIEvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    cost_score: Score
    feasibility_score: Score
    execution_score: Score
    suggestions: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
    ]


class EvaluationError(Exception):
    """`reason` is a short internal code, never the text received."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class TransientError(EvaluationError):
    """The AI is down or slow: try again later."""

    @property
    def is_timeout(self):
        return self.reason == "timeout"


class PermanentError(EvaluationError):
    """Trying again with the same content would not help."""


class _Gateway(OpenAILike):
    """Keeps the original error, which `Agent.run` turns into plain text."""

    error = None

    def invoke(self, *args, **kwargs):
        try:
            return super().invoke(*args, **kwargs)
        except Exception as exc:
            self.error = exc.__cause__ or exc
            raise


def build_agent(prompt_text):
    for name in ("LITELLM_BASE_URL", "LITELLM_API_KEY", "AI_MODEL"):
        if not getattr(settings, name):  # otherwise the library would use its own defaults
            raise ValueError(f"{name} is not configured")
    model = _Gateway(
        id=settings.AI_MODEL,
        base_url=settings.LITELLM_BASE_URL,
        api_key=settings.LITELLM_API_KEY,
        temperature=settings.AI_TEMPERATURE,
        timeout=settings.AI_TIMEOUT_SECONDS,
        retries=0,
        max_retries=0,
    )
    return Agent(
        model=model,
        instructions=build_instructions(prompt_text),
        resolve_in_context=False,  # the text is not a template: `$$` and `{x}` go as written
        output_schema=AIEvaluationResult,
        structured_outputs=settings.AI_STRUCTURED_OUTPUTS,
        use_json_mode=not settings.AI_STRUCTURED_OUTPUTS,
        retries=0,
        # All off by default today; fixed here so that a new version cannot turn them on.
        telemetry=False,
        db=None,
        memory_manager=None,
        knowledge=None,
        tools=None,
        learning=False,
        enable_agentic_memory=False,
        update_memory_on_run=False,
        enable_session_summaries=False,
        add_history_to_context=False,
        add_knowledge_to_context=False,
        search_knowledge=False,
        cache_session=False,
        debug_mode=False,
    )


def _classify(error):
    if isinstance(error, APITimeoutError):
        return TransientError("timeout")
    if isinstance(error, APIConnectionError):
        return TransientError("connection")
    if isinstance(error, APIStatusError):
        status = error.status_code
        if status in TIMEOUT_STATUSES:
            return TransientError("timeout")
        kind = TransientError if status == 429 or status >= 500 else PermanentError
        return kind(f"http_{status}")
    return PermanentError("invalid_response")


def evaluate(payload, prompt_text):
    """One call to the model. Returns an AIEvaluationResult or raises an EvaluationError."""
    agent = build_agent(prompt_text)
    images = [Image(content=item.content, mime_type=item.mime_type) for item in payload.images]
    output = agent.run(payload.text, images=images or None)
    if agent.model.error is not None:
        raise _classify(agent.model.error)
    if not isinstance(output.content, AIEvaluationResult):
        raise PermanentError("invalid_response")
    return output.content

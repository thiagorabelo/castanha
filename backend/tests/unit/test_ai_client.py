"""The assembled agent (T046; research R4). Each item protects a LGPD or security decision."""

import json

import pytest
from agno.models.openai.like import OpenAILike
from pydantic import ValidationError

from apps.ai_evaluation.client import AIEvaluationResult, build_agent
from apps.ai_evaluation.prompts import build_instructions
from tests.support.ai import STUB_URL, use_stub

VALID = {"cost_score": 0, "feasibility_score": 5, "execution_score": 3, "suggestions": "Detalhe."}


@pytest.fixture
def agent(settings):
    use_stub(settings, AI_TIMEOUT_SECONDS=77)
    return build_agent("Avalie.")


def test_the_model_is_the_litellm_gateway_only(agent):
    assert isinstance(agent.model, OpenAILike)
    assert agent.model.base_url == STUB_URL
    assert (agent.model.id, agent.model.api_key) == ("stub-model", "stub-key")
    assert str(agent.model.get_client().base_url).rstrip("/") == STUB_URL
    for other in ("reasoning_model", "parser_model", "output_model", "fallback_models"):
        assert not getattr(agent, other)


@pytest.mark.parametrize("missing", ["LITELLM_BASE_URL", "LITELLM_API_KEY", "AI_MODEL"])
def test_never_falls_back_to_the_library_defaults(settings, missing):
    use_stub(settings, **{missing: ""})
    with pytest.raises(ValueError, match=missing):
        build_agent("Avalie.")


def test_the_prompt_is_not_a_template(agent):
    """Agno would replace `$$` and `{x}` in the text written by the Laboratório (R303)."""
    assert agent.resolve_in_context is False


def test_the_instructions_are_the_given_text_and_the_fixed_part(agent):
    assert agent.instructions == build_instructions("Avalie.")


def test_a_single_call_per_run(agent):
    assert (agent.retries, agent.model.retries, agent.model.max_retries) == (0, 0, 0)
    sdk = agent.model.get_client()
    assert (sdk.max_retries, sdk.timeout) == (0, 77)


def test_no_telemetry_memory_sessions_or_knowledge(agent):
    for name in (
        "telemetry", "enable_agentic_memory", "update_memory_on_run", "enable_session_summaries",
        "add_history_to_context", "add_knowledge_to_context", "search_knowledge", "cache_session",
        "enable_agentic_state", "read_chat_history", "learning", "debug_mode",
    ):  # fmt: skip
        assert getattr(agent, name) is False, name
    for name in ("db", "memory_manager", "knowledge", "tools", "session_summary_manager"):
        assert not getattr(agent, name), name


@pytest.mark.parametrize("structured", [True, False])
def test_output_mode(settings, structured):
    use_stub(settings, AI_STRUCTURED_OUTPUTS=structured)
    agent = build_agent("Avalie.")
    assert agent.output_schema is AIEvaluationResult
    assert (bool(agent.structured_outputs), agent.use_json_mode) == (structured, not structured)


def test_result_schema():
    assert AIEvaluationResult(**VALID).suggestions == "Detalhe."
    for change in (
        {"cost_score": 6},
        {"cost_score": -1},
        {"cost_score": 2.5},
        {"cost_score": "3"},
        {"cost_score": True},
        {"cost_score": None},
        {"suggestions": "  "},
        {"suggestions": "x" * 5001},
        {"extra": 1},
    ):
        with pytest.raises(ValidationError):
            AIEvaluationResult.model_validate_json(json.dumps(VALID | change))

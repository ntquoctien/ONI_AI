import json

import httpx2
import pytest
from openai import OpenAI
from typesafe_sdk import TypeSafeClient

from agent.config import Settings
from agent.jev_decision import JevDecision
from agent.llm_planner import LLMPlanner
from agent.safety import GameState


@pytest.mark.parametrize("case", ["valid", "refusal", "invalid_action", "malformed", "empty", "truncated"])
def test_groq_parser_over_mock_transport(monkeypatch, case):
    def respond(request):
        assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer fake-test-key"
        payload = json.loads(request.content)
        assert payload["response_format"]["type"] == "json_schema"
        assert payload["response_format"]["json_schema"]["strict"] is True
        assert not payload.get("tools")
        content = json.dumps({"tasks": [{"id": "observe", "action": "dig" if case == "invalid_action" else "observe",
                                          "reason": "Inspect safely"}]})
        if case == "malformed":
            content = "invalid json"
        return httpx2.Response(200, json={
            "id": "chat_test", "created": 1, "model": "configured-model", "object": "chat.completion",
            "choices": [] if case == "empty" else [{"index": 0,
                "finish_reason": "length" if case == "truncated" else "stop",
                "message": {"role": "assistant", "content": content,
                            "refusal": "Cannot comply" if case == "refusal" else None}}]})

    monkeypatch.setattr("agent.llm_planner.OpenAI", lambda **kwargs: OpenAI(
        **kwargs, http_client=httpx2.Client(transport=httpx2.MockTransport(respond))))
    state = GameState(save_name="fixture", cycle=1, paused=True, duplicant_count=3, active_world_id=0)
    settings = Settings(groq_api_key="fake-test-key", groq_model="configured-model")
    if case == "valid":
        proposal = LLMPlanner(settings).propose(state, {})
        assert proposal.tasks[0].action == "observe"
    else:
        from openai import LengthFinishReasonError
        with pytest.raises((ValueError, LengthFinishReasonError)):
            LLMPlanner(settings).propose(state, {})


def test_jev_gateway_parser_over_mock_transport(monkeypatch):
    from agent.task_manager import Candidate, Proposal

    def respond(request):
        assert str(request.url) == "https://ai-gateway.vercel.sh/typesafe/v1/systemone"
        assert request.headers["authorization"] == "Bearer fake-test-key"
        payload = json.loads(request.content)
        assert payload["model"] == "typesafe-ai/jev"
        assert set(payload["questions"]["task"]["criteria"]) == {"observe"}
        return httpx2.Response(200, json={"model": "typesafe-ai/jev", "usage": {"input_tokens": 20},
                                        "answers": {"task": {"type": "choice", "choice": "observe",
                                                             "confidence": 1.0, "probabilities": {"observe": 1.0}}}})

    monkeypatch.setattr("agent.jev_decision.TypeSafeClient", lambda **kwargs: TypeSafeClient(
        **kwargs, http_client=httpx2.Client(transport=httpx2.MockTransport(respond))))
    state = GameState(save_name="fixture", cycle=1, paused=True, duplicant_count=3, active_world_id=0)
    proposal = Proposal(tasks=[Candidate(id="observe", action="observe", reason="Inspect")])
    result = JevDecision(Settings(ai_gateway_api_key="fake-test-key")).choose(proposal, state)
    assert result.candidate_id == "observe" and result.confidence == 1.0

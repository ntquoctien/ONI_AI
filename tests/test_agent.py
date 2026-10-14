import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp.shared.exceptions import MCPError
from pydantic import ValidationError

from agent.config import Settings
from agent.jev_decision import JevDecision
from agent.llm_planner import LLMPlanner
from agent.logger import EventLogger
from agent.main import run_once
from agent.oni_client import GameNotInitialized, OniClient, discover
from agent.safety import GameState, execute, execution_blocker, preview
from agent.task_manager import Candidate, Proposal, TaskManager, TaskState


@pytest.fixture
def state():
    return GameState(save_name="test-colony", cycle=1, paused=False, duplicant_count=3, active_world_id=0)


@pytest.fixture
def pause():
    return Candidate(id="pause", action="pause", reason="Stop simulation for inspection")


@pytest.fixture
def client(state):
    schema = {"type": "object", "required": ["domain", "action", "task"],
              "properties": {"domain": {"const": "speed"}, "action": {"const": "pause"},
                             "task": {"type": "string"}}, "additionalProperties": False}
    return SimpleNamespace(tools={"game_control": SimpleNamespace(input_schema=schema)},
                           read_state=AsyncMock(return_value=state),
                           session=SimpleNamespace(call_tool=AsyncMock(return_value=SimpleNamespace(is_error=False))))


@pytest.fixture
def enabled():
    return Settings(dry_run=False, allow_game_actions=True, test_save_confirmed=True,
                    dedicated_test_save="test-colony")


@pytest.fixture
def manager(tmp_path):
    instance = TaskManager(tmp_path / "tasks.db")
    yield instance
    instance.close()


def test_sdk_initialization_and_discovery(monkeypatch):
    info = SimpleNamespace(protocol_version="2025-11-25")
    session = SimpleNamespace(initialize=AsyncMock(return_value=info),
                              list_tools=AsyncMock(return_value=SimpleNamespace(tools=[], next_cursor=None)),
                              list_resources=AsyncMock(return_value=SimpleNamespace(resources=[], next_cursor=None)))

    @asynccontextmanager
    async def transport(url):
        yield "reader", "writer"

    @asynccontextmanager
    async def session_factory(reader, writer, **kwargs):
        assert (reader, writer) == ("reader", "writer")
        yield session

    monkeypatch.setattr("agent.oni_client.streamable_http_client", transport)
    monkeypatch.setattr("agent.oni_client.ClientSession", session_factory)

    async def check():
        async with OniClient.connect(Settings()) as connected:
            assert connected.info is info
        info.protocol_version = "2026-07-28"
        with pytest.raises(RuntimeError, match="2025"):
            async with OniClient.connect(Settings()):
                pass
    asyncio.run(check())
    assert session.initialize.await_count == 2


def test_discovery_pagination_and_unsupported():
    session = SimpleNamespace(list_tools=AsyncMock(side_effect=[
        SimpleNamespace(tools=["first"], next_cursor="next"),
        SimpleNamespace(tools=["second"], next_cursor=None)]))
    assert asyncio.run(discover(session, "list_tools", "tools")) == (["first", "second"], None)
    session.list_tools.side_effect = MCPError(-32601, "unsupported")
    assert "unsupported" in asyncio.run(discover(session, "list_tools", "tools"))[1]
    session.list_tools.side_effect = MCPError(-32602, "bad params")
    with pytest.raises(MCPError):
        asyncio.run(discover(session, "list_tools", "tools"))


def test_pagination_loop_fails():
    session = SimpleNamespace(list_tools=AsyncMock(return_value=SimpleNamespace(tools=[], next_cursor="same")))
    with pytest.raises(RuntimeError, match="Repeated"):
        asyncio.run(discover(session, "list_tools", "tools"))


def test_resource_validation(state):
    session = SimpleNamespace(read_resource=AsyncMock(return_value=SimpleNamespace(
        contents=[SimpleNamespace(text=json.dumps(state.model_dump(by_alias=True)))])))
    connected = OniClient(session, None)
    assert asyncio.run(connected.read_state()) == state
    with pytest.raises(ValueError):
        asyncio.run(connected.read_json("oni://game/saves"))
    session.read_resource.return_value.contents[0].text = '{"error":true,"message":"Game not initialized"}'
    with pytest.raises(GameNotInitialized, match="no colony is loaded"):
        asyncio.run(connected.read_state())


def test_connection_probe_reports_unloaded_colony_cleanly(monkeypatch, tmp_path, capsys):
    import test_oni_connection

    info = SimpleNamespace(server_info=SimpleNamespace(name="OniMcp", version="0.2.5"),
                           protocol_version="2025-11-25", model_dump=lambda **kwargs: {})
    client = SimpleNamespace(info=info, tools={}, resources=[], warnings=[],
                             read_json=AsyncMock(side_effect=[{}, GameNotInitialized(
                                 "ONI is running, but no colony is loaded yet")]))

    @asynccontextmanager
    async def connect(settings):
        yield client

    monkeypatch.setattr(test_oni_connection.OniClient, "connect", connect)
    monkeypatch.setattr(test_oni_connection, "ROOT", tmp_path)
    assert asyncio.run(test_oni_connection.main()) == 2
    output = capsys.readouterr().out
    assert "Game state unavailable" in output
    assert "Load a colony" in output
    assert "ExceptionGroup" not in output
    evidence = json.loads((tmp_path / "logs/mcp_probe.json").read_text(encoding="utf-8"))
    assert evidence["state"]["available"] is False
    assert not (tmp_path / "logs/mcp_error.txt").exists()


@pytest.mark.parametrize("payload", [
    {"id": "dig", "action": "dig", "reason": "unsafe"},
    {"id": "build", "action": "observe", "reason": "unsafe", "x": 7},
    {"id": "pause", "action": "pause", "reason": "unsafe", "tool": "world_editor"},
])
def test_invalid_proposals(payload):
    with pytest.raises(ValidationError):
        Proposal(tasks=[payload])


def test_duplicate_candidates(pause):
    with pytest.raises(ValidationError):
        Proposal(tasks=[pause, pause])
    with pytest.raises(ValidationError):
        Proposal(tasks=[pause, pause.model_copy(update={"id": "other"})])


def test_planner_mock(state):
    assert LLMPlanner(Settings()).propose(state, {}).tasks[0].action == "observe"


def test_planner_sdk_call_and_refusal(monkeypatch, state, pause, client):
    sdk = MagicMock()
    message = SimpleNamespace(parsed=Proposal(tasks=[pause]), refusal=None)
    sdk.chat.completions.parse.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason="stop")])
    factory = MagicMock()
    factory.return_value.__enter__.return_value = sdk
    monkeypatch.setattr("agent.llm_planner.OpenAI", factory)
    planner = LLMPlanner(Settings(groq_api_key="test-key", groq_model="configured-model"))
    assert planner.propose(state, client.tools).tasks == [pause]
    assert sdk.chat.completions.parse.call_args.kwargs["response_format"] is Proposal
    assert sdk.chat.completions.parse.call_args.kwargs["model"] == "configured-model"
    assert factory.call_args.kwargs["base_url"] == "https://api.groq.com/openai/v1"
    with pytest.raises(ValueError, match="unavailable"):
        planner.propose(state, {})
    message.parsed = None
    with pytest.raises(ValueError, match="no validated"):
        planner.propose(state, client.tools)


def test_jev_mock(state, pause):
    decision = JevDecision(Settings()).choose(Proposal(tasks=[pause]), state)
    assert decision.candidate_id == "pause"
    assert decision.confidence is None


def test_jev_sdk_choice_and_unknown_id(monkeypatch, state, pause):
    from typesafe_sdk import ChoiceAnswer, SystemOneResponse, Usage
    response = SystemOneResponse(model="typesafe-ai/jev", usage=Usage(), answers={
        "task": ChoiceAnswer(choice="pause", confidence=0.9, probabilities={"pause": 1.0})})
    sdk = MagicMock()
    sdk.system_one.return_value = response
    factory = MagicMock()
    factory.return_value.__enter__.return_value = sdk
    monkeypatch.setattr("agent.jev_decision.TypeSafeClient", factory)
    selector = JevDecision(Settings(ai_gateway_api_key="test-key"))
    proposal = Proposal(tasks=[pause])
    assert selector.choose(proposal, state).confidence == 0.9
    assert list(sdk.system_one.call_args.kwargs["questions"]["task"].criteria) == ["pause"]
    assert factory.call_args.kwargs["base_url"] == "https://ai-gateway.vercel.sh/typesafe"
    assert factory.call_args.kwargs["model"] == "typesafe-ai/jev"
    sdk.system_one.return_value = SystemOneResponse(model="typesafe-ai/jev", usage=Usage(), answers={
        "task": ChoiceAnswer(choice="destroy", confidence=0.9, probabilities={"destroy": 1.0})})
    with pytest.raises(ValueError, match="candidate"):
        selector.choose(proposal, state)


def test_preview_schema(state, pause, client):
    assert preview(pause, state, client.tools)["arguments"]["action"] == "pause"
    with pytest.raises(ValueError, match="not advertised"):
        preview(pause, state, {})


@pytest.mark.parametrize("change", [
    {"dry_run": True}, {"allow_game_actions": False}, {"test_save_confirmed": False},
    {"dedicated_test_save": ""}, {"dedicated_test_save": "different-colony"}])
def test_write_gates(change, enabled, pause, state, client, manager):
    settings = enabled.model_copy(update=change)
    status, _ = asyncio.run(execute(pause, client, settings, manager, state))
    assert status == "Blocked"
    client.session.call_tool.assert_not_awaited()


def test_execution_and_postcondition(enabled, pause, state, client, manager):
    client.read_state.side_effect = [state, state.model_copy(update={"paused": True})]
    assert asyncio.run(execute(pause, client, enabled, manager, state))[0] == "Completed"
    client.session.call_tool.assert_awaited_once()
    client.read_state.side_effect = [state]
    assert asyncio.run(execute(pause, client, enabled, manager, state))[0] == "Blocked"
    client.session.call_tool.assert_awaited_once()


def test_failed_postcondition_no_retry(enabled, pause, state, client, manager):
    with pytest.raises(ValueError, match="postcondition"):
        asyncio.run(execute(pause, client, enabled, manager, state))
    assert asyncio.run(execute(pause, client, enabled, manager, state))[0] == "Blocked"
    client.session.call_tool.assert_awaited_once()


def test_changed_save_blocks(enabled, pause, state, client, manager):
    client.read_state.return_value = state.model_copy(update={"save_name": "other"})
    with pytest.raises(ValueError, match="Colony changed"):
        asyncio.run(execute(pause, client, enabled, manager, state))
    client.session.call_tool.assert_not_awaited()


def test_persistent_duplicate_prevention(tmp_path, state):
    path = tmp_path / "tasks.db"
    first = TaskManager(path)
    assert first.claim("pause", state)
    first.close()
    second = TaskManager(path)
    assert not second.claim("pause", state)
    second.close()


def test_logging_redacts_secrets(tmp_path):
    path = tmp_path / "events.jsonl"
    logger = EventLogger(path, ['secret"key'])
    logger.write("test", diagnostic='secret"key')
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["event"] == "test"
    assert record["diagnostic"] == "[REDACTED]"


def test_full_dry_run(client, manager, tmp_path):
    logger = EventLogger(tmp_path / "events.jsonl")
    result = asyncio.run(run_once(client, Settings(mock_ai=True), manager, logger))
    assert result["status"] == "Completed"
    assert result["preview"]["method"] == "resources/read"
    client.session.call_tool.assert_not_awaited()
    assert manager.connection.execute("SELECT state FROM tasks").fetchone()[0] == TaskState.Completed


def test_settings_fail_closed():
    assert Settings().dry_run and not Settings().allow_game_actions
    with pytest.raises(ValidationError):
        Settings(dry_run="typo")
    with pytest.raises(ValidationError):
        Settings(mcp_url="https://example.com/mcp")

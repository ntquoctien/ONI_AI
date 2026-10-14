from jsonschema import validate
from pydantic import BaseModel, ConfigDict, Field


class GameState(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, populate_by_name=True)
    save_name: str = Field(alias="saveName", min_length=1)
    cycle: int = Field(ge=0)
    paused: bool = Field(alias="isPaused")
    duplicant_count: int = Field(alias="duplicantCount", ge=0)
    active_world_id: int = Field(alias="activeWorldId", ge=0)


def preview(task, state, tools):
    if task.action == "observe":
        return {"method": "resources/read", "uri": "oni://colony/status"}
    if task.action != "pause":
        raise ValueError("Action outside the reviewed allowlist")
    if "game_control" not in tools:
        raise ValueError("game_control not advertised by this session")
    arguments = {"domain": "speed", "action": "pause", "task": "Pause dedicated test colony"}
    validate(arguments, tools["game_control"].input_schema)
    return {"method": "tools/call", "name": "game_control", "arguments": arguments}


def execution_blocker(task, state, settings):
    if task.action == "observe":
        return None
    if settings.dry_run or not settings.allow_game_actions:
        return "Preview only: DRY_RUN or ALLOW_GAME_ACTIONS gate"
    if not settings.test_save_confirmed or not settings.dedicated_test_save:
        return "A dedicated test save must be explicitly confirmed"
    if state.save_name != settings.dedicated_test_save:
        return "Loaded colony does not match DEDICATED_TEST_SAVE"
    if state.paused:
        return "Already paused; redundant command blocked"
    return None


async def execute(task, client, settings, manager, before):
    current = await client.read_state()
    if current.save_name != before.save_name or current.active_world_id != before.active_world_id:
        raise ValueError("Colony changed since planning")
    command = preview(task, current, client.tools)
    blocker = execution_blocker(task, current, settings)
    if blocker:
        return "Blocked", blocker
    if task.action == "pause":
        if not manager.claim(task.action, current):
            return "Blocked", "Duplicate command for this save and cycle"
        result = await client.session.call_tool(command["name"], command["arguments"])
        if result.is_error:
            raise RuntimeError("OniMcp rejected pause; command will not be retried automatically")
    after = await client.read_state()
    if after.save_name != current.save_name or after.active_world_id != current.active_world_id:
        raise ValueError("Colony changed during verification")
    if task.action == "pause" and not after.paused:
        raise ValueError("Pause postcondition failed")
    return "Completed", "Postcondition verified" if task.action == "pause" else "Read-only observation verified"

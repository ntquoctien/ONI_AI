import argparse
import asyncio
import json
import traceback
from uuid import uuid4

from agent.config import ROOT, Settings
from agent.jev_decision import JevDecision
from agent.llm_planner import LLMPlanner
from agent.logger import EventLogger
from agent.oni_client import OniClient
from agent.safety import execute, preview
from agent.task_manager import TaskManager, TaskState


async def run_once(client, settings, manager, logger):
    run_id = uuid4().hex
    state = await client.read_state()
    planner, selector = LLMPlanner(settings), JevDecision(settings)
    logger.write("observed", run_id=run_id, state=state.model_dump(),
                 planner_mode="mock" if planner.mock else "live",
                 jev_mode="mock" if selector.mock else "live")
    proposal = await asyncio.to_thread(planner.propose, state, client.tools)
    for task in proposal.tasks:
        manager.status(f"{run_id}:{task.id}", TaskState.Planned)
    decision = await asyncio.to_thread(selector.choose, proposal, state)
    selected = next((task for task in proposal.tasks if task.id == decision.candidate_id), None)
    if selected is None:
        raise ValueError("Selected ID is not a candidate")
    task_id = f"{run_id}:{selected.id}"
    try:
        command = preview(selected, state, client.tools)
        manager.status(task_id, TaskState.Queued)
        logger.write("preview", run_id=run_id, task=selected.model_dump(),
                     command=command, decision=decision.model_dump(exclude_none=True))
        manager.status(task_id, TaskState.InProgress)
        status, detail = await execute(selected, client, settings, manager, state)
        manager.status(task_id, TaskState(status))
        logger.write("task_result", run_id=run_id, task_id=selected.id, status=status, detail=detail)
        return {"task": selected.id, "status": status, "detail": detail, "preview": command,
                "planner_mode": "mock" if planner.mock else "live",
                "jev_mode": "mock" if selector.mock else "live"}
    except BaseException:
        manager.status(task_id, TaskState.Failed)
        logger.write("task_failed", run_id=run_id, task_id=selected.id, diagnostic=traceback.format_exc())
        raise


async def main(settings):
    logger = EventLogger(ROOT / "logs/agent.jsonl", (
        settings.groq_api_key.get_secret_value(), settings.ai_gateway_api_key.get_secret_value()))
    manager = TaskManager(ROOT / "logs/tasks.db")
    try:
        async with asyncio.timeout(180):
            async with OniClient.connect(settings) as client:
                result = await run_once(client, settings, manager, logger)
                print(json.dumps(result, ensure_ascii=False, indent=2))
    except BaseException:
        logger.write("run_failed", diagnostic=traceback.format_exc())
        raise
    finally:
        manager.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run exactly one ONI observation/decision cycle")
    parser.add_argument("--mock", action="store_true", help="Force both AI adapters to mock mode")
    args = parser.parse_args()
    settings = Settings.from_env()
    if args.mock:
        settings.mock_ai = True
    asyncio.run(main(settings))

import argparse
import json

from agent.config import Settings
from agent.jev_decision import JevDecision
from agent.llm_planner import LLMPlanner
from agent.safety import GameState


def main():
    parser = argparse.ArgumentParser(description="Test AI adapters independently; no MCP/game access")
    parser.add_argument("--live", choices=["groq", "jev", "both"], help="Explicitly test selected paid API")
    args = parser.parse_args()
    settings = Settings.from_env()
    planner_settings = settings.model_copy(update={"mock_ai": args.live not in {"groq", "both"}})
    jev_settings = settings.model_copy(update={"mock_ai": args.live not in {"jev", "both"}})
    if args.live in {"groq", "both"} and not settings.groq_api_key.get_secret_value():
        raise RuntimeError("GROQ_API_KEY is not configured; live test cannot run")
    if args.live in {"jev", "both"} and not settings.ai_gateway_api_key.get_secret_value():
        raise RuntimeError("AI_GATEWAY_API_KEY is not configured; live test cannot run")
    state = GameState(save_name="synthetic-test", cycle=1, paused=True, duplicant_count=3, active_world_id=0)
    proposal = LLMPlanner(planner_settings).propose(state, {})
    decision = JevDecision(jev_settings).choose(proposal, state)
    print(json.dumps({"planner_mode": "mock" if planner_settings.mock_ai else "live",
                      "proposal": proposal.model_dump(), "decision": decision.model_dump(exclude_none=True)}, indent=2))


if __name__ == "__main__":
    main()

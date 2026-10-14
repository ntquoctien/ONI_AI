from pydantic import BaseModel, ConfigDict, Field
from typesafe_sdk import Choice, RetryPolicy, TypeSafeClient

from agent.task_manager import Proposal


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    candidate_id: str
    mode: str
    model: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    probabilities: dict[str, float] | None = None


class JevDecision:
    def __init__(self, settings):
        self.settings = settings
        self.mock = settings.mock_ai or not settings.ai_gateway_api_key.get_secret_value()

    def choose(self, proposal, state):
        proposal = Proposal.model_validate(proposal.model_dump())
        candidates = {task.id: task for task in proposal.tasks}
        if self.mock:
            return Decision(candidate_id=proposal.tasks[0].id, mode="mock")
        with TypeSafeClient(api_key=self.settings.ai_gateway_api_key.get_secret_value(),
                            base_url="https://ai-gateway.vercel.sh/typesafe",
                            model=self.settings.jev_model, timeout=self.settings.timeout_seconds,
                            retry=RetryPolicy(max_retries=0)) as client:
            response = client.system_one(
                state={"colony": state.model_dump(), "candidates": proposal.model_dump()},
                questions={"task": Choice(instructions="Choose the safest useful candidate task.",
                                          criteria={key: task.model_dump() for key, task in candidates.items()})},
            )
        answer = response.choices.get("task")
        if answer is None or answer.choice not in candidates:
            raise ValueError("Jev did not select a valid candidate ID")
        if set(answer.probabilities) - candidates.keys():
            raise ValueError("Jev returned probabilities for unknown candidates")
        if any(not 0 <= value <= 1 for value in answer.probabilities.values()):
            raise ValueError("Invalid Jev probabilities")
        return Decision(candidate_id=answer.choice, mode="live", model=response.model,
                        confidence=answer.confidence, probabilities=answer.probabilities)

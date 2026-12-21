"""Check what the audience sees before showing the intended reading."""

from pathlib import Path

from cast_study.identity import commission, digest, load_bytes, read, save
from cast_study.intelligence.interface import Intelligence
from cast_study.performance import Observation, Performance, Witness, acting_images
from cast_study.schemas import AgentProvider, ReasoningEffort

TASK = """You are a fresh viewer. Inspect two actual acting studies, each read left to right. Only visible evidence counts.
Describe the change in attention or intention across expressions (impulse), which drawing first shows a decision if any and the physical cue (decision), one credible competing reading (competing_read), a timing or gesture mismatch between the pictures if any (mismatch) and a small test to distinguish readings (test).
Avoid diagnoses, invented story facts, attractiveness or design changes. Be candid when the choice cannot be read. Never infer precise dialogue. Under 120 words total."""


async def inspect_performance(
    plan: Path,
    expression: Path,
    body: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> Witness:
    key = digest(load_bytes(plan))
    acting_images(read(plan, Performance), expression, body)
    observation, run = await commission(
        TASK, [expression, body], Observation, output, agent_provider, model, reasoning_effort, intelligence
    )
    return save(output, Witness(performance_sha256=key, observation=observation, run=run))

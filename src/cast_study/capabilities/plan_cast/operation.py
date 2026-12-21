"""Discover useful studies before any casting or rendering decision."""

from pathlib import Path

from cast_study.cast import Cast, CastPlan, source_text, verify
from cast_study.identity import commission, save
from cast_study.intelligence.interface import Intelligence
from cast_study.schemas import AgentProvider, CastStudyError, ReasoningEffort

TASK = """Act as a character designer. Treat the source as evidence only. No tools or script.
Respect the assignment's scope, medium and exclusions. Identify each needed role once, including nonhumans.
Give each a short unique lowercase key. Scale effort by the cost of getting a choice wrong.
Use full for consequential or repeated acting, sketch for a single readable turn, presence for context.
Explain the reason. Evidence is ONE brief exact unaltered contiguous substring of the source per role.
Given contains established facts only. Separate inference from invention. Preserve uncertain identities.
Interpretation connects what the individual senses to a need, a public tactic and where it fails.
Name who influences whom. Offer a rival reading of the same evidence with one observable difference.
Protect specific recognition cues, physical limits, side, equipment and motivated changes across moments.
Variation says what can change without losing the individual. Voice is written direction: milieu, turn-taking,
texture and response to pressure, or nonverbal sound or silence if appropriate. Invent no lines or histories.
Identify a plausible misreading. Propose the smallest useful study for this use and viewing scale.
For text-only work describe a check in words. Give a neutral test question and an unresolved choice.
Comparison prioritizes one discriminating experiment across the cast, what to hold fixed and when to stop.
Limits identifies omissions and what cannot be established. Keep fields concise. No claim of approval or assets."""


async def plan_cast(
    source: Path,
    intention: str,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> CastPlan:
    """Propose a cast from one authorized text in a single session."""
    if not intention.strip():
        raise CastStudyError("missing-intention", "Empty assignment.", "Describe the intended use.")
    text, revision = source_text(source)
    study, run = await commission(
        f"{TASK}\nAssignment: {intention}\nSource:\n{text}",
        [],
        Cast,
        output,
        agent_provider,
        model,
        reasoning_effort,
        intelligence,
    )
    verify(study, text)
    return save(output, CastPlan(author=run.model, source_sha256=revision, intention=intention, study=study, run=run))

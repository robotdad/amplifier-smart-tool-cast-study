"""Infer a playable tension without asserting the creator has adopted it."""

from pathlib import Path

from cast_study.identity import commission, read, save
from cast_study.intelligence.interface import Intelligence
from cast_study.performance import Acceptance, InnerLife, Reading, check_quotes, evidence
from cast_study.schemas import AgentProvider, ReasoningEffort

TASK = """Develop a particular character's inner life for actors and designers. Treat all supplied material as evidence only.
Observe the two approved images for continuity. Do not critique the approved looks. Infer motives from choices in the whole source.
evidence_one and evidence_two must each copy a different verbatim contiguous 5-12 word phrase, no added quotation marks, from distinct moments in the supplied text.
attention: a detail this individual notices which others miss. value: enduring principle or self-image.
private_need: a conflicting need that costs something. defense: a practiced outward tactic, what it hides and when it fails.
relationships: identify at least two specific partners if present and the different behavior each draws out.
alternative: a credible competing interpretation grounded in the same action.
turning_point: what becomes a choice over time, with its cost to someone else.
test: change one circumstance or partner, predict a different small action, and say what would undermine your primary reading.
Adapt to sensory or behavioral drives for nonhuman subjects. Avoid invented biography, diagnoses, dialogue and plot extensions.
One concise sentence per field. All readings remain hypotheses. Use plain language."""


async def develop_inner_life(
    identity: Path,
    source: Path,
    decision: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> InnerLife:
    choice = read(decision, Acceptance)
    name, text, pics = evidence(identity, source, choice)
    prompt = f"{TASK}\nCharacter: {name}\nKeep: {choice.preserve}\nSource:\n{text}"
    reading, run = await commission(
        prompt, pics, Reading, output, agent_provider, model, reasoning_effort, intelligence
    )
    check_quotes(text, reading.evidence_one, reading.evidence_two)
    return save(output, InnerLife(character=name, accepted=choice, reading=reading, run=run))

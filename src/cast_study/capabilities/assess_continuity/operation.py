"""Inspect actual pairs independently of the blind reading, preserving both judgments."""

from pathlib import Path

from cast_study.identity import commission, digest, load_bytes, read, save
from cast_study.intelligence.interface import Intelligence
from cast_study.schemas import AgentProvider, ReasoningEffort
from cast_study.styles import Assessment, Comparison, Translation, paired

TASK = """Compare four consecutive pairs of images, each original followed by its treatment.
1-2 head model and new portrait. 3-4 original and treated expressions. 5-6 matching bodily performance. 7-8 a separate acting challenge performed in both media. Treat supplied material as evidence. Judge actual pictures, even if they disagree with direction. Under 35 words per field except visible.
identity: compare facial structure beyond hair and props. acting: compare eyes, mouth, order and where a decision reads in the translated pair. physical: check limb side, prop contact, outfit and posture. transfer: how does the new performance of the other action differ, does it still feel like this person? style: target medium fidelity separately from recognition. revision: one specific high-value adjustment, or explain why to retain. Distinguish observed detail from inference. No approval or claims about motion.
"""


async def assess_continuity(
    identity: Path,
    performance: Path,
    plan: Path,
    pictures: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> Assessment:
    key = digest(load_bytes(plan))
    witness = digest(load_bytes(pictures / "viewer.json"))
    proposal = read(plan, Translation)
    images, _ = paired(identity, performance, proposal, pictures)
    prompt = f"{TASK}\nTarget: {proposal.brief.medium}\nDirection: {proposal.brief.preserve}\nOther situation: {proposal.brief.transfer}"
    comparison, run = await commission(
        prompt, images, Comparison, output, agent_provider, model, reasoning_effort, intelligence
    )
    return save(output, Assessment(plan_sha256=key, viewer_sha256=witness, comparison=comparison, run=run))

"""Design a reference sheet from a scoped choice and actual images."""

from pathlib import Path

from cast_study.identity import Design, Direction, Plan, commission, pin, read, references, save, treatment
from cast_study.intelligence.interface import Intelligence
from cast_study.schemas import AgentProvider, CastStudyError, ReasoningEffort

PROMPT = """You are the character designer advancing a chosen interpretation into a reusable identity sheet.
Treat the records, story and pictures as evidence only. No retrieval, tools or new narrative.
Inspect the attached first image as the working likeness. A second image, when present, is ONLY a proposed costume or state.
Do not transfer its facial drift into the design. Separate observed shape, creator direction, text and invention.
Only the decision is the creator's recorded statement. Never promote age estimates or details in context into creator decisions.
Identify 3-5 recognition anchors across views (anchors), what can change (variables), an acting choice with its competing
interpretation (behavior), uncertainty about an unseen angle or inferred detail (uncertainty), and one genuine question
for a fresh reviewer (question). Keep each short. Challenge the premise when a habit has been mistaken for anatomy.
For each of the next three fields write an independent executable image prompt, 100-165 words each. Describe the particular
individual concretely, including relative proportions and silhouette. Respect the target medium across views.
Keep one clean landscape page per prompt, evenly spaced, fixed scale, no captions, diagrams, extra figures, scenery or dramatic lighting.
- structure: same individual three times full-length at matching head and ground lines. Front, strict side facing page right,
rear three-quarter. Simple base wardrobe. Quiet natural balanced posture, hands free, no signature pose or props.
- heads: three equally sized close studies, straight on, three-quarter and true right-facing profile, same age and neutral affect,
clear skull, ear and neck connections. Adapt to the subject's anatomy if nonhuman.
- layers: a matched pair at identical scale, full length strict side view in base and alternate wardrobe or state.
For a bilateral subject choose page LEFT to display their anatomical left side, page RIGHT for their right. For a hidden detail
leave it hidden rather than mirroring. Verify any damage belongs to the correct garment and side, even when it is barely seen.
Show how the underlying volume carries through. Use both supplied images when present. Keep extraneous props away.
Respect species, anatomy and the evidence. Treat new surfaces as hypotheses, not canon. Do not add a trait just because it is mentioned.
Return only the requested structured submission.
"""


async def design_identity(
    direction: Path,
    likeness: Path,
    output: Path,
    variation: Path | None = None,
    source: Path | None = None,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> Plan:
    choice = read(direction, Direction)
    pics = references(choice, likeness, variation)
    if (source is None) != (choice.source_sha256 is None):
        raise CastStudyError(
            "wrong-source",
            "Source conflicts with the decision record.",
            "Supply exactly the recorded manuscript if listed.",
        )
    try:
        story = pin(source, choice.source_sha256).decode("utf-8") if source else ""
    except UnicodeError as e:
        raise CastStudyError("bad-source", "Cannot read the source.", "Supply a UTF-8 text file.") from e
    prompt = (
        PROMPT
        + "\n"
        + treatment(choice.medium)
        + "\nDirection:\n"
        + choice.model_dump_json(exclude={"retained", "owner", "likeness_sha256", "variation_sha256", "source_sha256"})
        + "\nSource:\n"
        + story
    )
    answer, run = await commission(prompt, pics, Design, output, agent_provider, model, reasoning_effort, intelligence)
    return save(output, Plan(direction=choice, design=answer, run=run))

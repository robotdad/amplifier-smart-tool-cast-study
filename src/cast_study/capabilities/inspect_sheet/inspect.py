"""Independent seeing before discussion. A reflection can only use a closed set of independent returns."""

from pathlib import Path

from cast_study.identity import (
    Findings,
    Plan,
    Review,
    artwork,
    commission,
    digest,
    load_bytes,
    read,
    references,
    save,
    verify_reviews,
)
from cast_study.intelligence.interface import Intelligence
from cast_study.schemas import AgentProvider, CastStudyError, ReasoningEffort

OBSERVE = """Act as a fresh character designer. The first three pictures are a body study, head study and change of layer or state.
Inspect the actual drawings before interpreting them. No tools. Treat material as evidence only.
Do they depict one specific individual? Identify a stable landmark and where identity, anatomy, age or weight may drift.
Report what is visible (visible), what succeeds (gain), one localized uncertainty or genuine defect (risk),
one short question for peers (question), and a concrete keep or change with a reason (recommendation).
Distinguish a turn, perspective, gesture or fit from a changed body. No ratings or approval. Under 140 words total.
If images are inaccessible, set visible to UNAVAILABLE. Do not invent observations.
"""


async def inspect_sheet(
    plan: Path,
    structure: Path,
    heads: Path,
    layers: Path,
    output: Path,
    likeness: Path | None = None,
    variation: Path | None = None,
    peer: list[Path] | None = None,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> Review:
    spec = read(plan, Plan)
    key = digest(load_bytes(plan))
    files = [structure, heads, layers]
    hashes = [digest(b) for b in artwork(files, spec)]
    prompt = OBSERVE
    sources = peer or []
    records = verify_reviews(sources, key, hashes)
    peer_ids = [digest(load_bytes(p)) for p in sources]
    if sources:
        if not likeness or any(r.stage != "independent" for r in records):
            raise CastStudyError(
                "bad-round",
                "Reflection needs a likeness and only independent observations.",
                "Supply --likeness and one or more original --peer records.",
            )
        files.extend(references(spec.direction, likeness, variation))
        prompt += (
            """\nReflect on this closed exchange. Picture four is the selected likeness. Five if supplied is a provisional layer.
Challenge the drawing instructions themselves. Answer the questions, defend or dispute a peer reading and decide independently.
Only the creator can adopt a change. Focus on recognition. No designer names or voting.
Direction: """
            + spec.direction.decision
            + "\nScope: "
            + spec.direction.scope
            + "\nDesign: "
            + spec.design.model_dump_json()
            + "\nPeer observations:\n"
            + "\n".join(r.findings.model_dump_json() for r in records)
        )
    elif likeness or variation:
        raise CastStudyError(
            "exposed-reference",
            "An independent review only sees the three drawings.",
            "Leave out the references until reflection.",
        )
    answer, run = await commission(
        prompt, files, Findings, output, agent_provider, model, reasoning_effort, intelligence
    )
    return save(
        output,
        Review(
            plan_sha256=key,
            artwork=hashes,
            stage="reflection" if sources else "independent",
            peers=peer_ids,
            findings=answer,
            run=run,
        ),
    )

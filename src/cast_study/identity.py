"""Shared identity records and evidence handling. No provider or renderer is started on import."""

import asyncio
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from typing import Annotated, Literal, Self

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from cast_study.intelligence.interface import Intelligence, select_intelligence
from cast_study.intelligence.schemas import AgentRequest
from cast_study.schemas import DEFAULT_INTELLIGENCE_MODELS, AgentProvider, CastStudyError, ReasoningEffort

type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
type Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
VIEWS = ("structure", "heads", "layers")


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def treatment(medium: str | None) -> str:
    target = (
        medium or "Follow the supplied artistic direction. Where unspecified, continue the working reference medium."
    )
    return (
        f"Target medium: {target}\n"
        "State the treatment in each independent commission. Carry the character and action across media. "
        "Separate identity from incidental reference style, setting and lighting. "
        "When a cue would be lost at the requested scale, find a readable equivalent."
    )


class Direction(Record):
    """A selection supplied by the owner. Context can include project-specific evidence and risks."""

    character: Text
    owner: Text
    decision: Text
    scope: Text
    context: Text
    medium: Text | None = None
    open_questions: Text
    retained: list[Text]
    likeness_sha256: Digest
    variation_sha256: Digest | None = None
    source_sha256: Digest | None = None


class Design(Record):
    visible: Text
    anchors: Text
    variables: Text
    behavior: Text
    uncertainty: Text
    structure: Text
    heads: Text
    layers: Text
    question: Text


class RunRecord(Record):
    request: Digest
    model: Text
    implementation: Text
    session_digest: Digest | None
    completed: datetime
    images: list[Digest]


class Correction(Record):
    parent: Digest
    prior_artwork: Digest
    target: Literal["structure", "heads", "layers"]
    author: Text
    instruction: Text


class Plan(Record):
    version: Literal[1] = 1
    status: Literal["awaiting-images"] = "awaiting-images"
    direction: Direction
    design: Design
    run: RunRecord
    corrections: list[Correction] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_evidence(self) -> Self:
        expected = [self.direction.likeness_sha256]
        if self.direction.variation_sha256:
            expected.append(self.direction.variation_sha256)
        if expected != self.run.images:
            raise ValueError("The selected references and the design run differ")
        current = {c.target: c.instruction for c in self.corrections}
        if any(getattr(self.design, key) != value for key, value in current.items()):
            raise ValueError("The supplied instructions differ from the correction record")
        return self


class Findings(Record):
    visible: Text
    gain: Text
    risk: Text
    question: Text
    recommendation: Text


class Review(Record):
    plan_sha256: Digest
    artwork: list[Digest] = Field(min_length=3, max_length=3)
    stage: Literal["independent", "reflection"]
    peers: list[Digest]
    findings: Findings
    run: RunRecord


class Sheet(Record):
    renderer: str
    status: Literal["unreviewed", "reviewed"]
    character: str
    plan_sha256: Digest
    artwork: list[Digest]
    reviews: list[Digest]
    page: Path


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def load_bytes(file: Path) -> bytes:
    try:
        return file.read_bytes()
    except OSError as e:
        raise CastStudyError("missing-input", f"Cannot read {file}.", "Supply a readable file.") from e


def read[T: Record](file: Path, kind: type[T]) -> T:
    return read_version(file, kind)[0]


def read_version[T: Record](file: Path, kind: type[T]) -> tuple[T, str]:
    data = load_bytes(file)
    try:
        return kind.model_validate_json(data), digest(data)
    except ValidationError as e:
        error = e.errors(include_input=False)[0]
        raise CastStudyError(
            "invalid-record",
            f"Invalid {kind.__name__} in {file} at {error['loc']}: {error['msg']}.",
            "Check the schema and supply the original record.",
        ) from e


def pin(file: Path, expected: str | None) -> bytes:
    data = load_bytes(file)
    if digest(data) != expected:
        raise CastStudyError(
            "changed-input",
            f"The supplied {file.name} differs from its recorded version.",
            "Restore the exact reference or start a new revision.",
        )
    return data


def image(file: Path, expected: str | None = None) -> bytes:
    data = load_bytes(file) if expected is None else pin(file, expected)
    try:
        with Image.open(BytesIO(data), formats=["PNG"]) as im:
            if im.width * im.height > 40000000 or getattr(im, "is_animated", False) or file.suffix.lower() != ".png":
                raise ValueError
            im.load()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as e:
        raise CastStudyError(
            "invalid-picture", f"Cannot inspect {file.name}.", "Supply one intact still PNG up to 40 megapixels."
        ) from e
    return data


def references(direction: Direction, likeness: Path, variation: Path | None) -> list[Path]:
    image(likeness, direction.likeness_sha256)
    if (variation is None) != (direction.variation_sha256 is None):
        raise CastStudyError(
            "wrong-references",
            "Variation conflicts with the decision record.",
            "Supply exactly the recorded references.",
        )
    if variation is not None:
        image(variation, direction.variation_sha256)
        return [likeness, variation]
    return [likeness]


def artwork(files: list[Path], plan: Plan) -> list[bytes]:
    data = [image(p) for p in files]
    ids = {digest(b) for b in data}
    if any(c.prior_artwork in ids for c in plan.corrections):
        raise CastStudyError(
            "old-picture",
            "A prior drawing was returned for a requested correction.",
            "Provide the revised picture, or reopen its earlier plan.",
        )
    if len(files) != 3 or len(ids) != 3 or ids.intersection(plan.run.images):
        raise CastStudyError(
            "missing-views",
            "Expected three distinct new sheets.",
            "Supply structure, heads and layers in that order. Keep the plan if work remains.",
        )
    return data


def verify_reviews(files: list[Path], key: str, hashes: list[str]) -> list[Review]:
    records = [read(p, Review) for p in files]
    independent = {digest(load_bytes(p)) for p, r in zip(files, records, strict=True) if r.stage == "independent"}
    sessions = [r.run.session_digest for r in records if r.run.session_digest]
    if len(set(sessions)) != len(sessions) or len({digest(load_bytes(p)) for p in files}) != len(files):
        raise CastStudyError("repeat-review", "Repeated review.", "Supply each review once.")
    for r in records:
        if r.plan_sha256 != key or r.artwork != hashes or r.run.images[:3] != hashes:
            raise CastStudyError(
                "wrong-review",
                "The review belongs to another revision.",
                "Use the original plan and exact pictures in order.",
            )
        if (
            (r.stage == "reflection") != bool(r.peers)
            or not set(r.peers) <= independent
            or (r.stage == "independent" and r.run.images != hashes)
        ):
            raise CastStudyError(
                "broken-round",
                "Missing or inconsistent peer evidence.",
                "Include the independent reports used by each reflection.",
            )
    return records


def ensure_output(output: Path) -> None:
    if output.exists() or not output.parent.is_dir():
        raise CastStudyError(
            "output-conflict",
            f"Cannot create {output}.",
            "Choose a new destination in an existing directory. Reopen earlier work directly.",
        )


async def commission[T: Record](
    prompt: str,
    images: list[Path],
    schema: type[T],
    output: Path,
    agent_provider: AgentProvider | None,
    model: str | None,
    reasoning_effort: ReasoningEffort | None,
    intelligence: Intelligence | None,
) -> tuple[T, RunRecord]:
    """Reserve one attempt before starting. Keep the reservation on an uncertain outcome."""
    adapter, selected = select_intelligence(intelligence, agent_provider, model, DEFAULT_INTELLIGENCE_MODELS)
    # An image provider can drop pixels when a submission tool triggers a second turn.
    if images:
        prompt += (
            "\nAnswer in one message, only a JSON object. No tools or code fences. If any image is missing set visible to UNAVAILABLE. Otherwise identify an incidental visual detail in each image absent from the instructions. Required nonempty string fields: "
            + ", ".join(schema.model_fields)
        )
    else:
        prompt += (
            "\nAnswer in one message, only a JSON object. No tools or code fences. Match this schema: "
            + json.dumps(schema.model_json_schema())
        )
    request = AgentRequest(
        initial_message=prompt,
        model=selected,
        images=images,
        reasoning_effort=reasoning_effort,
        timeout_seconds=210,
        study_only=True,
    )
    hashes = [digest(load_bytes(p)) for p in images]
    rid = digest(
        json.dumps(
            [prompt, hashes, selected, reasoning_effort, adapter.implementation, request.output_schema], sort_keys=True
        ).encode()
    )
    marker = output.with_suffix(output.suffix + ".attempt")
    ensure_output(output)
    try:
        with marker.open("x", encoding="utf8") as f:
            json.dump(
                {"request": rid, "started": datetime.now(UTC).isoformat(), "model": selected, "images": hashes}, f
            )
    except OSError as e:
        raise CastStudyError(
            "attempt-unavailable",
            f"Cannot reserve {marker}.",
            "Inspect prior attempts before authorizing a new output path.",
        ) from e
    run = await adapter.start(request)
    try:
        result = await run.result()
    except asyncio.CancelledError:
        await run.cancel()
        raise
    if result.cancelled or result.error or not result.text.strip():
        raise CastStudyError(
            "incomplete-run",
            result.error or "No structured result was received.",
            "Inspect the attempt and provider before starting another run.",
        )
    for p, expected in zip(images, hashes, strict=True):
        pin(p, expected)
    try:
        raw = result.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        obj = json.loads(raw)
        if isinstance(obj, dict) and str(obj.get("visible", "")).strip().upper().startswith("UNAVAILABLE"):
            raise CastStudyError(
                "no-vision",
                "The reviewer could not see the pictures.",
                "Check the image provider before making a new attempt.",
            )
        answer = schema.model_validate(obj)
    except (ValidationError, ValueError) as e:
        raise CastStudyError(
            "invalid-answer", "The model returned an incomplete study.", "Check the model and attempt record."
        ) from e
    return answer, RunRecord(
        request=rid,
        model=selected,
        implementation=adapter.implementation,
        session_digest=digest(result.session_id.encode()) if result.session_id else None,
        completed=datetime.now(UTC),
        images=hashes,
    )


def save[T: Record](output: Path, record: T) -> T:
    try:
        with output.open("x", encoding="utf8") as f:
            f.write(record.model_dump_json(indent=2))
    except OSError as e:
        raise CastStudyError(
            "write-failed", f"Could not save {output}.", "Inspect the attempt and available space before retrying."
        ) from e
    return record

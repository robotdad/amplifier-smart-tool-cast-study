"""Shared evidence for performance work. Adopted drawings and inferred motives have separate scopes."""

from datetime import date
from pathlib import Path
from typing import Literal

from cast_study.identity import Digest, Plan, Record, RunRecord, Sheet, Text, digest, image, pin, read
from cast_study.schemas import CastStudyError


class Moment(Record):
    title: Text
    start: Text
    end: Text
    staging: Text
    medium: Text | None = None

    def select(self, text: str) -> str:
        i = text.find(self.start)
        j = text.find(self.end, i + len(self.start))
        if i < 0 or j < 0 or text.count(self.start) != 1 or text.count(self.end) != 1:
            raise CastStudyError(
                "ambiguous-passage",
                "Missing, ambiguous or reversed passage boundaries.",
                "Use unique verbatim start and end phrases in source order.",
            )
        return text[i : j + len(self.end)]


class Acting(Record):
    visible: Text
    evidence: Text
    objective: Text
    pressure: Text
    conceal: Text
    alternate: Text
    before: Text
    choice: Text
    after: Text
    voice: Text
    expression_prompt: Text
    performance_prompt: Text
    question: Text


class Performance(Record):
    status: Literal["awaiting-drawings"] = "awaiting-drawings"
    life_sha256: Digest
    passage_sha256: Digest
    moment: Moment
    acting: Acting
    run: RunRecord


class Observation(Record):
    visible: Text
    impulse: Text
    decision: Text
    competing_read: Text
    mismatch: Text
    test: Text


class Witness(Record):
    performance_sha256: Digest
    observation: Observation
    run: RunRecord


class Take(Record):
    plan: Text
    expression: Text
    body: Text
    witness: Text | None = None
    note: Text | None = None
    expression_edit: Text | None = None
    body_edit: Text | None = None


class Collection(Record):
    renderer: Text
    takes: list[Take]


class Edition(Record):
    character: Text
    status: Literal["for-review"] = "for-review"
    renderer: Text
    page: Path
    take_count: int
    observed: int
    files: dict[str, Digest]


def acting_images(plan: Performance, expression: Path, body: Path) -> list[bytes]:
    data = [image(expression), image(body)]
    hashes = {digest(b) for b in data}
    if len(hashes) != 2 or hashes.intersection(plan.run.images):
        raise CastStudyError(
            "wrong-acting-images",
            "The pair repeats an identity picture or the same drawing.",
            "Use two distinct new PNGs.",
        )
    return data


class Acceptance(Record):
    owner: Text
    on: date
    statement: Text
    scope: Text
    preserve: Text
    sheet_sha256: Digest
    source_sha256: Digest


class Reading(Record):
    visible: Text
    evidence_one: Text
    evidence_two: Text
    attention: Text
    value: Text
    private_need: Text
    defense: Text
    relationships: Text
    alternative: Text
    turning_point: Text
    test: Text


class InnerLife(Record):
    status: Literal["interpretation"] = "interpretation"
    character: Text
    accepted: Acceptance
    reading: Reading
    run: RunRecord


def evidence(identity: Path, source: Path, choice: Acceptance) -> tuple[str, str, list[Path]]:
    """Read only the selected plates and source. Earlier critiques stay outside the prompt."""
    pin(identity / "sheet.json", choice.sheet_sha256)
    sheet = read(identity / "sheet.json", Sheet)
    pin(identity / "plan.json", sheet.plan_sha256)
    plan = read(identity / "plan.json", Plan)
    if (
        len(sheet.artwork) != 3
        or len(set(sheet.artwork)) != 3
        or sheet.character != plan.direction.character
        or plan.direction.source_sha256 not in (None, choice.source_sha256)
    ):
        raise CastStudyError(
            "inconsistent-identity",
            "The direction, source and sheet do not agree.",
            "Reopen the accepted edition and manuscript.",
        )
    files = [identity / "heads.png", identity / "structure.png"]
    for file, idx in zip(files, [1, 0], strict=True):
        image(file, sheet.artwork[idx])
    image(identity / "layers.png", sheet.artwork[2])
    try:
        text = pin(source, choice.source_sha256).decode("utf-8")
    except UnicodeError as e:
        raise CastStudyError("invalid-source", "Cannot read the text.", "Supply the pinned UTF-8 source.") from e
    if not text.strip():
        raise CastStudyError("empty-source", "No source material.", "Provide a nonempty text.")
    return sheet.character, text, files


def check_quotes(source: str, *quotes: str) -> None:
    if len(set(quotes)) != len(quotes) or any(q not in source or len(q.split()) < 3 for q in quotes):
        raise CastStudyError(
            "unsupported-evidence",
            "A quotation was missing, repeated or too short.",
            "Check the source wording before authorizing another reading.",
        )

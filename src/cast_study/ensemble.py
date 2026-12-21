"""A three-way encounter anchored to an existing acting edition."""

from pathlib import Path
from typing import Literal

from pydantic import Field

from cast_study.identity import Digest, Record, RunRecord, Text, digest, image, load_bytes, pin, read
from cast_study.performance import Edition, InnerLife, Performance
from cast_study.schemas import CastStudyError


class PartnerBrief(Record):
    character: Text
    side: Literal["left", "right"]
    question: Text
    direction: Text
    medium: Text | None = None
    take: int = Field(gt=0)
    edition_sha256: Digest


class Interpretation(Record):
    visible: Text
    evidence_one: Text
    evidence_two: Text
    given: Text
    inference: Text
    design: Text
    impulse: Text
    alternative: Text
    voice: Text
    model_prompt: Text
    acting_prompt: Text


class Partner(Record):
    lead: Text
    brief: PartnerBrief
    reading: Interpretation
    run: RunRecord


def check(condition: bool, message: str) -> None:
    if not condition:
        raise CastStudyError(
            "ensemble-mismatch", message, "Check role order, source edition and exact picture versions."
        )


def anchor(performance: Path, brief: PartnerBrief) -> tuple[InnerLife, Performance, list[Path]]:
    pin(performance / "edition.json", brief.edition_sha256)
    edition = read(performance / "edition.json", Edition)
    check(brief.take <= edition.take_count, "No such moment.")

    def file(name: str) -> Path:
        path = performance / name
        pin(path, edition.files.get(name))
        return path

    life_path = file("inner-life.json")
    life = read(life_path, InnerLife)
    plan = read(file(f"{brief.take}-plan.json"), Performance)
    check(
        life.character == edition.character
        and plan.life_sha256 == digest(load_bytes(life_path))
        and plan.run.images == life.run.images,
        "Mixed identity or performance records.",
    )
    check(brief.character.casefold() != life.character.casefold(), "Supply a different partner.")
    plates = [file(f"{brief.take}-{key}.png") for key in ("expression", "body")]
    for path in plates:
        image(path)
    return life, plan, plates


class Staging(Record):
    visible: Text
    separation: Text
    relationship: Text
    left_choice: Text
    right_choice: Text
    blocking: Text
    before: Text
    choice: Text
    after: Text
    variant: Text
    question: Text


class Encounter(Record):
    title: Text
    lead: Text
    left_sha256: Digest
    right_sha256: Digest
    adjustments: list[Text]
    staging: Staging
    run: RunRecord


class Reading(Record):
    visible: Text
    request: Text
    influence: Text
    commitment: Text
    consequence: Text
    uncertainty: Text


class Audience(Record):
    encounter_sha256: Digest
    reading: Reading
    run: RunRecord


def partners(performance: Path, left: Path, right: Path) -> tuple[Partner, Partner, Performance, list[Path]]:
    a, b = [read(folder / "partner.json", Partner) for folder in (left, right)]
    check(a.brief.side == "left" and b.brief.side == "right", "Incorrect screen positions.")
    check(a.brief.character.casefold() != b.brief.character.casefold(), "Choose distinct partners.")
    check(
        (a.brief.edition_sha256, a.brief.take, a.brief.direction, a.brief.medium)
        == (b.brief.edition_sha256, b.brief.take, b.brief.direction, b.brief.medium),
        "The partners have different direction.",
    )
    life, plan, plates = anchor(performance, a.brief)
    check(
        a.lead == b.lead == life.character and life.character.casefold() != b.brief.character.casefold(),
        "Different lead or duplicate role.",
    )
    check(a.run.images == b.run.images == life.run.images, "Different lead images.")
    images = [*plates, left / "model.png", right / "model.png"]
    check(
        len(set([digest(image(p)) for p in images] + life.run.images)) == 6, "Duplicate model or performance picture."
    )
    return a, b, plan, images


def frames(folder: Path, encounter: Encounter) -> list[Path]:
    paths = [folder / f"{name}.png" for name in ("before", "choice", "after")]
    ids = {digest(image(p)) for p in paths}
    check(
        len(ids) == 3 and not ids.intersection(encounter.run.images), "The encounter needs three distinct new frames."
    )
    return paths


def adjustments(left: Path, right: Path) -> list[str]:
    notes = []
    for folder in (left, right):
        path = folder / "adjustment.txt"
        try:
            notes.append(load_bytes(path).decode("utf8").strip() if path.exists() else "No further direction.")
        except UnicodeError as e:
            raise CastStudyError("invalid-note", "Unreadable adjustment.", "Use UTF-8 text.") from e
        check(bool(notes[-1]), "Empty adjustment.")
    return notes

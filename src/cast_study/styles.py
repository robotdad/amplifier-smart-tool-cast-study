"""Fingerprints, inputs and evidence shared by visual treatment capabilities."""

from pathlib import Path

from pydantic import Field

from cast_study.identity import Digest, Record, RunRecord, Sheet, Text, digest, image, load_bytes, pin, read
from cast_study.performance import Edition, InnerLife, Performance, Witness
from cast_study.schemas import CastStudyError


class Brief(Record):
    name: Text
    medium: Text
    preserve: Text
    transfer: Text
    take: int = Field(gt=0)
    challenge: int = Field(gt=0)
    edition_sha256: Digest


class Treatment(Record):
    visible: Text
    landmarks: Text
    adaptation: Text
    risk: Text
    portrait: Text
    expression: Text
    body: Text
    transfer: Text


class Translation(Record):
    character: Text
    brief: Brief
    treatment: Treatment
    run: RunRecord


class Comparison(Record):
    visible: Text
    identity: Text
    acting: Text
    physical: Text
    transfer: Text
    style: Text
    revision: Text


class Assessment(Record):
    plan_sha256: Digest
    viewer_sha256: Digest
    comparison: Comparison
    run: RunRecord


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise CastStudyError(
            "style-mismatch", reason, "Check the edition, plan, observation and exact picture versions."
        )


def originals(identity: Path, performance: Path, brief: Brief) -> tuple[str, list[Path]]:
    pin(performance / "edition.json", brief.edition_sha256)
    edition = read(performance / "edition.json", Edition)

    def checked(name: str) -> Path:
        path = performance / name
        pin(path, edition.files.get(name))
        return path

    require(
        brief.take != brief.challenge and max(brief.take, brief.challenge) <= edition.take_count,
        "Use two different moments in the edition.",
    )
    life_path = checked("inner-life.json")
    life = read(life_path, InnerLife)
    pin(identity / "sheet.json", life.accepted.sheet_sha256)
    sheet = read(identity / "sheet.json", Sheet)
    require(
        sheet.character == life.character == edition.character and len(sheet.artwork) == 3,
        "The character or sheet differs.",
    )
    heads, structure = identity / "heads.png", identity / "structure.png"
    pins = [sheet.artwork[1], sheet.artwork[0]]
    require(life.run.images == pins, "The identity plates differ.")
    image(heads, pins[0])
    image(structure, pins[1])
    plan = read(checked(f"{brief.take}-plan.json"), Performance)
    require(plan.run.images == pins and plan.life_sha256 == digest(load_bytes(life_path)), "The acting plan differs.")
    paths = [heads, structure, checked(f"{brief.take}-expression.png"), checked(f"{brief.take}-body.png")]
    for path in paths[2:]:
        image(path)
    return sheet.character, paths


def paired(identity: Path, performance: Path, plan: Translation, pictures: Path) -> tuple[list[Path], Witness]:
    name, refs = originals(identity, performance, plan.brief)
    require(
        name == plan.character and plan.run.images == [digest(load_bytes(p)) for p in refs],
        "Style plan belongs to different references.",
    )
    held = performance / f"{plan.brief.challenge}-body.png"
    edition = read(performance / "edition.json", Edition)
    require(held.name in edition.files, "Missing comparison plate.")
    image(held, edition.files[held.name])
    other_name = f"{plan.brief.challenge}-plan.json"
    pin(performance / other_name, edition.files.get(other_name))
    other = read(performance / other_name, Performance)
    require(
        other.life_sha256 == edition.files.get("inner-life.json") and other.run.images == plan.run.images[:2],
        "Second performance belongs to a different reading.",
    )
    targets = [pictures / f"{key}.png" for key in ("portrait", "expression", "body", "transfer")]
    hashes = [digest(image(p)) for p in targets]
    require(
        len(set(hashes + plan.run.images + [digest(load_bytes(held))])) == 9, "Duplicate picture or reused original."
    )
    viewer = read(pictures / "viewer.json", Witness)
    require(
        viewer.performance_sha256 == digest(load_bytes(performance / f"{plan.brief.take}-plan.json"))
        and viewer.run.images == hashes[1:3],
        "Blind observation belongs to another plan or pair.",
    )
    return [refs[0], targets[0], refs[2], targets[1], refs[3], targets[2], held, targets[3]], viewer

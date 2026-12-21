"""A caller-curated branch of a cast plan, with explicit evidence and entry and exit states."""

from pathlib import Path

from pydantic import Field

from cast_study.cast import CastPlan, Key, confirmed
from cast_study.identity import Digest, Record, Text, image, read_version
from cast_study.schemas import CastStudyError


class State(Record):
    role: Key
    history: Key
    event: Text
    item: Key
    feature: Key
    entry: Text | None
    exit: Text | None
    change: Text | None = None
    bridge: Text | None = None


class Plate(Record):
    role: Key
    file: Text
    sha256: Digest
    aspect: Text
    origin: Text
    limits: Text
    observation: Text | None = None


class Production(Record):
    plan_sha256: Digest
    branch: Text
    treatment: Text
    purpose: Text
    recipient: Text
    direction: Text
    states: list[State] = Field(default_factory=list)
    plates: list[Plate] = Field(default_factory=list)


class Finding(Record):
    role: Key
    history: Key
    event: Text
    item: Key
    feature: Key
    issue: Text


class Audit(Record):
    plan_sha256: Digest
    production_sha256: Digest
    state_count: int
    plate_count: int
    findings: list[Finding]
    limits: Text = "Checks declared state transitions and exact files. No visual judgment, permission or approval."


def continuity(states: list[State]) -> list[Finding]:
    previous: dict[tuple[str, str, str], State] = {}
    result: list[Finding] = []
    for state in states:
        key = (state.history, state.item, state.feature)
        prior = previous.get(key)
        issues = []
        if state.entry is None or state.exit is None:
            issues.append("Unknown state. Inspect the missing endpoint.")
        if (
            prior
            and prior.exit is not None
            and state.entry is not None
            and prior.exit != state.entry
            and not state.bridge
        ):
            issues.append(
                f"After {prior.event}, expected {prior.exit}, found {state.entry}. Check the intervening change."
            )
        if state.entry is not None and state.exit is not None and state.entry != state.exit and not state.change:
            issues.append(f"Unexplained change from {state.entry} to {state.exit}. Check motivation or revise.")
        for message in issues:
            result.append(
                Finding(
                    role=state.role,
                    history=state.history,
                    event=state.event,
                    item=state.item,
                    feature=state.feature,
                    issue=message,
                )
            )
        previous[key] = state
    return result


def examine(plan: Path, source: Path, production: Path) -> tuple[CastPlan, Production, Audit]:
    project, revision = read_version(production, Production)
    cast, actual = confirmed(plan, source)
    if actual != project.plan_sha256:
        raise CastStudyError(
            "changed-plan",
            f"Expected {project.plan_sha256}, found {actual}.",
            "Reconcile the cast revision and production choices.",
        )
    roles = {r.key for r in cast.study.roles}
    for row in [*project.states, *project.plates]:
        if row.role not in roles:
            raise CastStudyError("unknown-role", f"Unknown role {row.role}.", "Use an existing cast key.")
    return (
        cast,
        project,
        Audit(
            plan_sha256=actual,
            production_sha256=revision,
            state_count=len(project.states),
            plate_count=len(project.plates),
            findings=continuity(project.states),
        ),
    )


def plate_bytes(root: Path, plate: Plate) -> bytes:
    relative = Path(plate.file)
    try:
        path = (root / relative).resolve()
        if relative.anchor or not path.is_relative_to(root.resolve()) or ":" in plate.file:
            raise CastStudyError(
                "outside-project",
                "Reference outside production folder.",
                "Use a relative local PNG within the production folder.",
            )
    except (ValueError, OSError, RuntimeError) as exc:
        raise CastStudyError("invalid-path", "Cannot resolve plate.", "Check the local reference path.") from exc
    return image(path, plate.sha256)

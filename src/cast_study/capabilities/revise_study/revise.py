"""Preserve the original designer's receipt when a host amends a drawing instruction."""

from pathlib import Path
from typing import Literal

from cast_study.identity import VIEWS, Correction, Plan, digest, ensure_output, image, load_bytes, read, save
from cast_study.schemas import CastStudyError


def revise_study(
    plan: Path,
    target: Literal["structure", "heads", "layers"],
    previous: Path,
    author: str,
    instruction: str,
    output: Path,
) -> Plan:
    spec = read(plan, Plan)
    ensure_output(output)
    if target not in VIEWS or not instruction.strip() or not author.strip():
        raise CastStudyError(
            "bad-correction", "Missing correction details.", "Name the view, author and replacement instruction."
        )
    correction = Correction(
        parent=digest(load_bytes(plan)),
        prior_artwork=digest(image(previous)),
        target=target,
        author=author,
        instruction=instruction,
    )
    updated = spec.design.model_copy(update={target: correction.instruction})
    return save(output, spec.model_copy(update={"design": updated, "corrections": [*spec.corrections, correction]}))

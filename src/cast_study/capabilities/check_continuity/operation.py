"""Check caller-declared continuity independently of how the work was made."""

from pathlib import Path

from cast_study.production import Audit, examine, plate_bytes


def check_continuity(plan: Path, source: Path, production: Path) -> Audit:
    """Read a single interpretation and report potential breaks without changing it."""
    _, project, report = examine(plan, source, production)
    for plate in project.plates:
        plate_bytes(production.parent, plate)
    return report

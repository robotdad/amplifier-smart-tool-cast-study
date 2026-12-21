"""Assemble an offline reading copy and exact reusable inputs."""

from html import escape
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from cast_study.identity import (
    VIEWS,
    Plan,
    Review,
    Sheet,
    artwork,
    digest,
    ensure_output,
    load_bytes,
    pin,
    read,
    references,
    verify_reviews,
)
from cast_study.schemas import CastStudyError


def paragraph(heading: str, body: str) -> str:
    return f"<article><h3>{escape(heading)}</h3><p>{escape(body)}</p></article>"


def render(plan: Plan, reviews: list[Review], renderer: str) -> str:
    d = plan.design
    notes = (
        paragraph("Working interpretation", d.anchors)
        + paragraph("Range", d.variables)
        + paragraph("Performance", d.behavior)
        + paragraph("Unresolved", d.uncertainty)
    )
    for i, r in enumerate(reviews, 1):
        f = r.findings
        notes += f"<details><summary>{i:02} / {r.stage.title()} &middot; {escape(r.run.model)}</summary>"
        notes += (
            "".join(
                paragraph(label, value)
                for label, value in [
                    ("Observed", f.visible),
                    ("Gain", f.gain),
                    ("Risk", f.risk),
                    ("Question", f.question),
                    ("Suggestion", f.recommendation),
                ]
            )
            + "</details>"
        )
    variation = (
        '<a href="variation.png"><img alt="Proposed variation" src="variation.png"></a>'
        if plan.direction.variation_sha256
        else ""
    )
    return Template(Path(__file__).with_name("sheet.html").read_text(encoding="utf8")).substitute(
        name=escape(plan.direction.character),
        notes=notes,
        variation=variation,
        question=escape(d.question),
        renderer=escape(renderer),
        decision=escape(plan.direction.decision),
        scope=escape(plan.direction.scope),
    )


def assemble_sheet(
    plan: Path,
    structure: Path,
    heads: Path,
    layers: Path,
    likeness: Path,
    output: Path,
    variation: Path | None = None,
    review: list[Path] | None = None,
    renderer: str = "unspecified",
) -> Sheet:
    ensure_output(output)
    spec = read(plan, Plan)
    key = digest(load_bytes(plan))
    reference_files = references(spec.direction, likeness, variation)
    images = artwork([structure, heads, layers], spec)
    hashes = [digest(b) for b in images]
    files = review or []
    reports = verify_reviews(files, key, hashes)
    if any(r.stage == "reflection" and r.run.images[3:] != spec.run.images for r in reports):
        raise CastStudyError(
            "wrong-refs", "Reflection used different references.", "Select the matching original plan and references."
        )
    sheet = Sheet(
        renderer=renderer,
        character=spec.direction.character,
        status="reviewed" if files else "unreviewed",
        plan_sha256=key,
        artwork=hashes,
        reviews=[digest(load_bytes(p)) for p in files],
        page=output / "index.html",
    )
    try:
        with TemporaryDirectory(dir=output.parent) as temp:
            folder = Path(temp) / "sheet"
            folder.mkdir()
            for view, data in zip(VIEWS, images, strict=True):
                (folder / f"{view}.png").write_bytes(data)
            for i, path in enumerate(reference_files):
                name = ("likeness", "variation")[i]
                (folder / f"{name}.png").write_bytes(pin(path, spec.run.images[i]))
            for i, file in enumerate(files, 1):
                (folder / f"review-{i}.json").write_bytes(pin(file, sheet.reviews[i - 1]))
            (folder / "plan.json").write_bytes(pin(plan, key))
            (folder / "index.html").write_text(render(spec, reports, renderer), encoding="utf8")
            manifest = sheet.model_copy(update={"page": Path("index.html")})
            (folder / "sheet.json").write_text(manifest.model_dump_json(indent=2), encoding="utf8")
            ensure_output(output)
            folder.rename(output)
    except OSError as e:
        raise CastStudyError(
            "cannot-export", f"Cannot write {output}.", "Verify space and permissions and use a new directory."
        ) from e
    return sheet

"""An editable, offline review edition. Hosts can use the same records in their own views."""

from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from cast_study.cast import CastPlan
from cast_study.identity import Digest, Record, digest, ensure_output, pin
from cast_study.production import Audit, Production, examine, plate_bytes
from cast_study.schemas import CastStudyError


class Book(Record):
    status: str = "for-review"
    page: Path
    audit: Audit
    files: dict[str, Digest]


def page(cast: CastPlan, project: Production, audit: Audit) -> str:
    def field(key: str, value: str) -> str:
        return f"<p><b>{escape(key)}</b>{escape(value)}</p>"

    html = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cast Study | Review</title>',
        """<style>
        body{background:#f5f1e7;color:#173731;margin:auto;width:min(92%,980px);font:18px/1.52 Georgia,serif;overflow-wrap:anywhere}
        h1,h2{font-weight:400;font-size:clamp(32px,6vw,68px);line-height:1.08;margin:.6em 0}
        section{border-top:1px solid #958866;margin:2rem 0;padding-top:1rem}
        nav{display:flex;flex-wrap:wrap;gap:20px}a{color:inherit;text-underline-offset:4px}
        b,summary,nav{font:600 13px/1.6 system-ui;letter-spacing:.05em;color:#804b24}
        b{display:block}summary{cursor:pointer}img{width:100%;display:block}
        figure{margin:1rem 0;break-inside:avoid}figcaption{font-size:16px}aside{padding:1rem;background:#e8e3d5}
        </style><body id="top"><b>CAST STUDY / FOR REVIEW</b>""",
        f"<h1>{escape(project.purpose)}</h1>",
        field("Recipient", project.recipient),
        field("Interpretation", project.branch),
        field("Treatment", project.treatment),
        field("Direction supplied by caller", project.direction),
        "<nav>",
    ]
    for role in cast.study.roles:
        html.append(f'<a href="#role-{role.key}">{escape(role.name)}</a>')
    html.append("</nav>")
    for role in cast.study.roles:
        html.append(f'<section id="role-{role.key}"><b>{escape(role.depth.upper())}</b><h2>{escape(role.name)}</h2>')
        for plate in project.plates:
            if plate.role == role.key:
                url = escape(plate.file)
                html.append(
                    f'<figure><a href="{url}"><img src="{url}" alt="{escape(plate.aspect)}"></a><figcaption>{escape(plate.aspect)} / {escape(plate.origin)}. {escape(plate.limits)}</figcaption></figure>'
                )
        html.append(field("Try first", role.test))
        html.append("<details><summary>Reveal the proposed reading and evidence</summary>")
        for key, value in role.model_dump().items():
            if key not in ("key", "name", "depth", "test"):
                html.append(field(key.replace("_", " ").capitalize(), value))
        for plate in project.plates:
            if plate.role == role.key and plate.observation:
                html.append(field(plate.aspect, plate.observation))
        html.append("</details>")
        for state in project.states:
            if state.role == role.key:
                label = f"{state.history} / {state.event} / {state.item} / {state.feature}"
                html.append(field(label, f"{state.entry or 'Unknown'} to {state.exit or 'Unknown'}"))
                if state.bridge:
                    html.append(field("Before this event", state.bridge))
                if state.change:
                    html.append(field("During this event", state.change))
        for f in audit.findings:
            if f.role == role.key:
                html.append(
                    "<aside>" + field(f"{f.history} / {f.event} / {f.item} / {f.feature}", f.issue) + "</aside>"
                )
        html.append('<a href="#top">Cast</a></section>')
    html.extend(
        [
            field("Comparison", cast.study.comparison),
            field("Limits", cast.study.limits),
            field("Checks", audit.limits),
            '<nav><a href="cast.json">Cast record</a><a href="production.json">Continuity and plates</a><a href="book.json">Checks and file hashes</a></nav></body></html>',
        ]
    )
    return "".join(html)


def assemble_book(plan: Path, source: Path, production: Path, output: Path) -> Book:
    """Export only explicitly selected material. Preserve discrepancies for discussion."""
    ensure_output(output)
    cast, project, audit = examine(plan, source, production)
    try:
        with TemporaryDirectory(dir=output.parent) as temp:
            folder = Path(temp) / "book"
            folder.mkdir()
            (folder / "cast.json").write_bytes(pin(plan, audit.plan_sha256))
            plates = []
            for n, plate in enumerate(project.plates, 1):
                filename = f"plate-{n:03}.png"
                (folder / filename).write_bytes(plate_bytes(production.parent, plate))
                plates.append(plate.model_copy(update={"file": filename}))
            export = project.model_copy(update={"plates": plates})
            (folder / "production.json").write_text(export.model_dump_json(indent=2), encoding="utf8")
            (folder / "index.html").write_text(page(cast, export, audit), encoding="utf8")
            files = {p.name: digest(p.read_bytes()) for p in folder.iterdir()}
            result = Book(page=Path("index.html"), audit=audit, files=files)
            (folder / "book.json").write_text(result.model_dump_json(indent=2), encoding="utf8")
            ensure_output(output)
            folder.rename(output)
    except OSError as exc:
        raise CastStudyError(
            "cannot-export", f"Cannot write {output}.", "Check permissions and choose a new directory."
        ) from exc
    return result.model_copy(update={"page": output / "index.html"})

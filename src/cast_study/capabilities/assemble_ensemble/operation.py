"""Portable side-by-side review of a three-way interaction and one optional intervention."""

from html import escape
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from cast_study.ensemble import Audience, Encounter, Partner, adjustments, check, frames, partners
from cast_study.identity import Digest, Record, Text, digest, ensure_output, image, load_bytes, pin, read
from cast_study.schemas import CastStudyError


class Gallery(Record):
    lead: Text
    page: Path
    versions: int
    files: dict[str, Digest]


def entries(rows: list[tuple[str, str]]) -> str:
    return "".join(f"<dt>{key}</dt><dd>{escape(value)}</dd>" for key, value in rows)


def partner_panel(side: str, person: Partner, note: str) -> str:
    r = person.reading
    name = escape(person.brief.character)
    details = entries(
        [
            ("In the source", r.given),
            ("Proposed design", r.design),
            ("Working direction", note),
            ("Private impulse", r.inference),
            ("Voice and rhythm", r.voice),
        ]
    )
    return f"""<section id="{side}" class="panel">
    <h2>{name}</h2>
    <a href="{side}-model.png" target="_blank" rel="noopener"><img src="{side}-model.png" alt="{name} model study"></a>
    <div class="columns"><div><p class="label">A / Upper row</p><p>{escape(r.impulse)}</p></div><div><p class="label">B / Lower row</p><p>{escape(r.alternative)}</p></div></div>
    <a href="{side}-acting.png" target="_blank" rel="noopener"><img src="{side}-acting.png" alt="{name} paired acting studies"></a>
    <details><summary>Character and voice</summary><blockquote>{escape(r.evidence_one)} &nbsp; / &nbsp; {escape(r.evidence_two)}</blockquote><dl>{details}</dl>
    <a href="{side}.json">Design record</a></details></section>"""


def assemble_ensemble(performance: Path, left: Path, right: Path, plan: Path, pictures: Path, output: Path) -> Gallery:
    ensure_output(output)
    encounter = read(plan, Encounter)
    a, b, _, refs = partners(performance, left, right)
    check(encounter.lead == a.lead and encounter.adjustments == adjustments(left, right), "Direction has changed.")
    check(len(encounter.run.images) == 4, "Missing ensemble references.")
    payload = {"encounter.json": load_bytes(plan)}
    for name, path, key in zip(
        ["expression", "body", "left-model", "right-model"], refs, encounter.run.images, strict=True
    ):
        payload[f"{name}.png"] = image(path, key)
    for side, folder, key in [("left", left, encounter.left_sha256), ("right", right, encounter.right_sha256)]:
        payload[f"{side}.json"] = pin(folder / "partner.json", key)
        payload[f"{side}-acting.png"] = image(folder / "acting.png")
    variants = ["main"]
    if (pictures / "alternate" / "choice.png").exists():
        variants.append("alternate")
    readings = []
    for label, version in zip(["A", "B"], variants, strict=False):
        folder = pictures / version
        viewer = read(folder / "viewer.json", Audience)
        paths = frames(folder, encounter)
        check(
            viewer.encounter_sha256 == digest(payload["encounter.json"]) and len(viewer.run.images) == 3,
            "Wrong encounter or incomplete observation.",
        )
        payload[f"{version}.json"] = load_bytes(folder / "viewer.json")
        for name, frame, expected in zip(["before", "choice", "after"], paths, viewer.run.images, strict=True):
            data = image(frame, expected)
            if version == "alternate" and name != "choice":
                check(payload[f"{name}.png"] == data, "Only the middle frame may differ.")
            else:
                payload[f"{version if name == 'choice' else name}.png"] = data
        r = viewer.reading
        verdict = entries(
            [
                ("Request", r.request),
                ("Influence", r.influence),
                ("Decision", r.commitment),
                ("Consequence", r.consequence),
                ("Uncertainty", r.uncertainty),
            ]
        )
        readings.append(
            f'<div><h3>Reading {label}</h3><dl>{verdict}</dl><a href="{version}.json">Viewer record</a></div>'
        )
    hashes = [digest(data) for key, data in payload.items() if key.endswith(".png")]
    check(len(set(hashes)) == len(hashes), "Repeated artwork in the review.")
    s = encounter.staging
    directions = [
        ("Working interpretation", s.relationship),
        ("Screen left", s.left_choice),
        ("Screen right", s.right_choice),
        ("Cast distinction", s.separation),
        ("Staging", s.blocking),
    ]
    if len(variants) == 2:
        directions.append(("Intervention requested for B", s.variant))
    note = pictures / "notes.txt"
    if note.exists():
        try:
            directions.append(("Studio observations", load_bytes(note).decode("utf8")))
        except UnicodeError as e:
            raise CastStudyError("invalid-note", "Unreadable studio notes.", "Use UTF-8 text.") from e
    template = Template(Path(__file__).with_name("review.html").read_text(encoding="utf8"))
    payload["index.html"] = template.substitute(
        title=escape(encounter.title),
        lead=escape(a.lead),
        left=escape(a.brief.character),
        right=escape(b.brief.character),
        toggle="" if len(variants) == 2 else "hidden",
        question=escape(s.question),
        direction=entries(directions),
        readings="".join(readings),
        people=partner_panel("left", a, encounter.adjustments[0]) + partner_panel("right", b, encounter.adjustments[1]),
    ).encode()
    gallery = Gallery(
        lead=a.lead, page=Path("index.html"), versions=len(variants), files={k: digest(v) for k, v in payload.items()}
    )
    try:
        with TemporaryDirectory(dir=output.parent) as tmp:
            folder = Path(tmp) / "review"
            folder.mkdir()
            for filename, data in payload.items():
                (folder / filename).write_bytes(data)
            (folder / "gallery.json").write_text(gallery.model_dump_json(indent=2), encoding="utf8")
            ensure_output(output)
            folder.rename(output)
    except OSError as e:
        raise CastStudyError("export-failed", "Cannot save this review.", "Check permissions and free space.") from e
    return gallery.model_copy(update={"page": output / "index.html"})

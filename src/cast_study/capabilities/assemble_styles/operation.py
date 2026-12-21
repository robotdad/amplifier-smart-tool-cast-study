"""Assemble a portable review of complete visual treatments, retaining blind and informed readings."""

from html import escape
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from pydantic import Field

from cast_study.identity import Digest, Record, Text, digest, ensure_output, image, load_bytes, pin, read
from cast_study.schemas import CastStudyError
from cast_study.styles import Assessment, Translation, paired, require


class Collection(Record):
    renderer: Text
    folders: list[Text] = Field(min_length=1)
    feature: Text | None = None
    feature_caption: Text | None = None
    include_prompts: bool = False


class Gallery(Record):
    character: Text
    renderer: Text
    treatments: list[Text]
    page: Path
    files: dict[str, Digest]


def local(root: Path, name: str) -> Path:
    path = (root / name).resolve()
    require(
        not Path(name).is_absolute() and path.is_relative_to(root.resolve()),
        "Supply a relative path inside the collection.",
    )
    return path


def assemble_styles(identity: Path, performance: Path, collection: Path, output: Path) -> Gallery:
    ensure_output(output)
    index = read(collection, Collection)
    payload: dict[str, bytes] = {}
    notes = []
    labels = []
    names = []
    source = None
    seen: set[str] = set()
    for n, folder in enumerate(index.folders, 1):
        path = local(collection.parent, folder)
        plan = read(path / "plan.json", Translation)
        report = read(path / "assessment.json", Assessment)
        images, viewer = paired(identity, performance, plan, path)
        require(len(report.run.images) == len(images), "Missing comparison evidence.")
        pictures = [image(p, key) for p, key in zip(images, report.run.images, strict=True)]
        current = (plan.character, plan.brief.model_dump(exclude={"name", "medium"}), plan.run.images)
        if source is None:
            source = current
        require(source == current, "Use the same character, direction and source moments across styles.")
        require(
            plan.brief.name not in names and not seen.intersection(report.run.images[1::2]),
            "Repeat treatment name or drawing.",
        )
        seen.update(report.run.images[1::2])
        names.append(plan.brief.name)
        for k in range(4):
            payload[f"0-{k}.png"] = pictures[2 * k]
            payload[f"{n}-{k}.png"] = pictures[2 * k + 1]
        payload[f"{n}-plan.json"] = pin(path / "plan.json", report.plan_sha256)
        payload[f"{n}-viewer.json"] = pin(path / "viewer.json", report.viewer_sha256)
        payload[f"{n}-assessment.json"] = load_bytes(path / "assessment.json")
        label = escape(plan.brief.name)
        labels.append(f'<option value="{n}">{label}</option>')
        obs = viewer.observation
        c = report.comparison
        rows = [
            ("First impression", obs.impulse),
            ("Decision, blind read", obs.decision),
            ("Another reading", obs.competing_read),
            ("Recognition", c.identity),
            ("Timing", c.acting),
            ("Body and objects", c.physical),
            ("Second situation", c.transfer),
            ("Medium", c.style),
            ("Suggested change", c.revision),
        ]
        parts = "".join(f"<dt>{k}</dt><dd>{escape(value)}</dd>" for k, value in rows)
        if index.include_prompts:
            parts += "<dt>Renderer instructions</dt><dd>"
            for plate in ("portrait", "expression", "body", "transfer"):
                filename = f"{n}-{plate}.txt"
                text = load_bytes(local(collection.parent, f"{folder}/{plate}.txt"))
                try:
                    text.decode("utf-8")
                except UnicodeError as e:
                    raise CastStudyError("invalid-prompt", "Unreadable instructions.", "Supply UTF-8 text.") from e
                payload[filename] = text
                parts += f'<a href="{filename}">{plate.title()}</a> '
            parts += "</dd>"
        notes.append(
            f'<article data-col="{n}"><h3>{label}</h3><dl>{parts}</dl><a href="{n}-plan.json">Direction</a> / <a href="{n}-viewer.json">Blind read</a> / <a href="{n}-assessment.json">Comparison</a></article>'
        )
    assert source is not None
    feature = ""
    if index.feature:
        payload["feature.png"] = image(local(collection.parent, index.feature))
        feature = f'<figure id="feature"><a href="feature.png"><img src="feature.png" alt="Additional portrait"></a><figcaption>{escape(index.feature_caption or "Additional portrait")}</figcaption></figure>'
    cards = "".join(
        f'<figure data-col="{n}"><figcaption><span>0{n}</span> {escape(name)}</figcaption><a href="{n}-0.png" target="_blank" rel="noopener"><img alt="{escape(name)}" src="{n}-0.png"></a></figure>'
        for n, name in enumerate(["Original", *names])
    )
    template = Template(Path(__file__).with_name("styles.html").read_text(encoding="utf8"))
    payload["index.html"] = template.substitute(
        character=escape(source[0]), options="".join(labels), cards=cards, notes="".join(notes), feature=feature
    ).encode()
    gallery = Gallery(
        character=source[0],
        renderer=index.renderer,
        treatments=names,
        page=Path("index.html"),
        files={k: digest(v) for k, v in payload.items()},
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
        raise CastStudyError(
            "export-failed", "Could not save the comparison.", "Check permissions and disk space."
        ) from e
    return gallery.model_copy(update={"page": output / "index.html"})

"""Produce a portable offline performance comparison with the rationale hidden at first sight."""

from html import escape
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

from cast_study.identity import digest, ensure_output, load_bytes, read
from cast_study.performance import Collection, Edition, InnerLife, Performance, Witness, acting_images
from cast_study.schemas import CastStudyError


def block(key: str, body: str) -> str:
    return f"<article><h3>{escape(key)}</h3><p>{escape(body)}</p></article>"


def asset(root: Path, name: str) -> Path:
    path = (root / name).resolve()
    if Path(name).is_absolute() or not path.is_relative_to(root.resolve()):
        raise CastStudyError(
            "unsafe-entry",
            "A study points outside the collection directory.",
            "Use a relative path inside that directory.",
        )
    return path


def panel(number: int, plan: Performance, witness: Witness | None, note: str | None, edits: list[str]) -> str:
    a = plan.acting
    finding = ""
    if witness:
        f = witness.observation
        finding = (
            "<details><summary>What a fresh viewer saw</summary>"
            + "".join(
                block(label, value)
                for label, value in [
                    ("Visible evidence", f.visible),
                    ("Impulse", f.impulse),
                    ("Decision", f.decision),
                    ("Another reading", f.competing_read),
                    ("Mismatch", f.mismatch),
                    ("Test", f.test),
                ]
            )
            + "</details>"
        )
    if note:
        finding += block("Studio note", note)
    drawings = ""
    for key, label in [("expression", "Expression"), ("body", "Physical performance")]:
        path = f"{number}-{key}.png"
        drawings += f'<figure class="{key}"><figcaption>{label}</figcaption><a class="plate" href="{path}" target="_blank" rel="noopener"><img alt="{label}, study {number}, three beats" src="{path}"></a></figure>'
    beats = "".join(
        block(key, b) for key, b in [("01 / Before", a.before), ("02 / Choice", a.choice), ("03 / After", a.after)]
    )
    intent = "".join(
        block(key, value)
        for key, value in [
            ("Objective", a.objective),
            ("Pressure", a.pressure),
            ("What slips through", a.conceal),
            ("Rival reading", a.alternate),
            ("Breath and voice", a.voice),
        ]
    )
    return f"""<section id="s{number}" class="take"><h2>{number:02} &nbsp; {escape(plan.moment.title)}</h2>
    {drawings}<details class="reading"><summary>Reveal the acting choices</summary>
    <h2>{escape(a.question)}</h2><blockquote>{escape(a.evidence)}</blockquote>
    <div class="beats">{beats}</div><div class="intent">{intent}</div>{finding}
    <a href="{number}-plan.json">Drawing instructions</a>{"".join(" &middot; " + link for link in edits)}</details></section>"""


def assemble_performance(inner_life: Path, collection: Path, output: Path) -> Edition:
    ensure_output(output)
    life = read(inner_life, InnerLife)
    source = load_bytes(inner_life)
    index = read(collection, Collection)
    if not index.takes:
        raise CastStudyError("empty-studies", "No performance supplied.", "Include at least one take.")
    root = collection.parent
    payload = {"inner-life.json": source}
    sections = []
    nav = []
    observed = 0
    for i, t in enumerate(index.takes, 1):
        plan_path = asset(root, t.plan)
        plan = read(plan_path, Performance)
        raw = load_bytes(plan_path)
        if plan.life_sha256 != digest(source) or plan.run.images != life.run.images:
            raise CastStudyError(
                "wrong-reading",
                "Performance belongs to a different interpretation.",
                "Reopen the exact inner-life record.",
            )
        expr, body = acting_images(plan, asset(root, t.expression), asset(root, t.body))
        witness = None
        if t.witness:
            path = asset(root, t.witness)
            witness = read(path, Witness)
            if witness.performance_sha256 != digest(raw) or witness.run.images != [digest(expr), digest(body)]:
                raise CastStudyError(
                    "stale-observer",
                    "Observation does not match the actual drawings and plan.",
                    "Use the original pair or request fresh observation.",
                )
            payload[f"{i}-witness.json"] = load_bytes(path)
            observed += 1
        payload[f"{i}-plan.json"] = raw
        payload[f"{i}-expression.png"] = expr
        payload[f"{i}-body.png"] = body
        edits = []
        for label, edit in [("expression", t.expression_edit), ("body", t.body_edit)]:
            if edit:
                edit_name = f"{i}-{label}-edit.txt"
                try:
                    payload[edit_name] = load_bytes(asset(root, edit)).decode("utf-8").encode()
                except UnicodeError as e:
                    raise CastStudyError(
                        "invalid-edit", "Unreadable renderer correction.", "Supply a UTF-8 instruction file."
                    ) from e
                edits.append(f'<a href="{edit_name}">{label.title()} correction</a>')
        sections.append(panel(i, plan, witness, t.note, edits))
        nav.append(f'<a href="#s{i}">{i:02}</a>')
    r = life.reading
    interpretation = "".join(
        block(label, value)
        for label, value in [
            ("What draws attention", r.attention),
            ("A value", r.value),
            ("A private need", r.private_need),
            ("A defense", r.defense),
            ("Relationships", r.relationships),
            ("What changes", r.turning_point),
            ("Another explanation", r.alternative),
            ("Test the interpretation", r.test),
        ]
    )
    html = Template(Path(__file__).with_name("performance.html").read_text(encoding="utf8")).substitute(
        name=escape(life.character),
        navigation="".join(nav),
        sections="".join(sections),
        interpretation=interpretation,
        first=escape(r.evidence_one),
        second=escape(r.evidence_two),
        preserve=escape(life.accepted.preserve),
    )
    payload["index.html"] = html.encode()
    result = Edition(
        character=life.character,
        page=Path("index.html"),
        renderer=index.renderer,
        take_count=len(sections),
        observed=observed,
        files={k: digest(v) for k, v in payload.items()},
    )
    try:
        with TemporaryDirectory(dir=output.parent) as temp:
            folder = Path(temp) / "review"
            folder.mkdir()
            for name, data in payload.items():
                (folder / name).write_bytes(data)
            (folder / "edition.json").write_text(result.model_dump_json(indent=2), encoding="utf8")
            ensure_output(output)
            folder.rename(output)
    except OSError as e:
        raise CastStudyError(
            "cannot-export", f"Cannot export {output}.", "Check permissions and available space."
        ) from e
    return result.model_copy(update={"page": output / "index.html"})

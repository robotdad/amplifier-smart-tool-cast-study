"""A synthetic case for the installed workflow. No provider, manuscript or personal assets required."""

import asyncio
from collections.abc import AsyncIterator
import json
from pathlib import Path

from PIL import Image
import pytest
from typer.testing import CliRunner

from cast_study import lib
from cast_study.cli import app
from cast_study.ensemble import Interpretation, PartnerBrief, Staging
from cast_study.ensemble import Reading as AudienceReading
from cast_study.identity import Design, Direction, Findings, digest
from cast_study.intelligence.schemas import AgentEvent, AgentRequest, AgentResult, Steering
from cast_study.performance import Acceptance, Acting, Moment, Observation, Reading, check_quotes
from cast_study.schemas import CastStudyError
from cast_study.styles import Brief, Comparison, Treatment


class Desk:
    implementation = "test"
    steering: Steering = "restart"
    session_id: str | None = None

    def __init__(self) -> None:
        self.requests: list[AgentRequest] = []
        self.answer = "{}"
        self.cancelled = False

    def preflight(self) -> None:
        pass

    async def start(self, request: AgentRequest) -> "Desk":
        self.requests.append(request)
        self.session_id = str(len(self.requests))
        return self

    async def events(self) -> AsyncIterator[AgentEvent]:
        yield AgentEvent(kind="terminal")

    async def result(self) -> AgentResult:
        if self.answer == "cancel":
            raise asyncio.CancelledError
        return AgentResult(text=self.answer, session_id=self.session_id)

    async def cancel(self) -> None:
        self.cancelled = True

    async def steer(self, message: str) -> None:
        raise AssertionError


def fixture_files(root: Path) -> tuple[Path, Path, Path, Path, Path]:
    ref, body, heads, layers = [root / f"{i}.png" for i in range(4)]
    for i, p in enumerate([ref, body, heads, layers]):
        Image.new("RGB", (5, 5), (i, 0, 0)).save(p)
    choice = root / "choice.json"
    direction = Direction(
        character="Moth <script>",
        owner="owner",
        decision="short wings",
        scope="animation",
        context="antennae",
        medium="cut paper",
        open_questions="wingspan",
        retained=["private-alt"],
        likeness_sha256=digest(ref.read_bytes()),
    )
    choice.write_text(direction.model_dump_json(), encoding="utf8")
    return choice, ref, body, heads, layers


async def test_from_design_through_frozen_peer_review_and_export(tmp_path: Path) -> None:
    choice, ref, body, heads, layers = fixture_files(tmp_path)
    plan = tmp_path / "plan.json"
    desk = Desk()
    desk.answer = json.dumps(dict.fromkeys(Design.model_fields, "designer idea"))
    await lib.design_identity(choice, ref, plan, intelligence=desk)
    assert "Target medium: cut paper" in desk.requests[0].initial_message
    assert "private-alt" not in desk.requests[0].initial_message
    assert desk.requests[0].images == [ref]
    assert "anatomical left" in desk.requests[0].initial_message
    desk.answer = json.dumps(dict.fromkeys(Findings.model_fields, "specific observation"))
    blind = tmp_path / "blind.json"
    reflection = tmp_path / "reflection.json"
    await lib.inspect_sheet(plan, body, heads, layers, blind, intelligence=desk)
    assert desk.requests[1].images == [body, heads, layers]
    for hidden in ["short wings", "owner", "Moth", "designer idea"]:
        assert hidden not in desk.requests[1].initial_message
    result = await lib.inspect_sheet(
        plan, body, heads, layers, reflection, likeness=ref, peer=[blind], intelligence=desk
    )
    assert desk.requests[2].images == [body, heads, layers, ref]
    assert "specific observation" in desk.requests[2].initial_message
    assert all(r.study_only and not r.resume and r.output_schema is None for r in desk.requests)
    assert result.peers == [digest(blind.read_bytes())]
    for reviews in [[reflection], [blind, blind]]:
        with pytest.raises(CastStudyError):
            lib.assemble_sheet(plan, body, heads, layers, ref, tmp_path / "wrong", review=reviews)
        assert not (tmp_path / "wrong").exists()
    with pytest.raises(CastStudyError, match="another revision"):
        lib.assemble_sheet(plan, heads, body, layers, ref, tmp_path / "stale", review=[blind])
    sheet = lib.assemble_sheet(plan, body, heads, layers, ref, tmp_path / "bundle", review=[blind, reflection])
    page = sheet.page.read_text(encoding="utf8")
    assert "Moth &lt;script&gt;" in page
    assert (sheet.page.parent / "heads.png").read_bytes() == heads.read_bytes()
    assert sheet.status == "reviewed"
    with pytest.raises(CastStudyError, match="Cannot create"):
        lib.assemble_sheet(plan, body, heads, layers, ref, tmp_path / "bundle")
    assert len(desk.requests) == 3


async def test_revision_only_changes_requested_prompt_and_rejects_old_art(tmp_path: Path) -> None:
    choice, ref, body, heads, layers = fixture_files(tmp_path)
    plan, new = tmp_path / "plan.json", tmp_path / "new.json"
    desk = Desk()
    desk.answer = json.dumps(dict.fromkeys(Design.model_fields, "original"))
    before = await lib.design_identity(choice, ref, plan, intelligence=desk)
    after = lib.revise_study(plan, "layers", layers, "artist", "face left", new)
    assert after.direction == before.direction
    assert after.design == before.design.model_copy(update={"layers": "face left"})
    assert after.corrections[0].parent == digest(plan.read_bytes())
    with pytest.raises(CastStudyError, match="prior drawing"):
        lib.assemble_sheet(new, body, heads, layers, ref, tmp_path / "old")
    Image.new("RGB", (2, 3)).save(layers)
    result = CliRunner().invoke(app, ["assemble-sheet", *map(str, [new, body, heads, layers, ref, tmp_path / "new"])])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["status"] == "unreviewed"


@pytest.mark.parametrize(
    ("answer", "code"), [("bad", "invalid-answer"), ('{"visible":"UNAVAILABLE"}', "no-vision"), ("", "incomplete-run")]
)
async def test_unusable_response_cannot_be_accepted_or_silently_repeated(
    tmp_path: Path, answer: str, code: str
) -> None:
    choice, ref, *_ = fixture_files(tmp_path)
    desk = Desk()
    desk.answer = answer
    path = tmp_path / "plan"
    for expected in [code, "attempt-unavailable"]:
        with pytest.raises(CastStudyError) as error:
            await lib.design_identity(choice, ref, path, intelligence=desk)
        assert error.value.code == expected
    assert not path.exists()
    assert len(desk.requests) == 1


async def test_mismatch_and_cancel(tmp_path: Path) -> None:
    choice, ref, other, *_ = fixture_files(tmp_path)
    desk = Desk()
    output = tmp_path / "plan"
    with pytest.raises(CastStudyError, match="recorded version"):
        await lib.design_identity(choice, other, output, intelligence=desk)
    assert not desk.requests
    desk.answer = "cancel"
    with pytest.raises(asyncio.CancelledError):
        await lib.design_identity(choice, ref, output, intelligence=desk)
    assert desk.cancelled
    assert not output.exists()


async def test_from_adoption_to_independent_acting_review(tmp_path: Path) -> None:
    choice, ref, body, heads, layers = fixture_files(tmp_path)
    plan, identity = tmp_path / "draft.json", tmp_path / "identity"
    desk = Desk()
    desk.answer = json.dumps(dict.fromkeys(Design.model_fields, "discarded opinion"))
    await lib.design_identity(choice, ref, plan, intelligence=desk)
    lib.assemble_sheet(plan, body, heads, layers, ref, identity)
    source, decision, life = tmp_path / "source", tmp_path / "decision", tmp_path / "life"
    source.write_text("Earlier in winter. The flame faded. She tucked her wings. Night came.")
    adopted = Acceptance(
        owner="owner",
        on="2026-12-21",
        statement="Keep this one",
        scope="visual",
        preserve="Keep the spots",
        sheet_sha256=digest((identity / "sheet.json").read_bytes()),
        source_sha256=digest(source.read_bytes()),
    )
    decision.write_text(adopted.model_dump_json())
    desk.answer = json.dumps(
        {
            **dict.fromkeys(Reading.model_fields, "inferred motive"),
            "evidence_one": "The flame faded",
            "evidence_two": "She tucked her wings",
        }
    )
    reading = await lib.develop_inner_life(identity, source, decision, life, intelligence=desk)
    assert reading.status == "interpretation"
    assert reading.accepted == adopted
    prompt = desk.requests[-1].initial_message
    assert "discarded opinion" not in prompt
    assert "Keep the spots" in prompt
    assert "Earlier in winter" in prompt
    assert desk.requests[-1].images == [identity / "heads.png", identity / "structure.png"]
    moment, acting = tmp_path / "moment", tmp_path / "acting"
    moment.write_text(
        Moment(
            title="departure", start="The flame", end="her wings.", staging="window", medium="cinematic live action"
        ).model_dump_json()
    )
    desk.answer = json.dumps({**dict.fromkeys(Acting.model_fields, "secret choice"), "evidence": "The flame faded"})
    await lib.direct_performance(identity, source, life, moment, acting, intelligence=desk)
    prompt = desk.requests[-1].initial_message
    assert "Target medium: cinematic live action" in prompt
    assert "graphite" not in prompt
    assert "ivory" not in prompt
    assert "inferred motive" in prompt
    assert "Earlier in winter" not in prompt
    assert "Keep the spots" in prompt
    face, pose, witness = tmp_path / "face.png", tmp_path / "pose.png", tmp_path / "viewer"
    Image.new("RGB", (6, 2)).save(face)
    Image.new("RGB", (9, 3)).save(pose)
    desk.answer = json.dumps(dict.fromkeys(Observation.model_fields, "viewer impression"))
    with pytest.raises(CastStudyError, match="repeats"):
        await lib.inspect_performance(acting, heads, pose, witness, intelligence=desk)
    await lib.inspect_performance(acting, face, pose, witness, intelligence=desk)
    assert desk.requests[-1].images == [face, pose]
    for hidden in ["secret choice", "inferred motive", "departure", "Moth", "Keep the spots", "flame"]:
        assert hidden not in desk.requests[-1].initial_message
    index, output = tmp_path / "index", tmp_path / "edition"
    take = {
        "plan": acting.name,
        "expression": face.name,
        "body": pose.name,
        "witness": witness.name,
        "note": "<script>test",
    }
    index.write_text(json.dumps({"renderer": "fixture", "takes": [take]}))
    edition = lib.assemble_performance(life, index, output)
    assert edition.observed == edition.take_count == 1
    assert edition.status == "for-review"
    page = edition.page.read_text(encoding="utf8")
    assert "&lt;script&gt;test" in page
    assert "viewer impression" in page
    assert page.index("Reveal the acting choices") < page.index("secret choice")
    for name, expected in edition.files.items():
        assert digest((output / name).read_bytes()) == expected
    stale = tmp_path / "duplicate"
    Image.new("RGB", (6, 3)).save(face)
    with pytest.raises(CastStudyError, match="does not match"):
        lib.assemble_performance(life, index, stale)
    take["expression"] = "../outside.png"
    index.write_text(json.dumps({"renderer": "fixture", "takes": [take]}))
    with pytest.raises(CastStudyError, match="outside"):
        lib.assemble_performance(life, index, stale)
    assert not stale.exists()
    source.write_text("Another manuscript.")
    with pytest.raises(CastStudyError, match="recorded version"):
        await lib.direct_performance(identity, source, life, moment, stale, intelligence=desk)
    assert len(desk.requests) == 4


def test_ambiguous_passage_and_unfounded_readings() -> None:
    passage = Moment(title="departure", start="She", end="left.", staging="at rest")
    with pytest.raises(CastStudyError, match="ambiguous"):
        passage.select("She paused. She left.")
    source = "The flame faded."
    for quotes in [("She flew away",), ("The flame faded", "The flame faded"), ("faded",)]:
        with pytest.raises(CastStudyError, match="quotation"):
            check_quotes(source, *quotes)


async def make_edition(tmp_path: Path) -> tuple[Path, Path, Path]:
    desk = Desk()
    choice, ref, structure, heads, layers = fixture_files(tmp_path)
    plan, identity, edition = tmp_path / "base", tmp_path / "identity", tmp_path / "acting"
    desk.answer = json.dumps(dict.fromkeys(Design.model_fields, "design detail"))
    await lib.design_identity(choice, ref, plan, intelligence=desk)
    lib.assemble_sheet(plan, structure, heads, layers, ref, identity)
    source, decision, life = tmp_path / "source", tmp_path / "decision", tmp_path / "life"
    source.write_text("One light faded. Two wings fell. A shadow rose. Then she vanished.")
    decision.write_text(
        Acceptance(
            owner="artist",
            on="2026-12-21",
            statement="yes",
            scope="visual",
            preserve="wings",
            sheet_sha256=digest((identity / "sheet.json").read_bytes()),
            source_sha256=digest(source.read_bytes()),
        ).model_dump_json()
    )
    desk.answer = json.dumps(
        {
            **dict.fromkeys(Reading.model_fields, "private hypothesis"),
            "evidence_one": "One light faded",
            "evidence_two": "Two wings fell",
        }
    )
    await lib.develop_inner_life(identity, source, decision, life, intelligence=desk)
    takes = []
    for n, (start, end) in enumerate([("One light faded", "Two wings fell"), ("A shadow rose", "Then she vanished")]):
        moment = tmp_path / f"moment{n}"
        moment.write_text(Moment(title="scene", start=start, end=end, staging="quiet").model_dump_json())
        desk.answer = json.dumps({**dict.fromkeys(Acting.model_fields, "private acting"), "evidence": start})
        await lib.direct_performance(identity, source, life, moment, tmp_path / f"plan{n}", intelligence=desk)
        for i in range(2):
            Image.new("RGB", (6 + n, 3), (10, i, 2)).save(tmp_path / f"{n}-{i}.png")
        takes.append({"plan": f"plan{n}", "expression": f"{n}-0.png", "body": f"{n}-1.png"})
    index = tmp_path / "collection"
    index.write_text(json.dumps({"renderer": "fixture", "takes": takes}))
    lib.assemble_performance(life, index, edition)
    return identity, source, edition


async def test_style_transfer_isolation_and_replay(tmp_path: Path) -> None:
    identity, _, edition = await make_edition(tmp_path)
    desk = Desk()
    brief = tmp_path / "brief"
    request = Brief(
        name="Ink <script>",
        medium="ink and wash",
        take=1,
        challenge=2,
        preserve="wing markings",
        transfer="attempt flight",
        edition_sha256=digest((edition / "edition.json").read_bytes()),
    )
    style = tmp_path / "ink"
    style.mkdir()
    target = style / "plan.json"
    brief.write_text(request.model_copy(update={"challenge": 1}).model_dump_json())
    with pytest.raises(CastStudyError, match="different moments"):
        await lib.translate_style(identity, edition, brief, target, intelligence=desk)
    brief.write_text(request.model_dump_json())
    desk.answer = json.dumps(dict.fromkeys(Treatment.model_fields, "translate"))
    await lib.translate_style(identity, edition, brief, target, intelligence=desk)
    design = desk.requests[-1]
    assert len(design.images) == 4
    assert edition / "2-body.png" not in design.images
    assert "private hypothesis" not in design.initial_message
    assert "Then she vanished" not in design.initial_message
    for i, key in enumerate(["portrait", "expression", "body", "transfer"]):
        Image.new("RGB", (8, 4), (20, i, 0)).save(style / f"{key}.png")
    desk.answer = json.dumps(dict.fromkeys(Observation.model_fields, "blind judgment"))
    await lib.inspect_performance(
        edition / "1-plan.json", style / "expression.png", style / "body.png", style / "viewer.json", intelligence=desk
    )
    desk.answer = json.dumps(dict.fromkeys(Comparison.model_fields, "comparative judgment"))
    await lib.assess_continuity(identity, edition, target, style, style / "assessment.json", intelligence=desk)
    assert "blind judgment" not in desk.requests[-1].initial_message
    assert desk.requests[-1].images[-2:] == [edition / "2-body.png", style / "transfer.png"]
    collection = tmp_path / "styles.json"
    collection.write_text(json.dumps({"renderer": "fixture", "folders": ["ink"]}))
    export = lib.assemble_styles(identity, edition, collection, tmp_path / "review")
    html = export.page.read_text(encoding="utf8")
    assert "Ink &lt;script&gt;" in html
    assert "blind judgment" in html
    assert "comparative judgment" in html
    assert export.files["0-3.png"] == digest((edition / "2-body.png").read_bytes())
    assert export.files["1-0.png"] == digest((style / "portrait.png").read_bytes())
    for folders, reason in [(["../outside"], "relative path"), (["ink", "ink"], "Repeat treatment")]:
        collection.write_text(json.dumps({"renderer": "fixture", "folders": folders}))
        with pytest.raises(CastStudyError, match=reason):
            lib.assemble_styles(identity, edition, collection, tmp_path / "bad")
    collection.write_text(json.dumps({"renderer": "fixture", "folders": ["ink"]}))
    Image.new("RGB", (6, 4)).save(style / "portrait.png")
    with pytest.raises(CastStudyError, match="recorded version"):
        lib.assemble_styles(identity, edition, collection, tmp_path / "bad")
    Image.new("RGB", (8, 6)).save(style / "body.png")
    with pytest.raises(CastStudyError, match="Blind observation"):
        lib.assemble_styles(identity, edition, collection, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


async def test_ensemble_separates_proposals_direction_and_receipts(tmp_path: Path) -> None:
    identity, source, edition = await make_edition(tmp_path)
    left, right = tmp_path / "left", tmp_path / "right"
    desk = Desk()
    for i, folder in enumerate([left, right]):
        folder.mkdir()
        brief = PartnerBrief(
            character=f"insect {i}",
            side="left" if i == 0 else "right",
            question="flight?",
            direction="wait for movement",
            medium="stop motion",
            take=1,
            edition_sha256=digest((edition / "edition.json").read_bytes()),
        )
        (folder / "intent").write_text(brief.model_dump_json())
        desk.answer = json.dumps(
            {
                **dict.fromkeys(Interpretation.model_fields, f"design {i}"),
                "evidence_one": "One light faded",
                "evidence_two": "Two wings fell",
            }
        )
        await lib.develop_partner(
            identity, source, edition, folder / "intent", folder / "partner.json", intelligence=desk
        )
        assert len(desk.requests[-1].images) == 2
        assert "Target medium: stop motion" in desk.requests[-1].initial_message
        assert "graphite" not in desk.requests[-1].initial_message
        assert f"design {1 - i}" not in desk.requests[-1].initial_message
        for j, key in enumerate(["model", "acting"]):
            Image.new("RGB", (8, 4), (20, i, j)).save(folder / f"{key}.png")
    (left / "adjustment.txt").write_text("distinct mark <script>")
    plan = tmp_path / "encounter"
    with pytest.raises(CastStudyError, match="positions"):
        await lib.direct_ensemble(identity, source, edition, right, left, plan, intelligence=desk)
    desk.answer = json.dumps(dict.fromkeys(Staging.model_fields, "hidden interpretation"))
    await lib.direct_ensemble(identity, source, edition, left, right, plan, intelligence=desk)
    assert "Target medium: stop motion" in desk.requests[-1].initial_message
    assert "distinct mark" in desk.requests[-1].initial_message
    assert desk.requests[-1].images[-2:] == [left / "model.png", right / "model.png"]
    desk.answer = json.dumps(dict.fromkeys(AudienceReading.model_fields, "observation"))
    for i, label in enumerate(["main", "alternate"]):
        folder = tmp_path / label
        folder.mkdir()
        for j, key in enumerate(["before", "choice", "after"]):
            Image.new("RGB", (8, 4), (30, i if j == 1 else 0, j)).save(folder / f"{key}.png")
        await lib.inspect_ensemble(plan, folder, folder / "viewer.json", intelligence=desk)
        assert len(desk.requests[-1].images) == 3
        for secret in [
            "hidden interpretation",
            "insect 1",
            "distinct mark",
            "wait for movement",
            "observation from version",
        ]:
            assert secret not in desk.requests[-1].initial_message
        gallery = lib.assemble_ensemble(edition, left, right, plan, tmp_path, tmp_path / f"gallery{i}")
        assert gallery.versions == i + 1
        assert "&lt;script&gt;" in gallery.page.read_text(encoding="utf8")
    bad = tmp_path / "bad"
    Image.new("RGB", (7, 3)).save(tmp_path / "alternate" / "before.png")
    with pytest.raises(CastStudyError, match="recorded version"):
        lib.assemble_ensemble(edition, left, right, plan, tmp_path, bad)
    fresh = tmp_path / "new.json"
    await lib.inspect_ensemble(plan, tmp_path / "alternate", fresh, intelligence=desk)
    (tmp_path / "alternate" / "viewer.json").write_bytes(fresh.read_bytes())
    with pytest.raises(CastStudyError, match="Only the middle"):
        lib.assemble_ensemble(edition, left, right, plan, tmp_path, bad)
    (left / "adjustment.txt").write_text("edited direction")
    with pytest.raises(CastStudyError, match="Direction"):
        lib.assemble_ensemble(edition, left, right, plan, tmp_path, bad)
    assert not bad.exists()

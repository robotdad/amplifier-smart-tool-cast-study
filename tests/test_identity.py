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
from cast_study.identity import Design, Direction, Findings, digest
from cast_study.intelligence.schemas import AgentEvent, AgentRequest, AgentResult, Steering
from cast_study.performance import Acceptance, Acting, Moment, Observation, Reading, check_quotes
from cast_study.schemas import CastStudyError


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
        Moment(title="departure", start="The flame", end="her wings.", staging="window").model_dump_json()
    )
    desk.answer = json.dumps({**dict.fromkeys(Acting.model_fields, "secret choice"), "evidence": "The flame faded"})
    await lib.direct_performance(identity, source, life, moment, acting, intelligence=desk)
    prompt = desk.requests[-1].initial_message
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

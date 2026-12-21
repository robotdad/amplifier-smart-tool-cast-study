"""Exercise both model and caller-authored paths through the public library."""

import json
from pathlib import Path

from PIL import Image
import pytest
from test_identity import Desk
from typer.testing import CliRunner

from cast_study import lib
from cast_study.cast import Role
from cast_study.cli import app
from cast_study.identity import digest
from cast_study.schemas import CastStudyError


def case(root: Path) -> tuple[Path, Path, Path, dict[str, object]]:
    source, plan, project = root / "text", root / "cast", root / "project"
    source.write_text("Two taps. She waits. Withheld ending.")
    record = dict.fromkeys(Role.model_fields, "cue")
    record.update(key="kit", name="Kit <x>", depth="sketch", evidence="She waits.")
    study = {"roles": [record], "limits": "unknown", "comparison": "test timing"}
    plan.write_text(
        json.dumps(
            {"study": study, "author": "host", "source_sha256": digest(source.read_bytes()), "intention": "blocking"}
        )
    )
    project.write_text(
        json.dumps(
            {
                "plan_sha256": digest(plan.read_bytes()),
                "purpose": "test",
                "recipient": "animator",
                "direction": "hold",
                "branch": "a",
                "treatment": "silhouette",
            }
        )
    )
    return source, plan, project, study


async def test_plan_cast(tmp_path: Path) -> None:
    source, _, _, study = case(tmp_path)
    desk = Desk()
    desk.answer = json.dumps(study)
    result = await lib.plan_cast(source, "only sound", tmp_path / "out", intelligence=desk)
    assert result.run
    assert result.run.images == []
    assert "only sound" in desk.requests[0].initial_message
    assert "If any image is missing" not in desk.requests[0].initial_message
    desk.answer = desk.answer.replace("She waits.", "Not here.")
    with pytest.raises(CastStudyError, match="Missing source excerpt"):
        await lib.plan_cast(source, "cinema", tmp_path / "bad", intelligence=desk)
    assert not (tmp_path / "bad").exists()
    desk.answer = json.dumps({**study, "roles": [{}, {}]})
    with pytest.raises(CastStudyError):
        await lib.plan_cast(source, "game", tmp_path / "invalid", intelligence=desk)


def test_continuity_and_reuse(tmp_path: Path) -> None:
    source, plan, project, _ = case(tmp_path)
    data = json.loads(project.read_text())
    state = {
        "role": "kit",
        "history": "a",
        "event": "arrival",
        "item": "coat",
        "feature": "cuff",
        "entry": "torn",
        "exit": "torn",
    }
    data["states"] = [
        state,
        {**state, "history": "b", "entry": "new", "exit": "new"},
        {**state, "event": "later", "entry": "mended", "exit": "mended"},
        {**state, "event": "dusk", "entry": "mended", "exit": "torn"},
        {**state, "event": "night", "entry": None},
    ]
    project.write_text(json.dumps(data))
    audit = lib.check_continuity(plan, source, project)
    assert [f.event for f in audit.findings] == ["later", "dusk", "night"]
    data["states"][2]["bridge"] = "tailor"
    data["states"][3]["change"] = "snag"
    project.write_text(json.dumps(data))
    result = CliRunner().invoke(app, ["check-continuity", str(plan), str(source), str(project)])
    assert len(json.loads(result.stdout)["findings"]) == 1
    assert lib.assemble_book(plan, source, project, tmp_path / "text-only").audit.plate_count == 0
    picture = tmp_path / "private-name.png"
    Image.new("RGB", (6, 6)).save(picture)
    data["plates"] = [
        {
            "role": "kit",
            "file": picture.name,
            "sha256": digest(picture.read_bytes()),
            "aspect": "sleeve",
            "origin": "caller",
            "limits": "internal",
        }
    ]
    project.write_text(json.dumps(data))
    book = lib.assemble_book(plan, source, project, tmp_path / "review")
    html = book.page.read_text()
    assert "Kit &lt;x&gt;" in html
    assert "Withheld ending" not in html
    out = book.page.parent
    assert "private-name" not in (out / "production.json").read_text()
    assert lib.check_continuity(out / "cast.json", source, out / "production.json").plate_count == 1
    with pytest.raises(CastStudyError):
        lib.assemble_book(plan, source, project, out)
    picture.write_bytes(b"wrong version")
    with pytest.raises(CastStudyError, match="differs"):
        lib.assemble_book(plan, source, project, tmp_path / "stale")
    assert not (tmp_path / "stale").exists()
    data["plates"][0]["file"] = "../other.png"
    project.write_text(json.dumps(data))
    with pytest.raises(CastStudyError, match="outside"):
        lib.check_continuity(plan, source, project)
    plan.write_text(plan.read_text() + " ")
    with pytest.raises(CastStudyError, match="Expected"):
        lib.check_continuity(plan, source, project)
    source.write_text("different")
    with pytest.raises(CastStudyError, match="source revision"):
        lib.check_continuity(plan, source, project)

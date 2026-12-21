"""Portable proposals. A caller can contribute a reading without inventing an agent session."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from cast_study.identity import Digest, Record, RunRecord, Text, digest, load_bytes, read_version
from cast_study.schemas import CastStudyError

Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]


class Role(Record):
    key: Key
    name: Text
    depth: Literal["full", "sketch", "presence"]
    reason: Text
    evidence: Text
    given: Text
    interpretation: Text
    alternative: Text
    protect: Text
    variation: Text
    voice: Text
    misreading: Text
    study: Text
    test: Text
    open_question: Text


class Cast(Record):
    roles: list[Role] = Field(min_length=1)
    comparison: Text
    limits: Text

    @model_validator(mode="after")
    def distinct(self) -> Cast:
        if len({role.key for role in self.roles}) != len(self.roles):
            raise ValueError("Assign distinct keys even to namesakes.")
        return self


class CastPlan(Record):
    status: Literal["proposal"] = "proposal"
    author: Text
    source_sha256: Digest
    intention: Text
    study: Cast
    run: RunRecord | None = None


def source_text(source: Path) -> tuple[str, str]:
    data = load_bytes(source)
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise CastStudyError("invalid-source", "Unreadable source.", "Supply UTF-8 text.") from exc
    if not text.strip():
        raise CastStudyError("invalid-source", "Empty source.", "Supply the selected source text.")
    return text, digest(data)


def verify(study: Cast, text: str) -> None:
    missing = [role.key for role in study.roles if role.evidence not in text]
    if missing:
        raise CastStudyError(
            "unsupported-evidence",
            f"Missing source excerpt for {missing}.",
            "Check the source revision and quote an exact continuous passage for each role.",
        )


def confirmed(plan: Path, source: Path) -> tuple[CastPlan, str]:
    result, key = read_version(plan, CastPlan)
    text, revision = source_text(source)
    if revision != result.source_sha256:
        raise CastStudyError("changed-source", "The source revision changed.", "Reopen the recorded source or replan.")
    verify(result.study, text)
    return result, key

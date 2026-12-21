"""Skill: what the tool tells an agent that has decided to drive it."""

from importlib.metadata import metadata
from importlib.metadata import version as distribution_version
from pathlib import Path

from cast_study.core.manifest import MANIFEST_PATH, load_manifest
from cast_study.schemas import Capability, CastStudyError

DISTRIBUTION = "cast-study"

# One table drives the skill's capability list, so it cannot drift from what the CLI exposes.
# Every capability added to the library gets a row here, naming the capability's own skill:
# the Markdown in the `skills/` folder beside its code, at `capabilities/<name>/skills/skill_<capability>.md`.
CAPABILITIES = (
    Capability(
        "assemble-book",
        "Build an offline cast book with character records, continuity findings and selected plates.",
        False,
        "capabilities/assemble_book/skills/skill_assemble_book.md",
    ),
    Capability(
        "check-continuity",
        "Check event order, item changes and reference versions across a cast.",
        False,
        "capabilities/check_continuity/skills/skill_check_continuity.md",
    ),
    Capability(
        "plan-cast",
        "Identify roles, compare interpretations and prioritize character studies.",
        True,
        "capabilities/plan_cast/skills/skill_plan_cast.md",
    ),
    Capability(
        "assemble-ensemble",
        "Compare group acting with individual references and independent readings.",
        False,
        "capabilities/assemble_ensemble/skills/skill_assemble_ensemble.md",
    ),
    Capability(
        "inspect-ensemble",
        "Read the interaction without disclosing the intended decision or identity.",
        True,
        "capabilities/inspect_ensemble/skills/skill_inspect_ensemble.md",
    ),
    Capability(
        "direct-ensemble",
        "Reconcile two partner designs and direct a shared three-beat encounter.",
        True,
        "capabilities/direct_ensemble/skills/skill_direct_ensemble.md",
    ),
    Capability(
        "develop-partner",
        "Design an individual for an existing encounter and contrast two ways to play it.",
        True,
        "capabilities/develop_partner/skills/skill_develop_partner.md",
    ),
    Capability(
        "assemble-styles",
        "Build a portable side-by-side comparison with original plates.",
        False,
        "capabilities/assemble_styles/skills/skill_assemble_styles.md",
    ),
    Capability(
        "assess-continuity",
        "Compare a rendered treatment with original plates and a blind observation.",
        True,
        "capabilities/assess_continuity/skills/skill_assess_continuity.md",
    ),
    Capability(
        "translate-style",
        "Translate an accepted likeness and choice into a new visual treatment.",
        True,
        "capabilities/translate_style/skills/skill_translate_style.md",
    ),
    Capability(
        "assemble-performance",
        "Export an offline comparison of acting, interpretation and observation.",
        False,
        "capabilities/assemble_performance/skills/skill_assemble_performance.md",
    ),
    Capability(
        "inspect-performance",
        "Check the acting without revealing its intended meaning.",
        True,
        "capabilities/inspect_performance/skills/skill_inspect_performance.md",
    ),
    Capability(
        "direct-performance",
        "Direct a specific choice across face, body and voice.",
        True,
        "capabilities/direct_performance/skills/skill_direct_performance.md",
    ),
    Capability(
        "develop-inner-life",
        "Connect an accepted identity and source to a testable inner conflict.",
        True,
        "capabilities/develop_inner_life/skills/skill_develop_inner_life.md",
    ),
    Capability(
        "assemble-sheet",
        "Build a portable visual review with version-checked evidence.",
        False,
        "capabilities/assemble_sheet/skills/skill_assemble_sheet.md",
    ),
    Capability(
        "revise-study",
        "Branch one drawing instruction without changing selection or earlier evidence.",
        False,
        "capabilities/revise_study/skills/skill_revise_study.md",
    ),
    Capability(
        "inspect-sheet",
        "Review three drawings independently or reflect on a frozen exchange.",
        True,
        "capabilities/inspect_sheet/skills/skill_inspect_sheet.md",
    ),
    Capability(
        "design-identity",
        "Prepare an identity study from a selection and reference images.",
        True,
        "capabilities/design_identity/skills/skill_design_identity.md",
    ),
    Capability(
        "manifest", "Print the tool's manifest as JSON.", model_backed=False, skill="core/skills/skill_manifest.md"
    ),
    Capability(
        "list-intelligence-models",
        "Print the models the model-backed capabilities run on, with their reasoning efforts, as JSON.",
        model_backed=False,
        skill="capabilities/intelligence_models/skills/skill_list_intelligence_models.md",
    ),
    Capability(
        "app",
        "Serve the app in a browser page on this machine and print its URL.",
        model_backed=False,
        skill="capabilities/app/skills/skill_app.md",
    ),
    Capability(
        "mcp",
        "Serve the app over stdio as an MCP App, so a host that renders MCP Apps shows it to the person.",
        model_backed=False,
        skill="adapters/skills/skill_mcp.md",
    ),
)

# Paths relative to the skill directory. Both ship inside the package, so both resolve after installation.
SKILL_RESOURCES = ("SMART_TOOL.md", "lib.py")


def skill_directory() -> Path:
    """The installed package root, resolved at runtime, where the tool's own files live."""
    return MANIFEST_PATH.parent.resolve()


def version() -> str:
    """The installed package's version, from its metadata."""
    return distribution_version(DISTRIBUTION)


def repository_url() -> str | None:
    """The tool's canonical source, from the package metadata, or None when the package declares none."""
    for entry in metadata(DISTRIBUTION).get_all("Project-URL") or []:
        label, _, url = str(entry).partition(",")
        if label.strip().lower() == "repository":
            return url.strip()
    return None


def capability(name: str) -> Capability:
    """The capability that answers to `name`, as the skill and the CLI both present it."""
    for entry in CAPABILITIES:
        if entry.name == name:
            return entry
    known = ", ".join(entry.name for entry in CAPABILITIES)
    raise CastStudyError(
        code="unknown-capability",
        message=f"'{name}' is not a capability of this tool.",
        remedy=f"Name one of: {known}.",
    )


def skill_resources() -> list[str]:
    """The files the skill lists, as paths relative to the skill directory."""
    return _installed(SKILL_RESOURCES)


def skill(capability: str | None = None) -> str:
    """The tool's skill, or one capability's skill when named."""
    if capability is None:
        return _tool_skill()
    return _capability_skill(capability)


def _tool_skill() -> str:
    """The tool's skill: the manifest body, the capability list, and where the tool's files are."""
    manifest = load_manifest()
    body = [
        manifest.body,
        "",
        "## Capabilities",
        "",
        f"Each has its own skill: `{manifest.name} <capability> --help`.",
        "",
    ]
    for entry in CAPABILITIES:
        kind = "model-backed" if entry.model_backed else "deterministic"
        body.append(f"- `{entry.name}` [{kind}] -- {entry.summary}")
    return _document(manifest.name, [], manifest.name, body, skill_resources())


def _capability_skill(name: str) -> str:
    """One capability's skill: the same shape as the tool's, scoped to what it takes, returns, and fails on."""
    entry = capability(name)
    tool = load_manifest().name
    # The body and the resources are checked together, so neither can name a file the package does not ship.
    body_path, *resources = _installed((entry.skill, *entry.resources))
    kind = "Model-backed." if entry.model_backed else "Deterministic."
    body = [kind, "", (skill_directory() / body_path).read_text(encoding="utf-8").strip()]
    return _document(
        f"{tool} {entry.name}",
        [f"Part of `{tool}`; `{tool} --help` is the tool's skill."],
        f"{tool} {entry.name}",
        body,
        resources,
    )


def _document(name: str, header: list[str], heading: str, body: list[str], resources: list[str]) -> str:
    """Render one skill, so the tool's and a capability's cannot drift apart in shape."""
    repository = repository_url()
    lines = [f'<skill_content name="{name}">', f"Skill directory: {skill_directory()}"]
    # A caller that can run the tool cannot always read its files, so the canonical source stands in for them.
    if repository:
        lines.append(f"Repository: {repository}")
    lines.append(f"Version: {version()}")
    lines.append("Relative paths in this skill are relative to the skill directory.")
    lines += header
    lines += ["", f"# {heading}", "", *body]
    if resources:
        lines += ["", "<skill_resources>"]
        lines += [f"  <file>{path}</file>" for path in resources]
        lines.append("</skill_resources>")
    lines.append("</skill_content>")
    return "\n".join(lines)


def _installed(paths: tuple[str, ...]) -> list[str]:
    """The given paths, checked against the installed package so a skill can never name a path that is not there."""
    root = skill_directory()
    missing = [path for path in paths if not (root / path).exists()]
    if missing:
        raise CastStudyError(
            code="skill-file-missing",
            message=f"The skill names paths that are not in the installed package: {', '.join(missing)}.",
            remedy=f"Ship them under {root} or drop them from the skill.",
        )
    return list(paths)

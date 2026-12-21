"""Command line entry point for Cast Study."""

import asyncio
from collections.abc import Callable
import contextlib
import io
from pathlib import Path
import sys
import time
from typing import Annotated, Any, Literal

import typer

# Typer 0.27 vendors Click, so a command that overrides Click's own hooks has to speak the vendored types.
from typer._click import Context, Parameter
from typer._coercion import bool_flag_type_descriptor
from typer.core import TyperCommand, TyperOption
from typer.models import CommandFunctionType

from cast_study import lib
from cast_study.adapters import mcp as mcp_adapter
from cast_study.core.skill import DISTRIBUTION
from cast_study.schemas import AgentProvider, CastStudyError, ReasoningEffort


class CapabilityCommand(TyperCommand):
    """Every capability answers `-h` with the generated summary and `--help` with its skill from the library."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs["add_help_option"] = False
        super().__init__(*args, **kwargs)

    def get_params(self, ctx: Context) -> list[Parameter]:
        def short(ctx: Context, param: Parameter, value: bool) -> None:
            if value and not ctx.resilient_parsing:
                typer.echo(ctx.get_help())
                ctx.exit()

        def capability_skill(ctx: Context, param: Parameter, value: bool) -> None:
            if value and not ctx.resilient_parsing:
                typer.echo(lib.skill(self.name))
                ctx.exit()

        return [
            *super().get_params(ctx),
            TyperOption(
                param_decls=["-h"],
                type_descriptor=bool_flag_type_descriptor(),
                is_flag=True,
                is_eager=True,
                expose_value=False,
                callback=short,
                help="Terse summary of this capability.",
            ),
            TyperOption(
                param_decls=["--help"],
                type_descriptor=bool_flag_type_descriptor(),
                is_flag=True,
                is_eager=True,
                expose_value=False,
                callback=capability_skill,
                help="This capability's skill, for an agent about to call it.",
            ),
        ]


class SmartToolTyper(typer.Typer):
    """A Typer whose commands are CapabilityCommand by default, so a capability added later inherits the help split."""

    def command(
        self, *args: Any, cls: type[TyperCommand] | None = None, **kwargs: Any
    ) -> Callable[[CommandFunctionType], CommandFunctionType]:
        return super().command(*args, cls=cls or CapabilityCommand, **kwargs)


app = SmartToolTyper(
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
    # `-h` is the terse summary and `--help` is the skill, at both scopes. On the root, the callback's parameter
    # claims `--help` and Click drops a help option name a parameter already took, which leaves the generated
    # summary on `-h`; on a capability, CapabilityCommand splits the two itself.
    context_settings={"help_option_names": ["-h", "--help"]},
)


def _print_skill(value: bool) -> None:
    """Answer the root `--help` with the skill the library composes, leaving `-h` to Typer."""
    if value:
        typer.echo(lib.skill())
        raise typer.Exit()


def _print_version(value: bool) -> None:
    if value:
        typer.echo(f"{DISTRIBUTION} {lib.version()}")
        raise typer.Exit()


@app.callback()
def cli(
    version: Annotated[
        bool,
        typer.Option("--version", "-V", is_eager=True, callback=_print_version, help="Print the version and exit."),
    ] = False,
    help: Annotated[
        bool,
        typer.Option(
            "--help", is_eager=True, callback=_print_skill, help="This tool's skill, for an agent driving it."
        ),
    ] = False,
) -> None:
    """Develop distinctive characters from creative intentions, source material and references, explore alternative interpretations, and preserve their identity, behavior and visual direction across stories, images, animation, film and games"""


@app.command()
def develop_partner(
    identity: Path,
    source: Path,
    performance: Path,
    brief: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Design an individual for an existing encounter and contrast two ways to play it. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.develop_partner(identity, source, performance, brief, output, agent_provider, model, reasoning_effort)
        ).model_dump_json(indent=2)
    )


@app.command()
def direct_ensemble(
    identity: Path,
    source: Path,
    performance: Path,
    left: Path,
    right: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Reconcile two partner designs and direct a shared three-beat encounter. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.direct_ensemble(
                identity, source, performance, left, right, output, agent_provider, model, reasoning_effort
            )
        ).model_dump_json(indent=2)
    )


@app.command()
def inspect_ensemble(
    plan: Path,
    pictures: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Read the interaction without disclosing the intended decision or identity. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.inspect_ensemble(plan, pictures, output, agent_provider, model, reasoning_effort)
        ).model_dump_json(indent=2)
    )


@app.command()
def assemble_ensemble(performance: Path, left: Path, right: Path, plan: Path, pictures: Path, output: Path) -> None:
    """Compare group acting with individual references and independent readings. Deterministic."""
    typer.echo(lib.assemble_ensemble(performance, left, right, plan, pictures, output).model_dump_json(indent=2))


@app.command()
def translate_style(
    identity: Path,
    performance: Path,
    brief: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Translate an accepted likeness and choice into a new visual treatment. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.translate_style(identity, performance, brief, output, agent_provider, model, reasoning_effort)
        ).model_dump_json(indent=2)
    )


@app.command()
def assess_continuity(
    identity: Path,
    performance: Path,
    plan: Path,
    pictures: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Compare a rendered treatment with original plates and a blind observation. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.assess_continuity(
                identity, performance, plan, pictures, output, agent_provider, model, reasoning_effort
            )
        ).model_dump_json(indent=2)
    )


@app.command()
def assemble_styles(identity: Path, performance: Path, collection: Path, output: Path) -> None:
    """Build a portable side-by-side comparison with original plates. Deterministic."""
    typer.echo(lib.assemble_styles(identity, performance, collection, output).model_dump_json(indent=2))


@app.command()
def develop_inner_life(
    identity: Path,
    source: Path,
    decision: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Propose source-grounded motives and counterreadings. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.develop_inner_life(identity, source, decision, output, agent_provider, model, reasoning_effort)
        ).model_dump_json(indent=2)
    )


@app.command()
def direct_performance(
    identity: Path,
    source: Path,
    inner_life: Path,
    moment: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Direct matched expressions and physical acting from a passage. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.direct_performance(
                identity, source, inner_life, moment, output, agent_provider, model, reasoning_effort
            )
        ).model_dump_json(indent=2)
    )


@app.command()
def inspect_performance(
    plan: Path,
    expression: Path,
    body: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Inspect visible performance in a fresh session. Model-backed."""
    typer.echo(
        asyncio.run(
            lib.inspect_performance(plan, expression, body, output, agent_provider, model, reasoning_effort)
        ).model_dump_json(indent=2)
    )


@app.command()
def assemble_performance(inner_life: Path, collection: Path, output: Path) -> None:
    """Create an offline performance review. Deterministic."""
    typer.echo(lib.assemble_performance(inner_life, collection, output).model_dump_json(indent=2))


@app.command()
def design_identity(
    direction: Path,
    likeness: Path,
    output: Path,
    variation: Path | None = None,
    source: Path | None = None,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Commission identity drawing instructions from selected evidence. Model-backed."""
    result = asyncio.run(
        lib.design_identity(direction, likeness, output, variation, source, agent_provider, model, reasoning_effort)
    )
    typer.echo(result.model_dump_json(indent=2))


@app.command()
def inspect_sheet(
    plan: Path,
    structure: Path,
    heads: Path,
    layers: Path,
    output: Path,
    likeness: Path | None = None,
    variation: Path | None = None,
    peer: list[Path] | None = None,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Review rendered pictures independently or reflect on prior reviews. Model-backed."""
    result = asyncio.run(
        lib.inspect_sheet(
            plan, structure, heads, layers, output, likeness, variation, peer, agent_provider, model, reasoning_effort
        )
    )
    typer.echo(result.model_dump_json(indent=2))


@app.command()
def revise_study(
    plan: Path,
    target: Literal["structure", "heads", "layers"],
    previous: Path,
    author: str,
    instruction: str,
    output: Path,
) -> None:
    """Record a drawing correction in a new plan. Deterministic."""
    typer.echo(lib.revise_study(plan, target, previous, author, instruction, output).model_dump_json(indent=2))


@app.command()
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
) -> None:
    """Build a portable identity sheet for creator review. Deterministic."""
    result = lib.assemble_sheet(plan, structure, heads, layers, likeness, output, variation, review, renderer)
    typer.echo(result.model_dump_json(indent=2))


@app.command()
def plan_cast(
    source: Path,
    intention: str,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
) -> None:
    """Identify roles, compare interpretations and prioritize character studies. Model-backed."""
    typer.echo(
        asyncio.run(lib.plan_cast(source, intention, output, agent_provider, model, reasoning_effort)).model_dump_json(
            indent=2
        )
    )


@app.command()
def check_continuity(plan: Path, source: Path, production: Path) -> None:
    """Check event order, item changes and reference versions across a cast. Deterministic."""
    typer.echo(lib.check_continuity(plan, source, production).model_dump_json(indent=2))


@app.command()
def assemble_book(plan: Path, source: Path, production: Path, output: Path) -> None:
    """Build an offline cast book with character records, continuity findings and selected plates. Deterministic."""
    typer.echo(lib.assemble_book(plan, source, production, output).model_dump_json(indent=2))


@app.command()
def manifest() -> None:
    """Print the tool's manifest as JSON. Deterministic."""
    typer.echo(lib.load_manifest().model_dump_json(indent=2))


@app.command()
def list_intelligence_models() -> None:
    """Print the models the model-backed capabilities run on, with their reasoning efforts, as JSON. Deterministic."""
    typer.echo(lib.list_intelligence_models().model_dump_json(indent=2))


@app.command("app")
def app_(
    port: Annotated[
        int | None, typer.Option("--port", help="The port to bind; a free one is chosen when omitted.")
    ] = None,
) -> None:
    """Serve the app in a browser page on this machine and print its URL. Deterministic.

    Keeps serving until Ctrl+C. Exits 1 with the cause and remedy when the port is held or the app is not built.
    """
    app_server = lib.app_server()
    typer.echo(app_server.open(port).url)
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            time.sleep(1)
    app_server.close()


@app.command()
def mcp() -> None:
    """Serve the app's MCP server on stdio, with the app as an MCP App. Deterministic.

    For MCP clients that launch the server themselves. Reads and writes MCP messages on stdin and stdout until the
    client disconnects; prints nothing else to stdout.
    """
    mcp_adapter.run_stdio()


def main() -> int:
    # A Windows console or pipe defaults to a legacy code page, which cannot encode much of what a tool prints.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        app()
    except CastStudyError as error:
        typer.echo(error, err=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

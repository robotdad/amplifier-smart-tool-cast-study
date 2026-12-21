# CLI Reference

See [cast development](cast-development.md) for plan-cast, check-continuity and assemble-book.

See [ensemble studies](ensemble.md) for develop-partner, direct-ensemble, inspect-ensemble and assemble-ensemble.

See [visual translation](styles.md) for translate-style, assess-continuity and assemble-styles.

See [performance studies](performance.md) for develop-inner-life, direct-performance, inspect-performance and assemble-performance.

Run commands through `uv run --frozen` from this checkout. The App is a starter view. See [identity sheets](identity-sheets.md) for the design-identity, revise-study, inspect-sheet and assemble-sheet commands.

The CLI is a thin wrapper over the [library](01-library.md): one command per capability, taking the same arguments under the same names, and doing nothing the library does not. 
What each argument means and what a capability returns or raises is documented there. This page covers only what the CLI adds: the invocation shape, and what reaches stdout, stderr, and the exit code.

Results go to stdout and diagnostics to stderr. A failure the library can name prints its message and remedy to stderr and exits 1; a bad invocation exits 2.

`cast-study --version` (or `-V`) prints the distribution name and its installed version.

## Help

```
cast-study -h                 terse summary for a person: the commands, a line each
cast-study --help             the tool's skill, written for an agent driving it
cast-study <command> -h       terse summary of one command: its arguments and defaults
cast-study <command> --help   that command's skill, written for an agent about to call it
```

`--help` on the tool prints what `lib.skill()` returns and on a command what `lib.skill("<command>")` returns; the CLI adds nothing of its own.

## cast-study manifest

```bash
cast-study manifest
```

`lib.load_manifest()`, printed as JSON.

## cast-study list-intelligence-models

```bash
cast-study list-intelligence-models
```

`lib.list_intelligence_models()`, printed as JSON.

## cast-study app

```bash
cast-study app [--port N]
```

`lib.app_server().open(port)`: prints the URL of the browser host page and serves it until Ctrl+C. A free port is chosen when `--port` is omitted.

## cast-study mcp

```bash
cast-study mcp
```

Serves `lib.app_server().server` over stdio for an MCP client that launches it, and prints nothing else to stdout. It runs until the client disconnects.

## Adding a command

Each command gets a section here: the invocation shape with its options and defaults, which library function it calls, and what it prints and exits with. Argument meanings belong in the library reference, not here.

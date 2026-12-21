---
smart_tool_format: 1
name: cast-study
version: 0.1.0
description: >-
  Develop identity sheets and source-based acting studies, test how a character's choices read and assemble a portable review.
use_cases:
  - Choose cast studies, check item continuity and export a review with selected art
  - Direct a turnaround and head studies from a chosen reference
  - Check recognition independently before discussing peer observations
  - Branch a correction and export a versioned visual review
  - Compare a proposed inner conflict with what viewers see in facial and physical action
  - Translate a visual style and compare likeness and acting with the original
  - Develop two partners and compare the effect of a changed reaction in a shared encounter
platforms:
  - windows
---

Develop identity sheets and source-based acting studies, test how a character's choices read and assemble a portable review.

**The library is the tool.** `cast_study.lib` holds every capability. The CLI is a thin
wrapper over it, so anything you can do from the shell you can also do from Python.

## When to reach for it

- Start from text with plan-cast. Use its priorities and study questions independently, or adapt the record under your own authorship. Use check-continuity for declared changes and assemble-book for a portable cast review with optional PNGs from any artist. Custom presentations can consume the same JSON.

- Start with a scoped selection and a PNG. Use design-identity to commission three drawing prompts. Have an authorized external renderer draw them.
- Use inspect-sheet independently before supplying observations for reflection. Use revise-study for a correction and retain both revisions.
- Use assemble-sheet for offline review. Accepting the character remains a human decision.

- After the creator chooses an identity, use develop-inner-life with their decision and source. Use direct-performance once per moment, render the pairs externally, then inspect-performance before assemble-performance. Treat motives as hypotheses.

- Use translate-style for each medium. Render the individual targets, use inspect-performance on the new acting pair, then assess-continuity. Use assemble-styles for a side-by-side review.

- Use develop-partner separately for the two sides of an existing performance. Render their models before direct-ensemble. Inspect each rendered version with inspect-ensemble and assemble the comparison with assemble-ensemble.

## Before writing code

Every capability has its own skill. Read `cast-study <command> --help` before calling it: it
carries how to call it and what it returns. Do not fill gaps from memory. The library source beside this file, `lib.py`, carries the signatures. The
repository's `docs/01-library.md` and `docs/02-cli.md` carry the rest.

## Local checkout

Run `uv run --frozen cast-study --help` in the [source checkout](https://github.com/robotdad/amplifier-smart-tool-cast-study).
Image-based commands need a vision provider and share the supplied material as described by their skills.
Use the amplifier-agent extra and a configured provider, or the codex extra. Deterministic commands need no credentials.

## Output and failure contract

Results go to stdout, diagnostics to stderr. A failure prints a message naming what went
wrong and how to fix it, and exits non-zero: 1 for a failure the tool can name, 2 for a
bad invocation. Never treat an empty result as success.

## Choosing a surface

Import the library from Python. Shell out to the CLI from anything that cannot import
Python in-process: a shell script, a CI job, or an agent that can run commands but not
load a Python object. Both reach the same capabilities.
To inspect the starter view, `cast-study app` serves it in a browser, and
`cast-study mcp` serves it to a host that renders MCP Apps. It adds no capability.

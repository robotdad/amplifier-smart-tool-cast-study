---
name: cast-study
description: >-
  Develop identity sheets and source-based acting studies, test how a character's choices read and assemble a portable review. Drive it from the command line as `cast-study`, or from Python through
  `cast_study.lib`. Triggers on "cast-study".
metadata:
  version: "0.1.0"
  repository: https://github.com/robotdad/amplifier-smart-tool-cast-study
---

# Using cast-study

Develop identity sheets and source-based acting studies, test how a character's choices read and assemble a portable review.

Run `uv run --frozen cast-study --help` in the local checkout. Use an external renderer for PNG drawing requests.
The examples install both providers. Use `amplifier-agent` or `codex` in place of `all` for one.

## Install

```bash
# as a CLI, choosing the agent provider(s) you want
uv tool install "cast-study[all] @ git+https://github.com/robotdad/amplifier-smart-tool-cast-study"

# as a library, from another project
uv add "cast-study[all] @ git+https://github.com/robotdad/amplifier-smart-tool-cast-study"

# once, without installing
uvx --from "cast-study[all] @ git+https://github.com/robotdad/amplifier-smart-tool-cast-study" cast-study --help
```
## Use it

Run `cast-study --help`. It prints the tool's skill: when to use it, every capability, sharp
edges, and which files to read. Follow it. Then read the capability's own skill with
`cast-study <command> --help` before calling it: it carries how to call it and what
it returns. Never work from memory.

## Keep it current

Keep the tool up to date for the user by default if the permission mode allows it using `uv tool upgrade cast-study`.
Keep the skill up to date for the user with `npx skills update cast-study`, adding `-g` for global installs.
Do not try to get around restrictions or operate against the user's preferences to update tools (or skills).

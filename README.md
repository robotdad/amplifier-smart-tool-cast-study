# Cast Study

**Amplifier Smart Tool | Identity, expression and performance**

Cast Study turns a chosen character reference into a plan for identity drawings and helps you test how an audience might read the character's choices. It works as a Python library and a CLI.

Start from text with [cast development](docs/cast-development.md). Choose study depth, carry caller-authored work forward and check declared continuity before building an offline review.

Start with the [identity sheet workflow](docs/identity-sheets.md). Direct head, body and wardrobe studies. Supply drawings from your own artist or image renderer. Compare independent reviews, revise a view and build an offline review page.

Continue with [expression and performance studies](docs/performance.md) to test an interpretation in facial and physical action, then compare the drawings with a fresh viewer's reading.

Use [visual translation and continuity](docs/styles.md) to compare styles with the original, isolate a beat and test a second action without showing the earlier drawing to the designer.

Use [ensemble studies](docs/ensemble.md) to develop two partners for an established character and see how one partner's attention changes the reading of the encounter.

## Install

Use Python 3.13 or newer on Windows with uv and Git. Choose the provider extra you use, `amplifier-agent`, `codex` or `all`.

```powershell
uv tool install "cast-study[amplifier-agent] @ git+https://github.com/robotdad/amplifier-smart-tool-cast-study"
cast-study --help
cast-study design-identity --help
```

Assembly and revision work offline. For model-backed steps, configure a vision provider and review the command help before sharing source material or artwork. A review folder can include creator decisions and excerpts. Check its contents before sharing it.

## Inspect the tool

In this checkout, use the project environment.

```powershell
uv run --frozen cast-study --help
uv run --frozen cast-study manifest
uv run --frozen cast-study list-intelligence-models
```

Listing models does not establish live access. The optional `app` and `mcp` commands expose the starter interface. No service starts with an ordinary inspection. See the [library](docs/01-library.md), [CLI](docs/02-cli.md), [development setup](CONTRIBUTING.md) and [agent skill](skills/cast-study/SKILL.md).

Released under the [MIT License](LICENSE). Keep project files, references, credentials, provider configuration and model weights outside this repository.

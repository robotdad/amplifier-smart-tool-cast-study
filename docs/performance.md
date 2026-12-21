# From an accepted likeness to a choice

Use this when the creator has chosen the character and you want to see how the same individual behaves under different pressures. Pick a passage where a choice costs something. Find another where the same need might produce the opposite action. A quiet response to kindness can be as revealing as a confrontation.

## Prepare the materials

Use an [assembled identity](identity-sheets.md), the original UTF-8 source and a creator decision. Keep these in the project. In decision.json supply the creator's name in `owner`, ISO date in `on`, their words in `statement`, the extent of acceptance in `scope` and the visual constraints in `preserve`. Add lowercase SHA-256 digests of the exact sheet.json and source bytes as `sheet_sha256` and `source_sha256`. Record only what the creator actually adopted. Describe the features to keep directly. Prior viewers' reservations can stay in the identity archive.

Choose one moment at a time. Here is an illustrative moment.json for a source with these exact phrases.

```json
{
  "title": "At the door",
  "start": "The latch clicked.",
  "end": "The tray was still level.",
  "staging": "Listener off left. Keep the tray in both hands. Can we see the instant she recognizes the visitor?"
}
```

Each boundary must occur exactly once in the full text, in order, with no overlap. Include the lead-in and the cost of the choice. A title appears on the review page, so keep it neutral.

## Run one study

From the project directory with the CLI on PATH, choose configured vision models and authorized material. Use fresh output paths. The model-backed calls each use a fresh session, up to 210 seconds, with provider-dependent cost. An attempt file reserves the path even after failure. Inspect it before authorizing another run.

```powershell
cast-study develop-inner-life identity source.txt decision.json life.json --agent-provider amplifier-agent --model $director
cast-study direct-performance identity source.txt life.json moment.json plan.json --agent-provider amplifier-agent --model $director
# Render the two prompts separately before continuing.
cast-study inspect-performance plan.json face.png body.png viewer.json --agent-provider amplifier-agent --model $viewer
cast-study assemble-performance life.json collection.json review
```

The Python equivalents in `cast_study.lib` take paths in the same order. Await `develop_inner_life`, `direct_performance` and `inspect_performance`. Call `assemble_performance` synchronously. Records are defined in `cast_study.performance`.

1. **Interpret.** The first session sees the full source, character name, preservation constraints and accepted heads and structure plates. It proposes what catches this character's attention, what they want others to believe, what they need privately and how they protect themselves. Check the two quotations in context. Exact matching guards against invented wording. A plausible motive still needs a competing explanation and a change of circumstance that would distinguish them.
2. **Direct.** Reuse life.json across moments. The director gets the chosen passage, working interpretation, staging, character name, constraints and the same plates. Look for what this particular partner brings out. Keep the character's knowledge local to the moment. Require a physical distinction between rival motives, such as who receives the glance. Check facial and physical timing before, during and after the decision. Voice is a written suggestion for breath, rhythm or silence.
3. **Draw.** Send `acting.expression_prompt` and `acting.performance_prompt` separately to an authorized image renderer with heads.png and structure.png in that order. Each should yield a wide PNG of three equally spaced graphite studies. Inspect likeness, anatomical side, prop ownership, gaze, contact and timing across both rows. Keep rejected versions. Save any extra instructions as UTF-8 files. The tool cannot guarantee rendering fidelity.
4. **Observe.** A fresh model gets the two drawings and viewing task alone. Use neutral filenames. Ask where a decision first becomes legible. Compare the reported cue with the direction only after saving this observation. A disagreement can distinguish the first impulse from the public commitment. When redrawing, inspect the new pair again.
5. **Assemble.** Supply collection.json like the following. All file entries must be relative to and inside its directory. Add one take per moment. Omit witness for an unobserved pair. Optional `note`, `expression_edit` and `body_edit` preserve commentary and correction paths.

```json
{
  "renderer": "Studio artist",
  "takes": [{"plan":"plan.json","expression":"face.png","body":"body.png","witness":"viewer.json"}]
}
```

Open review/index.html offline. Compare rows separately before revealing direction. Isolating a beat displays a third of the sheet, so check the original if spacing varies. The edition includes the creator record, excerpts, plans, model receipts, pictures, supplied edits and observations. Inspect before sharing. The full manuscript and the original identity folder remain separate. Fingerprints check record relationships and reviewed picture versions. They cannot verify authorship or establish the creator's agreement. Every edition stays for review.

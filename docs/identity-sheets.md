# From a chosen likeness to an identity sheet

This first working path begins after casting. Keep the project outside the installation. A selected reading can guide new angles without settling unseen features. Preserve the creator's actual words separately from context supplied by a designer. Retain rejected alternatives in the project, with identifiers in the direction file.

## Prepare

Use a JSON object following [Direction](../src/cast_study/identity.py). For example, replace the digest below with the actual SHA-256 of the selected PNG. Supply variation_sha256 and source_sha256 only if using those inputs. A source is the complete file the caller wants disclosed, in UTF-8. Only send approved evidence.

```json
{
  "character": "Fenn",
  "owner": "Art director",
  "decision": "Keep the broad head. Let the ears move.",
  "scope": "Night patrol, graphite treatment",
  "context": "This fox carries a canvas pack. Her left ear has a nick.",
  "open_questions": "Does the pack hide her narrow shoulders?",
  "retained": ["alternate-b"],
  "likeness_sha256": "REPLACE_WITH_64_LOWERCASE_HEX_DIGITS"
}
```

## Commission and inspect

The public functions in [lib.py](../src/cast_study/lib.py) use Path arguments for files and directories. The two async functions take agent_provider, model, reasoning_effort and optional injected intelligence. Equivalent CLI calls from a configured project environment follow. For the tested provider add `--agent-provider amplifier-agent --model github-copilot/<vision-model>` to each model call and use the amplifier-agent extra with Copilot access.

```text
cast-study design-identity choice.json selected.png plan.json
cast-study inspect-sheet plan.json body.png heads.png layers.png observer-a.json
cast-study inspect-sheet plan.json body.png heads.png layers.png observer-b.json
cast-study inspect-sheet plan.json body.png heads.png layers.png response.json --peer observer-a.json --peer observer-b.json --likeness selected.png
cast-study assemble-sheet plan.json body.png heads.png layers.png selected.png edition --review observer-a.json --review observer-b.json --review response.json --renderer "Artist"
```

1. Await `design_identity`. This returns a Plan with an observation, interpretation, alternatives to watch for and three prompts. Check incidental observations against the references. A hash proves which bytes were supplied. It cannot prove what a provider saw. The schema accepts a report of availability only as a claim.
2. Between the first and second calls, send design.structure and design.heads separately to an authorized artist or renderer with the selected image. For design.layers supply the same likeness and the optional second image as a state reference. The host makes these calls. Keep three PNGs. An awaiting-images plan alone is partial work.
3. Await `inspect_sheet` for fresh eyes. Without peer records the request contains only a common question and the three actual views. No creator preference, earlier design, selection, manuscript or peer critique enters this pass. A Review records a specific visible cue, gain, risk, question and recommendation. Session digests distinguish fresh calls to the same model.
4. For reflection supply the same frozen list of independent peer paths, selected image and any variation. Only findings travel from the earlier reports. The decision, scope, plan's design and actual references now accompany the images. Do not describe this fresh handoff as a resumed agent. Run another reflection against the same inputs to hear dissent. This is a local exchange.
5. Call `assemble_sheet` to build an offline review with the exact drawings, reference files, plan and any linked critiques. Omit reviews for unreviewed work. The returned Sheet names the page. It opens without a provider or service. Access a preferred image alone from the folder. Review the whole folder before sharing, including private direction and notes. It does not include the manuscript file. The bundled plan keeps its original commissioning status. The sheet record describes delivery.

## Correct one view

```text
cast-study revise-study plan.json layers layers.png "Art director" "Full replacement prompt here" next.json
```

`revise_study` returns a new Plan with the original design run, the parent plan digest, the caller-identified prior drawing digest and a replacement for one prompt. Retain the original. Render that view and repeat inspection on the resulting trio. Assembly rejects the superseded drawing and old reviews. Records pin bytes, not equivalent images or authentic authorship. Reviewed never means adopted.

One model invocation starts one fresh session with a 210 second timeout. No automatic paid retry. Each output reserves an adjacent .attempt file before the call. A completed result reopens directly. A reservation without a result requires reconciliation with the provider before spending again. Use a new path for new work. The caller manages the total budget, image jobs and any external discussion. Persistent approvals, a general character repository, editable App and live Constellation transport remain future work.

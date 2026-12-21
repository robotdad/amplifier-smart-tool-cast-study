# Visual translation and continuity

Start with an assembled [identity](identity-sheets.md) and [performance edition](performance.md) containing at least two moments. Test the same acting in a new medium, then challenge it with a second situation. For the latter the designer receives a situation in words. The existing picture is reserved for comparison.

## Plan a controlled comparison

Create one folder per medium. For example, ink/brief.json could contain the following fields.

```json
{
  "name": "Cut paper",
  "medium": "Layered paper with shallow relief. Retain a narrow pupil gap even at small sizes.",
  "preserve": "The dark eye markings remain asymmetric. The head stills before the near wing folds.",
  "transfer": "It hears the hatchling calling behind the door and hesitates before leaving.",
  "take": 1,
  "challenge": 2,
  "edition_sha256": "REPLACE_WITH_LOWERCASE_SHA256_OF_EDITION_JSON"
}
```

Use one-based moment numbers. Keep all fields except name and medium identical across treatments. Describe the acting change in order. Avoid solving the second situation with a list of poses. Start each medium from the same sources. A convincing predecessor can bias later designs.

## Run

With the installed CLI on PATH, choose authorized vision models. Each of the first three commands below starts one independent session, up to 210 seconds, with provider-dependent cost. Use new output paths and inspect any .attempt record before retrying.

```powershell
cast-study translate-style identity acting ink/brief.json ink/plan.json --agent-provider amplifier-agent --model $designer
# Render externally before inspecting the new pair.
cast-study inspect-performance acting/1-plan.json ink/expression.png ink/body.png ink/viewer.json --agent-provider amplifier-agent --model $viewer
cast-study assess-continuity identity acting ink/plan.json ink ink/assessment.json --agent-provider amplifier-agent --model $reviewer
cast-study assemble-styles identity acting collection.json review
```

In Python use `cast_study.lib` and the same positional paths. Await `translate_style`, `inspect_performance` and `assess_continuity`. Call `assemble_styles` synchronously. See [record definitions](../src/cast_study/styles.py).

- **Translation** sends the character name, medium, constraints, situation, two identity plates and the first moment's expression and action. The result proposes landmarks, adaptations, risks and four prompts. Inspect the sources and choose the actual direction.
- **Rendering** uses an artist or separate image tool. For portrait.png supply the original head and structure. For expression.png and body.png supply the new portrait, original head and corresponding original acting sheet. For transfer.png use the new portrait, original head and structure only. The last three sheets each need three evenly spaced beats on a wide canvas. Check handedness, contact and eye direction at the intended scale.
- **Observation** sends only the new expression and action to the viewer. The comparison session sees eight images in original and target pairs with the written brief. It sees no viewer verdict. Keep differences between these readings visible. Similar model sessions are weak evidence of human recognition.
- **Revision** uses a fresh folder. Carry forward unchanged art and plan. Reuse viewer.json only if its plan and both acting images still match. Reassess every changed set. Preserve attempted versions separately.
- **Assembly** takes a collection such as `{"renderer":"Studio","folders":["ink","paint"]}`. Use trusted local project folders containing the named files. Optional `include_prompts` adds four UTF-8 files matching the picture stems with .txt suffix. Optional `feature` and `feature_caption` add a standalone PNG and label outside assessment. Use paths relative to the collection. The offline folder contains actual pictures, model plans and reports. Inspect before sharing.

The portrait preview centers the middle of a three-view source. Individual beats show equal thirds, with image heights aligned. Open the full images to check framing. Still-image comparisons do not qualify geometry, rigging or motion. Keep new colors, proportions and acting changes provisional until the creator adopts them.

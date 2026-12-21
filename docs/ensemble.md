# Direct an ensemble study

One character has an [identity](identity-sheets.md) and an [acting edition](performance.md). Choose a passage involving two other people or creatures. Test a decision whose meaning depends on someone else's response. This workflow supports three individuals on a fixed screen axis. Use a separate experiment for a different grouping.

## Two independent proposals

Use the original UTF-8 source, the accepted identity and the assembled acting folder. Create a folder per partner. In left/brief.json, for example, give a role that appears in the selected text.

```json
{
  "character": "The keeper",
  "side": "left",
  "question": "Does she offer the food confidently or hesitate to approach?",
  "direction": "The owl in the middle stills before reaching. The keeper stands left and an apprentice waits right.",
  "take": 1,
  "edition_sha256": "REPLACE_WITH_LOWERCASE_SHA256_OF_EDITION_JSON"
}
```

Use a different name, side and question for right/brief.json. Copy the same direction, one-based take number and edition digest. The two runs each see the full manuscript and the lead's head and structure plates. Neither receives the other's proposed design. The checked excerpts establish wording. Age, build, motives, delivery and gesture still need human review.

```powershell
cast-study develop-partner identity story.txt acting left/brief.json left/partner.json --agent-provider amplifier-agent --model $designer
cast-study develop-partner identity story.txt acting right/brief.json right/partner.json --agent-provider amplifier-agent --model $designer
```

Compare the two proposals for accidental family resemblance or similar habits. Record intentional departures in adjustment.txt beside the relevant proposal. Render each reading.model_prompt externally as model.png using the lead's drawing technique. Use that new model to draw reading.acting_prompt as acting.png. Each row shows an interpretation of the same exchange. Keep a separate record of renderer instructions and changes. The solo sheets are supplementary illustrations, outside the group viewer's assessment.

## Stage one choice

```powershell
cast-study direct-ensemble identity story.txt acting left right encounter.json --agent-provider amplifier-agent --model $director
```

The director receives the selected passage, direction, proposed designs and adjustments, two lead acting sheets and both new models. Inspect staging.separation and the chosen readings. Check who has cause to move first and whether anyone reacts before they can know the outcome. Treat the resulting choices as proposals. Check directions against physical placement and the source.

Create takes/main. Commission three single pictures from staging.before, staging.choice and staging.after as before.png, choice.png and after.png. The middle drawing often provides the best composition reference for both neighbors. Compare likeness, placement, gaze, hand ownership and objects in all three. If testing staging.variant, copy the initial and final frames exactly to takes/alternate and supply a fresh choice.png. Record any unplanned differences in takes/notes.txt.

## Read it cold

```powershell
cast-study inspect-ensemble encounter.json takes/main takes/main/viewer.json --agent-provider amplifier-agent --model $viewer
cast-study inspect-ensemble encounter.json takes/alternate takes/alternate/viewer.json --agent-provider amplifier-agent --model $viewer
cast-study assemble-ensemble acting left right encounter.json takes review
```

Skip the second inspection for a single version. Each viewer receives the three ordered drawings and the same questions, without story, cast choices, interpretation or peer opinions. Compare the perceived request, influence, commitment and consequence separately. Picking out who matters is different from spotting the exact instant of decision. A changed head angle or expression can confound an eye-direction test. A still sequence cannot establish the duration of a pause.

All model-backed commands use a fresh session per call, with provider-dependent cost and a 210 second timeout. Inspect the .attempt marker after an error and use a new output path for a fresh run. Use authorized material and a configured vision model. Assembly checks the records, model plates, viewer inputs and shared outer frames offline. Inspect the resulting drawings, excerpts and plans before sharing. The gallery does not confer approval.

In Python await `develop_partner`, `direct_ensemble` and `inspect_ensemble` from `cast_study.lib`. Call `assemble_ensemble` synchronously. Paths follow the CLI order. See the [record definitions](../src/cast_study/ensemble.py).

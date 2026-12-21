# From a brief to a reusable cast

Use the operations independently. A caller can supply a different reading, a bespoke comparison or its own renderer. Keep the source and original proposals.

```text
cast-study plan-cast scene.txt "Silent game at 64 pixels. Test the handoff." cast.json
cast-study check-continuity cast.json scene.txt production.json
cast-study assemble-book cast.json scene.txt production.json review
```

In Python use the same positional order with `cast_study.lib`. Await `plan_cast` with optional agent_provider, model and reasoning_effort. This one session receives the entire selected text and intention. It proposes a roster, priorities, counterreadings, voice or silence, recognition cues and tests. An excerpt check establishes occurrence only. Inspect relevance and omissions. No further actions are scheduled.

For a custom reading, use [CastPlan](../src/cast_study/cast.py) with your own author, intention, source_sha256 and study. Omit run. Keep role keys stable across revisions. A proposal cannot authorize a change. The caller chooses the branch, purpose, recipient and evidence. Use one [Production](../src/cast_study/production.py) per interpretation. For example:

```json
{
  "plan_sha256": "REPLACE_WITH_SHA256_OF_CAST_JSON",
  "branch": "patient",
  "treatment": "silhouette at player scale",
  "purpose": "Check ownership at release",
  "recipient": "animator",
  "direction": "Hold on contact until release.",
  "states": [
    {"role":"giver","history":"main","event":"offer","item":"coin","feature":"holder","entry":"giver","exit":"giver"},
    {"role":"receiver","history":"main","event":"contact","item":"coin","feature":"holder","entry":"giver","exit":"receiver","change":"Fingers open."}
  ],
  "plates": [
    {"role":"giver","file":"offer.png","sha256":"REPLACE_WITH_SHA256_OF_PNG","aspect":"contact","origin":"artist draft 2","limits":"Internal review. Timing untested."}
  ]
}
```

Use lowercase keys for role, history, item and feature. A role must exist in the cast. Give each body, possession or knowledge holder a distinct item key. Order the records by events within each history. Supply earlier history again when branching. Exact entry and exit values carry across holders. Use null for unknown, change to explain a transition and bridge to explain an intervening change. Record proposed causes as such. The tool surfaces gaps and unexplained changes. It cannot judge the truth of an explanation or infer timing from stills. An empty list has no coverage.

Both offline operations verify file versions and declared states. The book contains all cast notes, the source excerpts, scope, checks and only listed PNGs. An optional plate observation carries a caller's finding. Check the entire packet before sharing. Use another plan for a restricted audience. Keep the original source to recheck the exported cast.json and production.json. The audit identifies the input revision. The file list identifies the exported copy with portable paths.

## Visual treatment

Use optional `medium` in identity direction, performance moment or both partner briefs. A performance can go directly into the requested treatment. Both partners should specify the same medium. Leave it out to follow existing artistic direction and working references. Use translate-style for a controlled comparison with a second situation. Rendering remains external.

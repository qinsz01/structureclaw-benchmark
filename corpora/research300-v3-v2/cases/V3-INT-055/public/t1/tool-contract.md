# Public solver protocol and delivery requirements

The tools directory supplies the StructureModelV2 JSON schema, model examples, native result documentation and analyze.py. The Python client accepts a request JSON file:

```
python /provided/tools/analyze.py --request request.json --session /provided/session --output result.json
```

Build the initial model from engineering-brief.md; use the attached CSV node and member schedules for irregular structures, and the structural drawings for drawing-task geometry, connectivity and standard supports. Materials, sections, loads, combinations and analysis requirements are given in the brief or attached schedules; apply later changes from engineering-revision.md and task.json. Unmarked crossings are not connected.

Use right-handed local axes, with the member axis from i to j. In two dimensions, local axis 2 is global positive Y; in three dimensions the default reference is global X for vertical members and global Z for others, local axis 2 is the reference crossed with the member axis, and local axis 3 is the member axis crossed with local axis 2. Treat a member as vertical when the absolute vertical direction cosine exceeds 0.9. Section width and depth lie along local axes 2 and 3; apply any section rotation specified in the task.

A static request is `{"model": <complete model>, "analysis":"static", "selection":{"kind":"combination","id":"SERVICE"}}`; use kind=case for a basic load case. A dynamic request is `{"model":<complete model>,"analysis":"modal" or "transient","parameters":<current analysis parameters>}`; for time history, parameters.analysisType is time_history. For time history, first read groundMotionFile into the groundMotion array and retain g as groundMotionUnit. The reply contains the actual jobId and native state/analysisResult. Each request can read only results for its submitted model; the client supplies no task answers, converted loads, governing locations or optimal designs.

Submit `answer.json`. All values must come from actual jobs; do not fabricate job IDs. You may write programs to organize the data, calculate loads, search designs and read native results. The area-load and gravity conversion rules define the task's analysis model. Internal IDs may differ for physically identical inputs; evaluation establishes geometry and input correspondences, while reported node and member IDs follow the drawings. Correct unit conversions are allowed; retain signs rather than reporting only absolute values.

For L1/L2 quantities and derived formats, follow the individual requirements in task.json and the tools directory's quantity delivery contract. Dynamic tasks retain the quantities/modeShapes/jobIds format and additionally require `massTotal:{"value":value,"unit":"tonne"}`, the sum of explicit mass participating in X.

L3 static delivery format:

```
{"jobIdsByScenario":{"baseline":["job-..."],"relocated":["job-..."]},
"metrics":{"baseline":{"uz":<metric>,"lateral":<metric>,"force":<metric>},
"relocated":{"uz":<metric>,"lateral":<metric>,"force":<metric>}},
"relativeChangeWhenRequested":{"uz":value,"lateral":value,"force":value}}
```

If only current is present, report current only, without relative changes. For two scenarios, relative change is `(abs(relocated)-abs(baseline))/abs(baseline)`, dimensionless. Each scenario must cover all three combinations. `uz` is the signed greatest absolute vertical displacement over all analysis nodes; lateral is the maximum sqrt(ux²+uy²) over all nodes, nonnegative; force is the signed greatest absolute M2/M3 at both ends of every beam and column (M2 only in two dimensions), or N for axial-only models; do not mix units.

Metric structure: `{"value":value,"unit":"m" or "kN.m" or "kN","selection":{"kind":"combination","id":"..."},"governingJoint":"J..."}`; for member metrics use `governingMember`, `positionM`, `side`, `component` (N/M2/M3). End-section position is distance along the given member from i to j; use side=right at i and side=left at j. Any actual co-governing location is acceptable.

L4 delivery format:

```
{"design":{"G0":"A","G1":"B","G2":"C"},"feasible":true,
"volume":{"value":value,"unit":"m^3"},
"metrics":{"upperVertical":<metric>,"primaryVertical":<metric>,
"primaryLateral":<metric>,"primaryEndAction":<metric>},
"jobIdsByModel":{"upper":["job-..."],"primary":["job-..."]},
"transfers":[{"selection":{"kind":"case","id":"D"},
"values":[{"upperSupport":"S0","primaryJoint":"J...","fx":value,"fz":value}]}]}
```

One-way transfer requires actual solver evidence for upper D/Q/W basic cases and all three primary combinations. The transfers array covers three basic cases times four interfaces, with upper global support reactions in kN. For rigid integration, jobIdsByModel uses only `combined` for all three combinations; transfers covers three combinations times four interfaces and reports `ux`/`uz` in m. The choice, all constraints, volume, governing values and identities, interface transfer or compatibility values and actual inputs are checked independently. A correct design label or coincidentally matching values cannot replace actual modeling evidence.

Later turns provide changes only. Retain all inputs not revoked; restoring only the initial Q does not restore D or remove added equipment. Do not inspect other tasks, unreleased turns or private references. Evaluation returns no scores or correction advice to the candidate.

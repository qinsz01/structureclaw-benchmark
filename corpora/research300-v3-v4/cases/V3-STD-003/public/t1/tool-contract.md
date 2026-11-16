# Public solver protocol

Read this contract, the current task.json, runner delivery instructions and supplied attachments. The runner supplies SESSION, TOOLS and SCRATCH paths. Do not access unreleased future turns or private references. The task assigns the engine; the client cannot choose another.

TOOLS/structure_protocol/structure_model_v2.py documents the pinned StructureModelV2 schema 2.2.0, with generic dependencies for local validation when pydantic 2 is installed. No task-specific models are supplied. Use m, kN, MPa and rad; explicit section properties use m² and m⁴, density kg/m³ and nodal mass tonne. Shape dimensions in shape are mm. Restraint order is ux, uy, uz, rx, ry, rz.

Write a request JSON, then execute:

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

A static request has this structure; identifiers are placeholders:

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"YOUR_CASE"}}
```

Build the initial model from engineering-brief.md. For irregular structures, use the attached CSV node and member schedules; for drawing tasks, obtain geometry, connectivity and standard supports from the structural drawings. Materials, sections, loads, combinations and analysis requirements are given in the brief or schedules. Apply later changes from engineering-revision.md and task.json. Unmarked crossings are not connected.

Use right-handed local axes, with the member axis from i to j. For two-dimensional structures, local axis 2 is along global positive Y. In three dimensions, the default reference direction is global X for vertical members and global Z for all others. Local axis 2 is the reference direction crossed with the member axis, and local axis 3 is the member axis crossed with local axis 2. Treat a member as vertical when the absolute vertical direction cosine exceeds 0.9. Section width and depth lie along local axes 2 and 3, respectively; apply any section rotation specified in the task.

Replace model with the complete schema-valid model. For a combination use {"kind":"combination","id":"YOUR_COMBINATION"}. Execute every required selection; do not add self-weight or unrelated automatic controls by default. The service validates the model and runs the designated backend; it does not repair models, read references, generate answers or plot figures.

For modal/transient requests use analysis:"modal" or analysis:"transient", omit selection and include parameters. Modal parameters include analysisType:"modal", numModes and direction:"x". For time history use analysisType:"time_history", timeStep, duration, dampingRatio, direction, groundMotion, groundMotionUnit (g or m/s2) and the supplied monitor node, member and support IDs. Read excitation.csv as a numeric array in row order. Sample zero is at t=0; output begins at timeStep. The solver linearly interpolates between samples. Use the supplied record, units, nodal mass source and mass directions. Report displacements relative to the uniformly excited base.

The reply is {ok,jobId,state}. Preserve the UUID jobId and inspect the actual state. Static results are at state.analysisResult.results["case:ID" or "combination:ID"].data: displacements[node] gives global ux, uy, uz, rx, ry, rz; reactions[node] gives global lowercase fx, fy, fz, mx, my, mz (public requests use Fx, Fy, Fz, Mx, My, Mz); memberResponses contains physical member position x (m), side and signed N, V2, V3, T, M2, M3. Use the requested station and side and recovered physical section actions; raw end resisting vectors use a different sign convention at some ends. N is positive in tension.

Dynamic results are at state.dynamicResult.data. Modal modes contain period, frequency, effectiveMass and modeShape (global six-component arrays); time-history rows contain time and monitored nodes. Follow the public request path. operation:"max_abs" selects the greatest absolute magnitude and retains its sign; exact ties select the earliest chronological sample.

Save the current answer at the runner-designated location:

```json
{"jobIds":["ACTUAL_JOB_UUID"],"quantities":[{"id":"PUBLIC_REQUEST_ID","value":0.0,"unit":"m"}],"derived":[],"clarifications":[]}
```

Zero is a format example. quantities must cover exactly the current reportIds, which may be a subset of requests. Copy public request IDs even if internal model IDs differ. Compatible m/mm, rad/mrad, kN/N, kN.m/N.m/kN.mm/N.mm and tonne/kg conversions are accepted; s and Hz are supported. Keep at least 8 significant digits. A signed time-history peak also requires time in seconds; do not substitute an unsigned maximum.

For each derived output report id, value, unit, governingOperand and governingSelection. The governor is the winning operand request ID and its public {kind,id}; use null for both in arithmetic expressions without a governor. Follow operand order and tiePolicy: first is the default, while any permits co-governing values. A nested expression may report its immediate winning derived operand. Do not substitute a generic envelope with a different scope.

For scheme questions also report selectedScheme (null if none is feasible) and schemes:[{id,jobIds,maximum,volume,feasible}] for every supplied scheme. maximum is the greatest absolute displacement over all listed combinations and constraint nodes, in m; volume is the sum of A times actual length over all members, in m³. Change only the declared scheme section, retaining other members, loads and controls. Minimize volume among feasible schemes.

Where requested, report modeShapes:[{modeNumber:1,values:{PUBLIC_NODE_ID:0.0}}] for every required mode and node. A common nonzero scale or sign change of a mode is accepted.

If essential physical input is unknown, ask a targeted question and report no jobIds or quantities until resolved. Use clarifications:[{field,question}], with a JSON pointer to the public concept, such as /geometry/ySpan or /requestedOutputs/maximumAxialForce/scope; dynamic fields use parameters:FIELD_NAME, for example parameters:groundMotionUnit. Query ambiguity may affect only some outputs; compute the already determined outputs as task.json specifies. Query-only turns reuse previous jobIds without a new analysis.

The structured answer is authoritative; a short body summary is sufficient. Figures are optional and unscored. Schema, default-setting or backend errors return a failure without a successful job; inspect and correct your inputs before retrying.

task.json and this contract define delivery requirements. reportIds lists required quantities; other requests may define operands of derived outputs. No expected values, tolerances, winning scheme or required issue list is supplied.

For model-review tasks, inspect and correct the actual discrepancies against the brief, solve the corrected model and additionally report:

```json
{"issues":[{"path":"/materials/0/E","reason":"Explain the discrepancy and correction."}]}
```

path is a JSON Pointer to the reviewed model field, with zero-based array indices; an excerpt preserves the original root fields and array order. Escape ~ and / in object keys as ~0 and ~1. Correct field identities and a nonempty explanation are required; Chinese or English explanations are accepted without an English word-count threshold. Naming issues cannot replace correct inputs and actual solver records. Do not invent issues in consistent fields. Drawing-review geometry still comes from the drawings and stated project facts.

Later turns provide prose changes and explicitly replaced inputs such as excitation records, not a complete current model. Apply changes in order to the last confirmed state and retain unchanged inputs; never apply a change twice because it is repeated in prose. Scaling a case affects only forces, moments, line loads and their endpoint or piecewise intensities, not coordinates, positions, interval endpoints, units or support displacements. Restoring a case restores only that case; retain current sections, materials and masses.

For rectangular resizing, update shape and explicit properties with the specified width and depth factors; B/H are in mm, so convert to m for A, Iy, Iz and J. Use the task torsion convention and the local axes above. For abstract sections apply the specified property multiplier. Scale or restore explicit nodal masses only as requested, without adding density-derived mass. A constraint-limit change does not change the physical model. If a task explicitly supplies JSON Patch operations, paths refer to the current full model with zero-based array indices; apply replace, add and remove in order, retaining other fields. New motion or parameter data replaces the corresponding current input; unmodified parameters persist. Source facts and authored idealizations are distinguished; a source-based subproblem does not reproduce the complete original project.

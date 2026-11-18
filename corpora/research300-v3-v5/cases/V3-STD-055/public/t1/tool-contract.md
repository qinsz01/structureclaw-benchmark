# Solver and reporting contract

Use the supplied StructureModelV2 schema 2.2.0. Coordinates are m; forces kN; moments kN.m; E/G and stress MPa; density kg/m³; node mass tonne; section shape dimensions mm; A m² and I/J m⁴. Global restraints follow ux, uy, uz, rx, ry, rz. Geometry, material and load inputs must represent the issued engineering conditions. Internal IDs may differ; reported identities use the public marks.

The runner supplies TOOLS, SESSION and SCRATCH. Replace the empty model below with your full model. Static selections use kind case or combination. Modal/transient requests use analysis modal or transient, omit selection and include the issued parameters. Read excitation.csv as the groundMotion array; its acceleration unit is g.

```sh
python3 TOOLS/analyze.py --request SCRATCH/request.json --session SESSION --output SCRATCH/reply.json
```

```json
{"model":{},"analysis":"static","selection":{"kind":"case","id":"D"}}
```

Each reply contains ok, jobId and state. Report the actual returned jobId. Static data is in state.analysisResult.results["case:ID" or "combination:ID"].data. displacements has global ux, uy, uz, rx, ry, rz; reactions has global lowercase fx, fy, fz, mx, my, mz. memberResponses gives signed physical section actions N, V2, V3, T, M2, M3 at x in metres with side. Raw end resisting vectors have a different face convention. Tension is positive N. Dynamic data is in state.dynamicResult.data. Preserve at least eight significant digits and the sign of each signed metric.

L3 static answers have jobIdsByScenario, metrics and, when requested, relativeChangeWhenRequested. Each scenario has uz, lateral and force metrics. uz is the signed maximum absolute global vertical displacement over all issued analysis nodes. lateral is the maximum norm of horizontal displacement (absolute X in a plane). force is the signed maximum absolute M2/M3 over every beam/column end (M2 in a plane); an axial-only structure uses N at every member end, in kN. Report value, unit, selection {kind,id} and governingJoint, or governingMember, positionM, side and component. The i-end cut has positionM 0 and side right; the j-end cut has the member length and side left. Any actually tied governor is accepted. Relative change is (abs(relocated)-abs(baseline))/abs(baseline). For a single current scenario, omit relative change.

L4 answers have design {G0,G1,G2,G3}, feasible, volume {value,unit:"m^3"}, metrics {upperVertical,primaryVertical,primaryLateral,primaryEndAction}, jobIdsByModel and transfers. Engineering metric definitions are in the brief and task.json metricScopes. Include scopeId for relative deflection, reference displacement and drift. Stress uses unit MPa and component elastic-normal-stress. One-way transfer evidence has upper D/Q/W cases and primary SERVICE/WIND/REVERSE combinations; jobIdsByModel has upper and primary. transfers contains one block per upper case and four unique {upperSupport,primaryJoint,fx,fz} rows in kN. Rigid assemblies use only combined, with all three combinations; transfers has four interface {upperSupport,primaryJoint,ux,uz} rows per combination, in m. No full enumeration is required in the answer.

Dynamic answers have jobIds and quantities, covering exactly reportIds. Each quantity has id, value and unit; a max_abs time-history result also has time in seconds. Exact peak ties use the earliest sample. Modal answers also have modeShapes, one record per mode {modeNumber,values}, where modeNumber starts at 1 and values maps public node marks to X amplitudes. Overall modal scale and sign are arbitrary. massTotal {value,unit:"tonne"} reports the sum of participating nodal mass. All required quantities, controls and physical inputs are checked against the protected native job. Solver results and final answers must never be fabricated.

Later turns change only their named inputs, in order. Retain all unretracted state. No private reference, unreleased turn or other case is available. Scores and corrections are not provided during the run.

# Research150 v3

Human-reading structural analysis and design corpus: 147 cases, 265 turns,
Chinese and English, with STD, MM and INT families. INT keeps a conversation
within a case. Every public turn consists of an engineering commission,
drawings and, where applicable, section schedules.

| Level | Definition | Cases | Turns |
| --- | --- | ---: | ---: |
| L1 | Elementary static members | 30 | 40 |
| L2 | More involved static systems and actions | 36 | 60 |
| L3 | Structural static, modal or transient analysis | 42 | 84 |
| L4 | Code-based section design with a certified cost bound | 39 | 81 |

Levels follow task content. Selection and quality exclusions precede candidate
results. Source reuse has priority; 22 L1/L2 structures are newly authored with
seed 20261121. Geometry and topology are unique across cases, including every
issued turn. Three intrinsically defective L4 cases were excluded without
replacement; every family/language cell retains its required minimum.

`manifest.json` binds every corpus input by SHA256. `catalogue.json` identifies
whole cases and their ordered public/private turns. Only `public` materials and
the uniform tools are issued to candidates. `private` holds canonical reference
inputs, answer quantities, design catalogues and certified cost bounds. Detailed
calculation traces, actual solver runs, model outputs and grading records are
retained separately on NAS and excluded from this corpus.

This is a locally prepared development edition. Formal qualification and a
switch of the benchmark's default entry are separate operations.

The steel-primary L4 commissions explicitly limit their listed section checks
to the issued permanent, live and wind actions. Earthquake actions and seismic
design are outside those commissions; the six concrete-primary L4 commissions
retain their stated frequent-earthquake checks and imposed boundary actions.
Geometry, actions, section alternatives, engineering checks and cost bounds
are unchanged from v1.

L3 static reports use the joints and physical member ends shown in the
drawings. L3 dynamics first lump mass at those physical ends and retain that
joint-mass distribution during numerical refinement; modal shapes use the
drawing joints. These clarifications preserve all original numerical inputs.

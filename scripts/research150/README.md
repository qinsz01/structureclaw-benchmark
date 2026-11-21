# Research150 preparation

The `corpus-150` branch starts at `corpus-v3-v6` commit
`ee42041e0458227f6168f5617a7a24a0e3a4fcbe`. The existing corpus and
grading versions remain immutable.

`preflight.py` audits actual source geometry independently of catalogue topology
fingerprints. It reads structural references, never candidate answers or grades.
Internal IDs, materials, sections and loads do not distinguish geometry. Node
coordinates and member endpoints do; duplicate members retain multiplicity.
Coordinates compare exactly without rounding. Supports and complete INT turn
sequences receive separate diagnostic counts. Static loading scenarios must have
identical geometry and supports before sharing one structural signature.

```sh
python3 -B -m scripts.research150.preflight \
  --source corpora/research300-v3-v5 \
  --pilot /path/to/registered-human-pilot/SAMPLE.json \
  --output /path/to/task-evidence/SOURCE-FEASIBILITY.json
python3 -B -m unittest scripts.research150.test_preflight -v
```

The output must be new and outside the repository's tracked content. It binds
the catalogue, manifest, pilot registration and all private inputs by SHA256.
The maximum matching checks family/language quotas while allowing each first-turn
geometry only once. Per-level feasibility does not assert global feasibility or
feasibility with the mandatory L4 sample.

The approved authoring workflow uses seed `20261121`. `select.py` first maximizes
reuse of source cases subject to global geometry uniqueness and the level ×
family × language quotas, then applies seeded priorities. The duplicate pilot
pair retains STD096 and excludes INT097. `author.py` fills only the authorized
L1/L2 source gaps, drawing same-cell templates and perturbing horizontal grid
intervals while preserving vertical dimensions, topology and level definition.
Templates with no horizontal extent are redrawn from the same seeded stream.
All new physical responses are recomputed independently. `audit.py` also checks
every turn against every other case and new structures against all source turns.

Levels describe the task: L1 elementary static members, L2 more involved static
systems and actions, L3 structural static/modal/transient analysis, and L4 actual
code-based section design with the human pilot's checks, action derivation,
at least one million alternatives and certified cost bound. Measured model
success never changes the selection or level.

`build.py`, `l4_public.py` and `engineering_drawing.py` issue engineering
commissions, dimensioned drawings and section schedules. `prepare.py` supports
detached, byte-bound preparation and resumption. `packet.py` exports public
materials only. `repair_supports.py` and `overlay_packet.py` issue a separately
bound public repair without changing physical references or prior packets.
`assemble.py` produces a staging edition; its `ready-only` option is for
maintainer acceptance batches, never for reducing candidate scope. It does not
publish a corpus or claim acceptance.

`filter_packet.py` applies recorded quality drops to a fresh packet and writes
`FILTER-COMPLETE.json` last. Coordinators must wait for this completion record;
an index or image inventory copied from the source can appear before filtering
finishes. `review_pack.py` prepares maintainer-only question and answer notes,
explicitly marking missing certificates. Those notes never enter public packets.

The quality amendment permits intrinsic-defect drops without replacements.
Record each reason before candidate calls. Retain at least 120 cases and,
in every family/language cell, at least 4 L1, 4 L2, 5 L3 and 5 L4 cases.
Runtime unavailability and model failures are not reasons to remove cases.

Before dispatch, every retained turn needs private self/equivalence/mutation
checks, actual native acceptance, maintainer and independent public review
(actual image inspection, with exact-SHA reuse only), and normative-source
binding. The frontier reference must match the issued base inputs exactly;
its minimum section is infeasible and its cost certificate is retained on NAS.
Set `SCLAW_V36_REFERENCE_PYTHON` to the bound maintainer interpreter before
running the C/M acceptance checker or scorer, and verify its runtime descriptor.
A missing interpreter rejects evidence; it must not be treated as a task defect.

The new v3.7 scorer and runner live beside immutable earlier versions in
`scripts/research300_v3`. Both `gpt-6.1-sol` and `gpt-6-luna` receive all retained
whole cases and turns, high reasoning, 1800 seconds, 128 native attempts and
200 tool calls per turn, with four model slots globally. Run the two collections
sequentially so their process-local semaphores cannot create eight slots.
The fixed CLI and code-mode host are SHA-checked before each dispatch.
INT keeps its thread within each case. `seal_research150_v37.py` verifies both
complete collections before opening inspection; the scorer requires that joint
gate. Scoring-only amendments regrade sealed evidence, while public-input repairs
require preregistered affected whole cases. No formal qualification or entry
switch is performed by this workflow. Keep all evidence and task authentication
copies outside tracked source, and delete authentication copies on exit.

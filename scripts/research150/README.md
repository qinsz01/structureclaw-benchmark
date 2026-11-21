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

Preparation is awaiting a user decision: the specified source pool contains
only 16 independent L1 geometries for 30 requested cases, and 31 L2 geometries
for 36 requested cases. The mandatory 18-case L4 pilot includes a duplicate pair.
No selection is frozen, corpus generated, or model invoked by this preflight.
Resolve source/quota/deduplication conflicts before registering a fixed seed and
selection, authoring problems, or making independent-reader/candidate calls.

## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

The structure is a 2-story space frame with uniform story height 3.6 m. Provide 2 spans of 6 m each along X, with gridlines 1–3. Provide 2 spans of 5 m each along Y, with gridlines A–C. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m.

At Level 2, retain gridlines 1–2/A–C; use the full grid at all other levels.

Provide columns on each retained column line in every story, and beams between adjacent grid intersections at each level; provide no beams at the column bases.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal). The i-end of each column is at the lower end.

Use node IDs n{Xindex}-{Yindex}-{level}; X and Y indices start at 0, and levels start at 0 at the column bases and increase by 1 upward.

Use member ID prefixes c, x and y for columns, X-direction beams and Y-direction beams, followed by Xindex-Yindex-level of the end with smaller grid indices; use the upper-end level for columns and the same grid indices as the node IDs.

## Materials and sections

Assign material M1 and section "edge column" to all columns at Level 1 excluding the Level 1 column at gridlines 2/B.

Assign material M1 and section B1 to all beams.

Assign material M1 and section C1 to all columns at Level 2 and the Level 1 column at gridlines 2/B.

Material M1 is steel: E = 200000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B1 is rectangular, with width × depth = 264 × 528 mm.

Section C1 is rectangular, with width × depth = 440 × 440 mm.

Section "edge column" has the properties of a 440 × 440 mm rectangle, with both second moments of area multiplied by 1.5.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to (all beams at Level 1): wz = -8 kN/m. Apply the following global uniform line load to (all beams at Level 2): wz = -6 kN/m.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

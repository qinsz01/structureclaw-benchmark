## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

A 2-storey space frame, with uniform storey height 3.6 m. In X: 2 spans of 6 m each, with gridlines 1~3; In Y: 1 spans of 5 m each, with gridlines A~B in order from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X and Y between adjacent grid intersections at every floor; provide no beams at the column bases.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal); The i-end of each column is at the lower end.

Use node IDs n{Xindex}-{Yindex}-{level}; X and Y indices start at 0, and levels start at 0 at the column bases and increase by 1 upward.

Use member ID prefixes c, x and y for columns, X-direction beams and Y-direction beams, followed by Xindex-Yindex-level of the end with smaller grid indices; use the upper-end level for columns and the same grid indices as the node IDs.

## Materials and sections

Assign material M2 and section C1 to all column members at Level 1.

Assign material M1 and section B1 to X-direction beams.

Assign material M1 and section B2 to Y-direction beams.

Assign material M1 and section C1 to all column members at Level 2.

Material M1 is C30 concrete: Young's modulus E (MPa) = 30000; Poisson's ratio ν = 0.2.

Material M2 is C40 concrete: Young's modulus E (MPa) = 32500; Poisson's ratio ν = 0.2.

Section B1 is rectangular, with width × depth = 360 × 720 mm.

Section B2 is rectangular, with width × depth = 360 × 840 mm.

Section C1 is rectangular, with width × depth = 600 × 600 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to X-direction beams, in the global coordinate system: wz = -30 kN/m.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

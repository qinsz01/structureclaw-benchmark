## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

A 1-storey space frame, with storey height 3.2 m. In X: 1 spans of 5 m each, with gridlines 1~2; In Y: 1 spans of 4 m each, with gridlines A~B in order from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X and Y between adjacent grid intersections at every floor; provide no beams at the column bases.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal); The i-end of each column is at the lower end.

Label the node at the base intersection of gridlines 1/A as J001; Label the node at the intersection of gridlines 2/A at Level 1 as J007; Label the node at the intersection of gridlines 2/B at Level 1 as J008; Label the Level 1 column at gridlines 1/A as M001; Label the Level 1 beam on gridline A, between gridlines 1~2 as M002.

## Materials and sections

Assign material S and section C to corner column.

Assign material S and section B to all beam members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B is rectangular, with width × depth = 160 × 280 mm.

Section C is rectangular, with width × depth = 220 × 360 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

Rotate the sections of the Level 1 beam on gridline A, between gridlines 1~2 by 90°, with the longer side horizontal.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -8 kN/m.

Load case Q is a live-load case.

Apply a uniform line load to X-direction beams, in the global coordinate system: wz = -5 kN/m.

Load case W is a wind-load case.

Apply a concentrated load to node the intersection of gridlines 1/A at Level 1, in the global coordinate system: Fx = 6 kN, Fy = 3 kN.

Apply a concentrated load to node the intersection of gridlines 1/B at Level 1, in the global coordinate system: Fx = 6 kN.

Apply a concentrated load to node J007, in the global coordinate system: Fx = 6 kN, Fy = 3 kN.

Apply a concentrated load to node J008, in the global coordinate system: Fx = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

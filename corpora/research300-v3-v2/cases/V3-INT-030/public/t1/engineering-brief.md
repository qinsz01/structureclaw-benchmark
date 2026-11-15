## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A 1-storey plane frame, with storey height 33.6 m. In X: 1 spans of 22 m each, with gridlines 1~2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

In span 1 from the left at Level 1, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end.

Label the node at the base intersection of gridlines 1 as J001; Label the node at the intersection of gridlines 2 at Level 1 as J004; Label the node at the point at elevation 33.6 m, X = 11 m as J005; Label the Level 1 column at gridlines 1 as M001; Label the Level 1 column at gridlines 2 as M002.

## Materials and sections

Assign material S and section C to corner column.

Assign material S and section B to all beam members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B is rectangular, with width × depth = 300 × 700 mm.

Section C is rectangular, with width × depth = 500 × 850 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -10.8 kN/m.

Load case Q is a live-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -6.75 kN/m.

Load case W is a wind-load case.

Apply a concentrated load to node J004, in the global coordinate system: Fx = 10 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

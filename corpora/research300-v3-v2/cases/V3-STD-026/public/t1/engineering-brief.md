## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A 1-storey plane frame, with storey height 3.2 m. In X: 1 spans of 5 m each, with gridlines 1~2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

In span 1 from the left at Level 1, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

Provide one truss member between the base intersection of gridlines 1 and the point at elevation 3.2 m, X = 2.5 m.

Provide one truss member between the base intersection of gridlines 2 and the point at elevation 3.2 m, X = 2.5 m.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end; The i-end of each truss member is at the lower end.

Label the node at the base intersection of gridlines 1 as J001; Label the node at the intersection of gridlines 2 at Level 1 as J004; Label the node at the point at elevation 3.2 m, X = 2.5 m as J005; Label the Level 1 column at gridlines 1 as M001; Label the Level 1 column at gridlines 2 as M002.

## Materials and sections

Assign material S and section C to corner column.

Assign material S and section B to all beam members.

Assign material S and section A to all truss member members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B is rectangular, with width × depth = 180 × 280 mm.

Section C is rectangular, with width × depth = 245 × 360 mm.

Section A is rectangular, with width × depth = 70 × 80 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -8 kN/m.

Load case Q is a live-load case.

Apply a uniform line load to beam members within X = 0~2.5 m, Z = 3.2 m, in the global coordinate system: wz = -5 kN/m.

Load case W is a wind-load case.

Apply a concentrated load to node the intersection of gridlines 1 at Level 1, in the global coordinate system: Fx = 6 kN.

Apply a concentrated load to node J004, in the global coordinate system: Fx = 6 kN.

Apply a concentrated load to node J005, in the global coordinate system: Fx = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A planar parallel-chord truss lies in Y = 0 m, with its lower chord at elevation 0 m and a depth of 2.4 m; it has 2 panels of 3 m, starting at X = 0 m. Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right and upper left.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Reverse the default i-end direction for these members: the truss member between the upper-chord node at the right end of panel 1 and the right lower-chord node.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

The truss member between the left lower-chord node and the left upper-chord node is M001; the truss member between the lower-chord node at the right end of panel 1 and the upper-chord node at the right end of panel 1 is M002.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 70 × 80 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

At the left lower-chord node, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At all nodes except the left lower-chord node and the right lower-chord node, restrain uy, rx, ry, rz; leave ux, uz free.

At the right lower-chord node, restrain uy, uz, rx, ry, rz; leave ux free.

## Loads and combinations

Load case D is a dead-load case.

Apply identical global point loads at the left upper-chord node and the right upper-chord node: Fz = -6 kN.

Apply the following global concentrated load to the upper-chord node at the right end of panel 1: Fz = -12 kN.

Load case Q is a live-load case.

Apply the following global concentrated load to the upper-chord node at the right end of panel 1: Fz = -8 kN.

Load case W is a wind-load case.

Apply the following global concentrated load to the right upper-chord node: Fx = 8 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

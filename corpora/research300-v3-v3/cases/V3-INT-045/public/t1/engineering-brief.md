## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

The structure is a 6-story plane frame with uniform story height 3.2 m. Provide a single 5 m span along X, with gridlines 1–2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

The diagonal positions (level, span counted from the left, and direction from lower to upper end) are: level 1, span 1, truss member rising toward the upper right; Level 2, span 1, truss member rising toward the upper right; Level 3, span 1, truss member rising toward the upper right; Level 4, span 1, truss member rising toward the upper right; Level 5, span 1, truss member rising toward the upper right; Level 6, span 1, truss member rising toward the upper right.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end. The i-end of each truss member is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members story by story from bottom to top; in each story number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right, then diagonals by increasing X of their lower ends; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 160 × 520 mm.

Section C is rectangular, with width × depth = 220 × 600 mm.

Section A is rectangular, with width × depth = 60 × 140 mm.

Rotate the sections of all beams at Level 1 by 90°, with the longer side horizontal.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3 m.

West zone (X = 0–2.15 m): D, Q and W area loads are 1.2, 2.8, 0.5 kN/m², respectively.

East zone (X = 2.15–5 m): D, Q and W area loads are 1.45, 4.2, 0.75 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = 13 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

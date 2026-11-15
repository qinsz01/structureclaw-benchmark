## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A 6-storey plane frame, with uniform storey height 3.2 m. In X: 1 spans of 5 m each, with gridlines 1~2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

The diagonal positions (level, span counted from the left, and direction from lower to upper end) are: Level 1, span 1, truss member; Level 2, span 1, truss member rising toward the upper right; Level 3, span 1, truss member rising toward the upper right; Level 4, span 1, truss member rising toward the upper right; Level 5, span 1, truss member rising toward the upper right; Level 6, span 1, truss member rising toward the upper right rising toward the upper right.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end; The i-end of each truss member is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members storey by storey from bottom to top; in each storey number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right, then diagonals by increasing X of their lower ends; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to corner column.

Assign material S and section B to all beam members.

Assign material S and section A to all truss member members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section B is rectangular, with width × depth = 160 × 520 mm.

Section C is rectangular, with width × depth = 220 × 600 mm.

Section A is rectangular, with width × depth = 60 × 140 mm.

Rotate the sections of all beam members at Level 1 by 90°, with the longer side horizontal.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3 m.

Load zone west zone: X from 0 m to 2.15 m, area pressures for D, Q and W are 1.2, 2.8, 0.5 kN/m², respectively.

Load zone east zone: X from 2.15 m to 5 m, area pressures for D, Q and W are 1.45, 4.2, 0.75 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = 13 kN and total Fy = 0 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

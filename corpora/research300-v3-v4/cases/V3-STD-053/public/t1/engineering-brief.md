## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

The structure is a 6-story space frame with uniform story height 3.2 m. Provide 2 spans of 5 m each along X, with gridlines 1–3. Provide 2 spans of 4 m each along Y, with gridlines A–C from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X and Y between adjacent grid intersections at every floor; provide no beams at the column bases.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal). The i-end of each column is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members by story from bottom to top; within each story visit grid intersections in increasing X and Y, numbering the column below, the beam toward positive X and the beam toward positive Y at each intersection; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 220 × 520 mm.

Section C is rectangular, with width × depth = 295 × 600 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The two plan boundaries in Y are -0.35, 8.35 m; strip boundaries lie midway between adjacent Y lines.

West zone (X = 0–4.3 m): D, Q and W area loads are 1.3, 3.4, 0.55 kN/m², respectively.

East zone (X = 4.3–10 m): D, Q and W area loads are 1.35, 4.8, 0.8 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z. Use kg/m³ for ρ and m² for A.

Distribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = 10 kN and total Fy = 7 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 5.8 m, the west-to-east pressure ratio is 2.1, and the total live load remains 365.226 kN. Keep D, W, self-weight and all other inputs unchanged.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

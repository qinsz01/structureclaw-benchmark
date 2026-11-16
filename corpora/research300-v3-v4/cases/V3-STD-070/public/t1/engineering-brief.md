## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A planar parallel-chord truss lies in Y = 0 m, with its lower chord at elevation 0 m and a depth of 2.4 m; it has 13 panels of 3 m, starting at X = 0 m. Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, and upper right.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

Reverse the default i-end direction for these members: M020, M026, M032, M038, M044, M050.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 100 × 140 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

At node J001, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At all nodes except J001, J027, restrain uy, rx, ry, rz; leave ux, uz free.

At node J027, restrain uy, uz, rx, ry, rz; leave ux free.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.8 m.

West zone (X = 0–16.77 m): D, Q and W area loads are 1.1, 3.6, 0.45 kN/m², respectively.

East zone (X = 16.77–39 m): D, Q and W area loads are 1.55, 5, 0.7 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = 8 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 24.18 m, the west-to-east pressure ratio is 1.8, and the total live load remains 651.7836 kN. Keep D, W, self-weight and all other inputs unchanged.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

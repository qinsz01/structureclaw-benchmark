## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A plane parallel-chord truss at Y = 0 m, with lower-chord elevation 0 m and depth 2.4 m; starting at X = 0 m, panel lengths are 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 m in order. Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right.

All members are of type truss member.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

Reverse the default i-end direction for these members: M020, M026, M032, M038, M044, M050.

## Materials and sections

Assign material S and section A to all members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section A is rectangular, with width × depth = 100 × 140 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at node J001.

Restrain uy, rx, ry, rz at node J002, node J003, node J004, node J005, node J006, node J007, node J008, node J009, node J010, node J011, node J012, node J013, node J014, node J015, node J016, node J017, node J018, node J019, node J020, node J021, node J022, node J023, node J024, node J025, node J026, node J028; leave all other degrees of freedom free.

Restrain uy, uz, rx, ry, rz at node J027; leave all other degrees of freedom free.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.8 m.

Load zone west zone: X from 0 m to 16.77 m, area pressures for D, Q and W are 1.1, 3.6, 0.45 kN/m², respectively.

Load zone east zone: X from 16.77 m to 39 m, area pressures for D, Q and W are 1.55, 5, 0.7 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = 8 kN and total Fy = 0 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 24.18 m, the west-to-east pressure ratio is 1.8, and the total live load remains 651.7836 kN. Keep D, W, self-weight and all other inputs unchanged.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

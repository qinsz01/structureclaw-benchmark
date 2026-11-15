## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

All members are of type truss member.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X. Only exceptional members have an i-to-j direction arrow in the drawings.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section A to all members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section A is rectangular, with width × depth = 60 × 120 mm.

## Supports and connections

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Truss members carry axial force only, in tension or compression.

Additionally restrain ry at node J002, J003, J004, J005, J006, J007, J008, J009, J010, J011, J012, J013, J014, J015, J016, J018; apply the preceding conventions to the other degrees of freedom.

Additionally restrain uz, ry at node J017; apply the preceding conventions to the other degrees of freedom.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.8 m.

Load zone west zone: X from 0 m to 10.32 m, area pressures for D, Q and W are 1.3, 2.8, 0.55 kN/m², respectively.

Load zone east zone: X from 10.32 m to 24 m, area pressures for D, Q and W are 1.35, 4.2, 0.8 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = 10 kN and total Fy = 0 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 13.92 m, the west-to-east pressure ratio is 2.1, and the total live load remains 328.1376 kN. Keep D, W, self-weight and all other inputs unchanged.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

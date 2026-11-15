## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

All members are of type truss member.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Assign material S and section A to all members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section A is rectangular, with width × depth = 80 × 110 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Truss members carry axial force only, in tension or compression.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.2 m.

Load zone west zone: X from 0 m to 1.72 m, area pressures for D, Q and W are 1.2, 3.2, 0.5 kN/m², respectively.

Load zone east zone: X from 1.72 m to 4 m, area pressures for D, Q and W are 1.45, 4.6, 0.75 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = 13 kN and total Fy = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 2.4 m, the west-to-east pressure ratio is 1.95, and the total live load remains 51.1744 kN. Keep D, W, self-weight and all other inputs unchanged.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

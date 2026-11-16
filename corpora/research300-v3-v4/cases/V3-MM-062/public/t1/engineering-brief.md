## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. Analyze the structure in three dimensions.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X. Only exceptional members have an i-to-j direction arrow in the drawings.

Call the lower-left, lower-right and upper plan corners A, B and C; number nodes by elevation from bottom to top and in A, B, C order at each level, consecutively from J001, retaining the digit count.

Number members by story from bottom to top, visiting sides A–B, B–C and C–A in each story; on each side number the top horizontal member, the vertical at the first corner, and the diagonal from the first corner's lower end to the second corner's upper end, then the other crossing diagonal; start at M001 and retain the digit count.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 80 × 130 mm.

## Supports and connections

Truss members carry axial force only, in tension or compression.

Additionally restrain rx, ry, rz at nodes without support symbols.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.8 m.

West zone (X = 0–1.72 m): D, Q and W area loads are 1.4, 3.2, 0.6 kN/m², respectively.

East zone (X = 1.72–4 m): D, Q and W area loads are 1.55, 4.6, 0.85 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = 15 kN and total Fy = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Scenario relocated changes only Q: the boundary is X = 2.48 m, the west-to-east pressure ratio is 2.25, and the total live load remains 60.7696 kN. Keep D, W, self-weight and all other inputs unchanged.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). For each scenario, report the governing displacement and internal-force metrics over the whole structure and their locations; report relative changes where requested.

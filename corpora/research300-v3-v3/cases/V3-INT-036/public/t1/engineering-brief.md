## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

The structure is a 4-story plane frame with uniform story height 3.2 m. Provide a single 5 m span along X, with gridlines 1–2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

Extend the rightmost roof beam 2.2 m to the right as a cantilever, retaining a node at the tip.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining cantilever tips in the same order; start at J001, increment by 1 and retain the prefix and digit count.

The Level 1 column at gridline 1 is M001.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 240 × 400 mm.

Section C is rectangular, with width × depth = 320 × 480 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3.6 m.

West zone (X = 0–3.096 m): D, Q and W area loads are 1.3, 3.6, 0.55 kN/m², respectively.

East zone (X = 3.096–7.2 m): D, Q and W area loads are 1.35, 5, 0.8 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z. Use kg/m³ for ρ and m² for A.

Distribute the W horizontal force equally among all nodes at the greatest Z among the roof-strip endpoints, with total Fx = 14 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

## Analysis

Use linear elastic small-displacement analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Lump masses at nodes and include only the X direction.

Calculate mass by dividing the gravity load D + 0.3×Q by g. Allocate half the mass from beam and column self-weight to each end; exclude nodes restrained in X from the participating mass, and do not generate additional mass automatically from material density.

Perform a time-history analysis with a time step of 0.01 s, a duration of 1.2 s and a damping ratio of 0.04. Ground acceleration is in g. Monitor nodes J003, J004, J005, J006, J007, J008, J009, J010, J011. Monitor member M001. Monitor support nodes J001, J002. Ground motion is provided in excitation.csv.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the total participating mass.

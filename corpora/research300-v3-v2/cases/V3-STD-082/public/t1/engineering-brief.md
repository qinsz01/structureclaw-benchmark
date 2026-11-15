## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

The structure lies in the X-Z plane.

### primary structure

A plane parallel-chord truss at Y = 0 m, with lower-chord elevation 0 m and depth 2.4 m; starting at X = 0 m, panel lengths are 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 m in order.

Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left.

All members are of type truss member.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

Reverse the default i-end direction for these members: M019, M025, M031, M037, M043, M049.

### upper beam

A continuous beam along X, 3 spans of 12 m, divide each span into 4 equal segments; left end at X = 0 m, Y = 0 m, Elev. 2.4 m each.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are of type beam.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Assign material S and section A to all members.

Section A is rectangular, with width × depth = 70 × 140 mm.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" is rectangular, with width × depth = 110 × 375 mm.

Section "middle span" is rectangular, with width × depth = 110 × 375 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-end connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at node J001.

Restrain uy, rx, ry, rz at node J002, node J003, node J004, node J005, node J006, node J007, node J008, node J009, node J010, node J011, node J012, node J013, node J014, node J015, node J016, node J017, node J018, node J019, node J020, node J021, node J022, node J023, node J024, node J026; leave all other degrees of freedom free.

Restrain uy, uz, rx, ry, rz at node J025; leave all other degrees of freedom free.

Provide pinned supports at node S0.

Provide vertical rollers at node S1, node S2, node S3.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the shown supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J010; S2 corresponds to J018; S3 corresponds to J026.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 15.48 m, width 2.6 m, area pressures for D, Q and W are 0.9, 3, 0.6 kN/m², respectively.

east zone: X from 15.48 m to 36 m, width 3.15 m, area pressures for D, Q and W are 1.2, 4.25, 0.7 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam self-weight as a uniform line load ρAg/1000 in global -Z; Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 24.12 m, with Fx = 12.4 kN and Fy = 0 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary member end sections, and report the governing locations. Compare N for primary members; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

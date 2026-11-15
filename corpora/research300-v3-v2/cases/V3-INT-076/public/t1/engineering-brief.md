## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

The structure lies in the X-Z plane.

### primary structure

A 6-storey plane frame, with uniform storey height 3.2 m.

In X: 2 spans of 5 m each, with gridlines 1~3 from left to right.

The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m.

Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

In span 1 from the left at Level 1, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 2, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 1 from the left at Level 3, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 4, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 1 from the left at Level 5, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 6, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

Provide one truss member between the base intersection of gridlines 1 and the point at elevation 3.2 m, X = 2.5 m.

Provide one truss member between the base intersection of gridlines 2 and the point at elevation 3.2 m, X = 2.5 m.

Provide one truss member between the intersection of gridlines 2 at Level 1 and the point at elevation 6.4 m, X = 7.5 m.

Provide one truss member between the intersection of gridlines 3 at Level 1 and the point at elevation 6.4 m, X = 7.5 m.

Provide one truss member between the intersection of gridlines 1 at Level 2 and the point at elevation 9.6 m, X = 2.5 m.

Provide one truss member between the intersection of gridlines 2 at Level 2 and the point at elevation 9.6 m, X = 2.5 m.

Provide one truss member between the intersection of gridlines 2 at Level 3 and the point at elevation 12.8 m, X = 7.5 m.

Provide one truss member between the intersection of gridlines 3 at Level 3 and the point at elevation 12.8 m, X = 7.5 m.

Provide one truss member between the intersection of gridlines 1 at Level 4 and the point at elevation 16 m, X = 2.5 m.

Provide one truss member between the intersection of gridlines 2 at Level 4 and the point at elevation 16 m, X = 2.5 m.

Provide one truss member between the intersection of gridlines 2 at Level 5 and the point at elevation 19.2 m, X = 7.5 m.

Provide one truss member between the intersection of gridlines 3 at Level 5 and the point at elevation 19.2 m, X = 7.5 m.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end; The i-end of each truss member is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining beam division points and cantilever tips in the same order; start at J001, increment by 1 and retain the prefix and digit count.

Number members storey by storey from bottom to top; in each storey number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right, then diagonals by increasing X of their lower ends; start at M001, increment by 1 and retain the prefix and digit count.

### upper beam

All members are of type beam.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Assign material S and section C to all column members.

Assign material S and section B to all beam members.

Assign material S and section A to all truss member members.

Section B is rectangular, with width × depth = 220 × 520 mm.

Section C is rectangular, with width × depth = 295 × 600 mm.

Section A is rectangular, with width × depth = 90 × 140 mm.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" is rectangular, with width × depth = 100 × 156 mm.

Section "middle span" is rectangular, with width × depth = 100 × 156 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

Restrain uy, rx and rz at every node; use the node schedule for in-plane restraints.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the shown supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J019; S1 corresponds to J026; S2 corresponds to J027; S3 corresponds to J021.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 4.3 m, width 3 m, area pressures for D, Q and W are 0.8, 3.4, 0.55 kN/m², respectively.

east zone: X from 4.3 m to 10 m, width 3.45 m, area pressures for D, Q and W are 1.1, 4, 0.65 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 6.7 m, with Fx = 11.2 kN and Fy = 0 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

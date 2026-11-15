## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

The structure lies in the X-Z plane.

### primary structure

A 4-storey plane frame, with uniform storey height 3 m.

In X: 2 spans of 9 m each, with gridlines 1~3 from left to right.

The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m.

Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

In span 1 from the left at Level 1, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 1, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 1 from the left at Level 2, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 2, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 1 from the left at Level 3, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 3, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 1 from the left at Level 4, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

In span 2 from the left at Level 4, retain a node at 0.5 times the span length from the left column, dividing the beam continuously at that point.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining beam division points and cantilever tips in the same order; start at J001, increment by 1 and retain the prefix and digit count.

Number columns first, then beams; within each type, order by storey from bottom to top, then by starting-end X and Y and finishing-end X and Y (take the end with smaller elevation, X and Y as the starting end); start at M001, increment by 1 and retain the prefix and digit count.

### upper beam

All members are of type beam.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Assign material S and section C to all column members.

Assign material S and section B to all beam members.

Material S is concrete: Young's modulus E (MPa) = 30000; Poisson's ratio ν = 0.2; density ρ (kg/m³) = 2500.

Section B is rectangular, with width × depth = 300 × 600 mm.

Section C is rectangular, with width × depth = 500 × 600 mm.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section "outer span" is rectangular, with width × depth = 100 × 281 mm.

Section "middle span" is rectangular, with width × depth = 100 × 281 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Provide fixed supports at all base nodes.

Restrain uy, rx and rz at every node; use the node schedule for in-plane restraints.

Use rigid connections at all four interfaces, with compatible displacements and rotations. Combine the upper and primary structures in one model, merging each node pair listed below while retaining all other nodes independently. Place the upper structure in the common Y plane of the four primary interfaces, using the upper grid for X and Z positions. When the plane upper structure joins a space primary structure, leave all six degrees of freedom free at its internal nodes. The upper interfaces are not ground supports; retain only the primary structure's original ground supports. For a two-dimensional primary structure, release ry at interfaces joining upper beams if it was restrained at axial-only nodes to eliminate zero-stiffness degrees of freedom; retain all other primary restraints. Use P- and U- prefixes to distinguish primary and upper nodes if needed; retain the P- name at merged interfaces. Include self-weight once in D after merging; apply all area loads directly to the upper structure, without reapplying separate support reactions. Solve all three combinations and report ux and uz at the four shared interfaces in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J013; S1 corresponds to J022; S2 corresponds to J023; S3 corresponds to J015.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 7.74 m, width 2.4 m, area pressures for D, Q and W are 0.8, 2.8, 0.55 kN/m², respectively.

east zone: X from 7.74 m to 18 m, width 3 m, area pressures for D, Q and W are 1.1, 4, 0.65 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 12.06 m, with Fx = 11.2 kN and Fy = 0 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

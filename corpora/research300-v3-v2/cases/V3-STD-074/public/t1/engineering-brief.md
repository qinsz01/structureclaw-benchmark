## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

The structure lies in the X-Z plane.

### primary structure

A 4-storey plane frame, with uniform storey height 3.2 m.

In X: 3 spans of 5 m each, with gridlines 1~4 from left to right.

The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m.

Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

The diagonal positions (level, span counted from the left, and direction from lower to upper end) are: Level 1, span 1, truss member; Level 2, span 2, truss member rising toward the upper right; Level 3, span 3, truss member rising toward the upper right; Level 4, span 1, truss member rising toward the upper right rising toward the upper right.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end; The i-end of each truss member is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members by storey from bottom to top; within each storey number columns, then beams, then truss members, and within each type by lower-end X and Y, then upper-end X and Y (for equal elevations, use the end with smaller X and Y as the starting end); start at M001, increment by 1 and retain the prefix and digit count.

### upper beam

A continuous beam along X, 3 spans of 5 m, divide each span into 4 equal segments; left end at X = 0 m, Y = 0 m, Elev. 12.8 m each.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are of type beam.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Assign material S and section C to all column members.

Assign material S and section B to all beam members.

Assign material S and section A to all truss member members.

Section B is rectangular, with width × depth = 200 × 440 mm.

Section C is rectangular, with width × depth = 270 × 520 mm.

Section A is rectangular, with width × depth = 80 × 120 mm.

Rotate the sections of the Level 1 beam between gridlines 1~2 by 90°, with the longer side horizontal.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" is rectangular, with width × depth = 110 × 156 mm.

Section "middle span" is rectangular, with width × depth = 110 × 156 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

Provide pinned supports at node S0.

Provide vertical rollers at node S1, node S2, node S3.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the shown supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J017; S1 corresponds to J018; S2 corresponds to J019; S3 corresponds to J020.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 6.45 m, width 2.8 m, area pressures for D, Q and W are 0.9, 3.2, 0.6 kN/m², respectively.

east zone: X from 6.45 m to 15 m, width 3.3 m, area pressures for D, Q and W are 1.2, 4.25, 0.7 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 10.05 m, with Fx = 19.6 kN and Fy = 0 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

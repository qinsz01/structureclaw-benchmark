## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

### primary structure

Analyze the structure in three dimensions.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

### upper beam

The structure lies in the X-Z plane.

A continuous beam along X, span lengths of 7.5, 5, 7.5 m, in order, divide each span into 4 equal segments; the left end is at X = 0 m, Y = 0 m, elevation 2.5 m.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are of type beam.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Assign material S and section C to corner column.

Assign material S and section A to all truss member members.

Assign material S and section B to all beam members.

Section B is rectangular, with width × depth = 120 × 240 mm.

Section C is rectangular, with width × depth = 180 × 300 mm.

Section A is rectangular, with width × depth = 60 × 80 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" is rectangular, with width × depth = 120 × 234 mm.

Section "middle span" is rectangular, with width × depth = 120 × 234 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Provide pinned supports at node S0.

Provide vertical rollers at node S1, node S2, node S3.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the shown supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J003; S1 corresponds to J012; S2 corresponds to J018; S3 corresponds to J027.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 8.6 m, width 2.8 m, area pressures for D, Q and W are 1, 3.2, 0.55 kN/m², respectively.

east zone: X from 8.6 m to 20 m, width 3.3 m, area pressures for D, Q and W are 1.1, 4.5, 0.75 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 13.4 m, with Fx = 11.2 kN and Fy = 8.1 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Do not use rigid diaphragms.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

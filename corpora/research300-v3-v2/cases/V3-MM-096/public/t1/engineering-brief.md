## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m.

The structure lies in the X-Z plane.

### primary structure

Vertical members starting at the lowest elevation are columns; all other members are truss members.

The i-end of each column is at the lower end; The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Only exceptional members have an i-to-j direction arrow in the drawings.

Number axial-member end nodes by increasing X, elevation and Y, then number the remaining nodes in the same order; start at J001, increment by 1 and retain the prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; finally number columns from left to right; start at M001, increment by 1 and retain the prefix and digit count.

### upper beam

All members are of type beam.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Assign material S and section A to all truss member members.

Assign material S and section C to corner column.

Material S is concrete: Young's modulus E (MPa) = 30000; Poisson's ratio ν = 0.2; density ρ (kg/m³) = 2500.

Section C is rectangular, with width × depth = 500 × 650 mm.

Section A is rectangular, with width × depth = 90 × 110 mm.

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section "outer span" is rectangular, with width × depth = 130 × 188 mm.

Section "middle span" is rectangular, with width × depth = 130 × 188 mm.

The upper beam's outer-span section, "outer span", is group G0, its middle-span section, "middle span", is group G1, and all primary sections form group G2. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Truss members carry axial force only, in tension or compression.

Additionally restrain ry at unsupported nodes connected only to axial members; apply the preceding conventions to the other degrees of freedom.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the shown supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J006; S2 corresponds to J010; S3 corresponds to J014.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

west zone: X from 0 m to 7.74 m, width 3 m, area pressures for D, Q and W are 1.1, 3.4, 0.55 kN/m², respectively.

east zone: X from 7.74 m to 18 m, width 3.45 m, area pressures for D, Q and W are 1.1, 4.75, 0.8 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 12.06 m, with Fx = 14.8 kN and Fy = 0 kN; distribute it between the two adjacent interfaces using linear distance weights, preserving the resultant and first moment.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary column end sections, and report the governing locations. Compare M2 and M3 at primary column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

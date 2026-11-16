## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m.

### Primary structure

The structure lies in the X-Z plane.

Vertical members starting at the lowest elevation are columns; all other members are truss members.

The i-end of each column is at the lower end. The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Only exceptional members have an i-to-j direction arrow in the drawings.

Number axial-member end nodes by increasing X, elevation and Y, then number the remaining nodes in the same order; start at J001, increment by 1 and retain the prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; finally number columns from left to right; start at M001, increment by 1 and retain the prefix and digit count.

### Upper beam

The upper beam lies in the X-Z plane.

All members are beams.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Design group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

### Primary structure

Assign material S and section A to all truss members.

Assign material S and section C to all columns.

Material S is concrete: E = 30000 MPa, ν = 0.2, ρ = 2500 kg/m³.

Section C is rectangular, with width × depth = 500 × 650 mm.

Section A is rectangular, with width × depth = 90 × 110 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section "outer span" and section "middle span" are rectangular, with width × depth = 130 × 188 mm.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the specified supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J006; S2 corresponds to J010; S3 corresponds to J014.

### Primary structure

Truss members carry axial force only, in tension or compression.

Additionally restrain ry at unsupported nodes connected only to axial members.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

### Upper beam

The drawing symbol denotes a vertically supported, horizontally sliding support (Restrain uy, uz, rx, rz; leave ux, ry free).

The drawing symbol denotes a pinned support (Restrain ux, uy, uz, rx, rz; leave ry free).

## Loads and combinations

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Take gravitational acceleration as 9.80665 m/s².

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

In case W, apply an additional equipment force Fx = 14.8 kN to the primary structure at X = 12.06 m; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports) to preserve the resultant and first moment.

### Upper beam

D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

Tributary-width zone (X = 0–7.74 m): width in Y = 3 m.

Tributary-width zone (X = 7.74–18 m): width in Y = 3.45 m.

The tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow.

West zone (X = 0–7.74 m): D, Q and W area loads are 1.1, 3.4, 0.55 kN/m², respectively.

East zone (X = 7.74–18 m): D, Q and W area loads are 1.1, 4.75, 0.8 kN/m², respectively.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary column end sections, and report the governing locations. Compare M2 and M3 at primary column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

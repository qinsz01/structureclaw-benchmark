## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

### Primary structure

Analyze the structure in three dimensions.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

### Upper beam

The upper beam lies in the X-Z plane.

A continuous beam along X has spans of 7.5, 5, 7.5 m, from left to right. Divide each span into 4 equal segments. Its left end is at X = 0 m, Y = 0 m, elevation 2.5 m.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are beams.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

Design group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

### Primary structure

Assign material S and section C to all columns.

Assign material S and section A to all truss members.

Assign material S and section B to all beams.

Section B is rectangular, with width × depth = 120 × 240 mm.

Section C is rectangular, with width × depth = 180 × 300 mm.

Section A is rectangular, with width × depth = 60 × 80 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 120 × 234 mm.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the specified supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J003; S1 corresponds to J012; S2 corresponds to J018; S3 corresponds to J027.

### Primary structure

Truss members carry axial force only, in tension or compression.

### Upper beam

Restrain uy, rx and rz at every upper-beam node; apply the in-plane restraints specified below.

At node S0, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At nodes S1, S2, S3, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Loads and combinations

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Take gravitational acceleration as 9.80665 m/s².

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

The primary structure also carries an independent equipment force in case W at X = 13.4 m, with Fx = 11.2 kN and Fy = 8.1 kN; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports), preserving the resultant and first moment.

### Upper beam

D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

Tributary-width zone (X = 0–8.6 m): width in Y = 2.8 m.

Tributary-width zone (X = 8.6–20 m): width in Y = 3.3 m.

The tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow.

West zone (X = 0–8.6 m): D, Q and W area loads are 1, 3.2, 0.55 kN/m², respectively.

East zone (X = 8.6–20 m): D, Q and W area loads are 1.1, 4.5, 0.75 kN/m², respectively.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

### Primary structure

Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

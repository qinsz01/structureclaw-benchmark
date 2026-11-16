## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m.

### Primary structure

Analyze the structure in three dimensions.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal). The i-end of each column is at the lower end.

### Upper beam

The upper beam lies in the X-Z plane.

All members are beams.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

Design group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

### Primary structure

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Section B is rectangular, with width × depth = 240 × 560 mm.

Section C is rectangular, with width × depth = 360 × 600 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 120 × 241 mm.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Use rigid connections at all four interfaces, with compatible displacements and rotations. Combine the upper and primary structures in one model, merging each node pair listed below while retaining all other nodes independently. Place the upper structure in the common Y plane of the four primary interfaces, using the upper grid for X and Z positions. When the plane upper structure joins a space primary structure, leave all six degrees of freedom free at its internal nodes. The upper interfaces are not ground supports; retain only the primary structure's original ground supports. Use P- and U- prefixes to distinguish primary and upper nodes if needed; retain the P- name at merged interfaces. Include self-weight once in D after merging; apply all area loads directly to the upper structure, without reapplying separate support reactions. Solve all three combinations and report ux and uz at the four shared interfaces in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J013; S2 corresponds to J014; S3 corresponds to J006.

### Primary structure

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

### Upper beam

Restrain uy, rx and rz at every upper-beam node; use the supports shown for in-plane restraints.

## Loads and combinations

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Take gravitational acceleration as 9.80665 m/s².

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z. Use kg/m³ for ρ and m² for A.

The primary structure also carries an independent equipment force in case W at X = 10.318 m, with Fx = 12.4 kN and Fy = 7.4 kN; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports), preserving the resultant and first moment.

### Upper beam

Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Define the load zones by their X ranges.

Tributary-width zone (X = 0–6.622 m): width in Y = 3.2 m.

Tributary-width zone (X = 6.622–15.4 m): width in Y = 3.6 m.

The tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow.

West zone (X = 0–6.622 m): D, Q and W area loads are 1, 3.6, 0.6 kN/m², respectively.

East zone (X = 6.622–15.4 m): D, Q and W area loads are 1.2, 4.5, 0.75 kN/m², respectively.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

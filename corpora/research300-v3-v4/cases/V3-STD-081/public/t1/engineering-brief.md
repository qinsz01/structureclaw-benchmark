## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

### Primary structure

The structure lies in the X-Z plane.

A planar parallel-chord truss lies in Y = 0 m, with its lower chord at elevation 0 m and a depth of 2.4 m; it has 11 panels of 3 m, starting at X = 0 m.

Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, and upper right.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

Reverse the default i-end direction for these members: M018, M024, M030, M036, M042.

### Upper beam

The upper beam lies in the X-Z plane.

A continuous beam along X has spans of 12, 9, 12 m, from left to right. Divide each span into 4 equal segments. Its left end is at X = 0 m, Y = 0 m, elevation 2.4 m.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are beams.

The i-end of each beam is at the left end.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Design group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

### Primary structure

Assign material S and section A to all truss members.

Section A is rectangular, with width × depth = 90 × 130 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 120 × 375 mm.

## Supports and connections

Beam-end connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the specified supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J010; S2 corresponds to J016; S3 corresponds to J024.

### Primary structure

Truss members carry axial force only, in tension or compression.

At node J001, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At all nodes except J001, J023, restrain uy, rx, ry, rz; leave ux, uz free.

At node J023, restrain uy, uz, rx, ry, rz; leave ux free.

### Upper beam

At node S0, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At nodes S1, S2, S3, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Loads and combinations

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Take gravitational acceleration as 9.80665 m/s².

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam self-weight as a uniform line load ρAg/1000 in global -Z. Allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

In case W, apply an additional equipment force Fx = 19.6 kN to the primary structure at X = 22.11 m; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports) to preserve the resultant and first moment.

### Upper beam

D and Q are downward area loads per unit horizontal projected area (global -Z); W is an upward area load per unit horizontal area. Define the load zones by their X ranges.

Tributary-width zone (X = 0–14.19 m): width in Y = 3 m.

Tributary-width zone (X = 14.19–33 m): width in Y = 3.45 m.

The tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow.

West zone (X = 0–14.19 m): D, Q and W area loads are 1, 3.4, 0.6 kN/m², respectively.

East zone (X = 14.19–33 m): D, Q and W area loads are 1.2, 4.5, 0.75 kN/m², respectively.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary member end sections, and report the governing locations. Compare N for primary members; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

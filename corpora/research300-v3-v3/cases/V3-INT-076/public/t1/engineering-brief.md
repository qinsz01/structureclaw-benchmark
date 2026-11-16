## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

### Primary structure

The structure lies in the X-Z plane.

The structure is a 6-story plane frame with uniform story height 3.2 m.

Provide 2 spans of 5 m each along X, with gridlines 1–3 from left to right.

The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m.

Provide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

Retain a node at midspan of span 1 from the left at Level 1; the beam remains continuous at this node.

Retain a node at midspan of span 2 from the left at Level 2; the beam remains continuous at this node.

Retain a node at midspan of span 1 from the left at Level 3; the beam remains continuous at this node.

Retain a node at midspan of span 2 from the left at Level 4; the beam remains continuous at this node.

Retain a node at midspan of span 1 from the left at Level 5; the beam remains continuous at this node.

Retain a node at midspan of span 2 from the left at Level 6; the beam remains continuous at this node.

Provide one truss member between the base node on gridline 1 and midspan of the Level 1 beam between gridlines 1–2.

Provide one truss member between the base node on gridline 2 and midspan of the Level 1 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 1 and midspan of the Level 2 beam between gridlines 2–3.

Provide one truss member between the node on gridline 3 at Level 1 and midspan of the Level 2 beam between gridlines 2–3.

Provide one truss member between the node on gridline 1 at Level 2 and midspan of the Level 3 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 2 and midspan of the Level 3 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 3 and midspan of the Level 4 beam between gridlines 2–3.

Provide one truss member between the node on gridline 3 at Level 3 and midspan of the Level 4 beam between gridlines 2–3.

Provide one truss member between the node on gridline 1 at Level 4 and midspan of the Level 5 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 4 and midspan of the Level 5 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 5 and midspan of the Level 6 beam between gridlines 2–3.

Provide one truss member between the node on gridline 3 at Level 5 and midspan of the Level 6 beam between gridlines 2–3.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end. The i-end of each truss member is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining beam division points in the same order; start at J001, increment by 1 and retain the prefix and digit count.

Number members story by story from bottom to top; in each story number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right, then diagonals by increasing X of their lower ends; start at M001, increment by 1 and retain the prefix and digit count.

### Upper beam

The upper beam lies in the X-Z plane.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Design group G0 comprises the upper beam's outer spans (section "outer span"), G1 its middle span (section "middle span"), and G2 all primary sections. Independently select A, B or C from design-options.csv for each group. Multiply nominal widths and depths by the corresponding factors, round in m to 6 decimal places, convert the section dimensions, and recalculate A, Iy, Iz and J using the rectangular-section formulas; retain materials and coordinates.

### Primary structure

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Assign material S and section A to all truss members.

Section B is rectangular, with width × depth = 220 × 520 mm.

Section C is rectangular, with width × depth = 295 × 600 mm.

Section A is rectangular, with width × depth = 90 × 140 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 100 × 156 mm.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

Use one-way load transfer. Solve the upper structure separately for D, Q and W using the specified supports; negate the global Fx and Fz reactions at its four supports and apply them to the corresponding primary nodes listed below. Transfer each case separately and retain the primary structure's own loads; primary deformation does not feed back to the upper structure. Upper combination responses may be obtained by linear superposition of basic cases; solve all combinations for the primary structure. Do not apply upper support reactions without negating them, or convert the transferred loads from area pressures again. Report the upper support reactions in transfers.

The upper supports correspond to primary nodes as follows: S0 corresponds to J019; S1 corresponds to J026; S2 corresponds to J027; S3 corresponds to J021.

### Primary structure

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

### Upper beam

Restrain uy, rx and rz at every node; use the node schedule for in-plane restraints.

## Loads and combinations

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Take gravitational acceleration as 9.80665 m/s².

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

In case W, apply an additional equipment force Fx = 11.2 kN to the primary structure at X = 6.7 m; distribute it by linear distance weights to the nearest transfer node on each side of the equipment-force position (the primary nodes corresponding to the upper supports) to preserve the resultant and first moment.

### Upper beam

Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Define the load zones by their X ranges.

Tributary-width zone (X = 0–4.3 m): width in Y = 3 m.

Tributary-width zone (X = 4.3–10 m): width in Y = 3.45 m.

The tributary-width boundaries and Q-pressure boundary are independent; the initial D, Q and W pressure zones follow.

West zone (X = 0–4.3 m): D, Q and W area loads are 0.8, 3.4, 0.55 kN/m², respectively.

East zone (X = 4.3–10 m): D, Q and W area loads are 1.1, 4, 0.65 kN/m², respectively.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Calculate the three specified combinations, check every analysis node and all primary beam and column end sections, and report the governing locations. Compare M2 and M3 at primary beam and column ends; use √(ux²+uy²) as the lateral displacement metric. Satisfy all constraints and choose the feasible design with the smallest total volume. If no design is feasible, choose the design with the smallest maximum constraint utilization. Any equally optimal design is acceptable. Submit only the final design and its solver records; complete models for every trial design are not required.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the final design, feasibility, total volume, governing metrics and locations, interface forces or displacements, and solver records for each model; limits are specified in task.json.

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

### Primary structure

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Assign material S and section A to all truss members.

Section B is rectangular, with width × depth = 120 × 283.636 mm.

Section C is rectangular, with width × depth = 160.908 × 327.272 mm.

Section A is rectangular, with width × depth = 49.092 × 76.364 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 101.866 × 158.912 mm.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

The upper supports correspond to primary nodes as follows: S0 corresponds to J019; S1 corresponds to J026; S2 corresponds to J027; S3 corresponds to J021.

### Primary structure

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

### Upper beam

Restrain uy, rx and rz at every upper-beam node; use the node schedule for in-plane restraints.

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member. Each axial-bar end carries half its gravity.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

The upper beam carries the original load-zones.csv strips. D and Q act downward on projected horizontal area; W acts on actual strip area in the upward surface-normal direction. Zoned widths are fixed.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

## Connections and design

The upper beam bears on interfaces.csv primary joints, with one-way force transfer and no displacement feedback. The transfers fields fx and fz are upper global support reactions, in kN.

G0, G1 and G2 are the original upper left, middle and right spans; G3 contains all original primary members. The design-groups.csv schedule lists membership. The Materials and sections section gives nominal templates. Choose one of the five design-options.csv options independently per group; group members use the chosen option dimensions; its dimensions govern. Minimize total volume subject to all constraints. If infeasible, minimize maximum constraint utilization. Any tied optimum is accepted.

The upper relative-deflection limit is L/400. The task.json metricScopes field lists original span ends and checking joints. Relative deflection uses displacement increments and excludes initial camber. Interpolate endpoint vertical displacements using the joint orthogonal projection onto the initial endpoint chord; take the joint vertical-displacement difference and divide by initial endpoint distance L. Only listed original nodes are checked.

Primary vertical serviceability is L/400, using the task.json metricScopes reference-bearing chord at all listed joints. Interpolate or extrapolate bearing displacements linearly in initial X. A repeated bearing supplies its own displacement. Metric primaryVertical is signed relative vertical displacement divided by L. This global check is the project adoption of the code deflection concept.

The interstory drift limit is 1/550: divide the absolute relative X displacement at the listed column ends by column height. Metric primaryLateral reports the governing ratio.

The project elastic normal-stress limit at primary member ends is 160 MPa. Sum absolute axial stress and extreme-fiber bending stresses about the principal axes; planar members include only in-plane bending and axial bars only axial stress. Metric primaryEndAction reports the governing end, with component elastic-normal-stress. Stability, seismic strength and connection strength are outside this task.

The primary also carries a W equipment force at X = 6.7 m: Fx = 11.2 kN. The nearest transfer joints on either side carry it by the lever rule; these are interfaces.csv primary joints.

See terminology.md for term meanings, sources and adopted choices.

For primary reference-displacement ratios, L is the overall primary extent in X, or its total height when the reference bearings coincide. Section options give dimensions only; the Materials and sections conventions define their properties.

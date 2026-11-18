## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

The structure is a 4-story plane frame with uniform story height 3.2 m. Provide a single 5 m span along X, with gridlines 1–2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

Retain a node at midspan of span 1 from the left at Level 1; the beam remains continuous at this node.

Retain a node at midspan of span 1 from the left at Level 2; the beam remains continuous at this node.

Retain a node at midspan of span 1 from the left at Level 3; the beam remains continuous at this node.

Retain a node at midspan of span 1 from the left at Level 4; the beam remains continuous at this node.

Provide one truss member between the base node on gridline 1 and midspan of the Level 1 beam between gridlines 1–2.

Provide one truss member between the base node on gridline 2 and midspan of the Level 1 beam between gridlines 1–2.

Provide one truss member between the node on gridline 1 at Level 1 and midspan of the Level 2 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 1 and midspan of the Level 2 beam between gridlines 1–2.

Provide one truss member between the node on gridline 1 at Level 2 and midspan of the Level 3 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 2 and midspan of the Level 3 beam between gridlines 1–2.

Provide one truss member between the node on gridline 1 at Level 3 and midspan of the Level 4 beam between gridlines 1–2.

Provide one truss member between the node on gridline 2 at Level 3 and midspan of the Level 4 beam between gridlines 1–2.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end. The i-end of each truss member is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining beam division points in the same order; start at J001, increment by 1 and retain the prefix and digit count.

The Level 1 column at gridline 1 is M001.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 240 × 400 mm.

Section C is rectangular, with width × depth = 320 × 480 mm.

Section A is rectangular, with width × depth = 100 × 110 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member. Each axial-bar end carries half its gravity.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

The panels.csv schedule defines horizontal two-way panels and loaded edge beams, with 45-degree tributary boundaries. The other three edges have external bearings and transfer no force into this substructure. Panel gravity and finishes belong to D. The load-zones.csv schedule gives Q and upward W pressures and X zones. Thickness, unit weight and finishes define panel D.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 10 kN.

Dynamic mass uses representative gravity load with a live-load combination value coefficient of 0.5. Use nodal lumped mass: members and their carried gravity are equivalent to end-node forces, preserving resultant and first moment, without end moments. Only X inertia participates; omit X-fixed nodes from participating mass. No additional density-generated mass is present. See task.json analysisParameters.

See terminology.md for term meanings, sources and adopted choices.

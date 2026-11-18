## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

The structure is a 6-story space frame with uniform story height 3.2 m. Provide 2 spans of 5 m each along X, with gridlines 1–3. Provide 2 spans of 4 m each along Y, with gridlines A–C from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X and Y between adjacent grid intersections at every floor; provide no beams at the column bases.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal). The i-end of each column is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members by story from bottom to top; within each story visit grid intersections in increasing X and Y, numbering the column below, the beam toward positive X and the beam toward positive Y at each intersection; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 220 × 520 mm.

Section C is rectangular, with width × depth = 295 × 600 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

The panels.csv schedule defines horizontal two-way panels and loaded edge beams, with 45-degree tributary boundaries. The other three edges have external bearings and transfer no force into this substructure. Panel gravity and finishes belong to D. The load-zones.csv schedule gives Q and upward W pressures and X zones. Thickness, unit weight and finishes define panel D.

Revised Q preserves the initial total live load on the entire listed panels, including tributaries carried by external bearings. Panel tributaries persist when the Q boundary moves.

Spatial substructures use right-handed axes, with the member axis from i to j. Local axis 2 is the reference vector crossed with the member axis; local axis 3 completes the triad. Unless the original section-orientation notes state otherwise, members use global X when the absolute vertical direction cosine exceeds 0.9, and global Z otherwise. Positive section rotation takes local axis 2 toward local axis 3 about the member axis. Width and depth follow the rotated local axes 2 and 3.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 10 kN, Fy = 7 kN.

Scenario baseline is the initial state. In relocated, change Q only: boundary X = 5.8 m, west/east pressure ratio 2.1, original total live load 409.305 kN. D, W and other inputs are identical.

See terminology.md for term meanings, sources and adopted choices.

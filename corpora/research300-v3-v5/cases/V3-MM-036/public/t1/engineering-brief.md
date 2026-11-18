## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end.

Number nodes by increasing elevation, then increasing X and Y at each elevation, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number members story by story from bottom to top; in each story number columns from left to right, then proceed span by span from left to right, numbering each span's beam segments from left to right; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 240 × 440 mm.

Section C is rectangular, with width × depth = 320 × 520 mm.

## Supports and connections

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Beam-column connections are rigid unless releases are specified.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

The panels.csv schedule defines horizontal two-way panels and loaded edge beams, with 45-degree tributary boundaries. The other three edges have external bearings and transfer no force into this substructure. Panel gravity and finishes belong to D. The load-zones.csv schedule gives Q and upward W pressures and X zones. Thickness, unit weight and finishes define panel D.

Revised Q preserves the initial total live load on the entire listed panels, including tributaries carried by external bearings. Panel tributaries persist when the Q boundary moves.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 11 kN.

Scenario baseline is the initial state. In relocated, change Q only: boundary X = 3.1 m, west/east pressure ratio 2.25, original total live load 71.4675 kN. D, W and other inputs are identical.

See terminology.md for term meanings, sources and adopted choices.

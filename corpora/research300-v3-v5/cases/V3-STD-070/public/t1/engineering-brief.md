## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A planar parallel-chord truss lies in Y = 0 m, with its lower chord at elevation 0 m and a depth of 2.4 m; it has 13 panels of 3 m, starting at X = 0 m. Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, upper right, upper left, and upper right.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

Reverse the default i-end direction for these members: M020, M026, M032, M038, M044, M050.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 100 × 140 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

At node J001, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At all nodes except J001, J027, restrain uy, rx, ry, rz; leave ux, uz free.

At node J027, restrain uy, uz, rx, ry, rz; leave ux free.

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Each axial-bar end carries half its gravity.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

External actions retain the original lumped-strip model. Adjacent bearings on each Y line carry statically equivalent forces of the intervening strip, without end moments. D and Q act downward; W is upward pressure, all on horizontal strip area. The load-zones.csv schedule gives pressures and X zones.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

The original strip width is 3.8 m.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 8 kN.

Scenario baseline is the initial state. In relocated, change Q only: boundary X = 24.18 m, west/east pressure ratio 1.8, original total live load 651.7836 kN. D, W and other inputs are identical.

See terminology.md for term meanings, sources and adopted choices.

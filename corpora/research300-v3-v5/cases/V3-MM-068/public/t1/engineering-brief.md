## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

All members are truss members.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X. Only exceptional members have an i-to-j direction arrow in the drawings.

Number nodes by increasing X, then elevation, then Y, starting at J001; increment the number by 1, retaining its prefix and digit count.

Number axial members with verticals from left to right, then the remaining members panel by panel from left to right, taking lower chord, upper chord and diagonals in that order; start at M001, increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 100 × 100 mm.

## Supports and connections

Truss members carry axial force only, in tension or compression.

Restrain the out-of-plane degrees of freedom uy, rx and rz at every node; additionally restrain uz at node J013; also restrain ry at every node except J001. Use the supports shown.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Each axial-bar end carries half its gravity.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

External actions retain the original lumped-strip model. Adjacent bearings on each Y line carry statically equivalent forces of the intervening strip, without end moments. D and Q act downward; W is upward pressure, all on horizontal strip area. The load-zones.csv schedule gives pressures and X zones.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

The original strip width is 2.6 m.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 12 kN.

Scenario baseline is the initial state. In relocated, change Q only: boundary X = 10.44 m, west/east pressure ratio 1.8, original total live load 205.8264 kN. D, W and other inputs are identical.

See terminology.md for term meanings, sources and adopted choices.

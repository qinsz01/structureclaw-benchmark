## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section A is rectangular, with width × depth = 70 × 100 mm.

## Supports and connections

Truss members carry axial force only, in tension or compression.

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Each axial-bar end carries half its gravity.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

External actions retain the original lumped-strip model. Adjacent bearings on each Y line carry statically equivalent forces of the intervening strip, without end moments. D and Q act downward; W is upward pressure, all on horizontal strip area. The load-zones.csv schedule gives pressures and X zones.

Spatial substructures use right-handed axes, with the member axis from i to j. Local axis 2 is the reference vector crossed with the member axis; local axis 3 completes the triad. Unless the original section-orientation notes state otherwise, members use global X when the absolute vertical direction cosine exceeds 0.9, and global Z otherwise. Positive section rotation takes local axis 2 toward local axis 3 about the member axis. Width and depth follow the rotated local axes 2 and 3.

The original strip width is 3.4 m.

The original strip bearings are the highest original joints at each X/Y position, on Y lines containing at least two such joints.

All highest-Z original strip bearings share the W horizontal resultant equally: Fx = 15 kN, Fy = 5 kN.

Scenario baseline is the initial state. In relocated, change Q only: boundary X = 2.4 m, west/east pressure ratio 2.25, original total live load 51.6528 kN. D, W and other inputs are identical.

See terminology.md for term meanings, sources and adopted choices.

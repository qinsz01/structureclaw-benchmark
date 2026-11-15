## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A plane parallel-chord truss at Y = 0 m, with lower-chord elevation 0 m and depth 2.4 m; starting at X = 0 m, panel lengths are 3, 3 m in order. Provide upper and lower chords in each panel and vertical members at the panel ends.

From left to right, the panel diagonal directions from lower to upper chord are upper right, upper left.

All members are of type truss member.

The i-end of each truss member is at the lower end; for horizontal members use the end with smaller X.

Reverse the default i-end direction for these members: the truss member between the point at elevation 2.4 m, X = 3 m and the point at elevation 0 m, X = 6 m.

the the Label truss member as M002 between Label truss member as M001, the point at elevation 0 m, X = 3 m and the point at elevation 2.4 m, X = 3 m between Elev. Label the node at 0 m, the point at X = 0 m as J001; Label the node at the point at elevation 2.4 m, X = 3 m as J004; Label the node at the point at elevation 2.4 m, X = 6 m as J006; the point at elevation 0 m, X = 0 m and the point at elevation 2.4 m, X = 0 m.

## Materials and sections

Assign material S and section A to all members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section A is rectangular, with width × depth = 70 × 80 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at node J001.

Restrain uy, rx, ry, rz at node Elev. 2.4 m, the point at X = 0 m, node elevation 0 m, the point at X = 3 m, node J004, node J006; leave all other degrees of freedom free.

Restrain uy, uz, rx, ry, rz at node the point at elevation 0 m, X = 6 m; leave all other degrees of freedom free.

## Loads and combinations

Load case D is a dead-load case.

Apply a concentrated load to node the point at elevation 2.4 m, X = 0 m, in the global coordinate system: Fz = -6 kN.

Apply a concentrated load to node J004, in the global coordinate system: Fz = -12 kN.

Apply a concentrated load to node J006, in the global coordinate system: Fz = -6 kN.

Load case Q is a live-load case.

Apply a concentrated load to node J004, in the global coordinate system: Fz = -8 kN.

Load case W is a wind-load case.

Apply a concentrated load to node J006, in the global coordinate system: Fx = 8 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

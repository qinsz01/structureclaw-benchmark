## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

The structure is a 1-story plane frame with story height 3.2 m. Provide a single 5 m span along X, with gridlines 1–2 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each story, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

Retain a node at midspan of span 1 from the left at Level 1; the beam remains continuous at this node.

Provide one truss member between the base node on gridline 1 and midspan of the Level 1 beam between gridlines 1–2.

Provide one truss member between the base node on gridline 2 and midspan of the Level 1 beam between gridlines 1–2.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end. The i-end of each truss member is at the lower end.

Number column-line nodes by increasing elevation, X and Y, then number the remaining beam division points and cantilever tips in the same order; start at J001, increment by 1 and retain the prefix and digit count.

The Level 1 column at gridline 1 is M001; the Level 1 column at gridline 2 is M002.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Assign material S and section A to all truss members.

Material S is steel: E = 206000 MPa, ν = 0.3.

Section B is rectangular, with width × depth = 180 × 280 mm.

Section C is rectangular, with width × depth = 245 × 360 mm.

Section A is rectangular, with width × depth = 70 × 80 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -8 kN/m.

Load case Q is a live-load case.

Apply the following global uniform line load to the beam between the node on gridline 1 at Level 1 and midspan of the Level 1 beam between gridlines 1–2: wz = -5 kN/m.

Load case W is a wind-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fx = 6 kN.

Apply the following global concentrated load to node J004: Fx = 6 kN.

Apply the following global concentrated load to node J005: Fx = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

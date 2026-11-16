## Structure

Level n denotes the nth story columns from the bottom and the nodes at their tops; column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A single column lies on gridline 1, with its base at X = 0 m, Y = 0 m and elevation 0 m. From bottom to top, it has 2 segments of heights 7.5, 3.85 m, respectively. Provide one column segment between successive elevation nodes.

All members are columns.

The i-end of each column is at the lower end.

Number nodes from bottom to top, starting at J001; increment by 1 and retain the prefix and digit count.

The Level 1 column at gridline 1 is M001; the Level 2 column at gridline 1 is M002.

## Materials and sections

Assign material S and section C to all columns at Level 1.

Assign material S and section B to all columns at Level 2.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 220 × 480 mm.

Section C is rectangular, with width × depth = 320 × 550 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Column-end connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fz = -30 kN.

Apply the following global concentrated load to the node on gridline 1 at Level 2: Fz = -12 kN.

Load case Q is a live-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fz = -25 kN.

Load case W is a wind-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fx = 8 kN.

Apply the following global concentrated load to the node on gridline 1 at Level 2: Fx = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Level n denotes the nth story columns from the bottom and the nodes at their tops; column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A single column lies on gridline 1, with its base at X = 0 m, Y = 0 m and elevation 0 m. From bottom to top, it has 1 segment of height 3 m. Provide one column segment between successive elevation nodes.

All members are columns.

The i-end of each column is at the lower end.

Number nodes from bottom to top, starting at J001; increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section C to all columns.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section C has the following properties: A = 0.024 m², Iy = 0.0003 m⁴, Iz = 0.0001 m⁴, J = 4e-05 m⁴.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Column-end connections are rigid unless releases are specified.

At all base nodes, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fz = -10 kN.

Load case Q is a live-load case.

Use the same applied loads as in case D.

Load case W is a wind-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fx = 8 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; include self-weight automatically in load case D.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

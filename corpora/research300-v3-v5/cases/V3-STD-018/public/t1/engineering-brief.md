## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A continuous beam along X has 3 spans of 4 m, each divided into 2 equal segments. Its left end is at X = 0 m, Y = 0 m, elevation 0 m. Retain a node at every division point, with one beam segment between adjacent nodes.

All members are beams.

The i-end of each beam is at the left end.

Number the support nodes from left to right, followed by the remaining nodes from left to right; start at J001, increment by 1 and retain the prefix and digit count.

The beam segment between the left support and midspan of span 1 is M001; the beam segment between midspan of span 1 and the second support from the left is M002.

## Materials and sections

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 220 × 400 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-end connections are rigid unless releases are specified.

At the left support, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At the second support from the left, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At the third support from the left and the right support, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -10 kN/m.

Load case Q is a live-load case.

Apply identical global point loads at midspans of spans 1 and 3: Fz = -12 kN.

Load case W is a wind-load case.

Apply the following global concentrated load at midspan of span 3: Fx = 4 kN, Fz = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A continuous beam along X has a single 4 m span divided into 2 equal segments. Its left end is at X = 0 m, Y = 0 m, elevation 0 m. Retain a node at every division point, with one beam segment between adjacent nodes.

Beyond the rightmost support, the beam cantilevers 4 m to the right; divide this overhang into 2 equal segments and retain a node at every division point.

All members are beams.

The i-end of each beam is at the left end.

Number support and cantilever-tip nodes from left to right, followed by the remaining beam division points from left to right; start at J001, increment by 1 and retain the prefix and digit count.

The beam segment between the left support and midspan of span 1 is M001; the beam segment between midspan of span 1 and the second support from the left is M002.

## Materials and sections

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 160 × 320 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-end connections are rigid unless releases are specified.

At the left support, restrain ux, uy, uz, rx, ry, rz (fixed support; no degrees of freedom are free).

At the second support from the left, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -10 kN/m.

Load case Q is a live-load case.

Apply the following global concentrated load at midspan of span 1: Fz = -12 kN.

Load case W is a wind-load case.

Apply the following global concentrated load to the beam node 6 m from the left end: Fx = 4 kN, Fz = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

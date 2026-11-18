## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

All members are beams.

The i-end of each beam is at the left end.

## Materials and sections

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B is rectangular, with width × depth = 200 × 320 mm.

## Supports and connections

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Beam-end connections are rigid unless releases are specified.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

The drawing symbol denotes a vertically supported, horizontally sliding support (Restrain uy, uz, rx, rz; leave ux, ry free).

The drawing symbol denotes a pinned support (Restrain ux, uy, uz, rx, rz; leave ry free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -10 kN/m.

Load case Q is a live-load case.

Apply the following global concentrated load at midspan of the left span: Fz = -12 kN.

Load case W is a wind-load case.

Apply the following global concentrated load at midspan of the right span: Fx = 4 kN, Fz = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

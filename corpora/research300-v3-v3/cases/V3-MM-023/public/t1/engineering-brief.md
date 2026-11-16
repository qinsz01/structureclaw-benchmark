## Structure

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

All members are beams.

The i-end of each beam is at the left end.

## Materials and sections

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B has the following properties: A = 0.016 m², Iy = 0.00015 m⁴, Iz = 6e-05 m⁴, J = 2e-05 m⁴.

## Supports and connections

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Beam-end connections are rigid unless releases are specified.

Release ry at the i-end of the left half of the beam; retain all unlisted end degrees of freedom.

Release ry at the j-end of the right half of the beam; retain all unlisted end degrees of freedom.

The drawing symbol denotes a vertically supported, horizontally sliding support (Restrain uy, uz, rx, rz; leave ux, ry free).

The drawing symbol denotes a pinned support (Restrain ux, uy, uz, rx, rz; leave ry free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -10 kN/m.

Load case Q is a live-load case.

Use the same applied loads as in case D.

Load case W is a wind-load case.

Apply the following global concentrated load to the right support: Fx = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

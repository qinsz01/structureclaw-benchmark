## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A continuous beam along X, span lengths of 4, 5 m, in order; the left end is at X = 0 m, Y = 0 m, elevation 0 m. Provide one beam segment between adjacent nodes.

All members are beams.

The i-end of each beam is at the left end.

Number nodes from left to right, starting at J001; increment by 1 and retain the prefix and digit count.

## Materials and sections

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section B has the following properties: A = 0.016 m², Iy = 0.00015 m⁴, Iz = 6e-05 m⁴, J = 2e-05 m⁴.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-end connections are rigid unless releases are specified.

At the left support, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At all nodes except the left support, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Loads and combinations

Load case D is a dead-load case.

The prescribed support displacement at the intermediate support is uz = -0.006 m.

Load case Q is a live-load case.

Apply the following global concentrated load to the intermediate support: My = 2 kN·m.

Load case W is a wind-load case.

Apply the following global concentrated load to the right support: Fx = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

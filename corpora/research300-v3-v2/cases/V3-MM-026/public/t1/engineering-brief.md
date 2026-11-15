## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. The structure lies in the X-Z plane.

Vertical members are columns; all other members are beams.

The i-end of each beam is at the end with smaller X. The i-end of each column is at the lower end.

## Materials and sections

Assign material S and section C to all columns.

Assign material S and section B to all beams.

Material S is steel: E = 206000 MPa, ν = 0.3.

Section B is rectangular, with width × depth = 220 × 280 mm.

Section C is rectangular, with width × depth = 295 × 360 mm.

## Supports and connections

Restrain uy, rx and rz at every node; use the supports shown for in-plane restraints.

Beam-column connections are rigid unless releases are specified.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -8 kN/m.

Load case Q is a live-load case.

Apply the following global uniform line load to all beams excluding the Level 1 beam between gridlines 2–3: wz = -5 kN/m.

Load case W is a wind-load case.

Apply the following global concentrated load to the node on gridline 1 at Level 1: Fx = 6 kN.

Apply the following global concentrated load to the node on gridline 2 at Level 1: Fx = 6 kN.

Apply the following global concentrated load to node J006: Fx = 6 kN.

Apply the following global concentrated load to node J007: Fx = 6 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

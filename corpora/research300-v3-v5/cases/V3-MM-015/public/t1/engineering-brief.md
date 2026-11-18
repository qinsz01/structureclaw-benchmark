## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. Analyze the structure in three dimensions.

Members connecting levels are columns; members within a level are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal). The i-end of each column is at the lower end. Only exceptional members have an i-to-j direction arrow in the drawings.

## Materials and sections

Assign material M1 and section C1 to all columns.

Assign material M1 and section B1 to all beams.

Material M1 is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

Section C1 is rectangular, with width × depth = 400 × 400 mm.

Section B1 is rectangular, with width × depth = 240 × 480 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

The drawing symbol denotes a fixed support (Restrain ux, uy, uz, rx, ry, rz; leave no degrees of freedom free).

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams: wz = -8 kN/m.

Apply the following global concentrated load to the intersection of gridlines 2/B at Level 2: Fx = 10 kN.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

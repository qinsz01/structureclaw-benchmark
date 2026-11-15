## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

Vertical members are columns; all other members are beams.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Assign material M1 and section C1 to all columns.

Assign material M1 and section B1 to all beams.

Material M1 is steel: E = 200000 MPa, ν = 0.3.

Section B1 is rectangular, with width × depth = 360 × 720 mm.

Section C1 is rectangular, with width × depth = 600 × 600 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to member x0-0-1 and member x0-2-1 and member x0-0-2 and member x0-2-2 and member x0-0-3 and member x0-2-3: wz = -25 kN/m.

Apply the following global uniform line load to inner X-direction beams: wz = -50 kN/m.

Apply the following global concentrated load to node tip-0: Fz = -5 kN.

Apply the following global concentrated load to node tip-2: Fz = -5 kN.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Level n denotes the nth story columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

Vertical members are columns; all other members are beams.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

## Materials and sections

Assign material M1 and section C1 to all columns.

Assign material M1 and section B1 to all beams.

Material M1 is steel: E = 206000 MPa, ν = 0.3.

Section C1 is rectangular, with width × depth = 480 × 480 mm.

Section B1 is rectangular, with width × depth = 288 × 576 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

## Loads and combinations

Load case D is a dead-load case.

Apply the following global uniform line load to all beams at Level 1: wz = -10 kN/m.

Apply the following global uniform line load to beams within X = 0–6 m, Y = 0–5 m, Z = 7.2 m: wz = -8 kN/m.

Apply the following global uniform line load to beams within X = 6–12 m, Y = 5–10 m, Z = 7.2 m: wz = -6 kN/m.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

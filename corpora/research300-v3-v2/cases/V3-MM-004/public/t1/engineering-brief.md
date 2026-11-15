## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; drawing lengths and elevations are in m. Analyze the structure in three dimensions.

Members connecting levels are columns; members within a level are beams.

The i-end of each beam is at the end with smaller X (smaller Y when X is equal); The i-end of each column is at the lower end.

## Materials and sections

Assign material M1 and section C1 to corner column.

Assign material M1 and section B1 to X-direction beams.

Assign material M1 and section B2 to Y-direction beams.

Material M1 is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section C1 is rectangular, with width × depth = 440 × 440 mm.

Section B1 is rectangular, with width × depth = 264 × 528 mm.

Section B2 is rectangular, with width × depth = 264 × 616 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to X-direction beams, in the global coordinate system: wz = -25 kN/m.

At Level 1, the floor pressure in case D is 10 kN/m² in global -Z, distributed only to X-direction beams; the tributary width is the sum of half the adjacent retained Y-span widths.

At Level 2, the floor pressure in case D is 10 kN/m² in global -Z, distributed only to X-direction beams; the tributary width is the sum of half the adjacent retained Y-span widths.

The converted line loads are already included in the cases above; do not apply them again.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

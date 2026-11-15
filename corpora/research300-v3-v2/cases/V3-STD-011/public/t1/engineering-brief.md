## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. Analyze the structure in three dimensions.

Vertical members are columns; all other members are beams.

Node positions and supports are given in nodes.csv; member connectivity and i- and j-ends are given in members.csv.

Storey s1 starts at elevation 0 m and has height 3.6 m.

Storey s2 starts at elevation 3.6 m and has height 3.6 m.

## Materials and sections

Assign material M1 and section C1 to all column members.

Assign material M1 and section B1 to X-direction beams.

Assign material M1 and section B2 to Y-direction beams.

Material M1 is Q355 steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B1 is rectangular, with width × depth = 264 × 528 mm.

Section B2 is rectangular, with width × depth = 264 × 616 mm.

Section C1 is rectangular, with width × depth = 440 × 440 mm.

For rectangular sections, calculate the torsion constant as J = at³[1/3 − 0.21(t/a)(1 − t⁴/(12a⁴))], where a and t are the longer and shorter sides in m.

## Supports and connections

Beam-column connections are rigid unless releases are specified.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -8 kN/m.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically. Do not use rigid diaphragms.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

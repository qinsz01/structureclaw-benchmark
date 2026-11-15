## Structure

Level n denotes the nth storey columns from the bottom and the nodes at their tops; column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A 1-storey plane frame, with storey height 3 m. In X, use gridlines 1~1 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey.

All members are of type column.

The i-end of each column is at the lower end.

Label the node at the base intersection of gridlines 1 as J001; Label the node at the intersection of gridlines 1 at Level 1 as J002.

## Materials and sections

Assign material S and section C to corner column.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section C has the following properties: A（m²） = 0.024, Iy（m⁴） = 0.0003, Iz（m⁴） = 0.0001, J（m⁴） = 4e-05.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Column-end connections are rigid unless releases are specified.

Provide fixed supports at all base nodes.

## Loads and combinations

Load case D is a dead-load case.

Apply a concentrated load to node J002, in the global coordinate system: Fz = -10 kN.

Load case W is a wind-load case.

Apply a concentrated load to node J002, in the global coordinate system: Fx = 8 kN.

Load case Q is a live-load case.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; include self-weight automatically in load case D.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

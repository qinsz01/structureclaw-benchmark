## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A continuous beam along X, 1 spans of 6 m, divide each span into 2 equal segments; left end at X = 0 m, Y = 0 m, Elev. 0 m each. Retain a node at every division point, with one beam segment between adjacent nodes.

All members are of type beam.

The i-end of each beam is at the left end.

Label the node at the left support as J001; Label the node at midspan of span 1 as J002; Label the node at the right support as J003.

## Materials and sections

Assign material S and section B to all beam members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B has the following properties: A（m²） = 0.016, Iy（m⁴） = 0.00015, Iz（m⁴） = 6e-05, J（m⁴） = 2e-05.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-end connections are rigid unless releases are specified.

Release ry at end i of member the left half of the beam; retain all unlisted end degrees of freedom.

Release ry at end j of member the right half of the beam; retain all unlisted end degrees of freedom.

Provide pinned supports at node J001.

Provide vertical rollers at node J003.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -10 kN/m.

Load case Q is a live-load case.

Load case W is a wind-load case.

Apply a concentrated load to node J003, in the global coordinate system: Fx = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A continuous beam along X, 3 spans of 4 m, divide each span into 2 equal segments; left end at X = 0 m, Y = 0 m, Elev. 0 m each. Retain a node at every division point, with one beam segment between adjacent nodes.

All members are of type beam.

The i-end of each beam is at the left end.

Label the node at the left support as J001; Label the node at the right support as J004; Label the node at midspan of span 2 as J006; Label the node at midspan of span 3 as J007; Label the beam segment between the left support and midspan of span 1 as M001; Label the beam segment between midspan of span 1 and support 2 counted from the left as M002.

## Materials and sections

Assign material S and section B to all beam members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3.

Section B is rectangular, with width × depth = 160 × 440 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-end connections are rigid unless releases are specified.

Provide pinned supports at node J001.

Provide fixed supports at node support 2 counted from the left, node support 3 counted from the left.

Provide vertical rollers at node J004.

## Loads and combinations

Load case D is a dead-load case.

Apply a uniform line load to all beam members, in the global coordinate system: wz = -10 kN/m.

Load case Q is a live-load case.

Apply a concentrated load to node midspan of span 1, in the global coordinate system: Fz = -12 kN.

Apply a concentrated load to node J007, in the global coordinate system: Fz = -12 kN.

Load case W is a wind-load case.

Apply a concentrated load to node J007, in the global coordinate system: Fx = 4 kN, Fz = 3 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination REVERSE: 1.0D − 1.0W.

## Analysis

Use linear elastic small-displacement static analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId).

## Structure

Level n denotes the nth storey columns from the bottom and the beams and nodes at their tops; the column bases are at Level 0.

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m. The structure lies in the X-Z plane.

A 3-storey plane frame, with uniform storey height 3.2 m. In X: 3 spans of 5 m each, with gridlines 1~4 from left to right. The first gridlines are at X = 0 m and Y = 0 m; column bases are at elevation 0 m. Provide columns on every column line in each storey, and beams in X between adjacent grid intersections at every floor; provide no beams at the column bases.

The diagonal positions (level, span counted from the left, and direction from lower to upper end) are: Level 1, span 1, truss member; Level 2, span 2, truss member rising toward the upper right; Level 3, span 3, truss member rising toward the upper right rising toward the upper right.

Horizontal members are beams, vertical members are columns, and the remaining inclined members are truss members.

The i-end of each beam is at the end with smaller X; The i-end of each column is at the lower end; The i-end of each truss member is at the lower end.

Label the node at the base intersection of gridlines 1 as J001; Label the node at the base intersection of gridlines 2 as J002; Label the node at the base intersection of gridlines 3 as J003; Label the node at the base intersection of gridlines 4 as J004; Label the node at the intersection of gridlines 1 at Level 1 as J005; Label the node at the intersection of gridlines 2 at Level 1 as J006; Label the node at the intersection of gridlines 3 at Level 1 as J007; Label the node at the intersection of gridlines 4 at Level 1 as J008; Label the node at the intersection of gridlines 1 at Level 2 as J009; Label the node at the intersection of gridlines 2 at Level 2 as J010; Label the node at the intersection of gridlines 3 at Level 2 as J011; Label the node at the intersection of gridlines 4 at Level 2 as J012; Label the node at the intersection of gridlines 1 at Level 3 as J013; Label the node at the intersection of gridlines 2 at Level 3 as J014; Label the node at the intersection of gridlines 3 at Level 3 as J015; Label the node at the intersection of gridlines 4 at Level 3 as J016; Label the Level 1 column at gridlines 1 as M001.

## Materials and sections

Assign material S and section C to all column members.

Assign material S and section B to all beam members.

Assign material S and section A to all truss member members.

Material S is steel: Young's modulus E (MPa) = 206000; Poisson's ratio ν = 0.3; density ρ (kg/m³) = 7850.

Section B is rectangular, with width × depth = 180 × 400 mm.

Section C is rectangular, with width × depth = 245 × 480 mm.

Section A is rectangular, with width × depth = 70 × 110 mm.

## Supports and connections

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

Beam-column connections are rigid unless releases are specified.

Truss members carry axial force only, in tension or compression.

Provide fixed supports at all base nodes.

## Loads and combinations

Take gravitational acceleration as 9.80665 m/s². Calculate D and Q area loads using horizontal projected area, acting in global -Z; calculate W using the actual sloping area, acting along the upward surface normal. Clip load zones in the X direction.

At each X/Y position, take the highest node as a roof node; on each line of constant Y, adjacent roof nodes support the two ends of a strip. Integrate the strip load with linear distance weights to the two ends, distributing it to the two nodes while preserving the resultant and first moment. Use this one-way floor model with loads lumped at nodes; do not perform plate or shell analysis.

The strip width is 3 m.

Load zone west zone: X from 0 m to 6.45 m, area pressures for D, Q and W are 1.4, 3, 0.6 kN/m², respectively.

Load zone east zone: X from 6.45 m to 15 m, area pressures for D, Q and W are 1.55, 4.4, 0.85 kN/m², respectively.

Include member self-weight explicitly in D and disable automatic self-weight. Apply beam and column self-weight as a uniform line load ρAg/1000 in global -Z; allocate half the axial-member self-weight ρALg/1000 to each end node. Use kg/m³ for ρ, m² for A and m for L.

Distribute the W horizontal force equally among the roof nodes at the greatest Z, with total Fx = 15 kN and total Fy = 0 kN.

Load combination SERVICE: 1.0D + 1.0Q.

Load combination WIND: 1.0D + 0.5Q + 1.0W.

Load combination REVERSE: 1.0D + 0.25Q − 1.0W.

Keep the total live load equal to its initial value when changing the load zones.

## Analysis

Use linear elastic small-displacement analysis, excluding P-Δ effects, rigid offsets and construction stages; do not include self-weight automatically.

Lump masses at nodes and include only the X direction.

Calculate mass as the gravity load D + 0.4×Q divided by g, for motion in X only. Allocate half the mass from beam and column self-weight to each end; exclude nodes restrained in X from the participating mass, and do not generate additional mass automatically from material density.

Perform time-history analysis, time step 0.01 s, duration 1.2 s, damping ratio 0.04, include only the X direction, ground acceleration unit g, monitor nodes J005, J006, J007, J008, J009, J010, J011, J012, J013, J014, J015, J016, monitor members M001, monitor support nodes J001, J002, J003, J004, ground motion is given in excitation.csv.

## Required results

Submit the fields, locations and load selections specified in task.json, retaining signs and stating units and solver job IDs (jobId). Report the total participating mass.

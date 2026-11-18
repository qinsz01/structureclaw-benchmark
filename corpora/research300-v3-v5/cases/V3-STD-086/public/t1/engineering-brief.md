## Structure

Use SI units, with global Z upward and X and Y horizontal; lengths and elevations are in m.

Retain a node at every division point, with one beam segment between adjacent nodes.

All members are beams.

The i-end of each beam is at the left end.

### Primary structure

The structure lies in the X-Z plane.

A continuous beam along X has spans of 6.8, 7.5, 7.5, 7.4 m, from left to right. Divide each span into 2 equal segments. Its left end is at X = 0 m, Y = 0 m, elevation 0 m.

Number nodes from left to right, starting at J001; increment by 1 and retain the prefix and digit count.

Number beams from left to right; start at M001, increment by 1 and retain the prefix and digit count.

### Upper beam

The upper beam lies in the X-Z plane.

A continuous beam along X has spans of 7.15, 7.5, 7.45 m, from left to right. Divide each span into 4 equal segments. Its left end is at X = 3.4 m, Y = 0 m, elevation 0 m.

Label the four span-end nodes S0, S1, S2 and S3 from left to right; number spans from 0, and label the three quarter points in each span U{span}-1, U{span}-2 and U{span}-3 from left to right.

## Materials and sections

Material S is steel: E = 206000 MPa, ν = 0.3, ρ = 7850 kg/m³.

### Primary structure

Assign material S and section B to all beams.

Section B is rectangular, with width × depth = 125.365 × 291.027 mm.

### Upper beam

Assign material S and section "outer span" to the beams in the two outer spans.

Assign material S and section "middle span" to the middle-span beams.

Section "outer span" and section "middle span" are rectangular, with width × depth = 121.629 × 258.739 mm.

## Supports and connections

Beam-end connections are rigid unless releases are specified.

Restrain uy, rx and rz at every node; apply the in-plane restraints specified below.

The upper supports correspond to primary nodes as follows: S0 corresponds to J002; S1 corresponds to J004; S2 corresponds to J006; S3 corresponds to J008.

### Primary structure

At node J001, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At nodes J003, J005, J007, J009, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

### Upper beam

At node S0, use pinned supports: restrain ux, uy, uz, rx, rz; leave ry free.

At nodes S1, S2, S3, provide vertical support with horizontal sliding: restrain uy, uz, rx, rz; leave ux, ry free.

## Engineering conditions

Use linear elastic small-displacement analysis, without P-delta effects, rigid offsets or construction stages. Unmarked crossings are not connected; load panels and strips provide no stiffness.

## Loads and combinations

Member self-weight belongs to D. Automatic gravity is disabled; gravity actions are external loads within their assigned cases. Gravity is 9.80665 m/s². Beam and column gravity is uniform along the member.

The combinations are SERVICE = D + Q, WIND = D + 0.5Q + W, and REVERSE = D + 0.25Q − W. Metrics cover all issued combinations.

The upper beam carries the original load-zones.csv strips. D and Q act downward; W is upward pressure, all on horizontal strip area. Zoned widths are fixed.

Planar substructures use right-handed local axes: the member axis is i to j and local axis 2 is global Y.

## Connections and design

The upper beam bears on interfaces.csv primary joints, with one-way force transfer and no displacement feedback. The transfers fields fx and fz are upper global support reactions, in kN.

G0, G1 and G2 are the original upper left, middle and right spans; G3 contains all original primary members. The design-groups.csv schedule lists membership. The Materials and sections section gives nominal templates. Choose one of the five design-options.csv options independently per group; group members use the chosen option dimensions; its dimensions govern. Minimize total volume subject to all constraints. If infeasible, minimize maximum constraint utilization. Any tied optimum is accepted.

The upper relative-deflection limit is L/400. The task.json metricScopes field lists original span ends and checking joints. Relative deflection uses displacement increments and excludes initial camber. Interpolate endpoint vertical displacements using the joint orthogonal projection onto the initial endpoint chord; take the joint vertical-displacement difference and divide by initial endpoint distance L. Only listed original nodes are checked.

Primary vertical serviceability is L/400, using the task.json metricScopes reference-bearing chord at all listed joints. Interpolate or extrapolate bearing displacements linearly in initial X. A repeated bearing supplies its own displacement. Metric primaryVertical is signed relative vertical displacement divided by L. This global check is the project adoption of the code deflection concept.

The project horizontal serviceability limit is L/500: check the absolute relative X displacement from the reference-bearing chord, divided by L. Metric primaryLateral reports the governing ratio.

The project elastic normal-stress limit at primary member ends is 160 MPa. Sum absolute axial stress and extreme-fiber bending stresses about the principal axes; planar members include only in-plane bending and axial bars only axial stress. Metric primaryEndAction reports the governing end, with component elastic-normal-stress. Stability, seismic strength and connection strength are outside this task.

The primary also carries a W equipment force at X = 18.207 m: Fx = 12.4 kN. The nearest transfer joints on either side carry it by the lever rule; these are interfaces.csv primary joints.

This task retains the original literature- or project-adapted member substructure. Added loads, section options and checking criteria are authored assumptions and do not certify the source project.

See terminology.md for term meanings, sources and adopted choices.

For primary reference-displacement ratios, L is the overall primary extent in X, or its total height when the reference bearings coincide. Section options give dimensions only; the Materials and sections conventions define their properties.

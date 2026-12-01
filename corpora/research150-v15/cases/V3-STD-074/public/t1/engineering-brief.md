# Structural design commission — issue 1

Design the drawn primary support structure and its three-span continuous distribution girder.

Choose the minimum-cost feasible scheduled sections: one H-section per GL1/GL2/GL3 group and one primary ZT1 choice, shared within each assigned group. Count these selected members only, excluding fixed slabs and outside construction: steel 5 CNY/kg; concrete 600 CNY/m³. Submit sections, total cost, governing actions, principal checks and the sclaw model.

Safety grade II; life 50 years; ordinary offices, no live-load area/storey reductions. Use GB 55001-2021, GB 55002-2021, GB 50009-2012, GB 50011-2010 (2016 edition), GB 50017-2017 and the issued GB/T 11263-2017 schedule. General-code characteristic actions/factors prevail; take allowed minimum adverse and maximum favourable factors under GB 55001. Permanent/live actions are each fully correlated.

Drawings define geometry, supports, connections, loaded areas and screen dimensions. Primary terrace: 0.000; wind height from shown windward ground. Only the independent solid screen is exposed; others are sheltered. Use terrain B, flat ground, no neighbouring interference, independent-wall shape, linearly interpolated GB 50009 height coefficients, primary-structure pulsation and general-code minimum amplification. Apply uniform pressure over the full screen, evaluated at its top height, in both wind directions. The bracket transfers horizontal resultant only, without couple, stiffness or restraint; split it between the primary nodes (not the girder) at the adjacent A–D bearings bracketing the load point. Each share = resultant × horizontal distance from the load point to the opposite bearing / horizontal bearing spacing.

Analysis and checks:

- Use linear-elastic gross Euler–Bernoulli beams/columns without shear deformation; still check section shear. Include self-weight; omit second-order effects, rigid offsets and construction stages. Loaded surfaces add no stiffness. Axial-bar self-weight goes to original end joints; calculate/report N for joint-loaded trusses. Beam/column self-weight remains distributed.
- Q235: E = 206000 MPa, ν = 0.30, ρ = 7850 kg/m³; scheduled unperforated gross properties, no plastic reserve.
- Check strength, shear, reduced stress, stability and plate slenderness using maximum absolute moments. Equivalent-moment and H-section interaction factors: 1.0. Normal/stability design strength follows the thickest plate; shear strength follows the sheared plate.
- Effective-length factors: 1.0 in both directions. Forks are at drawn ends; unbraced lengths are original member lengths. Bending/beam-column plates: S1–S4; compression bars use axial-plate rules. Use the upper integer row of printed Appendix D; if that row is outside the table, use D.0.5 at actual slenderness with Table 4.4.1 fy for plate thickness. Retain project slenderness limits.
- For girders and primary steel beams, limit relative global-vertical deflection to L/400 (characteristic) and L/500 (live only), without camber deduction. For GL1/GL2/GL3, L is the original straight-line centreline distance between the two lettered bearings; for primary beams, use the original span-end distance; subtract same-combination endpoint displacements linearly interpolated at the original span position. This check definition changes no initial geometry, support restraints or specified unbraced lengths. Under wind alone, each KZ segment’s end-to-end horizontal displacement difference in any horizontal direction, divided by its height, must not exceed 1/250.
- Free-warping Saint-Venant torsion. Reduced stress: at each section of a member under one combination, combine the maximum extreme-fibre normal stress with both maximum transverse shear stresses, each plus the maximum torsional shear; the maxima need not coincide. Connections/bearing stiffeners are adequate.

The four-bearing, three-span girder is continuous at B/C; A is pinned and B/C/D slide horizontally. Transfer actions one way to the primary, without deformation feedback.

Each primary joint’s vertical displacement is limited to the overall X span/400 (characteristic) and /500 (live only); also check primary-beam relative deflection between bearings.

All steel members must have effective slenderness ≤249 in both principal directions, calculated for the original physical members. Check section admissibility before stability lookup; do not clamp or extrapolate tables. Retain the drawn effective lengths, supports and physical member boundaries.

In the calculation note, give the governing load selection, drawn physical member mark, distance along the original member, signed action or relative displacement, unit and utilization; identify the marked span/storey for a displacement ratio. Measure from the end with smaller global X, then smaller Y if tied, then lower Z. Cover the full member/span/storey; joint displacement does not replace continuous deflection.

Limit design to the given gravity and screen-wind actions in first-order elastic analysis. Earthquake actions and seismic design are excluded; cited seismic codes introduce no unspecified earthquake action.

In increasing X order, physical segments are GL1.1–GL1.4 in A–B, GL2.1–GL2.4 in B–C and GL3.1–GL3.4 in C–D. Each interval between solid joints is one physical member; retain moment continuity at internal joints and bearings.

Ten original code pages (complete Appendix D, curve classes, material strengths and symbols) are indexed at t1/ref-gb50017-2017.md and remain readable in later turns.

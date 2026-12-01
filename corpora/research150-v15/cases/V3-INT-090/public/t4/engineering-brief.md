# Structural design commission — issue 4

Design the drawn primary support structure and its three-span continuous distribution girder.

Choose the minimum-cost feasible scheduled sections: one H-section per GL1/GL2/GL3 group and one primary ZT1 choice, shared within each assigned group. Count structural members only: steel 5 CNY/kg; concrete 600 CNY/m³. Submit sections, total cost, governing actions, principal checks and the sclaw model.

Safety grade II; life 50 years; ordinary offices, no live-load area/storey reductions. Use GB 55001-2021, GB 55002-2021, GB 50009-2012, GB 50011-2010 (2016 edition), GB 50017-2017 and the issued GB/T 11263-2017 schedule. General-code characteristic actions/factors prevail; take allowed minimum adverse and maximum favourable factors under GB 55001. Permanent/live actions are each fully correlated.

Drawings define geometry, supports, connections, loaded areas and screen dimensions. Primary terrace: 0.000; wind height from shown windward ground. Only the independent solid screen is exposed; others are sheltered. Use terrain B, flat ground, no neighbouring interference, independent-wall shape, linearly interpolated GB 50009 height coefficients, primary-structure pulsation and general-code minimum amplification. Apply uniform pressure over the full screen, evaluated at its top height, in both wind directions. The bracket transfers horizontal resultant only, without couple, stiffness or restraint; split it between adjacent A–D bearings bracketing the load point. Each share = resultant × horizontal distance from the load point to the opposite bearing / horizontal bearing spacing.

Analysis and checks:

- Use linear-elastic gross Euler–Bernoulli beams/columns without shear deformation; still check section shear. Include self-weight; omit second-order effects, rigid offsets and construction stages. Loaded surfaces add no stiffness. Drawn widths collect vertical load on the girder centroidal line, not eccentric surfaces; add no couple from those widths.
- Q235: E = 206000 MPa, ν = 0.30, ρ = 7850 kg/m³; scheduled unperforated gross properties, no plastic reserve.
- Check strength, shear, reduced stress, stability and plate slenderness using maximum absolute moments. Equivalent-moment and H-section interaction factors: 1.0. Normal/stability design strength follows the thickest plate; shear strength follows the sheared plate.
- Effective-length factors: 1.0 in both directions. Forks are at drawn ends; unbraced lengths are original member lengths. Bending/beam-column plates: S1–S4; compression bars use axial-plate rules. Use the upper integer row of printed Appendix D; if that row is outside the table, use D.0.5 at actual slenderness with Table 4.4.1 fy for plate thickness. Retain project slenderness limits.
- For girders and primary steel beams, limit relative global-vertical deflection to L/400 (characteristic) and L/500 (live only), without camber deduction. For GL1/GL2/GL3, L is the original straight-line centreline distance between the two lettered bearings; for primary beams, use the original span-end distance; subtract same-combination endpoint displacements linearly interpolated at the original span position. This check definition changes no initial geometry, support restraints or specified unbraced lengths.
- Free-warping Saint-Venant torsion. Reduced stress: at each section of a member under one combination, combine the maximum extreme-fibre normal stress with both maximum transverse shear stresses, each plus the maximum torsional shear; the maxima need not coincide. Connections/bearing stiffeners are adequate.

C30: E = 30000 MPa, ν = 0.20, ρ = 2500 kg/m³, design compressive strength 14.3 MPa; elastic gross sections. Check frequent-earthquake elastic storey drift, column axial-force ratio and beam/column dimensions; exclude reinforcement, cracks and cracked stiffness. Use drawn parent-building seismic conditions and imposed frequent-earthquake standard actions, independent of section choice. Determine grade from 2016 tables without discretionary height adjustment or site reduction. Use earthquake-only actions in both signs for drift and earthquake combinations for axial ratio, without wind or confinement credit. Steel seismic resistance adjustment factor: 1.0; effective cover offset: 50 mm. Exclude columns with larger end shear-span ratio ≤2; zero shear means infinity. Column minima in the specified seismic provisions, including recommended minima, are project limits without discretionary departures.

Rigidly connect the distribution girder to the primary at all four marked bearings; analyze the assembled structure using the primary ground supports.

Owner revision: enlarge the screen as shown and retain the previously added permanent equipment. The seismic requirement, where applicable, is raised as shown. The current drawings define the complete current arrangement. Reassess and adjust the design.

Ten original code pages (complete Appendix D, curve classes, material strengths and symbols) are indexed at t1/ref-gb50017-2017.md and remain readable in later turns.

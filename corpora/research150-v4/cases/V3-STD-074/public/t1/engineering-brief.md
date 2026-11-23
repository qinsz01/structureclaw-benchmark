# Structural design commission — issue 1

Design the supporting structure and its three-span continuous distribution girder shown in the issued drawings. The structural arrangement is adapted from “braced beam-column structure”. The actions and design conditions below are project assumptions for this commission.

Provide an economical feasible design. Select GL1, GL2 and GL3 independently from the H-section schedule; ZT1 denotes the primary structure. All members within each scheduled group share its section choice. Count the structural members only: steel 5 CNY/kg; concrete 600 CNY/m³. Submit the chosen sections, total cost, governing actions and principal checks, and the sclaw calculation model.

Design conditions: safety grade II; 50-year life; ordinary offices; no live-load area or storey reductions. Use GB 55001-2021, GB 55002-2021, GB 50009-2012, GB 50011-2010 (2016 edition), GB 50017-2017 and the issued GB/T 11263-2017 section schedule. Current general-code characteristic action values and factors take precedence. Use the minimum adverse and maximum favourable factors allowed by GB 55001. Permanent and live loading are each one fully correlated action.

Wind reference height is measured from the windward screen ground shown in the load drawing; the primary building stands on its separate terrace at elevation 0.000. The drawings give all setting-out, supports, connections, loading areas and screen dimensions. Only the independent solid screen is exposed to wind; terrain B, flat terrain, no neighbouring-building interference. Use the independent-wall shape and linear interpolation between the printed GB 50009 height-table entries. For this commission, treat wind pulsation as for a primary load-bearing structure and adopt the general code minimum amplification factor. Adopt uniform pressure at the screen top and consider either wind direction. Its external bearings transmit a horizontal resultant to the primary at the indicated position; use a simply supported distribution bracket whose two ends are the adjacent lettered A–D bearings bracketing the indicated resultant. Other surfaces are sheltered.

Technical measures:

- Linear elastic gross sections; include member self-weight. No second-order effects, rigid offsets or construction stages. Loading surfaces provide no stiffness.
- Q235 steel: E = 206000 MPa, Poisson ratio 0.30, density 7850 kg/m³. Use the schedule's section properties. Full unperforated sections; no plastic reserve.
- Check strength, shear, reduced stress, member stability and plate slenderness. Use maximum absolute moments, equivalent-moment factors 1.0 and H-section interaction factor 1.0. Design strength for normal stress/stability follows the thickest plate; shear strength follows the plate carrying that shear.
- Both effective-length factors are 1.0. The marked member ends have fork restraint; unbraced length is the marked member length. Bending members must fall within S1–S4; compression-only bars follow the axial-member plate rules. Stability coefficients use the next higher integer slenderness in the printed GB 50017 Appendix D tables.
- Main-girder deflection: L/400 for characteristic combinations, L/500 for live load alone; measure relative to the displaced bearings and do not deduct initial camber. Use the same limits for primary steel beams. Under wind alone, each KZ column end-to-end horizontal displacement difference, in any horizontal direction, divided by its height must not exceed 1/250.
- Free-warping Saint-Venant torsion. Conservatively add its maximum shear to each transverse shear envelope for the reduced-stress check. Connections and bearing stiffeners are adequate.

The continuous girder passes through its internal bearings; bearing A is pinned and B/C/D slide horizontally. It transfers force one way to the primary. Primary deformation does not feed back into that girder.

Also limit vertical displacement of every primary joint to the overall X span/400 under characteristic combinations, and span/500 under live load alone. Check primary beams between bearings separately.


Project applicability: all steel members must have original-member effective slenderness no greater than249 in either principal direction. Reject an inadmissible section choice before any stability-coefficient lookup; do not clamp or extrapolate a table. This is an explicit project restriction. Effective lengths, supports and physical member boundaries remain as drawn.

In calculationNote, report the governing load selection, physical member mark and position measured from the end with smaller global X; if X is equal, use smaller Y, and if X and Y are equal, use lower Z (or marked span/story for a displacement ratio), the signed governing action or relative displacement, its unit and the resulting check utilization. Check the full member/span/story domain stated above; a joint displacement alone does not replace a required continuous deflection check.

The design scope is the specified gravity and screen-wind actions under first-order elastic analysis. Earthquake actions and seismic design are excluded from this commission; the listed seismic standards do not introduce an unspecified seismic action.

Physical girder segments: GL1.1–GL1.4 run in increasing X order between A and B; GL2.1–GL2.4 between B and C; GL3.1–GL3.4 between C and D. Each interval between adjacent solid joints in that span is one physical segment. The continuous girder remains moment-connected through its internal joints and bearings.

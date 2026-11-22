# Structural assessment commission — issue 4

Build the calculation model from the drawings, derive actions and load transfer, and complete this assessment. Floors and roofs contribute actions and mass, with no stiffness. Include member self-weight in D and omit second-order effects.

Derive X-direction lumped masses from D+0.5Q gravity, distributing to member ends while conserving resultant and first moment. Use the physical members and joints shown in the drawings for this lumping. Preserve that joint-mass distribution if the analysis mesh is refined; new mesh joints receive no additional mass. Omit inertia at X-fixed supports. Mass units are tonnes.

Apply uniform X base acceleration from excitation.csv (g). Duration 1.2 s, time step 0.01 s, damping ratio 0.04.

Owner revision: Restore only Q to its original zones; retain the added permanent equipment and all other conditions.

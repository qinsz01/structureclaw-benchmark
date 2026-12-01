# Structural assessment commission — issue 4

Model the drawings and derive loads and load transfer. Floors/roofs add loads and mass, no stiffness; include self-weight in D. Omit second-order effects.

Form X-direction lumped M (tonnes) from D+0.5Q only, distributing to drawn physical end joints preserving resultant and first moment. Mesh refinement retains these masses and adds none at new nodes; omit inertia at X-fixed supports.

Apply uniform X base acceleration from excitation.csv (g): 1.2 s, 0.01 s steps. Rayleigh damping C=αM+βK uses M above and full elastic K, retaining inertia-free DOF stiffness. Set 4% damping at each of the first two finite positive natural frequencies, without effective-mass selection.

Owner revision: Restore only Q to its original zones; retain the added permanent equipment and all other conditions.

Report earthquake increments from zero initial incremental displacement and velocity, without static/gravity offsets. Displacement is relative to the uniformly moving supports; member actions are elastic increments. Support reactions include inertia and damping; label any components so they reconstruct the full dynamic increment.

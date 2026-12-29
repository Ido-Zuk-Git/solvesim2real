# Sizes, fixed before the first corrected run of this fix (2026-12-28, Corrector)
- DOOR_MASS_PER_AREA 15.2 kg/m2: empty door, 13.45 kg / (1.276 x 0.695 m) = 15.17 (case source S2). Not the demo's 36.06 (full food load): the modelled door bins are empty.
- GASKET_PULL 12 N/m: chosen so that the median over the hinged doors of the 50 models is 25 N at the handle, hinge friction included (case source S1), from runs/survey_as_is.jsonl.
- GASKET_RANGE 0.05 m: 4 degrees (S1, Fig. 1 top) at a door width of 0.7 m.

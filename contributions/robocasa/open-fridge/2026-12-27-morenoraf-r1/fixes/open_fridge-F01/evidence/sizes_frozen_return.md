# Sizes and seeds of the return, fixed before any run with them (2026-12-28, Corrector)
- Law: the seal is one pressure on the door's front (pull-off force = pressure x area; about the hinge, x half the width). Reason: S1 names suction as the cause; S2's two doors fit one pressure (141 to 158 Pa) but not one force per length.
- SEAL_PRESSURE 65 Pa: the median of the 83 hinged doors then needs 25 N at the handle, hinge friction included (S1, 13 household appliances). `scripts/seal_law.py runs/survey_as_is.jsonl`. No flip result was used.
- DOOR_MASS_PER_AREA 15.2 and the 0.05 m range: unchanged.
- Strong seal, for point 3 of the review: 150 Pa (mean of S2's four values), at most 66.7 N at the latch edge (S3).
- Seeds, for both: all 80 (single door 0-49, French doors 0-29), the set of the first count, 21 of 80. No choice among them.

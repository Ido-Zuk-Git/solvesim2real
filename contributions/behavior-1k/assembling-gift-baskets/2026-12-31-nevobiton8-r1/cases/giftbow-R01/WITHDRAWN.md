minor: 3 of 24 results change (2 success to failure, 1 failure to success); a harmless change flips 1 of 48: unclear

(Pooled with 0-11, the seeds on which the candidate was found and the correction settled. On the unused seeds 12-23 alone:
`1 of 12 results change (1 success to failure, 0 failure to success); a harmless change flips 0 of 24: unclear`.)

# What is wrong
The two fingers of an R1 Pro hand are two independent joints in the simulator, each with its own 100 N motor
(`OmniGibson/omnigibson/controllers/multi_finger_gripper_controller.py:246`, `robots/robot.py:3494`). The defect is real and
large, but correcting it was not shown to change the results of this scene more often than a harmless change does. The test is
`unclear`, not `does not flip`: it does not show that the defect has no effect.

# Do the real fingers move by equal amounts?
Well supported, but for this exact gripper still an inference: no source found says it in words.
- For the maker's G1Z gripper, its own URDF couples the fingers: `<mimic joint="gripper_finger_left_joint" multiplier="-1" offset="0">`
  (`a1z_description/a1z_g1z_description/urdf/A1Z_G1Z.urdf`, https://github.com/userguide-galaxea/URDF , commit a19269bcff8c; also `LEMO.urdf`).
  The G1Z is a sibling model, not the one on the R1 Pro.
- The R1 Pro carries G1 grippers, "Gripper DOF: 1DOF" (https://docs.galaxea-dynamics.com/R1Pro/en/docs/2026/ , Performance Parameters and Robotic Arm).
- "G1 is composed of one motor, two clips, and one specially designed joint module"
  (https://userguide-galaxea.github.io/Product_User_Guide/Guide/A1/Hardware_Guide , End-Effector).
- The maker's drawing (`docs/en/Guide/A1/assets/G1_size.png`, https://github.com/userguide-galaxea/Product_User_Guide , commit aca42753cc03)
  shows a symmetric open gripper on one motor housing. That is consistent with equal motion; the mechanism inside is not drawn.
- Against: the maker's R1 Pro URDFs have two finger joints and no mimic. `urdf_r1pro_2025.urdf` gives each 100 N and 0.25 m/s, as the
  simulator does; `r1pro_2026.urdf` has them with zero limits. So the simulator follows the maker's 2025 file.

# The defect on recorded state
- Published demonstrations (`evidence/demonstrations.txt`): in all 30 seeds with a bow, cookie or cheese the median |q1 - q2| after closing is
  12.8 to 47.0 mm; with the 6 candles at most 2.1 mm.
- Seeds 0, 2, 4, 10 at 120 Hz (`evidence/fingers.txt`): as is up to 50.0 mm apart; with the correction at most 0.11 mm.

# The correction, and those rejected (all on seeds 0-11; `evidence/couplings_compared.txt`, `evidence/diffs/`)
| diff | what it does | verdict |
|---|---|---|
| couple (Scout) | the finger ahead waits | rejected: the waiting finger's force is lost, so the hand stalls. With lockstep seed 10 succeeds, so its flip there is not robust |
| mimic_hard, mimic_soft | engine mimic joint, rigid or compliant, finger 2 without a drive | rejected: rigid throws the arm off before closing (item 136 to 437 mm from the hand in seeds 4, 8, 10); compliant leaves the fingers up to 50 mm apart |
| lockstep | the finger ahead waits, its force goes to the other | rejected: the fingers walk inwards in alternating strokes and push the bow of seed 0 out; no real linkage does that |
| tendon | PhysX fixed tendon | rejected: no visible effect in seeds 2, 4, 10 |
| **mimic_arm = `demo.diff`** | rigid mimic, finger 1 with 200 N, 0.1 kg reflected inertia per finger | used: fingers equal, arm undisturbed. The inertia is an `estimate:` with no source; without it the arm is thrown off |

`demo.diff` was frozen before any result of seeds 12-23 was seen. An earlier call on those seeds with `couple.diff` was stopped
before it finished, and no result of it was read (`runs/flips_couple/`).

# Flip test (`evidence/flips_12-23.md`, `evidence/flips_pooled_0-23.md`)
- Harmless change: finger force +5 % and -5 %. Pooled 3 of 24 against 1 of 48: one-sided Fisher p = 0.105.
- Seed 2 (saved): as is one finger jams and the other pushes the bow 34 mm across the hand. Seed 10 (lost): one finger is blocked and a rigid
  linkage stops both; +5 % force alone loses this seed too. The blocker is probably the table (the hand is 2 cm above it); its contact was not measured.
- Seed 21 (cheese, lost with the correction): not examined at 120 Hz.
- Inertia alone (`arm_only.diff`) changes 0 of 12 on seeds 0-11 (`evidence/pushes_mimic_0-11.md`); not run on 12-23.

# Second source: 162 recorded bow grasps (`evidence/replay_stats.txt`)
Replayed from 1 and 2 actions before closing with a copy of the lead's script. Outcome `held`: the grasp assist holds the bow up to 30 actions
after closing. The lead's outcome (fingers under 2 mm apart) would count a stalled empty hand as held.
| change | held, start 1 / 2 (as is 83 / 87) | outcomes changed of 162, start 1 / 2 |
|---|---|---|
| rigid coupling (`demo.diff`) | 81 / 86 | 40 / 43 |
| inertia only | 98 / 96 | 27 / 31 |
| force +5 % | 82 / 80 | 11 / 17 |
| force -5 % | 88 / 87 | 13 / 18 |
- The coupling changes individual grasps more often than 5 % of force does, and more often than inertia alone (one-sided p = 0.012 and 0.021), but
  gains and losses cancel: net -2 and -1.
- This does not replace the flip test: it is one second of a grasp, not an episode; bows only; the actions were recorded with uncoupled fingers;
  the two starts are not independent; and the outcome was defined here.

# Which explanation holds
The missing coupling is a modelling error that the simulator shares with the maker's own 2025 URDF. In this scene the grasp assist fixes the item to the hand
after 0.3 s of contact with both fingers, so an episode depends on the coupling only when that first contact is marginal.

# Not done
- Finger force at the maker's figures (150 N rated, 350 N peak, R1 Pro page): not run, because the case was already withdrawn.
- Seeds 24-35 are the Judge's and were not used.
- Upstream: GitHub issue searches (gripper mimic; R1Pro gripper finger; gripper fingers independent; finger joint coupled) found nothing on this defect. The Scout
  searched the 35 open pull requests; that was not repeated.

# Worth passing on
- The rigid engine mimic joint works on this robot once the fingers have some reflected inertia. That answers the Scout's open question in C01.
- With more seeds this could be tested again: about 1 in 8 results changed here, too few to separate from chance with 24 seeds.
- Inertia alone raised the held bows (83 to 98 at start 1, p = 0.006; 87 to 96 at start 2, p = 0.15). The simulator gives these geared joints zero
  inertia. A sourced value for the G1 motor would make that a candidate of its own.

# Commands (from the workspace root, `RUN` as in `SCENE.md (not included)`)
```bash
C=pjl/cases/giftbow-R01; H=sim/uplift/e94a72b8f128/probes; export RUN="python3 sim/tools/run.py"
python3 pjl/flip.py --out $C/runs/flips --base $C/base.diff --fix $C/demo.diff --harmless $H/force_up.diff --harmless $H/force_down.diff --seeds 12-23 --all
python3 pjl/flip.py --out $C/runs/flips_pooled --base $C/base.diff --fix $C/demo.diff --harmless $H/force_up.diff --harmless $H/force_down.diff --seeds 0-23 --all
python3 pjl/flip.py --out $C/runs/push_mimic --base $C/base.diff --push mimic_arm=$C/runs/diffs/mimic_arm.diff --push arm_only=$C/runs/diffs/arm_only.diff --seeds 0-11
bash $C/runs/scripts/probes.sh 0,2,4,10 mimic_arm          # 120 Hz records
bash $C/runs/scripts/replays.sh mimic_arm $C/demo.diff     # 324 replays, 13 minutes; `as_is none` for the baseline
```

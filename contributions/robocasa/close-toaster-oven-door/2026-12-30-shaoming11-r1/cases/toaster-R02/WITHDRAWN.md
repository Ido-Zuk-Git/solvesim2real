minor: at the high end of the sourced range (hand housing μ 0.7) "0 of 12 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 24: does not flip"; only the low end (μ 0.2) flips, and no source says which end the real housing is at

# toaster-R02 withdrawn: C01 Panda gripper friction against fixtures

## What holds
- The wrong parameter is real for one part only, the hand housing. `hand_collision`
  (`robosuite/models/assets/grippers/panda_gripper.xml:18`) sets no friction, so MuJoCo uses its default of 1, and the
  max rule gives 1 against the door. The sourced range for plastic or metal on glass or steel is 0.2-0.7
  (`sourced_friction.md`).
- The finger bodies (1) and pads (2) are **dropped**. Their current values lie inside the honest range. Franka's own
  description gives the finger links Gazebo μ 1.13 ("Rubber/Rubber") and calls the tip a "rubber tip". Rubber on glass
  or steel measures about 1 to more than 4 (NBS RP1463; Roymech 1-4). See `sourced_friction.md`.
- No source narrows the housing within 0.2-0.7. Franka's manuals R50010/220010, the Panda handbook and franka.de do not
  name its material. So both ends were tested, as instructed, and the correction was not chosen by its result.
- Whether correcting the housing matters depends on that unknown number:
  - **μ 0.7** (aluminium-steel 0.61/0.47, glass-metal 0.5-0.7): no result changes.
    - Middle third: "0 of 12 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 24: does not flip" (`evidence/flips_0.7.md`).
    - First third: 0 of 12 change (`evidence/settle_first_pushes.md`).
  - **μ 0.45** (mid-range, first third only): 0 of 12 change. Seed 20 gets closer but still fails (door_norm_min 0.060 -> 0.018).
  - **μ 0.2** (polyethylene-steel 0.2, the lowest plastic row):
    - Unused seeds (middle third): "2 of 12 results change (0 success to failure, 2 failure to success); a harmless change flips 0 of 24: unclear" (`evidence/flips_0.2.md`; seeds 2 and 5 rescued, the only failures there).
    - Pooled with 0, 1, 3, 4, 6, 8, 9, 20, 22, 23, 25, 33 (the settling seeds, on which seed 20 was already seen to flip): "3 of 24 results change (0 success to failure, 3 failure to success); a harmless change flips 0 of 48: flips" (`evidence/flips_0.2_pooled.md`).
    - No result is spoiled at any value.
- Taking 0.2 as the demo correction would mean choosing the value because it flips, which is not allowed. With the
  housing anywhere from mid-range to the top of its sourced range, a real hand would give the same results as the
  simulator. So the case is minor unless the housing's friction is measured.
- The Scout's description of the mechanism on seed 1 is not borne out: seed 1 fails at every housing value tested
  (door_norm_min 0.027 as is, 0.020 at μ 0.2).

## The tests (all with --base pjl/cases/toaster-R02/base.diff, empty: the pinned commit)
- **Harmless controls**, as the human asked: the same geom, the same `priority="1"`, μ 1.05 and 0.95, which is 5 % around
  the *current* effective value 1 (`evidence/diffs/hand_up5.diff`, `hand_dn5.diff`). They flip 0 of 48 pairs.
- **The priority setting alone** at the current value (μ 1, `evidence/diffs/prio_hand.diff`) changes no result on any of
  the 24 seeds (`evidence/settle_first_pushes.md`, `evidence/prio_middle_pushes.md`).
  - Its runs are bit-identical to as-is on 21 of the 24 seeds.
  - The 3 that differ (1, 32, 33) are exactly the seeds where the hand touches an oven knob. Knob geoms have μ 100 and
    the priority makes that pair take 1 (`evidence/grip_contacts_asis.json`, `evidence/geom_params.json`).
- **Contact survey**, as is, 24 seeds (`evidence/scripts/grip_contacts.py`; every state hash equals the baseline). The
  housing does carry the largest share of the gripper's normal impulse on the door and handle: 14436 N s, against
  13385 for the fingers and 10512 for the pads, summed over the 24 seeds. MuJoCo's rule that priority takes friction,
  condim, solref and solimp from the higher-priority geom: Modeling, "Contact parameters"
  (`runs/sources/mujoco_modeling.rst`).
- **Sources**: `sourced_friction.md`, with saved copies in `runs/sources/`.

## Commands
```bash
C=pjl/cases/toaster-R02; D=$C/evidence/diffs
python3 $C/evidence/scripts/mkdiff.py $C/runs/sim $D/hand_0.2.diff 0.2 - -     # likewise 0.45, 0.7, 1 (prio_hand), 1.05, 0.95
python3 pjl/flip.py --out $C/runs/settle_first --base $C/base.diff --push prio_hand=$D/prio_hand.diff --push hand_0.2=$D/hand_0.2.diff --push hand_0.45=$D/hand_0.45.diff --push hand_0.7=$D/hand_0.7.diff --seeds 0,1,3,4,6,8,9,20,22,23,25,33
python3 pjl/flip.py --out $C/runs/prio_middle --base $C/base.diff --push prio_hand=$D/prio_hand.diff --seeds 2,5,7,13,14,15,16,21,26,27,28,32
python3 pjl/flip.py --out $C/runs/flips_0.2 --base $C/base.diff --fix $D/hand_0.2.diff --harmless $D/hand_up5.diff --harmless $D/hand_dn5.diff --seeds 2,5,7,13,14,15,16,21,26,27,28,32
python3 pjl/flip.py --out $C/runs/flips_0.7 --base $C/base.diff --fix $D/hand_0.7.diff --harmless $D/hand_up5.diff --harmless $D/hand_dn5.diff --seeds 2,5,7,13,14,15,16,21,26,27,28,32
python3 pjl/flip.py --out $C/runs/flips_0.2_pooled --base $C/base.diff --fix $D/hand_0.2.diff --harmless $D/hand_up5.diff --harmless $D/hand_dn5.diff --seeds 2,5,7,13,14,15,16,21,26,27,28,32,0,1,3,4,6,8,9,20,22,23,25,33 --all
EXP=$(python3 -c "import json;print(json.load(open('pjl/scout/runs/r02/as_is/s1/run.json'))['export'])")
MUJOCO_GL=disabled PYTHONPATH=$EXP:sim/robocasa-8471065f52d0 pjl/capped.sh $PY $C/evidence/scripts/grip_contacts.py $C/runs/grip_contacts_asis.json 0 1 3 4 6 8 9 20 22 23 25 33 2 5 7 13 14 15 16 21 26 27 28 32
MUJOCO_GL=disabled PYTHONPATH=$EXP:sim/robocasa-8471065f52d0 pjl/capped.sh $PY $C/evidence/scripts/geom_params.py $C/runs/geom_params.json 0 1 3 4 6 8 9 20 22 23 25 33 2 5 7 13 14 15 16 21 26 27 28 32
python3 $C/evidence/scripts/table.py $C/runs/flips_0.2_pooled      # per-seed success, door_norm_min/end
```

## What would decide it
A measured sliding friction coefficient of the Franka Hand housing on a toaster-oven door's glass and steel, for example a
tilt or pull test. At μ <= about 0.2-0.3 the low-end result applies; at μ >= 0.45 nothing in this scene changes.

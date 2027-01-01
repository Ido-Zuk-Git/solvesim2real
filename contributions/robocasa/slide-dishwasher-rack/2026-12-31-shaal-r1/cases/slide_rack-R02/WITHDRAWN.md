intended and documented behavior, not refuted: the controller uses the exact inertia of the simulated arm on purpose; most of the excess stiffness comes from the placeholder arm model (known, robosuite pull request 878), and what remains is a choice of controller

Not withdrawn as minor: correcting it does change results (below, "Flip tests"). `demo.diff` is kept for the record only.

## Which explanation holds
1. **Intended and documented.** `sim/robosuite/docs/modules/controllers.rst:149` says the inertia matrix scales the error "to remove the dynamic effects of the mechanism"; line 183 and following describe the same dynamically consistent formulation for OSC_POSE. The mechanism in the simulator includes the motors' inertia: MuJoCo defines `armature` as additional joint inertia, usually from a geared rotor [S1]. Leaving it out breaks the documented property. Measured (`evidence/drive.md`, free hand, acceleration given / asked): 1.00 as is, 0.43 (0.35 - 0.46) with links only.
   Isaac Lab's OSC tutorial likewise passes the simulator's own mass matrix to its controller without subtracting anything [S2]. Whether that matrix holds the armature there was not checked.
2. **Most of the excess is a known finding.** Median translational stiffness (kp x Lambda) at 60 postures of seed 1: 2424 N/m as is; 772 N/m with pull request 878 and the controller untouched; 524 N/m with 878, links only and the residual of deoxys (nearest to a real arm with that controller). So 878 alone takes the excess over that reference from 4.6 to 1.5 times.
3. **The rest is a choice of controller, and no single real value exists.** The reference is one lab's controller (deoxys [S3]), which itself adds 0.1, 0.5, 0.5 kg m2 at joints 5 to 7 to Franka's matrix, uses a rotational kp of 250 and adds joint-limit avoidance. Links only gives 279 N/m, with that residual 524 N/m: the answer depends as much on the tuning residual as on the motors' inertia.
4. **Real response not established.** libfranka's `mass()` has no rotor term [S4]. Whether the robot itself adds or hides rotor inertia is listed as not verified on hardware [S5]. With 878 and deoxys' matrix the free-hand response would be 0.65 if the rotors are felt and 1.97 if the torque loop hides them, so it cannot be said that the links-only simulator moves more like the real arm.

What stands: at equal kp, libfranka's matrix gives less static stiffness than robosuite's. That is a sim-to-real difference worth knowing when gains are transferred, not a wrong computation.

## Flip tests
As is = `base.diff` (pinned commit + slide_rack-F01). `demo.diff` changes only the OSC, not the hold of slide_rack-F01. Harmless: 5 % more and 5 % less armature in the controller's matrix.

| test | result | file |
|---|---|---|
| links only, unused seeds (middle third) | 2 of 25 results change (1 success to failure, 1 failure to success); a harmless change flips 0 of 50: unclear | `evidence/flips.md` |
| links only, pooled with the first third | 6 of 50 results change (2 success to failure, 4 failure to success); a harmless change flips 0 of 100: flips | `evidence/flips_pooled.md` |
| links + deoxys residual, middle third | 2 of 25 results change (1 success to failure, 1 failure to success); a harmless change flips 0 of 50: unclear | `evidence/flips_res.md` |
| links only, with 878, middle third | 9 of 20 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips | `evidence/flips878.md` |
| links + deoxys residual, with 878, middle third | 6 of 25 results change (3 success to failure, 3 failure to success); a harmless change flips 0 of 50: flips | `evidence/flips878_res.md` |

The changed seeds depend on which "real" matrix is used: in the middle third only `slide_rack` 17 is common to the first and third row, and with 878 links only gives only failures while the residual gives as many rescues as failures.

**Is it just a lower gain? Only partly.** Keeping the full matrix and lowering kp to the same median stiffness, middle third: with 878, kp x 0.36 changes 4 of 25 (all success to failure; `slide_rack` 4, `target` 2, 7, 14, all four among the 9 above) and kp x 0.68 changes 4 of 25 (3 and 1); on the current version, kp x 0.41 changes 2 of 25 (`slide_rack` 17, `target` 14). These had no harmless controls. In the first third, doubling kp on top of links only did not restore the results with 878 (still 6 of 10). So the matrix matters beyond one overall gain, and the withdrawal does not rest on this test. Files: `evidence/gain878.md`, `gain_cur.md`, `push_cur.md`, `push_878.md`.

## Limits
- Stiffness and response were computed at postures of one logged run (seed 1), in translation only.
- No hardware measurement of a Franka arm under this controller was found. One that shows its free-hand response and static stiffness would settle points 3 and 4 and could reopen the candidate, on top of pull request 878.

## Commands
```bash
CASE=pjl/cases/slide_rack-R02; PY="$(python3 sim/tools/run.py --python)"
python3 sim/tools/run.py --clone $CASE/runs/sim --base $CASE/base.diff
bash $CASE/evidence/q1.sh    # first third, variants; logged seed 1 on both versions
bash $CASE/evidence/q2.sh    # middle third, flip tests
bash $CASE/evidence/q3.sh    # gain tests; pooled flip test
PYTHONPATH=sim/tools/lib pjl/capped.sh $PY $CASE/evidence/drive.py $CASE/runs/as_is $CASE/runs/s1_878 $CASE/evidence/drive.md
```
The scripts read the variants in `runs/diffs/` (copies: `evidence/diffs/`; the last three were made by `evidence/mk.py`, the others by an earlier state of it). Pull request 878 is applied with the Scout's `pjl/scout/runs/r02/diffs/base878.diff`.

## Sources
- S1 | https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/XMLreference.rst | joint attribute `armature`
- S2 | https://raw.githubusercontent.com/isaac-sim/IsaacLab/main/scripts/tutorials/05_controllers/run_osc.py | line 321, `mass_matrix = robot.data.mass_matrix...`, passed to the controller at line 259
- S3 | https://raw.githubusercontent.com/UT-Austin-RPL/deoxys_control/main/deoxys/franka-interface/src/controllers/osc_impedance.cpp and deoxys/config/osc-pose-controller.yml | `M = M + residual_mass_vec_`; kp 150 / 250; residual 0, 0, 0, 0, 0.1, 0.5, 0.5 (the Scout's saved copies)
- S4 | https://raw.githubusercontent.com/frankarobotics/libfranka/main/src/robot_model.cpp | `RobotModel::mass`: Pinocchio `crba` on the URDF, no rotor term (the Scout's saved copy)
- S5 | https://github.com/personalrobotics/mj_franka/pull/118 ("Not verified") and /pull/130 ("Limits") | rotor inertia in Franka's own controller or model unverified on hardware
- S6 | https://github.com/ARISE-Initiative/robosuite/pull/878 | open; real link inertias and armature 0.6057 to 0.2055 kg m2
- S7 | https://github.com/ARISE-Initiative/robosuite/issues/330 | closed; the armature in the matrix explained by a user, no change made

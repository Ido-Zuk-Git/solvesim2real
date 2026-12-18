# Fix review door-F01

## answers

| F | answer | reason | evidence |
|---|---|---|---|
| F1 | no | The Panda drive and Franka Hand select automatically and the control trajectories match bit for bit. Stock joint mass and inertia randomization still produces an unrealizable Panda wrist. | [Generality and geometry checks](runs/review/extra-revision-2/validation.txt) |
| F2 | no | The independent Door seed 1 wall median rose 6.29% across 40 pairs, with every leave-one-pair estimate above 5%. TwoArmLift measured 5.31% across 12 pairs. | [Timing statistics](runs/review/extra-revision-2/timing-final.txt), [all 360 samples](runs/review/extra-revision-2/timing-samples.tsv), [variability and gate](runs/review/notes.md#independent-5-gate) |
| F3 | yes | The documented engine implements inertia-box drag and motor clipping. Robosuite's model assets set mass properties and ratings, and its shared arm controller owns the force history and slew. | [Physical and code trace](runs/review/notes.md#final-review-after-the-second-human-authorized-extra-revision), [post-suite export audit](runs/review/extra-revision-2/audit.after-tests.txt) |
| F4 | no | Door, restart, hardware and regression checks reproduce. At stock dynamics seed 46 the wrist's mass-normalized quadratic expectation is 0.005869 below the combined visual and collision hull minimum. | [Stock draw](runs/review/extra-revision-2/wrist.joint-randomization.retry2.out), [replay](runs/review/extra-revision-2/replay-metrics.out), [hardware](runs/review/extra-revision-2/hardware.out), [test status](runs/review/extra-revision-2/full-suites-status.txt) |
| F5 | yes | Isolated interventions establish separate needs for effort bounds, inertia and applied-force history. One optional force snapshot serves both stepping paths and the Jacobian reuse preserves both reference layouts. | [Ablations](runs/review/extra-revision-2/ablation-summary.txt), [live-limit isolation](runs/review/extra-revision-2/validation.txt), [reference equivalence](runs/review/extra-revision-2/reference.out) |

## outcome

reject
returned before: yes

## points

1. Use the effective motor bounds and track the torque the motor actually applied across live limit changes. In Lift JOINT_TORQUE with gravity disabled, derating J5 to ±3 N·m for one step forces the first drop. Restoring ±12 N·m on the next step jumps from ±3 to nearly ±12 N·m at about 4500 N·m/s, even though ±4.999998 N·m is feasible. Add a signed regression for restoration and retain the corrected original pause. See runs/review/extra-revision-1/motor_live.py, motor_live.1.json and motor_live.-1.json. | answered
2. Keep the perturbed link 7 mass distribution realizable inside the compiled wrist geometry across the stock ±2% inertia range. The nominal fit is supported and the triangle inequality holds, but factors [0.98, 1.02, 1.02] and inertia-only DynamicsModder draw 3779 with seed 0 violate a concave quadratic bound over the combined visual and collision hull. Demonstrate a geometry-supported perturbation range or mass distributions for all corners at fixed mass and center. Revalidate the affected nominal fit, hardware comparison and replay evidence. See runs/review/extra-revision-1/wrist_bound.py, wrist_bound.txt, wrist_draw.py and wrist_draw.json. | answered

## checks_run

```bash
pwd # Confirmed the isolated workspace.
git status --short # The workspace root is a file snapshot. The nested upstream repositories contain Git metadata.
rg --files --hidden -g 'AGENTS.md' -g 'README*' -g 'reviewer.md' -g '*door-F01*' -g '!.git' -g '!.venv' # Located role and evidence files.
cat pjl/reviewer.md pjl/README.md pjl/lessons.md (not included) pjl/history.md (not included) pjl/corrector.md pjl/config.json SCENE.md (not included) sim/version.json # Read review and scope rules, cap conventions, pin and 5% limit.
sed -n '483,515p' pjl/formats.md # Checked the final review template and status values.
F=pjl/fixes/door-F01
D=$F/runs/review/extra-revision-2
N=$F/runs/extra-revision-2
C=pjl/cases/door-R01
U=pjl/fixes/runs/upstream
PIN=5ce6643f3092639d08f7b0f90ed1c6a84f50552c
cat "$F/fix_review.md" "$C/verdict.md" "$C/ruling.md" "$C/case.md" # Preserved both numbered asks, the original restart evidence and BASE no.
rg -n '<h[1-4]|<summary|mujoco|franka' "$C/explanation.html" # Traced the case's force reconstruction and hardware sources.
sed -n '705,900p' "$F/fix.md" # Read the completed submission, interactions, review answers and timing disclosure.
cat "$F/evidence/extra-revision-2/README.md" "$N/timing-plan.md" # Read the frozen revision handoff and previous timing design.
python3 -B sim/tools/run.py --python # Confirmed the pinned interpreter path.
sim/env-5ce6643f3092/bin/python -B -c 'import sys,mujoco,scipy; print(sys.version, mujoco.__version__, scipy.__version__)' # Saw Python 3.13.5 and MuJoCo 3.9.0.
git -C "$U" rev-parse pjl/door-F01 # Resolved 6760d917886a89f28266ef08c24f8793eab98231.
git -C "$U" merge-base "$PIN" pjl/door-F01 # The pin is the merge base.
git -C "$U" diff --check "$PIN" pjl/door-F01 # The delta passes Git whitespace checking.
git -C "$U" diff "$PIN" pjl/door-F01 -- robosuite/controllers robosuite/utils robosuite/models tests/test_robots/test_panda.py # Read the full assets, drive, snapshot, Jacobian and tests.
git -C "$U" diff 4ff1abbb 6760d917 --stat # Identified the last revision's separable wrist and drive changes.
git -C sim/robosuite grep -nE 'class .*Panda|panda_gripper.xml|panda/robot.xml' -- robosuite/models/robots robosuite/models/grippers # Traced Panda derivatives and independent gripper selection.
git -C sim/robosuite grep -nE 'composite_controller.run_controller|actuator_ctrlrange' -- robosuite/robots # Traced control writes on fixed, wheeled and legged robots.
rg -n 'inertia_perturbation|mass_perturbation|def mod_inertia|def mod_mass' sim/robosuite/robosuite/utils/mjmod.py # Confirmed independent stock perturbations.
rg -n 'DEFAULT_DYNAMICS_ARGS|randomize_mass|def randomize_domain' sim/robosuite/robosuite/wrappers/domain_randomization_wrapper.py # Confirmed the public wrapper's defaults.
python3 -B "$D/timing.py" run 0 16 > "$D/timing.log" 2>&1 # Completed the first 96 fixed, serial AB and BA pairs.
python3 -B "$D/audit.py" > "$D/audit.txt" 2>&1 # Checked commit and patch bytes and every tracked file in the actual exports.
python3 -B "$D/submitted-timing.py" > "$D/submitted-timing.txt" # Recomputed all 216 submitted pairs and retained the host interruption samples.
python3 -B "$N/resume/verify.py" > "$D/submission-verifier.txt" 2>&1 # Matched staged deltas, the case video inputs and the archived clip digest.
python3 -B "$D/timing.py" report 0 16 > "$D/timing-first.txt" # The mobile and seed 1 bootstrap intervals still crossed 5%.
python3 -B "$D/compare-timing.py" # The first 192 samples matched archived state and action provenance.
python3 -B "$D/timing.py" run 16 28 > "$D/timing-extension.log" 2>&1 # Completed the prespecified 36 additional pairs.
python3 -B "$D/timing.py" report 16 28 > "$D/timing-extension.txt" # Reported the extension alone.
python3 -B "$D/timing.py" report 0 28 > "$D/timing-report.txt" # Reported all 132 pairs before the secondary confirmation.
bash "$D/checks.sh" physics > "$D/physics-status.txt" 2>&1 # Ran both signs and stepping modes, original restart, drive and wrist isolation, fixed-mass certificates and additional environment probes.
B="$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["export"])' "$N/B0/run.json")" # Selected the byte-verified final export.
CAP=6G MUJOCO_GL=disabled PYTHONPATH="$B:$PWD/$F/runs/deps" python3 -B "$F/runs/review/extra-revision-1/queued.py" sim/env-5ce6643f3092/bin/python -B "$D/joint-randomization.py" > "$D/wrist.joint-randomization.retry.out" 2> "$D/wrist.joint-randomization.retry.err" # The local dependencies resolved the wrapper import. A list-versus-tuple check in the probe needed correction.
bash "$D/checks.sh" regressions > "$D/regressions-status.txt" 2>&1 # Baseline and frozen smoke passes. Both old signed restorations and the original rejected pause failed at the expected assertions. All three frozen focused checks passed.
CAP=6G MUJOCO_GL=disabled PYTHONPATH="$B:$PWD/$F/runs/deps" python3 -B "$F/runs/review/extra-revision-1/queued.py" sim/env-5ce6643f3092/bin/python -B "$D/joint-randomization.py" > "$D/wrist.joint-randomization.retry2.out" 2> "$D/wrist.joint-randomization.retry2.err" # The real stock wrapper draw at seed 46 violates the combined-hull bound.
python3 -B "$D/validate.py" > "$D/validation.txt" 2>&1 # Verified all transition oracles, fixed-mass witnesses, the joint randomization result and the independent Sawyer and PandaDexRH comparisons.
bash "$D/checks.sh" replay > "$D/replay-status.txt" 2>&1 # Reran the case with the pin, submitted patch, cumulative patch and both ablations. Each archive comparison, nominal hardware rerun, independent one-factor test, Jacobian check and video regeneration passed.
cat "$D/clip-digest.out" # The submitted clip and fresh render are byte-identical. The submitted clip also decoded successfully.
python3 -B "$D/timing-confirmation.py" > "$D/timing-confirmation.log" 2>&1 # Completed the separate fixed confirmation of 48 pairs.
python3 -B "$D/timing.py" report 28 40 > "$D/timing-confirmation.txt" # Reported the confirmation block alone.
python3 -B "$D/timing.py" report 0 40 > "$D/timing-final.txt" # Calculated medians, ranges, IQRs, paired resampling, leave-one-pair sensitivity and RSS for all 15 workloads.
python3 -B "$D/compare-timing.py" > "$D/timing-provenance.txt" # All 360 independent samples match the intended source, trajectory and available action digests.
python3 -B "$D/timing-samples.py" > "$D/timing-samples.tsv" # Preserved all samples and the paths to their individual process logs.
bash "$D/checks.sh" full > "$D/full-suites-status.txt" 2>&1 # The independent pin and final suites passed serially with 261 and 268 passes, 61 skips each, and exit zero.
python3 -B "$D/audit.py" fresh > "$D/audit.after-tests.txt" # Rechecked the frozen branch and byte-verified actual exports after the full suites.
jobs -pr # All started command sessions exited and the shell had no remaining background job.
```

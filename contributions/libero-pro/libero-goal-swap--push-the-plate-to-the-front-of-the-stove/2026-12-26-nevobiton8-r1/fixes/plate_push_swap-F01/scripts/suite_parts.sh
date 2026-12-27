#!/usr/bin/env bash
# suite_parts.sh REPO REV REV0 OUT.jsonl : the upstream suite through pjl/suite.py in parts, one after another, each a fresh process
# (all in one process, the suite needs more than this machine's memory). One JSON line per part.
PY=$(python3 sim/tools/run.py --python); export MUJOCO_GL=osmesa; : > $4
part() { t=$1; shift; echo "$(date +%T) $t $*" >> $OUT.log; r=$(python3 pjl/suite.py --repo $REPO --rev $REV --against $REV0 --py $PY --tests $t "$@" 2>> $OUT.log); echo "$r" >> $OUT; }
REPO=$1 REV=$2 REV0=$3 OUT=$4
A="-q --continue-on-collection-errors"
part tests/test_grippers; for f in linear_interpolator variable_impedance; do part tests/test_controllers/test_$f.py; done
for c in None BASIC WHOLE_BODY; do for r in "(Baxter or IIWA or Jaco)" "(Kinova3 or Sawyer or UR5e or XArm7)" "(Spot or Tiago)" "Panda" "GR1 and not (Arms or Lower or Floating)" "(Arms or Lower)" "GR1Floating"; do
  part tests/test_controllers/test_composite_controllers.py --args="$A -k '$c and $r'"; done; done
part tests/test_robots/test_all_robots.py
part tests/test_robots/test_composite_robots.py --args="$A -k base_combinations"
for g in "Rethink or PandaG or Robotiq85" "JacoThreeFingerG or JacoThreeFingerD" "Wiping or Robotiq140 or BDG" "RobotiqThree" "(InspireLeft or InspireRight) and not GR1" "Fourier and not GR1" "(XArm7G or Suction or None) and not GR1" \
  "InspireLeft and GR1" "InspireRight and GR1" "FourierLeft and GR1" "FourierRight and GR1" "XArm7G and GR1" "Suction and GR1" "None and GR1"; do part tests/test_robots/test_composite_robots.py --args="$A -k 'gripper_combinations and ($g)'"; done
# test_all_environments.py and test_env_determinism.py: one test each, looping over all environments; too large in one process -> env_tests.sh
# test_action_playback.py, test_camera_transforms.py: fail to import on both versions (see fix.md)
part tests/test_renderers
echo "$(date +%T) done" >> $OUT.log

#!/usr/bin/env bash
# After chain_after.sh: upstream tests on the final branch, two more scene-cost repeats, 10 more env repeats on
# the active configs with the largest run-time difference and on one inactive reference.
cd <workspace>
W=$PWD; F=$W/pjl/fixes/ketchup_swap-F01
until [ -f $F/evidence/key.mp4 ] && ! pgrep -f "sim/tools/video.py" >/dev/null && ! pgrep -f chain_after.sh >/dev/null; do sleep 10; done
$F/runs/tests/pytest.sh pjl/fixes/runs/upstream $F/runs/tests/after.log
R0=4 REPS=5 $F/evidence/cost_scene.sh > $F/runs/cost2.out 2>&1
(cd <tmp> && flock <tmp>/slot_0.lock env CAP=6G $W/pjl/capped.sh python3 $F/evidence/driver.py $W/sim/exports/robosuite-5ce6643f3092-pinned-nodiff $W/sim/exports/robosuite-5ce6643f3092-pinned-91b50c7827b22513 $F/evidence/envs/envs_more.jsonl 10 200 TwoArmLift:Panda+Panda:default:0 PickPlaceCan:Panda:default:0 Lift:Panda:default:0 Lift:Sawyer@PandaGripper:default:0 Door:Sawyer:default:0) > $F/runs/envs_more.out 2>&1
echo chain2-done

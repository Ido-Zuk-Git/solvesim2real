# pick_place_can-R01

## id
pick_place_can-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
pick_place_can: a Franka Panda with its parallel gripper (the Franka Hand) follows a human demonstration, picks a can out of one bin and drops it in another

## kind
absent physics + wrong parameter + wrong modeling

## claim
The simulated Franka Hand starts closing 0.06 s after the command and shuts on the can in 0.26 s; the real one starts after about 0.2 s and needs about 0.5 s, so in a quarter of the test runs the arm would have lifted off before the can was held.

## bug_location
robosuite/models/grippers/panda_gripper.py:55; robosuite/models/assets/grippers/panda_gripper.xml:10; robosuite/models/assets/grippers/panda_gripper.xml:30

## bug
The gripper command acts in the same control step, on two independent finger motors whose force limit and damping allow 190 mm/s per finger.

## parts
- P1 | no delay between the close command and the start of the finger motion (the opening needs none, from the ramp of the integrated command: 0.31-0.32 s in corrected runs that hold the can, seeds 23 and 24; 0.34-0.35 s as is, seeds 23, 24, 28; real 0.26-0.32 s) | robosuite/models/grippers/panda_gripper.py:55 | kept
- P2 | the fingers close too fast: (20 N - 1 N)/100 N s/m = 190 mm/s per finger allowed, 136 mm/s for both together measured; real maximum 50 mm/s per finger | robosuite/models/assets/grippers/panda_gripper.xml:30 | kept
- P3 | the two fingers are not coupled, so the held can floats sideways with them (up to 1.1, 5.8, 1.4 mm in seeds 23, 24, 28; 0.00 mm corrected); in the real hand they mirror each other [S11]. Corrects this float only; does not affect success: without it demo.diff changes the same 12 of 40 results (demo 0-39) | robosuite/models/assets/grippers/panda_gripper.xml:10 | kept
- P4 | grip force 20 N per finger | robosuite/models/assets/grippers/panda_gripper.xml:10 | dropped: 40 N in total lies inside the hand's adjustable 30-70 N [S2]

## demo_correction
A close command takes effect 4 control steps (0.2 s) later (panda_gripper.py:55); finger damping 100 -> 435 N s/m and position gain 1000 -> 10000 N/m give 87 mm/s for both fingers together; a joint equality mirrors the fingers (panda_gripper.xml); it removes the sideways float and changes none of 40 results (demo 0-39). Force limit unchanged.
Only the bug: nothing outside the hand's drive changes.
Only a demo: the delay is counted in 50 ms control steps, so it is right only at 20 Hz, and its history is not cleared at a reset; a real fix needs a delay in seconds.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 28, side camera, 4x slower: as is the can is lifted; corrected the fingers close above it (4.35 s run time)
- flips.md | measurement | both | Q8,Q3 | all flip tests: 15 of 60 results change with demo.diff, 2 of 120 with a harmless change; without the delay 0 of 20; delay alone 4 of 20; delay 0.10 s 1 of 20, 0.15 s 7 of 20; without the finger coupling the same 12 of 40 as with it (demo 0-39)
- hold.txt | measurement | both | Q1,Q2 | runs that hold the can (seeds 23, 24): start of opening 0.35 s as is, 0.31-0.32 s corrected; sideways offset up to 1.1 and 5.8 mm as is, 0.00 corrected, 0.7 and 1.3 mm corrected without the coupling
- measure.json | measurement | both | Q1,Q2 | seed 28: both pads press after 0.264 s with the hand 7.9 mm up (as is); never (corrected), hand 47 mm up at 0.54 s
- sim_delay.txt | measurement | both | Q1,Q2 | start of closing 0.063 s as is, 0.202 s corrected; speed 136 and 87 mm/s
- real_delay.txt | measurement | none | Q1,Q5 | real hands, four datasets: speed 92-93 mm/s; start of closing median 0.40-0.43 s, of opening 0.26-0.30 s; arm lag behind its own commands
- real_delay_base.txt | measurement | none | Q1,Q5 | the same closings split into a fixed delay (0.18-0.25 s) and a waiting time (0 to about 0.4 s), attributed to the lab program by its published version [S7, S14]; the version used for each recording is not known
- real_camera.txt | measurement | none | Q5,Q7 | wrist camera, 128 closings with the arm still: motion starts at 0.27 s (0.22-0.32 s: the camera's own lateness, about 0.06 s, is uncertain by about one step, 0.05 s; correlation 0.141, 0.150, 0.144 at 0, 1, 2 steps), the width log says 0.23 s, so the log is at most about 0.01 s late
- lift_timing.txt | measurement | none | Q5,Q7 | the hand is 5 mm up after a median 7 control steps in 200 simulated demonstrations, 15 in 10 real ones of the same task
- real_can.txt | measurement | none | Q5 | the same real demonstrations: start of opening and lift time
- rise.txt | measurement | both | Q3,Q4 | hand rise after 0.54 s against H = 28.6 mm predicts 37 of 40 corrected results
- rise.json | measurement | both | Q3,Q4 | data of rise.txt
- scripts/ | code | none | Q3 | the scripts of all measurements
- diffs/ | code | none | Q3 | the diffs of the parts, delays and harmless changes

## why_problem
As is, closing starts 0.063 s after the command at 136 mm/s and both pads press the can after 0.264 s (sim_delay.txt, measure.json).
Expected: start after 0.18-0.25 s at 92 mm/s (real_delay_base.txt, real_delay.txt), so about 0.20 + 29/92 = 0.52 s.

## why_reality
Real Franka Hands: 4274 closings and 2981 openings in four datasets logged on Panda arms, fixed closing delay 0.18-0.25 s [S3-S6]; speed limit 50 mm/s per finger, 80 mm travel [S1, S2].
Franka calls long gripper times correct ("not realtime-ish"): 0.9-1.1 s for a 4 mm move, 0.24 s for a stop [S8].
The two fingers mirror each other: Franka's own description has a mimic joint [S11].

## sources
- S1 | https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf | page 1, table "Hand" | travel 80 mm, 50 mm/s per finger; continuous force 70 N
- S2 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | section 5, technical data table | force adjustable 30-70 N; travel 80 mm; speed 50 mm/s per finger
- S3 | https://huggingface.co/datasets/lerobot/austin_buds_dataset | data (action, state) and wrist video, 50 episodes; robot: Franka Emika Panda (arxiv.org/abs/2109.13841, real-robot experiments) | fixed closing delay 0.20 s; opening 0.26 s
- S4 | https://huggingface.co/datasets/lerobot/austin_sailor_dataset | data, 240 episodes, and the first 40000 wrist frames; robot: Franka Emika Panda (arxiv.org/abs/2210.11435, appendix) | fixed closing delay 0.20 s; opening 0.26 s; camera 0.27 s, uncertain by about 0.05 s
- S5 | https://huggingface.co/datasets/lerobot/austin_sirius_dataset | data, 559 episodes; robot: Franka Emika Panda (arxiv.org/abs/2211.08416) | fixed closing delay 0.25 s; opening 0.30-0.32 s
- S6 | https://huggingface.co/datasets/lerobot/utaustin_mutex | data, 1500 episodes; robot: Franka Panda (arxiv.org/abs/2309.14320, appendix) | fixed closing delay 0.18 s; opening 0.27 s
- S7 | https://github.com/UT-Austin-RPL/deoxys_control/blob/main/deoxys/franka-interface/src/gripper_control_node.cpp | main loop: move() and grasp() block; a repeated grasp is skipped after success, a repeated move is not | why a closing waits for the running open command and an opening does not (published version; the version used for each dataset is not known)
- S8 | https://github.com/frankarobotics/libfranka/issues/226 | profiling in the first post; reply of a Franka maintainer | 0.90-1.13 s per 4 mm move, 0.238 s per stop; "the numbers you see are correct"
- S9 | https://arxiv.org/abs/2602.10013 | appendix G, cross-gripper comparison (Franka Research 3) | "70-100 ms for the Franka Hand"; no method given
- S10 | http://downloads.cs.stanford.edu/downloads/rt_benchmark/can_real/ph/demo.hdf5 | robomimic real Can dataset, demos 0-9 | lift 13-17 control steps after the close command
- S11 | https://github.com/frankarobotics/franka_description/blob/main/end_effectors/common/franka_hand.xacro | joint finger_joint2: "<mimic joint=...finger_joint1>" | fingers coupled
- S12 | https://github.com/frankarobotics/franka_ros2/issues/92 | comment of 2026-08-24 | system 5.10.0 "significantly improved the latency", no number
- S13 | https://github.com/ARISE-Initiative/robosuite/blob/master/docs/algorithms/sim2real.md | section on sensors, line 92 | delay-free sensing called "often an unrealistic assumption"; no actuator delay mentioned
- S14 | https://zhuyifengzju.github.io/deoxys_docs/html/_sources/getting_started/overview.md.txt | section "Past research", "list of publications based on Deoxys" | lists the papers of all four datasets (arXiv 2109.13841, 2210.11435, 2211.08416, 2309.14320); gives no program version
- S15 | https://github.com/UT-Austin-RPL/MUTEX/blob/main/README.md | links at the top, "Real Robot Controller" | links to the Deoxys documentation

## strongest_objection
One paper gives 70-100 ms for a Franka Hand on the newer Franka Research 3 [S9], and at 0.10 s only 1 of 20 results changes.
Answer: it states no method; the simulated robot is the older Panda, and on Panda arms 4274 logged closings give 0.18-0.25 s, and by a camera the log is at most about 0.01 s late. At 0.15 s, below that range, 7 of 20 still change.

## flips
9 of 20 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips
Middle third, demo seeds 20-39. Other sets with the same demo.diff: demo 10-19 (untouched before) 3 of 10, controls 0 of 20: flips; fresh 10-19 3 of 10, controls 2 of 20: unclear; seeds 0-9 of both variants 0 of 20: does not flip. Together 15 of 60 against 2 of 120.
The force limit was restored to 20 N (P4 dropped) after a first middle-third run (also 9 of 20 and 3 of 10); demo 10-19 are the pairs untested before that change.

## alternatives
- intended or documented behavior | a statement that the gripper is idealised, or an option for its delay | robosuite documents sensor delay as a realism issue and says nothing of actuator delay [S13]; issue search "gripper delay", "gripper latency", "actuator delay": none about it | refuted
- an artifact of this scene's controller rather than the simulator | delay and speed would depend on the scene's script | both are set in the gripper model (panda_gripper.py:55, panda_gripper.xml:30); the lift timing is that of the published human demonstrations, 7 steps median over 200 (lift_timing.txt) | refuted
- the real system would do the same | real hands closing in about 0.26 s, real operators lifting as early | real closing starts at 0.18-0.25 s and runs at 92 mm/s; real operators lift after 13-17 steps against 7 (real_delay_base.txt, lift_timing.txt) | refuted
- the measured delay is the lab's software or network | the opening, which never waits, would start at once; the arm would lag as much | the program (Deoxys by [S14, S15]; published version read [S7], version used per recording not known) has a waiting time that is separated and left out (0 to 0.4 s, real_delay_base.txt); the opening, which in that version waits for nothing, still starts after 0.26-0.32 s; the arm, on the same computer, follows its commands within 0-1 step in two datasets; 3-4 steps in the other two, where this check does not decide (real_delay.txt) | refuted
- the logged finger width is itself late | the camera would see the motion before the log | camera 0.27 s, 128 closings, camera lag of about 0.06 s removed, uncertain by about one step (0.05 s), so 0.22-0.32 s; width log 0.23 s: at most about 0.01 s late (real_camera.txt) | refuted
- the results change because the scene flips at any touch | harmless changes would flip as many | 2 of 120 against 15 of 60 (flips.md); a rule without fitted numbers, rise after 0.54 s above 28.6 mm, predicts 37 of 40 (rise.txt) | refuted
- the slower fingers or the coupling cause the failures, not the delay | failures without the delay | 0 of 20 without it, 4 of 20 with the delay alone, 9 of 20 together; without the coupling the same 12 of 40 as with it, so the coupling has no part in the result (flips.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/pick_place_can-R01; S=$CASE/evidence/scripts; D=$CASE/evidence/diffs; OUT=$CASE/runs/repro; mkdir -p $OUT
$RUN --seed 28 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 28 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected" --t0 3.4 --t1 5.8
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam side --t0 3.6 --t1 5.0 --slow 4 --labels "as is" "corrected"
H="--harmless $D/damp105.diff --harmless $D/damp95.diff --all"
python3 pjl/flip.py --out $CASE/runs/flipsC --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 20-39 --scene "demo=$RUN"
python3 pjl/flip.py --out $CASE/runs/flipsA --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 10-19 --scene "demo=$RUN"
python3 pjl/flip.py --out $CASE/runs/flipsB --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 0-9 --scene "fresh=$RUN --variant fresh" --scene "demo=$RUN"
python3 pjl/flip.py --out $CASE/runs/flipsD --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 10-19 --scene "fresh=$RUN --variant fresh"
python3 pjl/flip.py --out $CASE/runs/push_parts --base $CASE/base.diff --push no_delay=$D/no_delay.diff --push delay_only=$D/delay_only.diff --push delay_100ms=$D/delay_100ms.diff --push delay_150ms=$D/delay_150ms.diff --seeds 20-39 --scene "demo=$RUN"
python3 pjl/flip.py --out $CASE/runs/push_coupling --base $CASE/base.diff --push no_coupling=$D/no_coupling.diff --push demo=$CASE/demo.diff --seeds 0-39 --scene "demo=$RUN"
HD=$CASE/runs/hold; L=""
for s in 23 24; do
  $RUN --seed $s --out $HD/as_is_$s --base $CASE/base.diff
  $RUN --seed $s --out $HD/corrected_$s --base $CASE/base.diff --diff $CASE/demo.diff
  $RUN --seed $s --out $HD/no_coupling_$s --base $CASE/base.diff --diff $D/no_coupling.diff
  L="$L $HD/as_is_$s $HD/corrected_$s $HD/no_coupling_$s"
done
($PY $S/simfoot.py $L; $PY $S/hold.py $L $CASE/runs/as_is) > $OUT/hold.txt
$PY $S/measure.py $CASE/runs/as_is $CASE/runs/corrected $OUT/measure.json
$PY $S/simfoot.py $CASE/runs/as_is $CASE/runs/corrected > $OUT/sim_delay.txt
$PY $S/rise.py $CASE/runs/as_is $CASE/runs/flipsA $CASE/runs/flipsB $CASE/runs/flipsC $OUT/rise.json > $OUT/rise.txt
# real data. pyarrow (parquet reader) is unpacked in runs/pydeps from its PyPI wheel; the datasets are in runs/rlds/<name>/d.parquet
HF=https://huggingface.co/datasets/lerobot; R=$CASE/runs/rlds
for d in austin_buds_dataset austin_sailor_dataset austin_sirius_dataset utaustin_mutex; do mkdir -p $R/$d; [ -s $R/$d/d.parquet ] || curl -sL -o $R/$d/d.parquet $HF/$d/resolve/main/data/chunk-000/file-000.parquet; done
SETS="buds=$R/austin_buds_dataset/d.parquet sailor=$R/austin_sailor_dataset/d.parquet sirius=$R/austin_sirius_dataset/d.parquet mutex=$R/utaustin_mutex/d.parquet"
$PY -I $S/delay.py $PWD/$CASE/runs/pydeps $SETS > $OUT/real_delay.txt
$PY -I $S/base.py $PWD/$CASE/runs/pydeps $SETS > $OUT/real_delay_base.txt
for x in "austin_buds_dataset 20000" "austin_sailor_dataset 40000"; do set -- $x; [ -s $R/$1/wrist.gray ] || ffmpeg -v error -threads 1 -i $HF/$1/resolve/main/videos/observation.images.wrist_image/chunk-000/file-000.mp4 -frames:v $2 -f rawvideo -pix_fmt gray $R/$1/wrist.gray; done
for s in .008 .015 .03; do for d in austin_buds_dataset austin_sailor_dataset; do echo "$d still < $s rad/step"; $PY -I $S/camdelay.py $PWD/$CASE/runs/pydeps $R/$d $s; done; done > $OUT/real_camera.txt
mkdir -p $CASE/runs/real; $PY -I $S/getimg.py $PWD/$S http://downloads.cs.stanford.edu/downloads/rt_benchmark/can_real/ph/demo.hdf5 $CASE/runs/real 0 1 2 3 4 5 6 7 8 9
$PY $S/lift.py cases/pick_place_can/demos $CASE/runs/real > $OUT/lift_timing.txt
```

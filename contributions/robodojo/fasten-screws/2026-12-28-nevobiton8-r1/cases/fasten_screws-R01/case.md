# fasten_screws-R01

## id
fasten_screws-R01

## simulator
RoboDojo v1.1 (commit c178b386181aba4caeed02c4b64d7df7d8401a38) + approved fixes none, PhysX of Isaac Sim 5.1.0

## scene
fasten_screws: two ARX X5 arms screw three hexagonal nuts onto fixed bolts; here driven by the recorded joint commands of public policy episodes, layout N = seed N

## kind
wrong modeling + wrong parameter

## claim
A released nut drops 6.9 mm down through the bolt's thread in 0.3 s without being screwed, and the benchmark counts it as fastened.

## bug_location
env/environment/base_env.py:197; env/scene_manager/objects/rigid.py:154; Assets/Object/RoboDojo/Rigid/factory_nut/*/object.usdz; Assets/Object/RoboDojo/Geometry/factory_bolt/*/object.usdz

## bug
`overwrite_gpu_setting(1)` forces PhysX's GPU contact path on a rigid scene labelled "cpu", with settings too coarse for a thread there: a 10 mm contact margin per part on a 3 mm thread, and the default 16 solver iterations on the nut.

## parts
- P1 | GPU physics is forced on although the device is "cpu" and the task has no cloth or soft body; with the shipped settings threads give way on that path only | env/environment/base_env.py:197 | kept
- P2 | the nut has no solver iteration count of its own (the asset's 32 sits on an articulation setting of a prim that is no rigid body) | env/scene_manager/objects/rigid.py:154 | dropped: contributes on the GPU (free nuts through 49 -> 23 of 1200) but does not stop the falls; not needed once P1 is corrected
- P3 | contact margin (contactOffset) 10 mm on each thread, 3 mm apart, so contact is sought over 20 mm | the object.usdz of nut and bolt, /root/collision | dropped: contributes on the GPU (49 -> 13; with P2 5 of 1200) but does not stop the falls; not needed once P1 is corrected

## demo_correction
Line 197 of env/environment/base_env.py: `overwrite_gpu_setting(1)` becomes `(0)`, so PhysX computes on the CPU. Shapes, masses, friction, time step, settings, robot and commands stay the same.
Only the bug: it selects the engine's code path; that also changes the contact generation (distance field to triangle mesh, [S4]). It is the only tested change that let no free nut through (0 of 1200; best GPU settings 5 of 1200, p = 0.06).
Only a demo: cloth and soft-body tasks need the GPU, so a real fix must choose per task or set P2 and P3 per asset, which removes nine tenths of the free falls but changes the result of only 1 of 6 replays (layout 18) (evidence/gpu_settings.diff, flips_settings.md).

## evidence
- key.mp4 | video | both | Q1,Q2 | layout 8, nut 0, run time 6.6-7.8 s, 5x slower: the released nut sinks to 10.24 mm as is and stays at 2.62 mm corrected
- bench.txt | measurement | both | Q2,Q3,Q7 | nut and bolt alone: free nuts through, of 1200: as shipped 49, 192 iterations 23, 2 mm margin 13, both 5, CPU (demo.diff) 0; pushes of 5 to 640 N
- bench/ | code | none | Q3 | the scripts of that test
- contact_settings.txt | code | as-is | Q4,Q6 | contact margin and iteration count written in all five nut and bolt files
- drop.txt | measurement | both | Q1,Q2,Q3 | the key moment in numbers, layout 8 nut 0
- key_numbers.json | measurement | both | Q1 | the same as the page prints them
- release.txt | measurement | both | Q1,Q3,Q7 | every finger-free interval sorted by the push just before it: unpushed releases that slip 1 mm or more
- creep.txt | measurement | both | Q3,Q7 | slip of nuts on their bolts against the push of the fingers, layouts 0 and 8, also with the finer GPU settings
- pushes.txt | measurement | both | Q1,Q7 | every slip of 2 mm or more in 0.2 s with the forces of fingers and bolt
- slips.txt | measurement | both | Q1 | per nut: end depth, turning and descent
- section.txt | measurement | none | Q1,Q7 | thread shapes the simulator loads: lead 3.0 mm, bolt crest 11.76 mm, root 9.59 mm; nut hole 10.44 mm
- own_controller.txt | measurement | both | Q2,Q7 | the scene's own controller, as is and corrected
- settings.txt | code | as-is | Q4,Q6 | the lines of code and asset settings cited
- flips.md | measurement | both | Q8 | the flip test of demo.diff: at least one nut fastened, layouts 13, 15, 17, 18; 4 of 4 results change (4 success to failure, 0 failure to success); a harmless change flips 0 of 8: flips
- flips_two_nuts.md | measurement | both | Q8 | the first flip test, success = at least two nuts: unclear
- flips_settings.md | measurement | both | Q7,Q8 | the flip test of the finer GPU settings (gpu_settings.diff): 1 of 4 results change (1 success to failure, 0 failure to success); a harmless change flips 0 of 8: unclear (layout 13: 2 nut(s) fastened (as is 3); layout 15: 1 nut(s) fastened (as is 3); layout 17: 1 nut(s) fastened (as is 1); layout 18: 0 nut(s) fastened (as is 2))
- gpu_settings.diff | code | none | Q7 | 192 iterations on the nut, contact margin 2 mm on nut and bolt, still on the GPU
- flip_plan.md | other | none | Q8 | the plan of all tests and why demo.diff was changed and changed back during the return, with times
- thresholds.txt | measurement | both | Q8 | nuts fastened per layout and side, and the flips at every threshold
- drop.json | other | both | Q1 | the data of the page's figures

## why_problem
As is, the free nut goes from 3.37 to 10.24 mm in 0.3 s while turning 13.7 deg the wrong way; the thread requires 825 deg of tightening for that (drop.txt, section.txt).
The contact forces on it reach 5012 N; its weight is 0.49 N (drop.txt).
Corrected, it rests tilted at 2.62 mm with 0.6 N of contact force (drop.txt).

## why_reality
A thread moves one lead per turn [S2]; the lead here is 3.0 mm, that of M24 coarse [S3].
The nut's hole (radius 10.44 mm) is narrower than the thread's crest (11.76 mm), so it cannot slide down.
The weakest listed M24 bolt carries 79 400 N [S1]: 160 000 times the nut's weight.

## sources
- S1 | https://optimas.com/technical-resources/iso-metric-thread-proof-loads/ | table "Coarse Pitch Thread", row M24: stress area 353 mm2, proof load 79400 N for property class 4.6 (EN ISO 898-1) | 79 400 N
- S2 | https://en.wikipedia.org/wiki/Screw_thread | "Lead is the distance along the screw's axis that is covered by one complete rotation of the screw thread (360°)." | definition of lead
- S3 | https://en.wikipedia.org/wiki/ISO_metric_screw_thread | table of ISO 262 pitches: M24, coarse pitch 3 mm | 3 mm
- S4 | https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/GPURigidBodies.html | "GPU Simulation Compatibility": "The Signed Distance Field (SDF) mesh is a GPU-only feature. For CPU simulations, it falls back to using TriangleMesh collision."; it adds that this "may result in reduced performance and accuracy" | what the switch also changes
- S5 | https://github.com/isaac-sim/IsaacLab | source/isaaclab_tasks/isaaclab_tasks/direct/factory/, read in the vendored copy: factory_env_cfg.py lines 103 and 111 "Important to avoid interpenetration", "Important for stable simulation"; factory_tasks_cfg.py lines 310 and 335 contact_offset=0.005 | 192 iterations, 1 partition, 5 mm
- S6 | https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/AdvancedCollisionDetection.html | "Tuning Shape Collision Behavior": contact points are generated when two shapes are closer than the sum of their contact offsets; the offset should be a little larger than the rest offset, more for a larger time step; a very large one "could lead to behavior artefacts" | what the margin does
- S7 | https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/RigidBodyCollision.html | "Dynamic Triangle Meshes with SDFs", list of remedies: "Increase the number of position iterations": "Gives the solver more iterations to improve convergence" | what the iterations do

## strongest_objection
PhysX's documentation says the CPU falls back to another shape and may be less accurate [S4], and finer settings repair most of the fault on the GPU, so the CPU switch may be the wrong correction.
Answer: checked against geometry the CPU is right: 0 of 1200 free nuts through (as is 49), 2.94 mm of descent per turn on a 3.0 mm thread (bench.txt, own_controller.txt).
The change of the result also depends on it: with the finer GPU settings 5 of the 6 layouts run still fasten at least one nut, as they do as is (flips_settings.md). It is not perfect: once it gave way by 2.26 mm with the fingers pushing at about 600 N (pushes.txt), and one unpushed nut moved 1.27 mm (release.txt).

## flips
4 of 4 results change (4 success to failure, 0 failure to success); a harmless change flips 0 of 8: flips
(success = at least one nut fastened, seeds 13, 15, 17, 18, chosen before any of their runs was seen; the first test, at least two nuts on seeds 10, 11, 13, 15, 17, 18, gave: "3 of 6 results change (3 success to failure, 0 failure to success); a harmless change flips 4 of 12: unclear": flip_plan.md. The 4 pairs are also in the first.)
Of the 10 layouts run both ways, 9 fasten no nut corrected; layouts 7 and 9 were run as is only. The finer GPU settings: 1 of 4 results change (1 success to failure, 0 failure to success); a harmless change flips 0 of 8: unclear (layout 13: 2 nut(s) fastened (as is 3); layout 15: 1 nut(s) fastened (as is 3); layout 17: 1 nut(s) fastened (as is 1); layout 18: 0 nut(s) fastened (as is 2)); in layouts 0 and 8 they still fasten 1 and 2 nuts (as is 2 and 3), by slips.
The replays show what two simulators do with the same commands, not what the recorded policy would score; success to failure means that the successes needed a thread that gives way.

## alternatives
- intended or documented behavior | a stated reason for these values, or a warning | none in the code; the nut's file asks for 32 iterations and does not get them (contact_settings.txt); NVIDIA's nut-and-bolt task uses 192 and 5 mm [S5] | refuted
- an artifact of this scene's controller rather than the simulator | falls only while the hand pushes, or only with these commands | the nut passes with no robot at all: 49 of 1200 (bench.txt); the scene's own controller slips 3.80 and 6.39 mm in layouts 21 and 25 with under 1 N of finger force (own_controller.txt) | refuted
- the real system would do the same | a hole wide enough, or a load near the thread's strength | hole 1.32 mm too narrow (section.txt); load 0.49 N against 79 400 N [S1] | refuted
- the nut's thread is 2 % finer than the bolt's | as many falls with the correction, which loads the same files | 49 against 0 of 1200 with the same starts (bench.txt) | refuted
- the nut was released deeper as is | a nut released at that depth falls in reality as well | a rigid thread holds at every depth (section.txt); same starts on both sides in bench.txt | refuted
- the GPU alone, whatever its settings | as many falls on the GPU with finer settings | 192 iterations + 2 mm margin: 5 of 1200 free nuts (as shipped 49), 0 of 24 at 160 N (24); in the replays with finer settings 1 of 31 unpushed releases slipped 1 mm or more, as is 7 of 28, CPU 1 of 12 (bench.txt, release.txt) | refuted: the settings are part of the cause
- the settings alone, not the GPU | falls on the CPU too, which has the same settings; none on the GPU with finer ones | CPU as shipped 0 of 1200; GPU at its best tested settings 5 of 1200 (p = 0.06); the Judge's 1 mm margin lets 24 of 24 through at 40 N, 12 of 24 on the CPU (bench.txt) | refuted for the shipped settings; whether better settings could hold fully on the GPU is open
- too many partitions on the GPU | fewer falls with 1 partition than with 8 | byte-identical paths in all 16 pairs of runs (runs/bench) | refuted for the nut alone

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands. Run one command at a time, or two at most (PJL_SLOTS=2). A corrected replay takes 6 to 11 minutes.
CASE=pjl/cases/fasten_screws-R01; PY=sim/env-c178b386181a/bin/python; VIDEO=sim/tools/video.py; P=sim/uplift/c178b386181a/probes; X=sim/exports/00c3d9aa9e475fac
# nut and bolt alone (writes runs/bench/<seed or push>/; about 20 s a run; set B in the scripts to write elsewhere), then the table
mkdir -p $CASE/runs/bench && cp $CASE/evidence/bench/* $CASE/runs/bench/ && for g in go go2 go3 go4; do $CASE/runs/bench/$g.sh; done; python3 $CASE/evidence/bench_table.py $CASE/runs/bench > $CASE/evidence/bench.txt
(source pjl/scout/runs/r01/usdenv.sh; $PY $CASE/evidence/contact_settings.py $X > $CASE/evidence/contact_settings.txt)
# the scene of this case: the recorded commands played on layout N; same options as $RUN
REPLAY=$CASE/replay/replay.py
$REPLAY --seed 8 --out $CASE/runs/as_is --base $CASE/base.diff
$REPLAY --seed 8 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 6.6 --t1 7.8 --slow 3 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam nut0 --t0 6.6 --t1 7.8 --slow 5 --labels "as is" "corrected"
$PY $CASE/evidence/drop.py $CASE/runs/as_is $CASE/runs/corrected --nut 0 --t0 6.6 --t1 7.7 --json $CASE/evidence/drop.json > $CASE/evidence/drop.txt
$PY $CASE/evidence/key_numbers.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/key_numbers.json
for s in 7 9; do $REPLAY --seed $s --out $CASE/runs/asis-$s --base $CASE/base.diff; done   # as is only
for s in 0 3 6; do $REPLAY --seed $s --out $CASE/runs/asis-$s --base $CASE/base.diff; $REPLAY --seed $s --out $CASE/runs/cpu-$s --base $CASE/base.diff --diff $CASE/demo.diff; done
$PY $CASE/evidence/drop.py $CASE/runs/asis-0 $CASE/runs/cpu-0 --nut 2 --t0 10.4 --t1 11.5 >> $CASE/evidence/drop.txt
# finer settings on the GPU: 192 iterations + 2 mm (m2-N); 192 iterations + 1 partition (tuned-N: runs/diffs/gpu_tuned.diff); the Judge's runs/judge/gpuall-N
for s in 0 8; do $REPLAY --seed $s --out $CASE/runs/m2-$s --base $CASE/base.diff --diff $CASE/evidence/gpu_settings.diff; done
R=$CASE/runs; $PY $CASE/evidence/release.py $R/{asis-0,asis-3,asis-6,as_is,asis-7,asis-9,cpu-0,cpu-3,cpu-6,corrected,m2-0,m2-8,tuned-0,tuned-8,judge/gpuall-0,judge/gpuall-8} > $CASE/evidence/release.txt
$PY $CASE/evidence/push.py $R/{asis-0,asis-3,asis-6,as_is,cpu-0,cpu-3,cpu-6,corrected,m2-0,m2-8} > $CASE/evidence/pushes.txt
$PY $CASE/evidence/slips.py $R/{asis-0,asis-3,asis-6,as_is,cpu-0,cpu-3,cpu-6,corrected,m2-0,m2-8} > $CASE/evidence/slips.txt
$PY $CASE/evidence/creep.py "as is=$R/asis-0,$R/as_is" "CPU switch (demo.diff)=$R/cpu-0,$R/corrected" "GPU with 192 iterations + 2 mm=$R/m2-0,$R/m2-8" > $CASE/evidence/creep.txt
# thread shapes (the first line sets the path of the USD library)
(source pjl/scout/runs/r01/usdenv.sh; $PY $CASE/evidence/section.py $X $CASE/evidence/section.json > $CASE/evidence/section.txt)
# the scene's own controller (runs of the Scout: seeds 1, 21, 25 as is; 1, 21 with demo.diff)
$PY $CASE/evidence/thread_follow.py pjl/scout/runs/r01/log/{cpu_s1,cpu_s21,s1,s21} > $CASE/evidence/own_controller.txt; $PY $CASE/evidence/push.py pjl/scout/runs/r01/log/{s21,s25,cpu_s1,cpu_s21} >> $CASE/evidence/own_controller.txt
# flip tests
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $P/friction_up5.diff --harmless $P/friction_down5.diff --seeds 10,11,13,15,17,18 --scene "replay=$REPLAY" --success "nuts_fastened>=2"
python3 pjl/flip.py --out $CASE/runs/flips1 --base $CASE/base.diff --fix $CASE/demo.diff --harmless $P/friction_up5.diff --harmless $P/friction_down5.diff --seeds 13,15,17,18 --scene "replay=$REPLAY" --success "nuts_fastened>=1"
cp $CASE/runs/flips1/flips.md $CASE/evidence/flips.md; cp $CASE/runs/flips/flips.md $CASE/evidence/flips_two_nuts.md
$PY $CASE/evidence/thresholds.py $CASE/runs/flips > $CASE/evidence/thresholds.txt
# the flip test of the finer GPU settings
python3 pjl/flip.py --out $CASE/runs/flips_new --base $CASE/base.diff --fix $CASE/evidence/gpu_settings.diff --harmless $P/friction_up5.diff --harmless $P/friction_down5.diff --seeds 13,15,17,18 --scene "replay=$REPLAY" --success "nuts_fastened>=1"
python3 $CASE/evidence/figures.py $CASE $R/figs.json   # the figures of explanation.html
```

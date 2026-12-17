# Fix review door-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | no | Automatic asset selection preserves unrelated trajectories, but one disabled policy interval in Lift still breaks the Panda rate limit with JOINT_TORQUE. | runs/review/final/transition_table.txt and runs/review/final/spread.txt |
| F2 | yes | Across 113 interleaved pairs the largest median wall increase was 3.27%, below 5%, and peak RSS changes stayed within measurement noise. | runs/review/final/summary.txt and runs/review/final/stability.txt |
| F3 | yes | MuJoCo implements the documented drag law. The assets define physical properties and the shared arm controller has the command history and live pose. | runs/review/notes.md, Return checks |
| F4 | no | The Door torque checks and new tests pass, but on resume the magnitude clamp forces joint 2 from 89.170742 to 87 N·m in 2 ms, or 1085.37 N·m/s, despite available motor capacity. | runs/review/final/B.pause.json, runs/review/final/current.pause.json, runs/review/final/comparison.txt and runs/review/final/tests.log |
| F5 | yes | Separate interventions justify the asset and drive changes. Jacobian reuse preserves reference fields and reduces cost. The remaining conflict requires no additional setting. | runs/review/final/ablate.txt and runs/review/final/reference.txt |

## outcome
reject
returned before: yes

## points
1. Bound the change from the last applied gravity-free command when an arm resumes after skipped updates. In Lift, disabling the arm for one policy action lets joint 3 jump by 51.999948 N·m in 2 ms on re-enable. Add a regression covering the transition and show successive applied rates stay below 1000 N·m/s. See runs/review/B.resume.json and B.plain.json. | not answered
2. Make the gravity term track actual body masses after DynamicsModder changes them. A single mass variation before stepping yields 0.207125 N·m of initial command and 70 rate violations. Recomputing constants removes both. Test startup and rate against independent zero-velocity gravity with varied masses and preserve unrelated trajectories. See runs/review/B.mass.json and B.mass_const.json. | answered
3. Keep the fitted link 7 inertia physically feasible under the standard 2% inertia variation. Its largest principal moment exceeds the sum of the other two in 47 of 100 draws, versus zero before. Add regression coverage and revalidate the affected fit, hardware comparisons and rollout evidence. See runs/review/randomize.py and runs/review/edges.txt. | answered

## checks_run
```bash
pwd && ls -la && cat README.md && cat pjl/reviewer.md  # No root README. Read the PJL files below.
cat pjl/reviewer.md && cat pjl/README.md  # One ruling after a return. All heavy jobs run serially.
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0  # No bytecode or optional git writes.
cat pjl/lessons.md (not included) pjl/history.md (not included); sed -n '135,163p' pjl/README.md; cat pjl/corrector.md pjl/config.json SCENE.md (not included); ls -l pjl/fixes/door-F01/; cat sim/version.json  # No previous approvals, 5% limit, local pinned simulator.
F=pjl/fixes/door-F01; R=$F/runs/review; C=pjl/cases/door-R01; U=pjl/fixes/runs/upstream  # Paths for initial inspection.
cat $F/fix_review.md; grep -n '^#' $F/fix.md; grep -n -A23 'fix_review.md' pjl/formats.md; ls -l $R; cat $C/verdict.md; cat sim/tools/execution.py; cat pjl/capped.sh; ls -l sim/env-*/bin/python*; python3 -V; python3 -B sim/tools/run.py --python  # Prior outcome return with three points. BASE no. Interpreter available.
sed -n '506,522p' pjl/formats.md; cat $R/{env.sh,tests.sh,style.sh,pytest_guard.py}; sed -n '1,27p;463,505p;774,$p' $F/fix.md; cat sim/tools/run.py; git -C "$U" merge-base 5ce6643f3092639d08f7b0f90ed1c6a84f50552c pjl/door-F01; git -C "$U" log -6 --oneline pjl/door-F01; wc -c "$C/base.diff"; cat $R/tests.log  # Pin is the merge base. Empty case base. Tip b1e3662c. All return answers present.
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0; R=pjl/fixes/door-F01/runs/review; source "$R/env.sh"; D=$R/final; export HOME="$PWD/$D/tmp" TMPDIR="$PWD/$D/tmp";  # Common shell setup repeated for the following blocks. Exports specific to a block expire with its shell.
# First review commands and findings are preserved in final/prior.md. Child commands are in the named scripts and process logs.
mkdir -p "$D/tmp"; cp "$F/fix_review.md" "$D/prior.md"; git -C "$U" diff --check "$PIN" pjl/door-F01; git -C "$U" diff "$PIN" pjl/door-F01 > "$D/branch.diff"; sha256sum "$D/branch.diff" "$F/fix.diff" "$F/current.diff"; python3 -B -c 'import time;print(time.ctime())'; cat "$R/notes.md" | head -25; $RUN --base "$C/base.diff" --seed 0 --out "$D/A" > "$D/A.log" 2>&1 && $RUN --base "$C/base.diff" --diff "$F/fix.diff" --seed 0 --out "$D/B" > "$D/B.log" 2>&1 && $RUN --base "$F/current.diff" --seed 0 --out "$D/current" > "$D/current.log" 2>&1  # Saved prior review. Branch diff clean and identical to both submissions. Logged seed 0 on all three versions.
cat "$F/fix.diff"; tail -4 "$D/A.log"  # Read every hunk, including hold handling, live mass projection, wrist tensor, effort limits, Jacobian reuse and regression tests.
tail -6 "$D/A.log"; ls -l "$D"; cat "$R/"{probe.py,edges.sh,randomize.py,edge_report.py,bench.py,summary.py,recheck.sh,repeat.py,compare.py}; cat "$E/pytest_rss.py"; cat "$E/tests.sh"  # Reviewed export probes, interleaved timing, comparison and test wrappers for reuse under final/.
tail -2 "$D/A.log"; ls -l "$D"; sed -n '506,554p;607,745p' "$F/fix.md"; cat "$E/spread.py"; cat "$R/stability.py"  # Read the spread, estimator limitations, interventions, timing procedure, clip settings and original stability diagnostic.
ls -l "$D"; tail -1 "$D/A.log"; cat "$E/"{transitions.sh,hold.py,perturb.py}; cat "$R/spread_results.py"; cat "$C/ruling.md" | head -36; cat "$C/case.md" | head -65  # Confirmed scope of P1–P5, including the command definition and armature exclusion. Inspected each requested transition control.
# Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.
sed 's|runs/review"|runs/review/final"|' "$R/env.sh" > "$D/env.sh"
sed -e 's|runs/review/env.sh|runs/review/final/env.sh|' -e 's|run.parent/|run.parents[1]/|' -e 's@runs/review|@runs/review/final|@' -e 's@R/../deps@R/../../deps@' "$R/tests.sh" > "$D/tests.sh"
cat "$D/tests.sh"; tail -1 "$D/B.log"; ls "$D"; cat "$E/transitions.py" | tail -68
# Appended protocol to notes. Restricted new test scripts and outputs to final/, using the existing workspace dependencies.
cp "$R/"{probe.py,edge_report.py,randomize.py,stability.py} "$D/"
sed 's|review/env.sh|review/final/env.sh|' "$R/edges.sh" > "$D/edges.sh"
# Appended to "$D/edges.sh" using cat. See final/commands.txt for literal input.
for script in summary bench spread_results compare repeat; do sed -e 's/D.parents\[1\]/D.parents[2]/g' -e "s|here.parent/'sources'|here.parents[1]/'sources'|" -e "s/'pair','mobile'/'varied','pair','mobile'/" "$R/$script.py" > "$D/$script.py"; done
sed 's|review/env.sh|review/final/env.sh|' "$R/recheck.sh" > "$D/recheck.sh"
tail -1 "$D/current.log"; cat "$E/varied.py"; cat "$D/env.sh"
# Prepared the serial probes for this revision, adding the Corrector’s moving pauses, combined variation and live mass update to the independent tests.
bash "$D/edges.sh" > "$D/edge_run.log" 2>&1 && bash "$D/tests.sh" > "$D/tests.log" 2>&1  # Ran A and B edge tests, upstream tests and style checks serially. Full child commands in edges.sh, tests.sh, style.sh and pytest_guard.py.
# Read MuJoCo 3.9.0 fluid documentation and engine_passive.c lines 965–1017. Inertia box dimensions drive viscous and quadratic drag.
# Read mj_comPos in engine_core_smooth.c lines 226–262 and engine_forward.c line 318. Confirmed mass normalization and control clipping.
# Read Franka FCI torque requirements, FER effort and speed tables, external controller docs and libfranka rate_limiting.h. Strict command rate takes precedence over recommended magnitude. URLs in runs/review/notes.md.
tail -4 "$D/edge_run.log"; ls "$D"; git -C sim/robosuite grep -nE 'Panda|panda_gripper.xml|panda/robot.xml|diaginertia="0.01 0.01 0.01"' -- robosuite/models/robots robosuite/models/grippers robosuite/models/assets/grippers | head -55; git -C sim/robosuite grep -nE 'def run_controller|composite_controller.run_controller|self\.sim\.data\.ctrl\[|\.enable_parts\(|def enable_parts\(' -- robosuite/controllers/composite robosuite/robots robosuite/environments; git -C sim/robosuite grep -nE 'body_mass\[|inertia_perturbation|def update\(|mod_inertia|\.forward\(' -- robosuite/utils/mjmod.py; grep -nE 'SEEDS|seed ' cases/door/run.py; cat "$E/sources.txt" | head -16  # Confirmed single arm and hand asset paths, independent composition, common motor writers, mass edits and only three scene recordings.
sed -n '405,524p' sim/robosuite/robosuite/environments/manipulation/two_arm_handover.py; grep -n -E 'prehensile|_ref_arm_joint_actuator_indexes' sim/robosuite/robosuite/{environments/manipulation/two_arm_handover.py,robots/*.py}; tail -3 "$D/edge_run.log"; if test -f "$D/edges.txt"; then cat "$D/edges.txt" "$D/hold.txt" "$D/varied.json"; fi; cat "$D/tests.log"  # The direct writes in TwoArmHandover are reset compensation. The suite log was not present yet.
tail -5 "$D/edge_run.log"; cat "$D/hold.txt" "$D/varied.json"; if test -f "$D/edges.txt"; then cat "$D/edges.txt" "$D/tests.log"; fi; cat "$D/repeat.py"; grep -n -e 'runs' -e 'sources' -e 'open(' -e 'write' -e 'R=' "$E"/{measure,model,spectrum,identify,hardware,work,reference,ablate,interface}.py  # Checked hold and variation results and audited every input and output path before rerunning the factor tests.
cat "$D/edges.txt" "$D/tests.log"; tail -1 "$D/mass_live.log"; tail -1 "$D/resume.log"; python3 -B "$D/repeat.py"; cat "$D/identify.py" "$D/model.py" "$D/ablate.py"  # Verified input checksums, reviewed the constrained fit and factor construction and checked the original return probes.
cat "$D/tests.log"; tail -4 "$D/A.style"; cat sim/robosuite/robosuite/controllers/config/robots/default_panda.json; cat sim/robosuite/robosuite/controllers/parts/generic/joint_tor.py | head -166; sed -n '115,173p' sim/robosuite/robosuite/robots/fixed_base_robot.py; cat "$D/measure.py"  # A.style had yet to start. Traced the torque path and log measurements.
cat "$D/tests.log"; ls -l "$D" | tail -22; cat "$D/style.sh"; cat sim/robosuite/robosuite/controllers/config/default/parts/joint_torque.json || git -C sim/robosuite ls-files '*torque*.json'; cat "$D/hardware.py" | head -50; grep -n -E 'def |mj_' "$C/evidence/measure.py" | head -60  # Verified the clone wrapper, torque-controller configuration paths and independent inverse-dynamics checks.
python3 -B -c 'import time;print(time.ctime())'; cat "$D/tests.log"; cat "$D/B.inertia.log" | tail -1; grep -nE 'joint_torque|JOINT_TORQUE|load_composite_controller_config|ref_name' sim/robosuite/tests/test_controllers/*.py | head -24; cat "$D/pytest_guard.py"; sed -n '152,236p' "$C/evidence/measure.py"  # Checked test guard paths and state alignment for time, force, contact and rate.
cat "$D/tests.log"; ls -a "$D/srcA"; sed -n '52,80p' sim/robosuite/tests/test_controllers/test_variable_impedance.py; grep -nE 'input|body_parts|arms' sim/robosuite/robosuite/controllers/composite/composite_controller_factory.py; cat "$D/"{interface.py,reference.py} | head -95; sed -n '645,655p' "$F/fix.md"  # Confirmed how upstream selects controller configurations and assessed the rate, velocity and controller-reference calculations.
tail -12 "$D/A.style"; if test -f "$D/A.pytest"; then tail -2 "$D/A.pytest"; fi; git -C "$U" diff b257e0b5 pjl/door-F01 -- robosuite/models/assets; sed -n '50,132p' "$D/hardware.py"; sed -n '135,163p' sim/robosuite/robosuite/controllers/parts/controller.py; grep -n 'torque_compensation\|actuator_limits' sim/robosuite/robosuite/controllers/parts/controller.py; cat "$F/runs/sources/hand"  # Only the link 7 tensor changed in asset data on return. Read the hardware validation and source hand components.
cat "$D/A.style" | tail -15; if test -f "$D/A.pytest"; then tail -2 "$D/A.pytest"; fi; cat sim/robosuite/robosuite/models/robots/manipulators/panda_robot.py | head -70; grep -nE 'ramp|rate|damping|JOINT_TORQUE' sim/robosuite/robosuite/controllers/parts/controller_factory.py; sed -n '294,332p' sim/robosuite/robosuite/controllers/parts/controller.py; grep -nE 'def |JOINT_TORQUE' sim/robosuite/tests/test_controllers/test_composite_controllers.py | head -30; cat "$D/recheck.sh"  # Verified Panda initial posture, actuator getter, supported torque controller and replay command paths.
# Wrote "$D/resume_limit.py" using cat. See final/commands.txt for literal input.
# Wrote "$D/extra.sh" using cat. See final/commands.txt for literal input.
tail -3 "$D/A.pytest"; grep -m 3 -E 'FAILED|ERROR' "$D/A.pytest" || true
# Prepared a public JOINT_TORQUE and default OSC Lift audit for longer holds. It checks true gravity by two methods, applied torque, rate and speeds.
python3 -B - "$D" <<'PY'
import sys,json,itertools
from pathlib import Path
d=Path(sys.argv[1])
for x in (d.parent,d):
    a=json.loads((x/'B.inertia.log').read_text().splitlines()[-1])
    corners=[[v*f for v,f in zip(a['original'],factors)] for factors in itertools.product([.98,1.02], repeat=3)]
    print(x,a['invalid'],min(sum(row)-2*max(row) for row in corners))
for k in ['plain','mass','mass_const','resume']:
    for x in (d.parent,d):
        a=json.loads((x/f'B.{k}.json').read_text())
        print(k,x,max(map(abs,a['start_e'])),a['rate'],a['over_limit'])
PY
tail -2 "$D/A.pytest"; python3 -B -c 'import time;print(time.ctime())'; cat "$D/bench.py" | head -30; head -14 "$D/spread_results.py"; head -13 "$D/summary.py"; git -C sim/robosuite grep -nE 'mj_jacSite|def get_site_xvel|def get_site_jac' -- robosuite/utils/binding_utils.py
# Enumerated all eight wrist uncertainty corners and compared each original return probe with the revision. Inspected benchmark and Jacobian paths.
# Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.
tail -2 "$D/A.pytest"; grep -m 3 'FAILED\|ERROR' "$D/A.pytest" || true
# Recorded the edge results and engine and simulator audit in notes.md. Baseline testing continues.
tail -6 "$D/tests.log"; for side in A B; do if test -f "$D/$side.pytest"; then tail -2 "$D/$side.pytest"; grep -m 2 'FAILED\|ERROR' "$D/$side.pytest" || true; fi; done  # Baseline passed camera transforms and was testing determinism.
tail -6 "$D/tests.log"; for side in A B; do if test -f "$D/$side.pytest"; then tail -2 "$D/$side.pytest"; grep -m 2 'FAILED\|ERROR' "$D/$side.pytest" || true; fi; done  # Baseline reached gripper combinations without errors.
tail -6 "$D/tests.log"; for side in A B; do if test -f "$D/$side.pytest"; then tail -2 "$D/$side.pytest"; grep -m 2 'FAILED\|ERROR' "$D/$side.pytest" || true; fi; done  # Baseline completed successfully and a second clone was created.
git -C "$D/srcA" diff pjl-pinned --stat; git -C "$D/srcB" diff --cached pjl-pinned | sha256sum; grep -E '^0$|^564$|returned|would reformat|ERROR:' "$D"/{A,B}.style; cat "$D/tests.log"; tail -1 "$D/B.pytest"; python3 -B -c 'import time;print(time.ctime())'  # The A tree is clean, B staged diff matches the branch digest. A has 261 passes and 61 skips. Only existing style findings on each side.
tail -6 "$D/tests.log"; for side in A B; do if test -f "$D/$side.pytest"; then tail -2 "$D/$side.pytest"; grep -m 2 'FAILED\|ERROR' "$D/$side.pytest" || true; fi; done  # Patched tests reached gripper combinations without errors.
tail -6 "$D/tests.log"; for side in A B; do if test -f "$D/$side.pytest"; then tail -2 "$D/$side.pytest"; grep -m 2 'FAILED\|ERROR' "$D/$side.pytest" || true; fi; done  # Patched tests completed with 265 passes and 61 skips.
bash "$D/extra.sh"  # Exercised public torque and OSC actions with disabled intervals on the revised and original Lift exports.
grep 'test_panda.py::' "$D/B.pytest"; tail -5 "$D/B.joint.log"; head -3 "$D/B.joint.jsonl"; tail -1 "$D/B.osc.log" || true  # All four added tests passed. Joint probe was starting.
tail -8 "$D/B.joint.log"; cat "$D/B.joint.jsonl"; wc -l "$D/"*.jsonl  # Examined joint-level gravity, speed and contact state around holds and the zero-pause control.
wc -l "$D/"*.jsonl; python3 -B - "$D" <<'PY'
import json, sys
from pathlib import Path
for f in sorted(Path(sys.argv[1]).glob('*.jsonl')):
    rows=[json.loads(s) for s in f.read_text().splitlines()]
    if rows: print(f,len(rows),max(r['rate'] for r in rows),sum(r['rate']>=1000 for r in rows))
PY
tail -5 "$D/A.osc.log"
# The controlled Lift torque input exposed a resume failure after two skipped actions. Checked OSC controls for the same effect.
# Wrote "$D/prepare_sweep.py" using cat. See final/commands.txt for literal input.
python3 -B "$D/prepare_sweep.py"
export PYTHONPATH="$(python3 -B -c "import json;print(json.load(open('$D/B/run.json'))['export'])")"
MUJOCO_GL=disabled $CAPRUN "$PY" "$D/sweep.py" joint > "$D/sweep.jsonl" 2> "$D/sweep.log"
# Searched for a within-speed example by preceding the same saturated action and hold with a short negative joint 2 input.
tail -2 "$D/sweep.log"; wc -l "$D/sweep.jsonl"; tail -1 "$D/sweep.jsonl"; head -6 "$D/summary.py"; sed -n '546,571p' "$F/fix.md"; cat "$D/work.py"  # Checked whether the sweep remained below the speed limits and verified the work and runtime conventions.
python3 -B - "$D/sweep.jsonl" <<'PY'
import sys,json
rows=[json.loads(line) for line in open(sys.argv[1])]
print(len(rows))
for t in sorted(rows,key=lambda a: abs(a['speed_ratio']-1))[:8]:print([t[k] for k in ['pre_count','pre_value','positive_count','rate','speed_ratio','pre_hold','E']])
print(rows[-1])
PY
# Examined the closest cases to the nominal joint speeds, including the enabled command immediately before the pause.
wc -l "$D/sweep.jsonl"; tail -1 "$D/sweep.jsonl"; cat "$D/recheck.sh" | head -7; sed -n '1,65p' "$D/srcB/robosuite/utils/control_utils.py"  # Located the saturation conflict in the source, where lower can exceed upper after the held gravity-free command drifts.
python3 -B - "$D" <<'PY'
from pathlib import Path
import sys,json
d=Path(sys.argv[1])
a=[json.loads(l) for l in (d/'sweep.jsonl').read_text().splitlines()]
print(sorted((v['speed_ratio'],v['pre_count'],v['pre_value'],v['positive_count'],v['rate']) for v in a if v['rate']>=1000)[:5])
s=(d/'sweep.py').read_text()
s=s[:s.index('    patterns=')]+'''    patterns=[(p,-f/1000,3,2) for p in (6,7,8,9,10,11,12,13,14) for f in range(int(1760/p),int(1970/p),3)]
'''+s[s.index('    for p,f,n,pause'):];(d/'narrow.py').write_text(s)
PY
export PYTHONPATH="$(python3 -B -c "import json;print(json.load(open('$D/B/run.json'))['export'])")"
MUJOCO_GL=disabled $CAPRUN "$PY" "$D/narrow.py" joint > "$D/narrow.jsonl" 2> "$D/narrow.log"
# Refined the pre-pause speed sweep near the nominal boundary with the same public inputs and observer.
wc -l "$D/narrow.jsonl"; tail -1 "$D/narrow.jsonl"; cat "$D/sweep.jsonl" | grep '"pre_count": 10, "pre_value": -0.12, "positive_count": 2'  # The coarse sweep found a near-limit preparation with two positive actions, used to refine the check.
wc -l "$D/narrow.jsonl"; tail -1 "$D/narrow.jsonl"  # The three-positive-action refinement did not find an example within nominal joint speeds.
sed -e 's/p,-f\/1000,3,2/p,-f\/1000,2,2/' -e 's/(6,7,8,9,10,11,12,13,14)/(10,11,12,13,14,15,16)/' -e 's/1760/1220/' -e 's/1970/1350/' "$D/narrow.py" > "$D/short.py"
export PYTHONPATH="$(python3 -B -c "import json;print(json.load(open('$D/B/run.json'))['export'])")"
MUJOCO_GL=disabled $CAPRUN "$PY" "$D/short.py" joint > "$D/short.jsonl" 2> "$D/short.log"; tail -1 "$D/short.jsonl"; bash "$D/recheck.sh" > "$D/recheck.log" 2>&1
# Tested two positive actions after preparation. Replayed the remaining Door recordings, clip, forces, hardware, effort, Jacobian and component interventions via recheck.sh.
tail -4 "$D/recheck.log"; sed -n '17,86p' "$D/short.py"; cat "$D/srcB/robosuite/utils/control_utils.py" | head -35 | nl -ba; grep -n -E '(held|resum|command|rate|limiter)' "$F/fix.md" | tail -9  # Verified a transition under nominal joint speeds in short.jsonl and located the intersection and clipping at control_utils.py lines 28–31.
# Wrote "$D/confirm.py" using cat. See final/commands.txt for literal input.
# Wrote "$D/confirm.sh" using cat. See final/commands.txt for literal input.
tail -8 "$D/recheck.log"; if test -f "$D/video.log"; then tail -5 "$D/video.log"; fi
# Prepared independent 10 Hz fresh-instance controls for B, current and A using mj_forward, a single pause and identical actions without a pause.
ls -l "$D"/{base*,fixed*,video*}*log; tail -1 "$D/fixed2.log" | cut -c1-120; tail -3 "$D/recheck.log"; python3 -B -c 'import time;print(time.ctime())'  # Seed 2 was still running and the video log was pending.
python3 -B - "$D" "$E" <<'PY'
import json,sys
from pathlib import Path
D,E=map(Path,sys.argv[1:])
orig=json.loads((E/'metrics.json').read_text())
for label,key in [('A','as_is'),('B','fixed0'),('current','current')]+[(s+str(i),s+str(i)) for i in (1,2) for s in ('base','fixed')]:
    data=json.loads((D/label/'run.json').read_text())
    assert data['state_hash']==orig[key]['hash'] and data['scene_metrics']==orig[key]['metrics']
    print(label,data['state_hash'][:16],data['scene_metrics']['hinge_angle_rad'],data['wall_s'],data['peak_rss_mb'])
PY
tail -3 "$D/video.log"; cat "$D/recheck.log" | tail -4
# Confirmed the seven trajectory hashes, scene metrics and hinge outcomes against the submitted evidence.
tail -6 "$D/video.log"; tail -8 "$D/recheck.log"; head -14 "$D/compare.py"; head -8 "$D/ablate.log" 2>/dev/null || true; cat "$D/summary.py" | head -24  # Checked the video and force processing and the timing summary's trajectory and warning assertions.
python3 -B - "$D" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
s=(d/'probe.py').read_text()
s=s.replace("env=suite.make(name", """cfg=None
if task=='joint':
    from robosuite.controllers import load_composite_controller_config
    cfg=load_composite_controller_config(controller=None,robot='Panda')
    cfg['body_parts']['right'].update(type='JOINT_TORQUE',output_max=[87]*4+[12]*3,output_min=[-87]*4+[-12]*3)
env=suite.make(name""").replace("control_freq=20)", "controller_configs=cfg,control_freq=10 if task=='joint' else 20)")
s=s.replace("for i,x in enumerate(actions):", """if task=='joint':
    actions[:]=0
    actions[:5,1]=-.122
    actions[5,1]=1
for i,x in enumerate(actions):
    if task=='joint': arm.enable_parts(right=i!=6)""")
(d/'joint.py').write_text(s)
p=d/'bench.py'
p.write_text(p.read_text().replace("code=D/'probe.py'", "code=D/'joint.py' if task=='joint' else D/'probe.py'"))
p=d/'spread_results.py'
p.write_text(p.read_text().replace("'panda','iiwa'","'panda','iiwa','joint'"))
PY
tail -12 "$D/recheck.log"; tail -4 "$D/video.log"; if test -f "$D/ablate.txt"; then tail -1 "$D/ablate.txt"; fi
# Added interleaved cost checks for joint torque in Lift, using the independent integration hash probe. Reviewed clip generation and replay progress.
tail -16 "$D/recheck.log"; tail -4 "$D/video.log"; if test -f "$D/ablate.txt"; then tail -2 "$D/ablate.txt"; fi  # Checked clip digest, decoded frames and reconstructed metrics during processing.
head -14 "$D/recheck.log"; tail -8 "$D/identify.txt"; grep -E 'attached False|static RMSE|RMSE, relative|full arm mass' "$D/hardware.txt"; grep -E 's work' "$D/work.txt"; grep -E 'above nominal|peak rate' "$D/interface.txt"; cat "$D/reference.txt"; tail -2 "$D/ablate.txt"  # Confirmed the constrained fit, improved hardware residuals, wrist-speed caveat, first-second work and reference equality on both site layouts.
tail -3 "$D/ablate.txt"; tail -3 "$D/ablate.log"; # Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.  # Recorded the upstream, replay, video, held-out hardware, motion and equivalence results in notes.md.
tail -2 "$D/recheck.log"; python3 -B "$D/compare.py" > "$D/comparison.txt"; cat "$D/comparison.txt"; bash "$D/confirm.sh"  # Compared all metrics, the fit, clip and intervention records. Rechecked one skipped policy action with independent gravity reconstruction.
tail -3 "$D/B.pause.log"; cat "$D/B.pause.json"; grep -E '^(tip |joint5 |drive |bodies |model |all )' "$D/ablate.txt"  # Read the one-action Lift transition and checked the single-component alternatives against the full patch.
python3 -B "$D/bench.py" 5 Door0 Door1 Door2 panda iiwa joint varied mobile pair bare hand other sawyer > "$D/bench.log" 2>&1  # Timed five serial A/B pairs per recording and supplementary configuration with the capped scene runner or export children. See cost/*/process.log and run.json.
# Wrote "$D/transition_table.py" using cat. See final/commands.txt for literal input.
python3 -B "$D/transition_table.py" > "$D/transition_table.txt"; cat "$D/transition_table.txt"; tail -4 "$D/bench.log"
# Confirmed the single-pause violation on both revised exports at nominal speeds with identical inputs and a clean continuous control.
# Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.
tail -8 "$D/bench.log"; grep ERROR "$D/bench.log" || true
# Recorded the exact counterexample, its continuous control, bound conflict, feasible motor alternative and balance evidence. Inspected the initial benchmark children.
tail -14 "$D/bench.log"; grep ERROR "$D/bench.log" || true; if test -f "$D/cost/sawyer_00B/run.json"; then python3 -B "$D/spread_results.py" > "$D/spread.txt"; cat "$D/spread.txt"; fi  # First Sawyer comparison still running. No process errors.
tail -3 "$D/bench.log"; python3 -B "$D/spread_results.py" > "$D/spread.txt"; cat "$D/spread.txt"  # All seven submitted non-Door diagnostics matched. ToolHang and JOINT_TORQUE are additional reviewer runs. Three negative controls agree bit for bit.
# Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.
tail -5 "$D/bench.log"; grep ERROR "$D/bench.log" || true
# Recorded spread and cost protocol while the remaining pairs ran.
tail -6 "$D/bench.log"; grep ERROR "$D/bench.log" || true; python3 -B "$D/summary.py" > "$D/initial.txt"; head -53 "$D/initial.txt"; python3 -B "$D/stability.py"  # Computed initial wall and RSS medians, spreads, paired shifts and leave-one-out sensitivity.
python3 -B "$D/bench.py" 11 Door1 bare sawyer other varied mobile > "$D/extra.log" 2>&1  # Extended six comparisons where the initial full or paired median was near or above 5%, with all prior observations retained.
grep -n -A10 '^## lessons.md (not included)' pjl/formats.md; sed -n '483,518p' pjl/formats.md; tail -5 "$D/extra.log"; grep -E 'ERROR' "$D/extra.log" || true; python3 -B -c 'import time;print(time.ctime())'  # Confirmed the final review and lesson formats. Checked the extension for errors.
tail -4 "$D/extra.log"; grep ERROR "$D/extra.log" || true; python3 -B "$D/summary.py" > "$D/extended.txt"; grep -E 'pairs|wall_s' "$D/extended.txt" | head -28; python3 -B "$D/stability.py"  # Recomputed timing changes and leave-one-out ranges for the extended measurements.
python3 -B "$D/bench.py" 23 Door1 > "$D/precision.log" 2>&1  # Extended Door1 because at eleven pairs the full increase was 4.89% and the leave-one-out range extended to 5.35%.
sed -n '164,191p' pjl/README.md; head -22 "$D/prior.md"; grep -A2 ' pairs$' "$D/extended.txt" | grep -E 'pairs|peak_rss'; tail -3 "$D/precision.log"; git -C "$U" rev-parse pjl/door-F01; git -C "$U" diff "$PIN" pjl/door-F01 | sha256sum; sha256sum "$F/"{fix,current}.diff  # Verified the review handoff, exact point texts, interim peak RSS, unchanged branch tip and submitted digests.
tail -3 "$D/precision.log"; grep ERROR "$D"/{bench,extra,precision}.log || true; python3 -B "$D/summary.py" > "$D/summary.txt"; python3 -B "$D/stability.py" > "$D/stability.txt"; cat "$D/stability.txt"; grep -A2 -E '^(Door1|Door pooled) [0-9]+ pairs' "$D/summary.txt"  # Checked all timing medians and their stability, including the twenty-three-pair Door1 series.
wc -l "$D"/{bench,extra,precision}.log; python3 -B - "$D" <<'PY'
from pathlib import Path
import sys,json
d=Path(sys.argv[1])
records=list((d/'cost').glob('*/run.json'))
assert len(records)==226
for path in records:
    r=json.loads(path.read_text())
    if path.parent.name.startswith('joint_') and path.parent.name.endswith('B'):
        assert r['over_limit']==1 and 1085.37<r['rate']<1085.38
print(len(records),'completed runs and repeated joint rate failure')
assert (d/'prior.md').read_bytes()==(d.parents[2]/'fix_review.md').read_bytes()
PY
jobs -p
# Verified 226 complete child records, the same single excess in every revised torque run, the preserved original review and no remaining jobs.
# Appended to "$R/notes.md" using cat. See final/commands.txt for literal input.
tail -3 pjl/lessons.md (not included); tail -4 "$D/stability.txt"; jobs -p
# Recorded the final cost and point dispositions. Confirmed lesson format and no live jobs.
```

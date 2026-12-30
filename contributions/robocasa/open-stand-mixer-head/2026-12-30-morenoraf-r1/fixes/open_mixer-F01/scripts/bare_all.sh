#!/bin/bash
# bare_all.sh OUTDIR PATH_FIX: bare_lock.py on all 25 mixers, 4 shards at once, with the fix's pin and with MuJoCo's default softness; then button_force.py
D=$(dirname "$0"); PY=$(python3 sim/tools/run.py --python); export PYTHONPATH=$2 MUJOCO_GL=disabled OMP_NUM_THREADS=1 CAP=2G
for v in fix default; do [ $v = fix ] && S="" || S="0.02 1"
 for i in 0 1 2 3; do SHARD=$i/4 pjl/capped.sh $PY -W ignore $D/bare_lock.py $1/bare_$v.$i.json "$S" >/dev/null 2>&1 & done; wait; done
pjl/capped.sh $PY -W ignore $D/button_force.py $1/button_force.json >/dev/null 2>&1
python3 - $1 <<'P'
import json, glob, sys
o = sys.argv[1]; r = {}
for v in ("fix", "default"):
    r[v] = {}
    for f in glob.glob(f"{o}/bare_{v}.?.json"): r[v].update(json.load(open(f)))
b = json.load(open(o + "/button_force.json"))
print("| mixer | pin | max head angle, torque 0 to 100 N m, button free (deg) | the same with the default solref (deg; torque at which it tears loose) | head opens with the button held at 5 N (deg) | button travel at 5 N (share) | 2 s after a 0.2 s press: button, pin |\n|" + "---|" * 7)
for k in sorted(r["fix"]):
    f, d = r["fix"][k], r["default"][k]
    print(f"| {k[-3:]} | {'yes' if f['pin'] else 'no (lever)'} | {f['max_deg_100Nm']:.3f} | {d['max_deg_100Nm']:.2f}" + (f"; {d['first_open_Nm']:.0f} N m" if f['pin'] and d['first_open_Nm'] else "") + f" | {f['max_deg_button_held']:.1f} | {b[k]['5']['end_frac'] if k in b else float('nan'):.2f} | {f['button_frac_pressed_and_2s_after'][1]:.2f}, {'holds' if f['pin_2s_after'] == 1 else 'off' if f['pin'] else '-'} |")
P

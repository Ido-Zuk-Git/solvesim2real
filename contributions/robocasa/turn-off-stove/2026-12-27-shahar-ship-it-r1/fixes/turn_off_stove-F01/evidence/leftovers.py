"""leftovers.py KNOBS.py EXPORT AS_IS.json FIX.json OUT.json: (1) the knobs the hand can no longer turn with the fix, tried again with a joint
friction of 0.1 N m (the value of RoboCasa's other toaster knobs); (2) pulls above 90 N: how much of the pull is normal force (the finger
hooks behind an edge) and how much friction."""
import json, runpy, sys
kp, ex, a, f, out = sys.argv[1:]
sys.argv = [kp, ex, "/dev/null", "NONE"]
K = runpy.run_path(kp); import numpy as np, mujoco
a, f = json.load(open(a)), json.load(open(f)); r = {"cannot_turn": {}, "pull": {}}
for k in f:
    p = K["ASSETS"] / k / "model.xml"
    if f[k]["turn_deg"] < 10 <= a[k]["turn_deg"]:
        m = K["build"](p); g = K["grip_bar"](m); v = m.jnt_dofadr[g[0]]
        m.dof_frictionloss[v] = .1
        r["cannot_turn"][k] = {"as_is": a[k]["turn_deg"], "fix": f[k]["turn_deg"], "fix_with_0.1_Nm": round(K["trial"](m, *g, "turn"), 2), "bar_half_sizes_mm": (m.geom_size[g[1]] * 1e3).round(1).tolist(), "frictionloss": f[k]["frictionloss"]}
    if f[k]["pull_N"] > 90 and a[k]["knob_friction"] == 100:
        m = K["build"](p); g = K["grip_bar"](m); full = K["trial"](m, *g, "pull")
        m.geom_friction[:, 0] = 1e-3
        r["pull"][k] = {"as_is": a[k]["pull_N"], "fix": round(full, 1), "without_any_friction": round(K["trial"](m, *g, "pull"), 1)}
r["turnable_10deg"] = {n: sum(v["turn_deg"] >= 10 for k, v in d.items() if a[k]["knob_friction"] == 100) for n, d in (("as_is", a), ("fix", f))}
r["knobs_with_friction_100"] = sum(v["knob_friction"] == 100 for v in a.values())
json.dump(r, open(out, "w"), indent=1); print(json.dumps(r, indent=1))

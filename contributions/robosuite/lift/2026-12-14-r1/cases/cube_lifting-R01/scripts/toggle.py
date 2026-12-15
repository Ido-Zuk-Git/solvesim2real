"""Same-state toggle of one setting (default MuJoCo's noslip_iterations; --param impratio | padsolref_timeconst).
Runs the scene twice for one seed with the simulator on PYTHONPATH: (a) unchanged, (b) with
the setting changed to --to at the first physics step with time >= --t-switch.
Both branches are bit-identical up to the switch (deterministic replay). Records the cube's yaw
about the hand's approach axis (hand z) relative to the hand, the finger slide positions and the
pad contacts. usage: toggle.py --seed 1 --t-switch 10.0 --to 10 --out FILE.npz"""
import argparse, json, sys, os
import numpy as np, mujoco
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "cases", "cube_lifting"))
from run import run_episode  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--t-switch", type=float, required=True); ap.add_argument("--to", type=float, required=True)
ap.add_argument("--param", default="noslip", choices=["noslip", "impratio", "padsolref_timeconst"])
ap.add_argument("--out", required=True); a = ap.parse_args()

def branch(switch):
    rec = {"t": [], "yaw": [], "f1": [], "f2": [], "nsi": [], "hash_pre": None}
    st = {}
    def on_step(env, k, phase):
        m, d = env.sim.model._model, env.sim.data._data
        if "hid" not in st:
            st["hid"] = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "gripper0_right_right_gripper")
            st["cid"] = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "cube_main")
            st["nsi0"] = int(m.opt.noslip_iterations)
        if switch and d.time >= a.t_switch - 1e-9 and "done" not in st:
            st["done"] = True; st["k"] = k
            rec["hash_pre"] = float(np.sum(d.qpos * np.arange(1, d.qpos.size + 1))) + float(np.sum(d.qvel))
            if a.param == "noslip": m.opt.noslip_iterations = int(a.to)
            elif a.param == "impratio": m.opt.impratio = a.to
            else:
                for n in ("gripper0_right_finger1_pad_collision", "gripper0_right_finger2_pad_collision"):
                    m.geom_solref[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)] = [a.to, 1.0]
        Rh = d.xmat[st["hid"]].reshape(3, 3); Rc = d.xmat[st["cid"]].reshape(3, 3)
        Rch = Rh.T @ Rc
        rec["t"].append(d.time); rec["yaw"].append(np.degrees(np.arctan2(Rch[1, 0], Rch[0, 0])))
        rec["f1"].append(d.qpos[7]); rec["f2"].append(d.qpos[8]); rec["nsi"].append(int(m.opt.noslip_iterations))
    res = run_episode(a.seed, on_step=on_step)
    out = {k: np.array(v) for k, v in rec.items() if k != "hash_pre"}
    return out, res, st.get("nsi0"), rec["hash_pre"]

A, resA, n0, _ = branch(False)
B, resB, _, hpre = branch(True)
ts = a.t_switch
def rate(r, t0, t1):
    i = (r["t"] >= t0) & (r["t"] <= t1); p = np.polyfit(r["t"][i], np.unwrap(np.radians(r["yaw"][i])), 1); return float(np.degrees(p[0]))
j = int(np.argmin(abs(A["t"] - ts)))
summ = {"seed": a.seed, "t_switch": ts, "param": a.param, "noslip_before": n0, "value_after_switch": a.to,
        "identical_before_switch": bool(np.array_equal(A["yaw"][:j], B["yaw"][:j]) and np.array_equal(A["f1"][:j], B["f1"][:j])),
        "yaw_rate_deg_s_before_[ts-1,ts]": rate(A, ts - 1, ts),
        "unchanged_yaw_rate_deg_s_[ts+0.5,end]": rate(A, ts + 0.5, A["t"][-1]),
        "switched_yaw_rate_deg_s_[ts+0.5,end]": rate(B, ts + 0.5, B["t"][-1]),
        "unchanged_yaw_change_deg_[ts,end]": float(A["yaw"][-1] - A["yaw"][j]),
        "switched_yaw_change_deg_[ts,end]": float(B["yaw"][-1] - B["yaw"][j]),
        "unchanged_finger1_change_mm_[ts,end]": float((A["f1"][-1] - A["f1"][j]) * 1e3),
        "switched_finger1_change_mm_[ts,end]": float((B["f1"][-1] - B["f1"][j]) * 1e3),
        "cube_height_mm_unchanged": resA.get("cube_height_mm"), "cube_height_mm_switched": resB.get("cube_height_mm"),
        "t_end": float(A["t"][-1])}
np.savez(a.out, **{"A_" + k: v for k, v in A.items()}, **{"B_" + k: v for k, v in B.items()})
open(os.path.splitext(a.out)[0] + ".json", "w").write(json.dumps(summ, indent=1))
print(json.dumps(summ))

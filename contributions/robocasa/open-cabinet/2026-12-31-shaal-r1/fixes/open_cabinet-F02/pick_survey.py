"""A scripted hand picks up the objects of robosuite's own environments: does the grasp hold?
usage: pick_survey.py OUT.json SEEDS [ENV ...] | --cost OUTDIR ENV SEED   (simulator by PYTHONPATH). The script aims the model's own grip site at the object, closes, lifts 15 cm, shakes."""
import json, os, resource, sys, hashlib, time
import numpy as np, mujoco, robosuite
from scipy.spatial.transform import Rotation as R
TASKS = {"Lift": ("Lift", {}, "cube_main", 0.0), "Stack": ("Stack", {}, "cubeA_main", 0.0)}
for o in ("Milk", "Bread", "Cereal", "Can"): TASKS["PickPlace" + o] = ("PickPlace" + o, {}, o + "_main", 0.0)
for o in ("Square", "Round"): TASKS["NutAssembly" + o] = ("NutAssembly" + o, {}, o + "Nut_main", 0.0)
LOW = {"ToolHangTool": ("ToolHang", {}, "tool_root", 0.0), "ToolHangFrame": ("ToolHang", {}, "frame_root", 0.0), "ToolHangFrameGrip": ("ToolHang", {}, "frame_root", 0.0), "LiftPlate": ("Lift", {}, "cube_main", 0.0)}  # only when named
def one(name, seed, dz=0.0):
    """dz: height of the aim above the object's own grasp point, m"""
    env_name, kw, body, _ = {**TASKS, **LOW}[name]
    if name == "LiftPlate":  # the cube of Lift as a plate of 40 x 40 x 20 mm
        import robosuite.environments.manipulation.lift as L; B = L.__dict__.setdefault("_Box", L.BoxObject)
        L.BoxObject = lambda **k: B(**{**k, "size_min": [.02, .02, .01], "size_max": [.02, .02, .01]})
    env = robosuite.make(env_name, robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=seed, control_freq=20, horizon=2000, **kw)
    np.random.seed(seed); env.reset(); m, d = env.sim.model._model, env.sim.data._data
    b = m.body(body).id; s = m.site("gripper0_right_grip_site").id; h = hashlib.sha256(); warn = d.warning.number.copy()
    hand = [s0 for s0 in range(m.nsite) if m.site(s0).name.endswith("Nut_handle_site")]
    across = "Nut" in name or name == "ToolHangFrameGrip"
    W = [0.0, 0, 0]  # time of env.step, physics steps, contacts
    def target():
        if "Nut" in name:
            k = [x for x in hand if m.site(x).name.startswith(body.split("_")[0])][0]
            M = d.xmat[b].reshape(3, 3); return d.site_xpos[k].copy(), np.arctan2(M[1, 0], M[0, 0]) + 0.0
        if name == "ToolHangFrameGrip":  # the frame's own handle, across its long axis
            g = m.geom("frame_grip_frame").id; x = d.geom_xmat[g].reshape(3, 3)[:, 2]; return d.geom_xpos[g].copy(), np.arctan2(x[1], x[0])
        M = d.xmat[b].reshape(3, 3); return d.xpos[b].copy(), np.arctan2(M[1, 0], M[0, 0])
    for _ in range(20): env.step(np.r_[np.zeros(env.action_dim - 1), -1])  # objects start above the table: let them land
    p0, yaw = target(); p0 = p0 + [0, 0, dz]; yaw = (yaw + np.pi / 4) % (np.pi / 2) - np.pi / 4 if not across else yaw
    S0 = d.site_xmat[s].reshape(3, 3).copy(); best = None
    for c in ([yaw - np.pi / 2, yaw + np.pi / 2] if across else [yaw]):  # the fingers close along the site's x axis: across the nut's handle
        want = np.column_stack([[np.cos(c), np.sin(c), 0], [np.sin(c), -np.cos(c), 0], [0, 0, -1]])
        a = np.linalg.norm(R.from_matrix(want @ S0.T).as_rotvec()); best = (a, want) if best is None or a < best[0] else best
    want = best[1]
    def go(pos, grip, n):
        for _ in range(n):
            a = np.zeros(env.action_dim); a[:3] = np.clip((pos - d.site_xpos[s]) / 0.05 * 1.0, -1, 1)
            a[3:6] = np.clip(R.from_matrix(want @ d.site_xmat[s].reshape(3, 3).T).as_rotvec() / 0.5, -1, 1); a[-1] = grip
            t0 = time.perf_counter(); env.step(a); W[0] += time.perf_counter() - t0; W[1] += 25; W[2] += d.ncon; h.update(d.qpos.tobytes())
    go(p0 + [0, 0, .12], -1, 50); go(p0, -1, 40); go(p0, 1, 20); g = d.site_xpos[s].copy(); z0 = d.xpos[b][2]
    f = [m.joint("gripper0_right_finger_joint%d" % i).qposadr[0] for i in (1, 2)]; op = d.qpos[f[0]] - d.qpos[f[1]]
    off = d.xpos[b] - d.site_xpos[s]; go(g + [0, 0, .15], 1, 40)
    for k in range(4): go(g + [0, (-1) ** k * .06, .15], 1, 8)
    go(g + [0, 0, .15], 1, 15)
    r = dict(held=bool(d.xpos[b][2] - z0 > .1), lift=round(float(d.xpos[b][2] - z0), 3), opening_mm=round(1e3 * op, 2), slip_mm=round(1e3 * float(np.linalg.norm(d.xpos[b] - d.site_xpos[s] - off)), 1),
             warnings=int((d.warning.number - warn).sum()), maxv=round(float(np.abs(d.qvel).max()), 2), grasp=bool(env._check_grasp(env.robots[0].gripper, [x for x in range(0)] or [m.geom(i).name for i in range(m.ngeom) if m.geom_bodyid[i] == b and m.geom_contype[i]])), wall_s=W[0], steps=W[1], contacts=round(25 * W[2] / W[1], 1), state_hash=h.hexdigest())
    env.close(); return r
if __name__ == "__main__" and sys.argv[1] == "--cost":  # --cost OUTDIR TASK SEED: one episode for pjl/cost.py
    r = one(sys.argv[3], int(sys.argv[4])); r["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1048576 if sys.platform == "darwin" else 1024)
    os.makedirs(sys.argv[2], exist_ok=True); json.dump(r, open(sys.argv[2] + "/run.json", "w")); print(json.dumps(r)); sys.exit()
res = {}
for n in sys.argv[3:] or TASKS:
    res[n] = [one(n, k) for k in range(int(sys.argv[2]))]
    print(n, "held %d/%d" % (sum(r["held"] for r in res[n]), len(res[n])), "grasp seen %d" % sum(r["grasp"] for r in res[n]), "median opening %.2f mm" % np.median([r["opening_mm"] for r in res[n]]), "median slip %.1f mm" % np.median([r["slip_mm"] for r in res[n]]), "warnings", sum(r["warnings"] for r in res[n]), flush=True)
json.dump(res, open(sys.argv[1], "w"), indent=1)

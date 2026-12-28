"""envrun.py REPO --env E --robots R [R2] --mode random|lift [--steps N] [--offset M] --seed S --out DIR
One short episode of a stock robosuite environment on the simulator in REPO; writes DIR/run.json and prints it as the last line.
random: smooth random arm actions, the gripper toggles every 25 control steps (same actions for every REPO).
lift:   scripted grasp of the Lift cube, the hand displaced by --offset metres along the finger axis; then lift and hold.
Jaw mismatch: the two driven jaws' distance from equal travel (m or rad); hash: sha256 of qpos,qvel at every control step."""
import argparse, hashlib, json, os, resource, sys, time
p = argparse.ArgumentParser(); p.add_argument("repo"); p.add_argument("--env", required=True); p.add_argument("--robots", nargs="+", required=True)
p.add_argument("--mode", default="random"); p.add_argument("--steps", type=int, default=150); p.add_argument("--offset", type=float, default=0)
p.add_argument("--dz", type=float, default=0, help="grasp height above the cube centre"); p.add_argument("--seed", type=int, default=0); p.add_argument("--out", required=True); a = p.parse_args()
sys.path.insert(0, os.path.abspath(a.repo))
import numpy as np, robosuite
assert robosuite.__file__.startswith(os.path.abspath(a.repo)), robosuite.__file__
np.random.seed(a.seed); kw = {}
if a.mode == "lift":   # the cube's sides parallel to the jaws
    from robosuite.utils.placement_samplers import UniformRandomSampler
    kw["placement_initializer"] = UniformRandomSampler(name="s", x_range=[-0.03, 0.03], y_range=[-0.03, 0.03], rotation=0, ensure_object_boundary_in_range=False, reference_pos=np.array((0, 0, 0.8)), z_offset=0.01, rng=np.random.default_rng(a.seed))
env = robosuite.make(a.env, robots=a.robots if len(a.robots) > 1 else a.robots[0], has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, use_object_obs=True, control_freq=20, horizon=10000, ignore_done=True, seed=a.seed, **kw)
obs = env.reset(); m, d = env.sim.model._model, env.sim.data._data
TWO = {"PandaGripper": (1, -1), "RethinkGripper": (1, -1), "Robotiq85Gripper": (1, 1), "Robotiq140Gripper": (1, -1)}
jaws = []
for r in env.robots:
    for arm in r.arms:
        g = r.gripper[arm]; n = type(g).__name__
        if n in TWO: jaws.append(([int(m.jnt_qposadr[m.actuator_trnid[m.actuator(x).id, 0]]) for x in g.actuators], TWO[n]))
names = [type(r.gripper[arm]).__name__ for r in env.robots for arm in r.arms]
lo, hi = env.action_spec; h = hashlib.sha256(); mis, rew, F = [], 0.0, []
def step(act):
    global rew
    o, r, _, _ = env.step(np.clip(act, lo, hi)); rew += r; h.update(d.qpos.tobytes() + d.qvel.tobytes())
    mis.append(max([abs(d.qpos[q[0]] * s[0] - d.qpos[q[1]] * s[1]) for q, s in jaws], default=0.0)); return o
extra = {}; t = time.perf_counter()
if a.mode == "random":
    rng = np.random.default_rng(a.seed); n = len(lo); x = np.zeros(n)
    grip = [i for r0, r in zip(np.cumsum([0] + [r.action_dim for r in env.robots]), env.robots) for i in range(r0 + 6, r0 + r.action_dim)] if n % 7 == 0 else [n - 1]
    for k in range(a.steps):
        x = 0.9 * x + 0.3 * rng.normal(size=n); u = x.copy(); u[[i for i in grip if i % 7 == 6]] = 1 if (k // 25) % 2 else -1; step(u)
else:
    r = env.robots[0]; sid = r.eef_site_id[r.arms[0]]; cube = env.cube_body_id; z0 = float(d.xpos[cube][2]); zg = z0 + a.dz
    q = [m.actuator_trnid[m.actuator(x).id, 0] for x in r.gripper[r.arms[0]].actuators]
    ax = d.xaxis[q[0]].copy(); ax = np.cross(ax, [0, 0, 1]) if m.jnt_type[q[0]] == 3 else ax; ax[2] = 0   # closing direction
    ax /= np.linalg.norm(ax); goal = d.xpos[cube].copy() + a.offset * ax; c0 = d.xpos[cube].copy()
    def go(z, g, n):
        for _ in range(n):
            u = np.zeros(len(lo)); u[:3] = np.clip((np.r_[goal[:2], z] - d.site_xpos[sid]) * 10, -1, 1); u[-1] = g; step(u)
    go(z0 + 0.10, -1, 40); go(zg, -1, 40); go(zg, 1, 60)
    extra["cube_shift_mm"] = round(float((d.xpos[cube] - c0) @ ax) * 1e3, 2); extra["hand_shift_mm"] = round(float((d.site_xpos[sid] - goal) @ ax) * 1e3, 2)
    go(z0 + 0.15, 1, 50); extra["jaw_mismatch_holding"] = float(mis[-1]); extra["finger_force_N"] = [round(float(d.actuator_force[m.actuator(x).id]), 2) for x in r.gripper[r.arms[0]].actuators]
    extra["lifted_mm"] = round(float(d.xpos[cube][2] - z0) * 1e3, 1)
wall = time.perf_counter() - t
out = dict(env=a.env, robots=a.robots, grippers=names, mode=a.mode, offset=a.offset, seed=a.seed, success=bool(env._check_success()), reward=round(float(rew), 4),
           max_jaw_mismatch=float(max(mis)), hash=h.hexdigest()[:16], warnings=int(sum(w.number for w in d.warning)), finite=bool(np.isfinite(d.qpos).all()),
           wall_s=wall, peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, **extra)
os.makedirs(a.out, exist_ok=True); json.dump(out, open(os.path.join(a.out, "run.json"), "w")); print(json.dumps(out))

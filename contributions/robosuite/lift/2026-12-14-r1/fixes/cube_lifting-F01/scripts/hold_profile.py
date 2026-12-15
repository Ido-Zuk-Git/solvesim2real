"""Where the time of a full-length held episode goes (F2, return point 1). One process = one run.

Same policy as the Reviewer's runs/review/grasp_run.py: move above the object, descend, close, lift 0.15 m, then hold
the arm still with the gripper closed until --steps env.steps. During the hold, the parts of env.step are timed
(sim.step1, sim.step2, _pre_action, _update_observables, _post_action, _get_observations) and the engine's per-substep
counts are logged (ncon, nefc, Newton iterations summed over islands).

Run with an export first on the path (README "Your own scripts"):
  PYTHONPATH=<export> SIM_ROOT_ROBOSUITE=<export> MUJOCO_GL=disabled pjl/capped.sh $PY hold_profile.py --out x.json
Optional, only on an export that has the fix: --set NAME=VALUE sets a module constant of manipulation_env
(e.g. GRASP_IMPRATIO=1000) before the environment is made.
"""
import argparse
import json
import resource
import time

T0 = time.time()
import numpy as np  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--env", default="PickPlaceCan")
p.add_argument("--robots", default="Panda")
p.add_argument("--gripper", default=None)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=1000)
p.add_argument("--offset", type=float, default=0.0)
p.add_argument("--set", action="append", default=[])
p.add_argument("--opt", action="append", default=[], help="NAME=VALUE: model option set after reset (all steps)")
p.add_argument("--no-parked", action="store_true", help="experiment: PickPlace parked objects get no contacts")
p.add_argument("--spread-parked", action="store_true", help="experiment: park PickPlace's unused objects 1 m apart")
p.add_argument("--park-rest", action="store_true", help="experiment: park PickPlace's unused objects at rest on the floor, 1 m apart")
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite  # noqa: E402
import robosuite.environments.manipulation.manipulation_env as me  # noqa: E402

for kv in a.set:
    k, v = kv.split("=")
    setattr(me, k, type(getattr(me, k))(float(v)))

kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True,
          seed=a.seed)
if a.gripper:
    kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make(a.env, **kw)
env.reset()
for kv in a.opt:
    k, v = kv.split("=")
    setattr(env.sim.model.opt, k, type(getattr(env.sim.model.opt, k))(float(v)))
d = env.sim.data
dd = d._data
if a.spread_parked:
    for i, o in enumerate(env.objects):
        if i != env.object_id:
            env.sim.data.set_joint_qpos(o.joints[0], np.array((10, 10 + i, 10, 1, 0, 0, 0)))
    env.sim.forward()
print("ngravcomp", env.sim.model._model.ngravcomp)
if a.park_rest:
    for i, o in enumerate(env.objects):
        if i != env.object_id:
            env.sim.data.set_joint_qpos(o.joints[0], np.array((10, 10 + i, -o.bottom_offset[2] + 0.001, 1, 0, 0, 0)))
            env.sim.data.set_joint_qvel(o.joints[0], np.zeros(6))
    env.sim.forward()
if a.no_parked:
    for i, o in enumerate(env.objects):
        if i != env.object_id:
            for g in o.contact_geoms:
                gid = env.sim.model.geom_name2id(g)
                env.sim.model.geom_contype[gid] = 0
                env.sim.model.geom_conaffinity[gid] = 0

parts = {}
on = [False]


def timed(obj, name):
    f = getattr(obj, name)

    def w(*args, **kw):
        if not on[0]:
            return f(*args, **kw)
        t0 = time.perf_counter()
        r = f(*args, **kw)
        parts[name] = parts.get(name, 0.0) + time.perf_counter() - t0
        return r

    setattr(obj, name, w)


for name in ("step1", "step2"):
    timed(env.sim, name)
for name in ("_pre_action", "_update_observables", "_post_action", "_get_observations"):
    timed(env, name)
cnt = {"ncon": [], "nefc": [], "niter": [], "nisland": []}
isl = {}
f2 = env.sim.step2


def step2_count():
    f2()
    if on[0]:
        ni = int(dd.nisland)
        cnt["ncon"].append(int(dd.ncon))
        cnt["nefc"].append(int(dd.nefc))
        cnt["nisland"].append(ni)
        cnt["niter"].append(int(dd.solver_niter[: max(ni, 1)].sum()))
        for i in range(min(ni, 20)):
            key = "island nv=%d nefc=%d" % (dd.island_nv[i], dd.island_nefc[i])
            k = int(dd.solver_niter[i])
            st = isl.setdefault(key, [0, 0, 0])
            st[0] += 1
            st[1] += k
            st[2] += int(sum(dd.solver[i * 200 + j].neval for j in range(min(k, 200))))


env.sim.step2 = step2_count

robot = env.robots[0]
arm = robot.arms[0]
gdof = robot.gripper[arm].dof
site = robot.eef_site_id[arm]
if a.env == "PickPlace":  # all four objects in the bin: grasp the can
    body = env.objects[3].root_body
elif a.env.startswith("PickPlace"):
    body = env.objects[env.object_id].root_body
elif a.env == "Stack":
    body = env.cubeA.root_body
elif a.env.startswith("NutAssembly"):
    body = env.nuts[env.nut_id].root_body
else:
    body = env.cube.root_body
ob = env.sim.model.body_name2id(body)
o0 = d.xpos[ob].copy()
xy = o0[:2] + [0.0, a.offset]
if a.env.startswith("NutAssembly"):  # grasp the nut's handle site
    xy = d.site_xpos[env.sim.model.site_name2id(env.nuts[env.nut_id].important_sites["handle"])][:2].copy()


def act(tgt, g):
    u = np.zeros(env.action_dim)
    u[:3] = np.clip((tgt - d.site_xpos[site]) * 20.0, -1, 1)
    u[env.action_dim - gdof:] = g
    return u


hz = int(env.control_freq)
n = 0
t_loop = time.time()
for tgt, g, s in [(np.r_[xy, o0[2] + 0.10], -1, 2.0), (np.r_[xy, o0[2]], -1, 2.0), (np.r_[xy, o0[2]], 1, 1.5),
                  (np.r_[xy, o0[2] + 0.15], 1, 2.5)]:
    for _ in range(int(s * hz)):
        env.step(act(tgt, g))
        n += 1
up = np.r_[xy, o0[2] + 0.15]
Rs = d.site_xmat[site].reshape(3, 3)
R0 = Rs.T @ d.xmat[ob].reshape(3, 3)
on[0] = True
t_hold = time.perf_counter()
hold_steps = 0
while n < a.steps:
    env.step(act(up, 1))
    n += 1
    hold_steps += 1
hold_s = time.perf_counter() - t_hold
on[0] = False
Rs = d.site_xmat[site].reshape(3, 3)
R1 = Rs.T @ d.xmat[ob].reshape(3, 3)
rot = float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1))))
out = dict(
    env=a.env, seed=a.seed, steps=n, hold_steps=hold_steps, set=a.set, opt=a.opt,
    hold_s=hold_s, hold_ms_per_step=hold_s / hold_steps * 1e3,
    parts_ms_per_step={k: v / hold_steps * 1e3 for k, v in parts.items()},
    substep_means={k: float(np.mean(v)) for k, v in cnt.items()},
    islands={k: dict(n=v[0], niter_mean=v[1] / v[0], neval_mean=v[2] / v[0]) for k, v in sorted(isl.items(), key=lambda x: -x[1][0])[:8]},
    hold_rot_deg=rot, lifted=bool(d.xpos[ob][2] - o0[2] > 0.05), impratio_after=float(env.sim.model.opt.impratio),
    loop_s=time.time() - t_loop, process_s=time.time() - T0,
    peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, robosuite=suite.__file__,
)
json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps(out))

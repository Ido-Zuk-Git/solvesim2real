"""In-situ cost of the fix during a held grasp (F2), on the export of the fixed version.
Runs the scripted grasp of spread.py, then, in the held state right after the lift: times one physics substep
(mj_step1+mj_step2 from the same state, --reps times per setting, interleaved), ManipulationEnv._object_held() alone,
and env.step over a --hold s hold in which GRASP_NOSLIP_ITERATIONS alternates between the settings at every step.
Settings: N = GRASP_NOSLIP_ITERATIONS N; impX = NoSlip off and opt.impratio X for the step (design alternative).
usage: profile_hold.py --env Lift --robots Panda --gripper default --seed 0 --settings 0,1,3,10,imp1000 --out X.json"""
import argparse
import json
import time

import mujoco
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("--env", default="Lift")
p.add_argument("--robots", default="Panda")
p.add_argument("--gripper", default="default")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--offset", type=float, default=0.01)
p.add_argument("--depth", type=float, default=0.0)
p.add_argument("--settings", default="0,1,3,10")
p.add_argument("--hold", type=float, default=6.0)
p.add_argument("--reps", type=int, default=2000)
p.add_argument("--block", type=int, default=1, help="env.steps per setting before switching (timed: all but the first 5 of a block when block > 5)")
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite
import robosuite.environments.manipulation.manipulation_env as me

kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True)
kw["seed"] = a.seed
if a.gripper != "default":
    kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make(a.env, **kw)
env.reset()
sim, m, d = env.sim, env.sim.model._model, env.sim.data._data
robot = env.robots[0]
arm = robot.arms[0]
gripper = robot.gripper[arm]
site = robot.eef_site_id[arm]
adim, gdof = env.action_dim, gripper.dof
obj = {"Lift": lambda: env.cube.root_body, "Stack": lambda: env.cubeA.root_body,
       "PickPlaceCan": lambda: env.objects[3].root_body}[a.env]()
ob = sim.model.body_name2id(obj)
try:
    gl = sim.model.geom_name2id(gripper.important_geoms["left_fingerpad"][0])
    gr = sim.model.geom_name2id(gripper.important_geoms["right_fingerpad"][0])
    cd = d.geom_xpos[gr] - d.geom_xpos[gl]
except (ValueError, IndexError, KeyError):
    cd = d.site_xmat[site].reshape(3, 3)[:, 1].copy()
cd[2] = 0
cd /= np.linalg.norm(cd)
perp = np.array([-cd[1], cd[0], 0.0])
obj0 = d.xpos[ob].copy()
txy = obj0[:2] + a.offset * perp[:2]


def act(t, g):
    u = np.zeros(adim)
    u[:3] = np.clip((t - d.site_xpos[site]) * 20.0, -1, 1)
    u[adim - gdof:] = g
    return u


hz = int(env.control_freq)
up = np.r_[txy, obj0[2] + a.depth + 0.15]
for T, g, s in ((np.r_[txy, obj0[2] + 0.1], -1, 2.0), (np.r_[txy, obj0[2] + a.depth], -1, 2.0),
                (np.r_[txy, obj0[2] + a.depth], 1, 1.5), (up, 1, 2.5)):
    for _ in range(int(s * hz)):
        env.step(act(T, g))

# a setting is "N" (GRASP_NOSLIP_ITERATIONS = N) or "impX" (NoSlip off, impratio X for the step)
settings = a.settings.split(",")
imp_model = float(m.opt.impratio)


def apply(s):
    if s.startswith("imp"):
        me.GRASP_NOSLIP_ITERATIONS = 0
        m.opt.impratio = float(s[3:])
    else:
        me.GRASP_NOSLIP_ITERATIONS = int(s)
        m.opt.impratio = imp_model

held_before = bool(env._object_held())

# one physics substep from the held state right after the lift, per setting (interleaved)
st = np.empty(mujoco.mj_stateSize(m, mujoco.mjtState.mjSTATE_FULLPHYSICS))
mujoco.mj_getState(m, d, st, mujoco.mjtState.mjSTATE_FULLPHYSICS)
ncon, nefc = int(d.ncon), int(d.nefc)
sub = {s: [] for s in settings}
for rep in range(a.reps):
    for s in settings:
        m.opt.noslip_iterations = 0 if s.startswith("imp") else int(s)
        m.opt.impratio = float(s[3:]) if s.startswith("imp") else imp_model
        mujoco.mj_setState(m, d, st, mujoco.mjtState.mjSTATE_FULLPHYSICS)
        mujoco.mj_forward(m, d)
        t0 = time.perf_counter()
        mujoco.mj_step1(m, d)
        mujoco.mj_step2(m, d)
        sub[s].append(time.perf_counter() - t0)
m.opt.noslip_iterations = 0
m.opt.impratio = imp_model
mujoco.mj_setState(m, d, st, mujoco.mjtState.mjSTATE_FULLPHYSICS)
mujoco.mj_forward(m, d)

# _object_held alone, in the held state
t0 = time.perf_counter()
for _ in range(2000):
    env._object_held()
t_held_us = (time.perf_counter() - t0) / 2000 * 1e6

# env.step in the hold, the setting alternating at every step; the parts of env.step timed separately
times = {s: [] for s in settings}
parts = {s: {} for s in settings}
cur = [settings[0]]


def timed(obj, name):
    f = getattr(obj, name)

    def w(*args, **kw):
        t0 = time.perf_counter()
        r = f(*args, **kw)
        acc = parts[cur[0]]
        acc[name] = acc.get(name, 0.0) + time.perf_counter() - t0
        return r

    setattr(obj, name, w)


for name in ("step1", "step2"):
    timed(env.sim, name)
for name in ("_pre_action", "_update_observables", "_post_action", "_get_observations", "_object_held"):
    timed(env, name)
niter = {s: [] for s in settings}
for i in range(int(a.hold * hz)):
    s = settings[(i // a.block) % len(settings)]
    apply(s)
    timed_step = a.block <= 5 or i % a.block >= 5
    cur[0] = s if timed_step else "_skip"
    parts.setdefault("_skip", {})
    u = act(up, 1)
    t0 = time.perf_counter()
    env.step(u)
    if timed_step:
        times[s].append(time.perf_counter() - t0)
        niter[s].append(int(d.solver_niter[0]))
apply("10")
held = bool(env._object_held())
out = dict(
    env=a.env, robots=a.robots, gripper=a.gripper, seed=a.seed, held_before=held_before, held_at_end=held, ncon=ncon, nefc=nefc,
    nv=int(m.nv), substeps_per_env_step=int(round(1 / hz / m.opt.timestep)),
    env_step_ms={s: dict(median=float(np.median(v) * 1e3), mean=float(np.mean(v) * 1e3), n=len(v)) for s, v in times.items()},
    physics_substep_us={s: float(np.median(v) * 1e6) for s, v in sub.items()},
    object_held_us=t_held_us,
    env_step_parts_ms_per_step={s: {k: v / len(times[s]) * 1e3 for k, v in acc.items()} for s, acc in parts.items() if s in times},
    solver_niter_mean={s: float(np.mean(v)) for s, v in niter.items()},
    object_lifted=bool(d.xpos[ob][2] - obj0[2] > 0.05),
)
json.dump(out, open(a.out, "w"), indent=1)
print(json.dumps(out))

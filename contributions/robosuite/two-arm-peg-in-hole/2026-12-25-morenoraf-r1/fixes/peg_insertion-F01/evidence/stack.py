"""stack.py OUT.json   (run with $PY): would the same change matter, and be safe, for the wood cubes of Stack?
1. Stack (Panda), scripted pick and place, seeds 0-9, cube friction 1 (as is) and 0.5: success, and the friction ratio the cube-on-cube contact needs.
2. For every gripper, the sliding friction of its colliding geoms that are below 1: there the cube's own value decides the grip (MuJoCo takes the larger)."""
import json, sys
from pathlib import Path
sys.path.insert(0, json.load(open(Path(__file__).resolve().parent.parent / "runs/exports.json"))["without"])
import mujoco, numpy as np, robosuite
from robosuite.models.grippers import GRIPPER_MAPPING
from robosuite.utils.placement_samplers import UniformRandomSampler

def episode(seed, mu):
    rng = np.random.default_rng(seed)
    pl = UniformRandomSampler(name="ObjectSampler", x_range=[-0.08, 0.08], y_range=[-0.08, 0.08], rotation=0.0, ensure_object_boundary_in_range=False,
                              ensure_valid_placement=True, reference_pos=np.array((0, 0, 0.8)), z_offset=0.01, rng=rng)
    env = robosuite.make("Stack", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=seed, horizon=400,
                         ignore_done=True, placement_initializer=pl)
    obs = env.reset(); m, d = env.sim.model._model, env.sim.data._data
    A, B = m.geom("cubeA_g0").id, m.geom("cubeB_g0").id
    m.geom_friction[[A, B], 0] = mu
    need, f6 = [], np.zeros(6)
    def go(target, grip, n):
        nonlocal obs
        for _ in range(n):
            e = target() - obs["robot0_eef_pos"]
            obs = env.step(np.r_[np.clip(e / 0.05, -1, 1), 0, 0, 0, grip])[0]
            fn = ft = 0
            for i, c in enumerate(d.contact[:d.ncon]):
                if {c.geom1, c.geom2} == {A, B}:
                    mujoco.mj_contactForce(m, d, i, f6); fn += f6[0]; ft += np.hypot(f6[1], f6[2])
            if fn > 0.05: need.append(ft / fn)
    a, b = lambda: obs["cubeA_pos"], lambda: obs["cubeB_pos"]
    go(lambda: a() + [0, 0, 0.10], -1, 25); a0 = a().copy(); go(lambda: a0, -1, 25); go(lambda: a0, 1, 10)
    lift = a0 + [0, 0, 0.15]; go(lambda: lift, 1, 25); b0 = b().copy(); off = obs["robot0_eef_pos"] - a()
    go(lambda: b0 + off + [0, 0, 0.12], 1, 35); go(lambda: b0 + off + [0, 0, 0.047], 1, 30); go(lambda: b0 + off + [0, 0, 0.047], -1, 10)
    up = obs["robot0_eef_pos"] + [0, 0, 0.12]; go(lambda: up, -1, 30)
    ok = bool(env._check_success()); env.close()
    return ok, (round(float(np.median(need)), 3), round(float(np.max(need)), 3)) if need else None

out = {"stack": {str(mu): [episode(s, mu) for s in range(10)] for mu in (1.0, 0.5)}, "grippers": {}}
for name, cls in GRIPPER_MAPPING.items():
    if name is None: continue
    try:
        env = robosuite.make("Lift", robots="Panda", gripper_types=name, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False); env.reset()
    except Exception as x:
        out["grippers"][name] = f"not built: {type(x).__name__}"; continue
    m = env.sim.model._model
    out["grippers"][name] = sorted({round(float(m.geom_friction[g, 0]), 3) for g in range(m.ngeom) if m.geom(g).name.startswith("gripper0")
                                    and (m.geom_contype[g] or m.geom_conaffinity[g]) and m.geom_friction[g, 0] < 1}); env.close()
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out))

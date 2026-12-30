"""navigate.py OUT.npz SEED [STEPS]: NavigateKitchen, a task with a closed stand mixer whose head never has to move; STEPS (100) control steps of seeded random actions.
Saves the joint names' positions after every control step, and prints one JSON line. PYTHONPATH=<robosuite export>:<RoboCasa export>.
navigate.py --compare DIR: table over DIR/<seed>_{without,standin,fix}.npz: how far the fix moves the run from the run without it."""
import glob, hashlib, json, os, sys
for k in ("OMP", "OPENBLAS", "MKL", "NUMBA"): os.environ[k + "_NUM_THREADS"] = "1"
import numpy as np
if sys.argv[1] == "--compare":
    print("| seed | mixer | pin present / on | head, max share of range, as is / fix | bit-identical | largest base joint difference (m or rad) | largest robot joint difference | stand-in = real fix | solver warnings as is / fix | finite |\n|" + "---|" * 10)
    for f in sorted(glob.glob(sys.argv[2] + "/*_fix.npz")):
        x, w, i = (np.load(f.replace("_fix", "_" + v)) for v in ("fix", "without", "standin")); q, p = x["q"], w["q"]
        n = [str(s) for s in x["names"]]; base = [k for k, s in enumerate(n) if s.startswith("mobilebase0")]; rob = [k for k, s in enumerate(n) if s.startswith(("mobilebase0", "robot0", "gripper0"))]
        assert n == [str(s) for s in w["names"]]; same = lambda a, b: bool((a["full"] == b["full"]).all()); D = np.abs(q - p).max(axis=0)
        print(f"| {os.path.basename(f).split('_')[0]} | {x['mixer']} | {x['pins']} / {x['on']} | {w['head']:.5f} / {x['head']:.5f} | {same(x, w)} | {D[base].max():.1e} | {D[rob].max():.1e} | {same(x, i)} | {w['warn']} / {x['warn']} | {bool(np.isfinite(x['full']).all())} |")
    sys.exit()
import random, robosuite, robocasa
from robocasa.models.fixtures import counter
from robosuite.controllers import load_composite_controller_config
counter.set = dict.fromkeys  # SCENE.md (not included), Determinism
out, seed, steps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 100
np.random.seed(seed); random.seed(seed)
env = robosuite.make("NavigateKitchen", robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"),
    has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=seed)
env.reset(); m, d = env.sim.model._model, env.sim.data._data; rng = np.random.default_rng(seed); lo, hi = env.action_spec
one = [j for j in range(m.njnt) if m.jnt_type[j] in (2, 3)]; adr = [m.jnt_qposadr[j] for j in one]
sm = [f for f in env.fixtures.values() if type(f).__name__ == "StandMixer"][0]; q, full, head = [], [], 0.0
for _ in range(steps):
    a = rng.uniform(lo, hi) * 0.5; a[-1] = 1  # 1: the base moves
    env.step(a); q.append(d.qpos[adr].copy()); full.append(np.concatenate([d.qpos, d.qvel])); head = max(head, abs(float(sm._head_value)))
r = dict(mixer=sm.file.split("/")[-2], pins=int(m.neq), on=int(d.eq_active.sum()), head=head, warn=int(sum(w.number for w in d.warning)))
np.savez(out, q=np.array(q), full=np.array(full), names=[m.joint(j).name for j in one], **r); print(json.dumps(dict(seed=seed, base_travel=np.ptp(np.array(q)[:, [k for k, j in enumerate(one) if m.joint(j).name.startswith("mobilebase0")]], axis=0).round(3).tolist(), **r)))

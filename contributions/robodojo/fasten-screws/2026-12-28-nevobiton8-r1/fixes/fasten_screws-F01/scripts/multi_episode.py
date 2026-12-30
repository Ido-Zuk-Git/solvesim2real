"""Copy of cases/fasten_screws/episode.py that plays the recorded commands recorded/layout-N.states.jsonl on layout N, open loop.
One episode of RoboDojo fasten_screws: the benchmark's own evaluation environment (src/eval_client/eval_env.py), layout and
success test, driven by controller.py. Started by sim/tools/run.py, which sets PYTHONPATH to an export of the simulator.

What differs from the benchmark's launch: no policy server (a stub takes its place), no cameras (nothing in the physics reads them),
one environment, and cuRobo's planner is not started (joint actions do not use it).
"""
import argparse, hashlib, json, os, sys, time, types
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--export", required=True)
ap.add_argument("--no-log", action="store_true")
ap.add_argument("--nuts", type=int, default=1, choices=(1, 3))
ap.add_argument("--max-actions", type=int, default=0)
a = ap.parse_args()
LAY = [int(x) for x in os.environ['LAYOUTS'].split(',')]; N = len(LAY)
OUT, EXPORT = Path(a.out).resolve(), Path(a.export).resolve()
HERE = Path(__file__).resolve().parents[4] / "pjl/cases/fasten_screws-R01/replay"
T0 = time.time()
MAX_STEPS_ONE = 750          # one nut: no more turns after this many control steps (the benchmark gives 1900 for three nuts)

from isaaclab.app import AppLauncher

app = AppLauncher(headless=True, enable_cameras=False,
                  kit_args="--enable isaacsim.replicator.behavior --enable isaacsim.sensors.camera").app
T_APP = time.time() - T0

import numpy as np
import torch


# ---- stand-ins for the policy server and the cameras
class NoClient:
    def __init__(self, *_, **__): pass
    def call(self, *_, **__): return None
    def close(self): pass


for name in ("client_server", "client_server.ws", "client_server.ws.model_client"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["client_server.ws.model_client"].WsModelClient = NoClient


class NoCameras:
    cameras, camera_names, num_cams = [[]], [[]], 0
    def __init__(self, *_, **__): pass
    def __getattr__(self, name): return lambda *_, **__: None


import env.camera_manager.camera_manager as cm
import env.camera_manager.capture.tiled_capture_manager as tcm
cm.CameraManager = NoCameras
tcm.TiledCaptureManager = NoCameras
import env.environment.task_env as te
te.CameraManager = NoCameras
from env.observation_manager.obs_manager import ObsManager
ObsManager.render_for_capture = lambda self: None
ObsManager.get_obs = lambda self, env_idx_list=None: {i: {} for i in (env_idx_list or range(self.num_envs))}

import isaaclab
from omegaconf import OmegaConf
from env.global_configs import BENCHMARK, ENV_CONFIG_PATH, ROOT_DIR
from src.eval_client.eval_env import create_eval_env
from utils.load_file import load_yaml
from utils.pipeline_utils import process_config, process_randomization

for m in (te, isaaclab):
    if EXPORT not in Path(m.__file__).resolve().parents:
        print(f"IMPORT-MISMATCH {m.__file__} is not in {EXPORT}", flush=True)
        os._exit(3)

TASK = "fasten_screws"
cfgp = lambda *p: load_yaml(os.path.join(ENV_CONFIG_PATH, *p))
ec = cfgp("arx_x5.yml")
ec.update(task_name=TASK, num_envs=N, device_id=0, eval_batch=True, step_limit_scale=1.0, policy_name="pjl", additional_info="pjl",
          seed=0, physx_monitor_enabled=False)
c = ec["config"]
cfg = OmegaConf.create({"sim": cfgp("sim", c["sim"] + ".yml"), "scene": cfgp("scene", c["scene"] + ".yml"),
                        "camera": cfgp("camera", c["camera"] + ".yml"), "robot": cfgp("robot", c["robot"] + ".yml"),
                        "task_env": load_yaml(os.path.join(ROOT_DIR, "task", BENCHMARK, "config", TASK + ".yml")),
                        "eval_cfg": ec, "deploy_cfg": {"policy_name": "pjl", "port": 0}})
OmegaConf.update(cfg, "sim.scene.num_envs", N, force_add=True)
cfg = process_randomization(cfg)
cfg, _ = process_config(cfg, task_name=TASK)
OmegaConf.update(cfg, "camera.default_frequency", ec["observation"]["collect_freq"], force_add=True)
cfg.sim.seed = [0] * N
for r in cfg.robot.robots:
    r["need_planner"] = False

work = OUT / "work"
work.mkdir(parents=True, exist_ok=True)
os.chdir(work)
env = create_eval_env(cfg, app)
env.render = lambda: None


RECS = [[json.loads(l)["action"] for l in open(HERE.parents[3] / f"recorded/layout-{n}.states.jsonl") if '"action"' in l] for n in LAY]
env.reset(seed=LAY); env.run_reward(); env.get_score()
from env.scene_manager.contact_monitor import to_numpy
from isaacsim.core.simulation_manager import SimulationManager
sm = env.scene_manager; lm = sm.layout_manager; view = SimulationManager.get_physics_sim_view()
nuts, bolts = [], []
for e in range(N):
    for i in range(3):
        nm = lm.get_instance_name(label=f"nut{i}", env_idx=e); o = [x for x in sm._rigid_and_dynamic_objects[e].values() if x.instance_name == nm][0]; nuts.append(o)
        nm = lm.get_instance_name(label=f"bolt{i}", env_idx=e); p, _ = lm.get_instance_pose(inst_name=nm, env_idx=e); p = np.asarray(p, float).reshape(-1)[:3]
        top = np.asarray(lm.get_instance_bbox_vertices(inst_name=nm, env_idx=e), float).reshape(-1, 3)[:, 2].max(); bolts.append([p[0], p[1], p[2] + top])
views = [view.create_rigid_body_view(o._prim_path) for o in nuts]; org = to_numpy(env.env_origins).reshape(N, 3)
rows, its = [], []
LOG = not a.no_log
def cb():
    if LOG: rows.append(np.stack([v.get_transforms().cpu().numpy()[0] for v in views]))
env.sim.post_physics_step_callback = cb
t1 = time.time(); steps = 0; upd = 0.0
C = getattr(env, "engaged_parts", None) or getattr(env, "sdf_contact_solver", None)
if C is not None:
    f = C.update
    def timed():
        global upd
        q = time.perf_counter(); f(); upd += time.perf_counter() - q
    C.update = timed
for k in range(a.max_actions or 640):
    act = [k for k in range(N)]
    live = [e for e in range(N) if not env.end_flag[e]]
    if not live: break
    env.take_action_batch([{q: np.array(v, float) for q, v in RECS[e][min(k, len(RECS[e]) - 1)].items()} for e in live], env_idx_list=live); steps += 1
    its.append([o.stage.GetPrimAtPath(o._prim_path).GetAttribute("physxRigidBody:solverPositionIterationCount").Get() or 16 for o in nuts])
T = time.time() - t1; its = np.array(its)
if LOG: np.savez_compressed(OUT / "envs.npz", poses=np.array(rows, "f4"), bolts=np.array(bolts), origins=org, its=its, layouts=LAY)
m = its.max(1)
print("MULTI", json.dumps({"envs": N, "layouts": LAY, "steps": steps, "ms_per_step": round(1e3 * T / steps, 1), "update_ms_per_step": round(1e3 * upd / steps, 2), "ended": [bool(x) for x in env.end_flag], "scores": [float(x) for x in np.ravel(env.get_score() or [])] if False else None,
  "scene_32": round(float((m >= 17).mean()), 3), "scene_96": round(float((m >= 90).mean()), 3)}), flush=True)
os._exit(0)

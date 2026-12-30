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

TASK = os.environ["GEN_TASK"]
cfgp = lambda *p: load_yaml(os.path.join(ENV_CONFIG_PATH, *p))
ec = cfgp("arx_x5.yml")
ec.update(task_name=TASK, num_envs=1, device_id=0, eval_batch=False, step_limit_scale=1.0, policy_name="pjl", additional_info="pjl",
          seed=0, physx_monitor_enabled=False)
c = ec["config"]
cfg = OmegaConf.create({"sim": cfgp("sim", c["sim"] + ".yml"), "scene": cfgp("scene", c["scene"] + ".yml"),
                        "camera": cfgp("camera", c["camera"] + ".yml"), "robot": cfgp("robot", c["robot"] + ".yml"),
                        "task_env": load_yaml(os.path.join(ROOT_DIR, "task", BENCHMARK, "config", TASK + ".yml")),
                        "eval_cfg": ec, "deploy_cfg": {"policy_name": "pjl", "port": 0}})
OmegaConf.update(cfg, "sim.scene.num_envs", 1, force_add=True)
cfg = process_randomization(cfg)
cfg, _ = process_config(cfg, task_name=TASK)
OmegaConf.update(cfg, "camera.default_frequency", ec["observation"]["collect_freq"], force_add=True)
cfg.sim.seed = [0]
for r in cfg.robot.robots:
    r["need_planner"] = False

work = OUT / "work"
work.mkdir(parents=True, exist_ok=True)
os.chdir(work)
env = create_eval_env(cfg, app)
env.render = lambda: None

REC = [json.loads(l)["action"] for l in open(HERE.parents[3] / "recorded/layout-1.states.jsonl") if '"action"' in l]      # arm motion over the table; any motion will do
env.reset(seed=[a.seed]); env.run_reward(); env.end_flag[0] = False
objs = {k: o for t in ("rigid",) for k, o in env.scene_manager.get_objects([0], object_type=t).items() if type(o).__name__ == "RigidObject"}; h = hashlib.sha256(); first = last = None; t1 = time.time(); steps = 0
from env.scene_manager.contact_monitor import to_numpy
for i, o in enumerate(objs.values()):                       # drop every object from 5 cm, tilted, so that contacts are exercised
    p, q = (to_numpy(x) for x in o.get_world_pose()); w, x, y, z = q; c, k = np.cos(.3), np.sin(.3); o.set_world_pose(p + np.array([0, 0, .05]), np.array([c * w - k * x, c * x + k * w, c * y - k * z, c * z + k * y]))
for r in REC[:a.max_actions or 300]:
    env.take_action({k: np.array(r[k], float) for k in r}); steps += 1
    P = np.concatenate([np.concatenate([to_numpy(x).ravel() for x in o.get_world_pose()]) for o in objs.values()] + [to_numpy(k.data.joint_pos).ravel() for k in env.robot_manager.robot_key]).astype("f4"); h.update(P.tobytes()); first = P if first is None else first; last = P
    if env.end_flag[0]: break
its = [env.scene_manager.stage.GetPrimAtPath(o._prim_path).GetAttribute("physxRigidBody:solverPositionIterationCount").Get() for o in objs.values()] if hasattr(env.scene_manager, "stage") else None
print("GEN", json.dumps({"task": TASK, "layout": a.seed, "steps": steps, "hash": h.hexdigest()[:16], "moved_mm": round(1e3 * float(np.abs(last - first)[:7 * len(objs)].max()), 1), "objects": len(objs), "ms_per_step": round(1e3 * (time.time() - t1) / steps, 1), "fine": [bool(getattr(o, "has_fine_sdf", False)) for o in objs.values()]}), flush=True)
os._exit(0)

"""Copy of lead/replay/replay.py (made by mkreplay in this folder) with a stricter outcome: held = the grasp assist holds the item
30 actions (1 s) after closing, or at the end of the attempt; both fingers are recorded. usage as there."""
import sys, json, time
import h5py, numpy as np, torch as th
import warp; import warp._src.apic.types; warp.init()  # load the pip warp fully, or Kit's older bundled copy gets mixed in
arg = lambda i, d: sys.argv[i] if len(sys.argv) > i else d
raw, clos, out = sys.argv[1:4]
hz = int(arg(4, 120)); starts = [int(x) for x in arg(5, "1,2,3").split(",")]
cats = arg(6, "bow").split(","); limit = int(arg(7, 10**9)); POST = 30
import omnigibson as og
from omnigibson.macros import gm
gm.HEADLESS = True; gm.ENABLE_TRANSITION_RULES = False; gm.USE_GPU_DYNAMICS = False; gm.RENDER_VIEWER_CAMERA = False
from omnigibson.envs import Environment, HDF5PlaybackWrapper
from omnigibson.envs.data_wrapper import _add_recorded_non_kin_states_to_scene_file as add_nk, _align_scene_object_states_with_recorded_schema as align

t0 = time.time(); ALL = json.load(open(clos)); eps = sorted({w["path"] for w in ALL}); inp = f"{raw}/{eps[0]}"  # all episodes use the same objects
f = h5py.File(inp, "r"); d = f["data"]; demo = d["demo_0"]
cfg = json.loads(d.attrs["config"]); sf = json.loads(d.attrs["scene_file"])
# recordings from 3.7 name the start-of-episode controller state "controllers"; per-step states have the same layout in both
for o in sf["state"]["registry"]["object_registry"].values():
    if "controllers" in o: o.pop("controllers"); o["controller_groups"] = {}
cfg["env"]["flatten_obs_space"] = True; cfg["env"]["physics_frequency"] = hz; cfg["env"]["external_sensors"] = []; cfg["objects"] = []
cfg["scene"]["scene_file"] = sf; add_nk(scene_file=sf, recorded_scene_files=[sf])
cfg["task"].update(include_obs=False, online_object_sampling=False, use_presampled_robot_pose=False)
for r in cfg["robots"]: r["obs_modalities"] = []
import omnigibson.envs.data_wrapper as dw
class J:  # the wrapper reads the scene file from the recording again: hand it the converted one
    def __getattr__(self, n): return getattr(json, n)
    def loads(self, x, *a, **k):
        r = json.loads(x, *a, **k); return sf if isinstance(r, dict) and "objects_info" in r else r
dw.json = J()
import omnigibson.envs.hdf5_data_wrapper as hw
hw.get_omnigibson_git_hash = lambda: "export"  # an export has no .git, and the wrapper cannot store None
env = HDF5PlaybackWrapper(env=Environment(configs=cfg), input_path=inp, output_path=out + ".hdf5", include_robot_control=True, include_contacts=True)
sc = env.scene
sc.restore(env.scene_file, update_initial_file=True); og.sim.stop()
for i, o in enumerate(sc.objects):
    for a, v in demo["init_metadata"].items():
        x = th.as_tensor(v[i]); setattr(o, a, x.item() if x.ndim == 0 else x)
og.sim.play(); env.reset(); align(scene=sc, recorded_scene_file=sf)
rob = sc.robots[0]; names = list(rob.joints.keys())
fj = {s: [names.index(n) for n in rob.finger_joint_names[w]] for s, w in (("L", "left"), ("R", "right"))}
print("LOADED", round(time.time() - t0), "s; finger joints", {s: [names[i] for i in v] for s, v in fj.items()}, flush=True)

ARM = {"L": "left", "R": "right"}
def look(side, obj):
    q = rob.get_joint_positions(); p, _ = obj.get_position_orientation(); h, _ = rob.eef_links[ARM[side]].get_position_orientation()
    a = rob._ag_obj_in_hand.get(ARM[side]); on = a is not None and a.name == obj.name
    return [*[float(q[i]) for i in fj[side]], float((p - h).norm()), float(p[2]), float(on)]
og.sim._render_on_step = False
EP = {}; uu = {o.name: float(np.float32(o.uuid)) for o in sc.objects}
def ep(path):
    """kept trajectory of an episode and, per object, the steps that contain it (objects at rest are left out of a step)"""
    if path not in EP:
        EP.clear(); m = h5py.File(f"{raw}/{path}", "r")["data"]["demo_0"]; X = m["state"][:]
        EP[path] = (m, X, m["state_size"][:], {n: np.where((X == u).any(1))[0] for n, u in uu.items()})
    return EP[path]
def restore(w, g, b):
    """loads step b of g, after giving each object that is at rest there its last recorded state"""
    m, X, sz, P = ep(w["path"]); need = {}
    kept = g is m; Y = X[max(0, b):b + 1] if kept else g["state"][: b + 1]; c = b if kept else int(w["k"].split("_")[1].split("-")[0])
    late = set()
    for n, u in uu.items():
        if not kept:
            r = np.where((Y == u).any(1))[0]
            if len(r): late.add(int(r[-1])); continue
        r = P[n][P[n] <= c]
        if len(r): need[int(r[-1])] = 1
    for k in sorted(need): og.sim.load_state(th.as_tensor(X[k][: int(sz[k])]), serialized=True)
    if not kept:
        for k in sorted(late): og.sim.load_state(th.as_tensor(Y[k][: int(g["state_size"][k])]), serialized=True)
def one(w, S):
    """kept episodes store state k before action k; discarded attempts store it after action k"""
    m = ep(w["path"])[0]; g = m if w["k"] == "kept" else m["rollbacks"][w["k"]]; obj = sc.object_registry("name", w["obj"])
    q = 1 if len(g["action"]) == len(g["state"]) else 0; b = w["t"] - S - q
    if b < 0: return None
    A = th.as_tensor(g["action"][b + q:b + q + S + POST]); restore(w, g, b)
    tr = [look(w["side"], obj)]
    for a in A: env.env.step(a); tr.append(look(w["side"], obj))
    x = np.array(tr)
    return dict(path=w["path"][-13:-5], k=w["k"], t=w["t"], cat=w["cat"], obj=w["obj"], side=w["side"], S=S, n=len(A) - S, rec_gap1=w["gap1"],
        held=bool(x[-1, 4]), d0=float(x[S, 2]), d1=float(x[-1, 2]), apart=float(abs(x[S:, 0] - x[S:, 1]).max()), tr=np.round(x[S:], 4).tolist())
import os, traceback, io, contextlib
W = sorted([w for w in ALL if w["cat"] in cats], key=lambda w: w["path"])[:limit]
fo = open(out, "a"); nq = 0; t1 = time.time()
n0, n1 = (int(v) for v in os.environ.get("PART", "0-1000000").split("-"))
for w in W[n0:n1]:
    for S in starts:
        r = one(w, S)
        if r: fo.write(json.dumps(r) + "\n"); fo.flush(); nq += 1
print("DONE", len(W), "grasps,", nq, "replays at", hz, "Hz,", round(time.time() - t1), "s, physics dt", og.sim.get_physics_dt(), flush=True)
sys.stdout.flush(); os._exit(0)

"""bench_run.py DIR/NAME [--T 2] [--dt 0.004] [--force-cpu]   runs DIR/NAME.usda, writes DIR/NAME.npz and a table.
through = 4.5 mm deep, centred (<1 mm), upright (<10 deg), turned <30 deg (the case's rule); excess = at any time, near the axis (<4 mm), more than 3 mm deeper than its start + turning explain; off = ends beside the bolt."""
import argparse, json, math, os, sys, time, glob, numpy as np
p = argparse.ArgumentParser(); p.add_argument("scene"); p.add_argument("--T", type=float, default=2); p.add_argument("--dt", type=float, default=0.004); p.add_argument("--push-time", type=float, default=1); p.add_argument("--gain", type=float, default=2e-3, help="N m s: torque per rad/s missing in the screwing test"); p.add_argument("--ramp", action="store_true", help="settle 0.3 s, ramp the push up over 0.5 s, hold it to the end; else full push from the start for 1 s, as in the case"); a = p.parse_args()
import isaacsim
from kit_app import KitApp
root = os.path.dirname(isaacsim.__file__); app = KitApp()
args = ["--no-window", "--/app/enableStdoutOutput=0", "--/log/outputStreamLevel=Error", "--/crashreporter/enabled=false", "--/app/extensions/registryEnabled=0"]
for d in sorted(glob.glob(root + "/ext*")) + [root + "/kit/exts", root + "/kit/extscore"]:
    if os.path.isdir(d): args += ["--ext-folder", d]
app.startup(args + ["--enable", "omni.physx"])
import carb, omni.kit.app; omni.kit.app.get_app().get_extension_manager().set_extension_enabled_immediate("omni.physx", True)
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import PhysicsSchemaTools, Usd, UsdUtils
M = json.load(open(a.scene + ".json")); I = M["items"]; N = len(I); stage = Usd.Stage.Open(os.path.abspath(a.scene + ".usda")); UsdUtils.StageCache.Get().Insert(stage)
sid = UsdUtils.StageCache.Get().GetId(stage).ToLongInt(); px, sim = get_physx_interface(), get_physx_simulation_interface()
px.overwrite_gpu_setting(0 if M["scene"].get("cpu") else 1); t0 = time.time(); sim.attach_stage(sid); sim.simulate(1e-9, 0); sim.fetch_results(); print("load s", round(time.time() - t0, 1), flush=True)
paths = [f"/World/nut_{i:04d}" for i in range(N)]; ids = [PhysicsSchemaTools.sdfPathToInt(x) for x in paths]; K = int(a.T / a.dt); SP = [i for i in range(N) if I[i][1] < 0]; Y = {}; HD = {i: f'/World/hand_{i:04d}' for i in range(N) if I[i][1] >= 1000}; hid = {i: PhysicsSchemaTools.sdfPathToInt(h) for i, h in HD.items()}; P = np.zeros((K, N, 7)); ts = 0
for k in range(K):
    f = min(1, max(0, (k * a.dt - 0.3) / 0.5)) if a.ramp else float(k * a.dt < a.push_time)
    for i in SP:                       # screwed: torque-limited spin (0.5 N m) after 0.3 s at rest, 0.5 N down; then no torque, push ramped over 0.3 s
        q = P[k - 1, i, 3:] if k else (0, 0, 0, 1); yw = math.atan2(2 * (q[3] * q[2] + q[0] * q[1]), 1 - 2 * (q[1] ** 2 + q[2] ** 2)); t = k * a.dt
        rate = -((yw - Y.get(i, yw) + math.pi) % (2 * math.pi) - math.pi) / a.dt; Y[i] = yw; tr = [*P[k - 1, i, :3]] if k else px.get_rigidbody_transformation(paths[i])["position"]
        if 0.3 < t < 2.4: sim.apply_torque(sid, ids[i], carb.Float3(0, 0, -max(-0.5, min(0.5, a.gain * (2.5 * 2 * math.pi - rate)))))
        sim.apply_force_at_pos(sid, ids[i], carb.Float3(0, 0, -0.5 * (t > 0.3) if t < 2.4 else -0.5 + I[i][1] * min(1, (t - 2.4) / 0.3)), carb.Float3(*tr))
    if f:
        for i in range(N):
            if i in HD: sim.apply_force_at_pos(sid, hid[i], carb.Float3(0, 0, -f * (I[i][1] - 1000)), carb.Float3(*px.get_rigidbody_transformation(HD[i])['position']))
            elif I[i][1] > 0: sim.apply_force_at_pos(sid, ids[i], carb.Float3(0, 0, -f * I[i][1]), carb.Float3(*(P[k - 1, i, :3] if k else px.get_rigidbody_transformation(paths[i])["position"])))
    t1 = time.perf_counter(); sim.simulate(a.dt, k * a.dt); sim.fetch_results(); ts += time.perf_counter() - t1
    for i in range(N): t = px.get_rigidbody_transformation(paths[i]); P[k, i, :3] = t["position"]; P[k, i, 3:] = t["rotation"]
np.savez_compressed(a.scene + ".npz", P=P.astype(np.float32)); x, y, z, w = [P[:, :, j] for j in (3, 4, 5, 6)]
ns = np.array([i[4] for i in I]); bx, by = np.array([i[2] for i in I]), np.array([i[3] for i in I]); yaw = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)); turn = -np.degrees(np.unwrap(yaw, axis=0)); turn -= turn[0]
tilt = np.degrees(np.arccos(np.clip(1 - 2 * (x * x + y * y), -1, 1))); depth = 1e3 * (M["bolt_top"] - P[:, :, 2] - M["nut_bottom"] * ns); ax = -0.000295 * ns
off = 1e3 * np.hypot(P[:, :, 0] + ax * (1 - 2 * (y * y + z * z)) - bx, P[:, :, 1] + ax * 2 * (x * y + w * z) - by)
thr = ((depth > 4.5) & (off < 1) & (tilt < 10) & (np.abs(turn) < 30)).any(0); near = np.logical_and.accumulate(off < 4, axis=0); exc = np.where(near, depth - np.clip(turn, 0, None) / 120, 0).max(0) > 6; beside = off[-1] > 4
print("LIB", *{os.path.getsize(l.split()[-1]) for l in open("/proc/self/maps") if "PhysXGpu" in l})
print(f"STEP_MS {1e3 * ts / K:.2f}")
for v in M["variants"]:
    s = []
    for push in sorted({i[1] for i in I if i[1] >= 0}):
        m = np.array([i[0] == v and i[1] == push for i in I]); s.append(f"{'hand' * (push >= 1000)}{push % 1000}N:{thr[m].sum()}/{exc[m].sum()}/{beside[m].sum()}of{m.sum()}")
    print(f"RESULT {v:22s}", " ".join(s), f"maxdepth {np.nanmax(np.where(near, depth, 0)[:, [i[0] == v for i in I]]):.1f}")
k1, k2 = int(1.0 / a.dt), int(2.4 / a.dt) - 1
for v in M["variants"]:
    for push in sorted({i[1] for i in I if i[1] < 0}):
        m = [j for j in SP if I[j][0] == v and I[j][1] == push]; tn = turn[k2, m] / 360; lead = (depth[k2, m] - depth[k1, m]) / np.maximum(1e-9, (turn[k2, m] - turn[k1, m]) / 360); sl = depth[-1, m] - depth[k2, m] - (turn[-1, m] - turn[k2, m]) / 120
        ok = (off[k2, m] < 1) & (tilt[k2, m] < 10) & (tn > 1); print(f"RESULT {v:22s} screwed {ok.sum()}of{len(m)} turns {np.median(tn):.2f} depth {np.median(depth[k2, m]):.1f} (max {depth[k2, m].max():.1f}) lead {np.median(lead[ok]) if ok.any() else 0:.2f} [{lead[ok].min() if ok.any() else 0:.2f},{lead[ok].max() if ok.any() else 0:.2f}]; then {-push}N: slip>1mm {(np.abs(sl) > 1)[ok].sum()} max {np.abs(sl[ok]).max() if ok.any() else 0:.2f}")
sys.stdout.flush(); sim.detach_stage(); os._exit(0)

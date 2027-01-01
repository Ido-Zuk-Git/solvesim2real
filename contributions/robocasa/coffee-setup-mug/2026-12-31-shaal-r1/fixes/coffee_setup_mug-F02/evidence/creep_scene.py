"""creep_scene.py OUT.md RUN_DIR ...: in logged runs of the scene, how far the pair of fingers moves sideways, (q1 + q2)/2, while the hand is closed on the mug:
from 0.7 s after the close command until the release command; total change, largest excursion, and the time held. Only runs with contact on both pads at the end of the hold count as held."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
L = ["| run | success | held s | mug still held at release | finger pair moves, start to end mm | largest mm | opening at the end mm |", "|---|---|---|---|---|---|---|"]
for d in sys.argv[2:]:
    G = rlr_log.Log(d); m = G.model(); sm = json.load(open(d + "/run.json"))["scene_metrics"]; q = [int(m.jnt_qposadr[m.actuator_trnid[a, 0]]) for a in range(m.nu) if "finger_joint" in m.actuator(a).name]
    i = int(np.searchsorted(G.time, .5 + sm["t_close_s"] + .7)); j = min(int(np.searchsorted(G.time, .5 + sm["t_open_s"])), len(G.time) - 2); c = 1e3 * (G.qpos[i:j, q[0]] + G.qpos[i:j, q[1]]) / 2
    mug = {g for g in range(m.ngeom) if m.geom_bodyid[g] == m.body("obj_main").id}; n = [0, 0]; s = G.contact_slice(j - 1)
    for a, b in zip(G.contact_geom1[s], G.contact_geom2[s]):
        if (a in mug) != (b in mug):
            x = m.geom(int(b if a in mug else a)).name or ""
            for k in (0, 1): n[k] += f"finger{k+1}" in x
    L.append(f"| {d.rstrip('/').split('/')[-1]} | {sm['success']} | {G.time[j] - G.time[i]:.2f} | {'yes' if min(n) else 'no'} | {c[-1] - c[0]:+.2f} | {np.abs(c - c[0]).max():.2f} | {1e3 * (G.qpos[j - 1, q[0]] - G.qpos[j - 1, q[1]]):.1f} |")
open(sys.argv[1], "w").write("\n".join(L) + "\n"); print("\n".join(L))

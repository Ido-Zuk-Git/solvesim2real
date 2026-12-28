"""compare.py AS_IS CORRECTED OUT.json: what the correction changes in the compiled model, and the oven door the hand touches."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
R = [rlr_log.Log(p) for p in sys.argv[1:3]]; M = [L.model() for L in R]; m = M[0]; O = mujoco.mjtObj; out = {"model_fields_that_differ": {}, "runs": {}}
nm = lambda t, i: mujoco.mj_id2name(m, t, int(i)); body = lambda g: nm(O.mjOBJ_BODY, m.geom_bodyid[g])
for f in dir(m):
    if f.startswith("_") or f in ("names", "paths", "names_map"): continue
    x = getattr(m, f)
    if not isinstance(x, np.ndarray) or f.startswith("tex_") or f.endswith(("pathadr", "rgba")): continue   # textures, colours, file paths: no physics
    y = getattr(M[1], f)
    if x.shape != y.shape: out["model_fields_that_differ"][f] = "shape"; continue
    if np.array_equal(x, y, equal_nan=x.dtype.kind == "f"): continue
    w = np.unique(np.where(np.reshape(x != y, (len(x), -1)).any(1))[0])
    out["model_fields_that_differ"][f] = sorted({nm(O.mjOBJ_JOINT, m.dof_jntid[i]) if f.startswith("dof") else body(i) if f.startswith("geom") else str(i) for i in w})
for p, L in zip(sys.argv[1:3], R):
    n = L.names["qpos"]; i = [k for k, x in enumerate(n) if "stove" in x and "door_joint" in x][0]; j = np.searchsorted(L.time, 11.6)
    h = [k for k in range(len(L.contact_geom1)) if {"stove_main_group_door", "gripper0_right_right_gripper"} == {body(L.contact_geom1[k]), body(L.contact_geom2[k])}]
    row = np.searchsorted(L.contact_offset, h, side="right") - 1; F = L.contact_force[h, 0]
    out["runs"][p] = {"door_deg_at_11.6s": float(np.degrees(L.qpos[j, i])), "door_deg_max": float(np.degrees(L.qpos[:, i].max())), "hand_door_first_s": float(L.time[row.min()]), "hand_door_peak_N": float(F.max()), "peak_at_s": float(L.time[row[F.argmax()]])}
json.dump(out, open(sys.argv[3], "w"), indent=1); print(json.dumps(out, indent=1))

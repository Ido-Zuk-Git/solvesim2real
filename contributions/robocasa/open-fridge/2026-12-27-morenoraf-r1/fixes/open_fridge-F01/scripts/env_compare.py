"""env_compare.py OUT.md AS_IS_DIR:FIXED_DIR ...: which model arrays the fix changes, and whether anything else moves differently."""
import json, sys, numpy as np
L = ["| task | seed | fridge | non-door model entries changed | doors changed | largest joint change, not fridge | fridge joints | warnings as is / fixed | same hash |", "|---|---|---|---|---|---|---|---|---|"]
for p in sys.argv[2:]:
    a, b = p.split(":"); ra, rb = (json.load(open(x + "/run.json")) for x in (a, b)); A, B = (np.load(x + "/state.npz") for x in (a, b))
    bodies = A["bodies"]; bad, doors = [], set()
    for k in A.files:
        if not k.startswith("m_") or np.array_equal(A[k], B[k], equal_nan=A[k].dtype.kind == "f"): continue
        # not compared: random colour of hidden solids (unseeded upstream), values derived from the whole model's mass, sizes set by nu
        if "actuator" in k or k.startswith("m_name_") or k in ("m_geom_rgba", "m_light_poscom0", "m_light_pos0", "m_key_ctrl", "m_names_map", "m_names", "m_paths", "m_B_rownnz", "m_B_rowadr", "m_B_colind", "m_M_rownnz"): continue
        if A[k].shape != B[k].shape: bad.append(k + " shape"); continue
        i = np.unique(np.nonzero(~np.isclose(A[k], B[k], rtol=0, atol=0))[0])
        if k.startswith("m_body_"): names = {str(bodies[x]) for x in i} - {"world"}   # the world's subtree sums follow from the doors
        elif k.startswith("m_dof_"): names = {str(bodies[A["m_dof_bodyid"][x]]) for x in i}
        else: names = {k}
        doors |= {n for n in names if "fridge" in n or "freezer" in n}
        bad += [f"{k}:{n}" for n in names if not ("fridge" in n or "freezer" in n)]
    J = A["joints"]; adr = A["m_jnt_qposadr"]; w = {0: 7, 1: 4, 2: 1, 3: 1}; D = np.abs(A["qpos"] - B["qpos"]).max(0); f = {True: 0., False: 0.}
    for j, n in enumerate(J):
        c = "fridge" in str(n) or "freezer" in str(n); s = adr[j]; f[c] = max(f[c], float(D[s:s + w[int(A["m_jnt_type"][j])]].max()))
    L.append(f"| {ra['task']} | {ra['seed']} | {','.join(x[1] for x in ra['fridges']) or 'none'} | {'; '.join(sorted(set(bad))[:6]) or 'none'} | {len(doors)} | {f[False]:.1e} | {f[True]:.1e} | {ra['warnings']} / {rb['warnings']} | {ra['state_hash'] == rb['state_hash']} |")
open(sys.argv[1], "w").write("\n".join(L) + "\n"); print("\n".join(L))

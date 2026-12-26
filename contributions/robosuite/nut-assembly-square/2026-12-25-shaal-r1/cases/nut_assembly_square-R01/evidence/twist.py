"""twist.py OUT.csv RUN_DIR : the twisting torque that each finger pad (and the square peg) puts on the nut, at every physics step.

For finger pad k (axis n_k = the pad's normal, through the pad's centre O_k; forces on the nut):
  N       normal force [N]
  M_slide moment about n_k of the sliding-friction forces at the 1-4 contact points, sum n.(r x F) [N m]
  M_twist moment given by the twisting coefficient alone, sum of the torsional contact torques along n_k [N m]
  use     |M_slide + M_twist| / (2 x N x r_max), r_max = 11.31 mm = distance from the centre of a 16 x 16 mm pad to its corner:
          above 1 no pressure distribution on the pad can give that torque with sliding friction 2
Peg: the same with sliding friction 1 and the corner of its 32 x 32 mm top (r_max = 22.63 mm), contact by contact.
nut_rot: rotation of the nut relative to the hand since the grasp, about the pads' axis [deg]; tilt: nut axis from vertical [deg].
"""
import sys; sys.path.insert(0, "sim/tools/lib")
import csv, numpy as np, rlr_log
out, run = sys.argv[1:3]
lg = rlr_log.Log(run); T = lg.T; nm = lg.names; g = np.array([x or "" for x in nm["geom"]])
kb, kg = nm["key_bodies"], nm["key_geoms"]
row = np.repeat(np.arange(T), np.diff(lg.contact_offset))
a, b = g[lg.contact_geom1], g[lg.contact_geom2]; f = np.asarray(lg.contact_force); fr = np.asarray(lg.contact_frame).reshape(-1, 3, 3)
isn = lambda s: np.char.startswith(s, "SquareNut")
sg = np.where(isn(b), 1.0, -1.0); nut = isn(a) | isn(b); oth = np.where(isn(a), b, a)
F = sg[:, None] * np.einsum("ij,ijk->ik", f[:, :3], fr); Tw = (sg * f[:, 3])[:, None] * fr[:, 0]; pos = np.asarray(lg.contact_pos)
model = lg.model(); import mujoco
pegid = [i for i in range(model.ngeom) if model.geom_bodyid[i] == mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "peg1")]
gid = np.where(isn(a), lg.contact_geom2, lg.contact_geom1); peg = nut & np.isin(gid, pegid)
add = lambda w, k: np.bincount(row[k], weights=w[k], minlength=T)
quat = lg.body_xquat[:, kb.index("SquareNut_main")]; hq = lg.body_xquat[:, kb.index("gripper0_right_right_gripper")]
def mat(q):
    w, x, y, z = q.T
    return np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
Rn, Rh = mat(quat), mat(hq); C = {"t": lg.time, "phase": lg.phase}
ph = np.asarray(lg.phase); g0 = int(np.argmax(ph == 1)); C["tilt"] = np.degrees(np.arccos(np.clip(Rn[:, 2, 2], -1, 1)))
nut_x = lg.body_xpos[:, kb.index("SquareNut_main")]; C["dx"], C["dy"], C["dz"] = ((nut_x - [.23, .10, .95]) * 1e3).T
rr = np.zeros(T); load = np.zeros(T)
for k in (1, 2):
    name = f"gripper0_right_finger{k}_pad_collision"; i = kg.index(name); O = lg.geom_xpos[:, i]; n = lg.geom_xmat[:, i].reshape(-1, 3, 3)[:, :, 1]
    s = nut & (oth == name); r = pos - O[row]
    C[f"N{k}"] = add(f[:, 0], s); C[f"Ms{k}"] = add(np.einsum("ij,ij->i", n[row], np.cross(r, F)), s); C[f"Mt{k}"] = add(np.einsum("ij,ij->i", n[row], Tw), s)
    C[f"use{k}"] = np.abs(C[f"Ms{k}"] + C[f"Mt{k}"]) / np.maximum(2 * C[f"N{k}"] * .0113137, 1e-9) * (C[f"N{k}"] > 1); C[f"npts{k}"] = add(np.ones(len(row)), s)
    if k == 1: # load on the nut from the peg about the same axis; rotation relative to the hand
        C["Mpeg"] = add(np.einsum("ij,ij->i", n[row], np.cross(r, F) + Tw), peg)
        rel = np.einsum("tji,tjk->tik", Rh, Rn); d = np.einsum("tij,kj->tik", rel, rel[g0]); nh = Rh[g0].T @ n[g0]
        v = np.stack([d[:, 2, 1]-d[:, 1, 2], d[:, 0, 2]-d[:, 2, 0], d[:, 1, 0]-d[:, 0, 1]], 1) @ nh / 2
        C["nut_rot"] = np.degrees(np.arctan2(v, (np.trace(d, axis1=1, axis2=2) - 1) / 2))
C["Npeg"] = add(f[:, 0], peg); C["Fpegz"] = add(F[:, 2], peg)
lev = np.where(f[:, 0] > 1, np.abs(f[:, 3]) / np.maximum(f[:, 0], 1e-9), 0) * 1e3
C["pegT"] = np.zeros(T); np.maximum.at(C["pegT"], row[peg], np.abs(f[peg, 3])); C["pegT_over_N_mm"] = np.zeros(T); np.maximum.at(C["pegT_over_N_mm"], row[peg], lev[peg])
fing = nut & np.char.find(oth, "finger") .__ge__(0) & (np.char.find(oth, "pad") < 0); C["Nfingerbody"] = add(f[:, 0], fing)
with open(out, "w", newline="") as h:
    w = csv.writer(h); w.writerow(C); w.writerows([[f"{float(C[c][i]):.6g}" for c in C] for i in range(T - 1)])
c = np.asarray(lg.phase)[:T] == 1
for k in (1, 2):
    M = np.abs(C[f"Ms{k}"] + C[f"Mt{k}"]); j = int(np.argmax(np.where(c, M, 0))); u = C[f"use{k}"]
    print(f"{run} pad {k}, carry: largest torque {M[j]:.3f} N m at t={C['t'][j]:.3f} s (N={C[f'N{k}'][j]:.1f} N, slide {C[f'Ms{k}'][j]:+.3f}, twist {C[f'Mt{k}'][j]:+.3f}); largest use {u[c].max():.2f}; time with use > 1: {np.sum(u[c] > 1)*.002:.3f} s")
j = int(np.argmax(C["pegT"])); pc = peg & (f[:, 0] > 1)
print(f"{run} peg: largest twisting torque of one contact {C['pegT'][j]:.3f} N m at t={C['t'][j]:.3f} s; contacts above 22.6 mm of torque/force: {np.mean(lev[pc] > 22.63):.2f} of {pc.sum()}, max {lev[pc].max():.0f} mm")
print(f"{run} rotation in the grip, carry: {C['nut_rot'][c].min():.1f} to {C['nut_rot'][c].max():.1f} deg; tilt max {C['tilt'][c].max():.1f} deg; finger-body force on nut max {C['Nfingerbody'][c].max():.1f} N")

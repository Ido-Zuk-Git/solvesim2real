"""Measurements for ketchup_swap-R01 (Panda armature / inertials).
Usage: $PY analyze.py AS_IS_RUN CORRECTED_RUN OUTDIR
Writes OUTDIR/measurements.json and OUTDIR/fig_torque.png, OUTDIR/fig_inertial.png."""
import json, os, sys
import numpy as np
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL
import mujoco
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

A, B, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
la, lb = RL.Log(A), RL.Log(B)
ma, mb = la.model(), lb.model()
da, db = mujoco.MjData(ma), mujoco.MjData(mb)
R = {}
arm = list(range(7))
jn = ["j%d" % (i + 1) for i in arm]

def massmat(m, d, q):
    d.qpos[:] = q
    mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv))
    mujoco.mj_fullM(m, M, d.qM)
    return M[:7, :7]

# 1. joint-space inertia at the initial arm pose (row 0), armature vs links
q0 = la.qpos[0]
Ma, Mb = massmat(ma, da, q0), massmat(mb, db, q0)
R["armature_asis"] = ma.dof_armature[:7].round(4).tolist()
R["armature_corr"] = mb.dof_armature[:7].round(4).tolist()
R["Mdiag_asis"] = np.diag(Ma).round(4).tolist()
R["Mdiag_corr"] = np.diag(Mb).round(4).tolist()
R["Mdiag_links_asis"] = (np.diag(Ma) - ma.dof_armature[:7]).round(4).tolist()
R["Mdiag_links_corr"] = (np.diag(Mb) - mb.dof_armature[:7]).round(4).tolist()
R["q0"] = q0[:7].round(4).tolist()

# 2. same motion, two models: inertial torque M(q) qacc on the as-is trajectory (t > 0.3 s)
t = la.time
ok = np.where((t > 0.3) & np.isfinite(la.qacc[:, :7]).all(1))[0][::5]
ta, tb = [], []
for i in ok:
    qa = la.qacc[i, :7]
    ta.append(massmat(ma, da, la.qpos[i]) @ qa)
    tb.append(massmat(mb, db, la.qpos[i]) @ qa)
ta, tb = np.abs(np.array(ta)), np.abs(np.array(tb))
R["same_motion_max_inertial_torque_asis_model"] = ta.max(0).round(3).tolist()
R["same_motion_max_inertial_torque_corr_model"] = tb.max(0).round(3).tolist()

# 3. actuator torques and saturation in each run
lim = ma.actuator_ctrlrange[:7, 1]
R["ctrl_limit"] = lim.tolist()
for nm, lg in (("asis", la), ("corr", lb)):
    c = np.abs(np.nan_to_num(lg.ctrl[:, :7]))
    rp = lg.time > 0.3   # after the initial push-out of the objects from the floor (SCENE.md (not included))
    R["steps_at_limit_after0.3s_" + nm] = (c[rp] >= lim - 1e-6).sum(0).tolist()
    R["max_abs_tau_" + nm] = c.max(0).round(3).tolist()
    R["steps_at_limit_" + nm] = (c >= lim - 1e-6).sum(0).tolist()
    sat = np.where((c >= lim - 1e-6).any(1))[0]
    R["sat_times_" + nm] = [round(float(lg.time[sat[0]]), 3), round(float(lg.time[sat[-1]]), 3)] if len(sat) else None

# 3b. torque ripple of joint 6 during the approach (0.4-1.4 s) and peak kinetic energy
for nm, lg in (("asis", la), ("corr", lb)):
    w = (lg.time > 0.4) & (lg.time < 1.4)
    R["tau6_peak_to_peak_0.4_1.4s_" + nm] = round(float(np.ptp(lg.ctrl[w, 5])), 3)
    R["kinetic_energy_max_J_" + nm] = round(float(np.nanmax(lg.kinetic_energy)), 3)

# 3c. physics steps (t > 0.3 s) with a joint acceleration above the real FER limit ddq_max (S1)
ddq_max = np.array([15, 7.5, 10, 12.5, 15, 20, 20.0])
for nm, lg in (("asis", la), ("corr", lb)):
    qa = np.abs(np.nan_to_num(lg.qacc[:, :7])); w = lg.time > 0.3
    R["steps_over_ddq_max_" + nm] = int((qa[w] > ddq_max).any(1).sum())

# 4. air drag (fluid generalized force) on the arm joints, as-is trajectory, both models
def fluid(m, d, q, v):
    out = []
    for dens, visc in ((m.opt.density, m.opt.viscosity), (0.0, 0.0)):
        m0 = (m.opt.density, m.opt.viscosity)
        m.opt.density, m.opt.viscosity = dens, visc
        d.qpos[:] = q; d.qvel[:] = v
        mujoco.mj_forward(m, d)
        out.append(d.qfrc_passive[:7].copy())
        m.opt.density, m.opt.viscosity = m0
    return out[0] - out[1]
fa, fb = [], []
for i in ok[::4]:
    fa.append(fluid(ma, da, la.qpos[i], la.qvel[i])); fb.append(fluid(mb, db, la.qpos[i], la.qvel[i]))
R["fluid_max_abs_asis_model"] = np.abs(fa).max(0).round(4).tolist()
R["fluid_max_abs_corr_model"] = np.abs(fb).max(0).round(4).tolist()
def box(m, name):
    b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, name); I = m.body_inertia[b]; M = m.body_mass[b]
    return np.sqrt(np.maximum(6 * (I.sum() - 2 * I) / M, 0)).round(3).tolist(), round(float(M), 4)
R["equiv_box"] = {n: {"asis": box(ma, n), "corr": box(mb, n)} for n in
                  ["robot0_link1", "robot0_link7", "robot0_right_hand", "gripper0_right_right_gripper",
                   "gripper0_right_leftfinger", "gripper0_right_finger_joint1_tip"]}

# 5. tracking error of the grip site to the controller goal (replay phase)
sid_a = mujoco.mj_name2id(ma, mujoco.mjtObj.mjOBJ_SITE, "gripper0_right_grip_site")
sid_b = mujoco.mj_name2id(mb, mujoco.mjtObj.mjOBJ_SITE, "gripper0_right_grip_site")
ORIG = np.array(la.meta["controller"]["robot0.right"]["origin_pos"]) if hasattr(la, "meta") and "controller" in la.meta else np.array([-0.6, 0, 0])
def track(lg, m, d, sid):
    e = []
    rows = np.where(lg.phase == 1)[0][::5]
    for i in rows:
        d.qpos[:] = lg.qpos[i]; mujoco.mj_kinematics(m, d)
        # the logged goal is in the robot base frame (after row 0); base origin = controller origin_pos
        e.append(np.linalg.norm(d.site_xpos[sid] - (lg.controller_goal[i, :3] + ORIG)))
    return lg.time[rows], np.array(e)
tea, ea = track(la, ma, da, sid_a); teb, eb = track(lb, mb, db, sid_b)
R["track_err_mm_max_asis"] = round(1000 * float(ea.max()), 2)
R["track_err_mm_max_corr"] = round(1000 * float(eb.max()), 2)
R["track_err_mm_median_asis"] = round(1000 * float(np.median(ea)), 2)
R["track_err_mm_median_corr"] = round(1000 * float(np.median(eb)), 2)

# 5b. same commands, different paths: distance between the two runs' gripper body and ketchup positions
kb = la.names["key_bodies"]; gi = kb.index("gripper0_right_right_gripper"); ki = kb.index("ketchup_1_main")
n = min(len(la.time), len(lb.time))
dg = 1000 * np.linalg.norm(la.body_xpos[:n, gi] - lb.body_xpos[:n, gi], axis=1)
dk = 1000 * np.linalg.norm(la.body_xpos[:n, ki] - lb.body_xpos[:n, ki], axis=1)
R["gripper_path_diff_mm_max"] = round(float(np.nanmax(dg)), 1)
R["gripper_path_diff_mm_at_t"] = {str(tt): round(float(dg[np.searchsorted(la.time[:n], tt)]), 1) for tt in (1, 2, 3, 5, 6, 8, 9.4)}
R["ketchup_diff_mm_max"] = round(float(np.nanmax(dk)), 1)

# 6. final ketchup and success
for nm, d in (("asis", A), ("corr", B)):
    rj = json.load(open(os.path.join(d, "run.json")))
    R["metrics_" + nm] = {k: rj["scene_metrics"][k] for k in
                          ("success", "first_success_step", "ketchup_to_basket_region_mm", "ketchup_x_m", "ketchup_y_m")
                          if k in rj["scene_metrics"]}
json.dump(R, open(os.path.join(OUT, "measurements.json"), "w"), indent=1)
print(json.dumps(R))

# figures: transparent background, mid-grey text (readable in light and dark)
G = "#888888"; CA = "#d9534f"; CB = "#2f7fd1"
plt.rcParams.update({"text.color": G, "axes.labelcolor": G, "xtick.color": G, "ytick.color": G,
                     "axes.edgecolor": G, "font.size": 11})
# torque figure: larger text (legible at 400 px page width), limits in the panel titles, legend above the axes
plt.rcParams.update({"font.size": 19})
fig, ax = plt.subplots(2, 1, figsize=(5.6, 5.6), sharex=True)
for k, (j, L) in enumerate(((1, 80.0), (5, 12.0))):
    ax[k].plot(la.time, la.ctrl[:, j], color=CA, lw=1.2, label="as is")
    ax[k].plot(lb.time, lb.ctrl[:, j], color=CB, lw=1.2, label="corrected")
    for s in (L, -L):
        ax[k].axhline(s, color=G, ls="--", lw=0.8)
    ax[k].set_ylabel(r"$\tau_{%d}$ [N·m]" % (j + 1))
    ax[k].set_title(r"dashed: $\pm\tau_{%d,\max}$ = $\pm$%g N·m" % (j + 1, L), color=G, fontsize=16, loc="left")
h, lab = ax[0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper right", ncol=2, frameon=False, fontsize=16)
ax[1].set_xlabel(r"$t$ [s]")
np.savez(os.path.join(OUT, "track.npz"), ta=tea, ea=ea, tb=teb, eb=eb)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(os.path.join(OUT, "fig_torque.png"), dpi=130, transparent=True)
plt.rcParams.update({"font.size": 11})

fig, ax = plt.subplots(figsize=(7, 3.2))
x = np.arange(7); w = 0.38
ax.bar(x - w / 2, R["armature_asis"], w, color=CA, alpha=0.45, label=r"$I_{a,i}$ as is")
ax.bar(x - w / 2, R["Mdiag_links_asis"], w, bottom=R["armature_asis"], color=CA, label=r"$M_{L,ii}$ as is")
ax.bar(x + w / 2, R["armature_corr"], w, color=CB, alpha=0.45, label=r"$I_{a,i}$ corrected")
ax.bar(x + w / 2, R["Mdiag_links_corr"], w, bottom=R["armature_corr"], color=CB, label=r"$M_{L,ii}$ corrected")
ax.set_xticks(x); ax.set_xticklabels([r"$i$=%d" % (i + 1) for i in x])
ax.set_ylabel(r"$M_{ii}(q_0)$ [kg·m²]"); ax.legend(frameon=False, fontsize=8, ncol=2)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_inertial.png"), dpi=130, transparent=True)

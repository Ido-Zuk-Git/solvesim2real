"""press_test.py RUN_ASIS RUN_CORRECTED OUT.csv: the same state (the corrected run, rod tip caught on the rim), both compiled models.
The hand is taken away; the frame keeps its orientation (stiff angular spring) and is free sideways; a constant downward push F acts
on it. Recorded: how deep the tip sinks into the wall and whether it slips off the rim into the hole within 1 s."""
import sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
TIP = np.array([0.04375, 0, -0.13445]); RIM = np.array([0, .045, .08])
def R(q):
    M = np.zeros(9); mujoco.mju_quat2Mat(M, q); return M.reshape(3, 3)
Lc = rlr_log.Log(sys.argv[2]); out = open(sys.argv[3], "w"); out.write("model,start_s,push_N,deepest_mm,tip_z_end_mm,into_hole\n")
for name, D in (("as_is", sys.argv[1]), ("corrected", sys.argv[2])):
    m = rlr_log.Log(D).model(); n = [m.geom(i).name for i in range(m.ngeom)]
    for g in range(m.ngeom):  # the robot takes no part
        if "robot0" in n[g] or "gripper0" in n[g] or "finger" in n[g] or "pad" in n[g]: m.geom_contype[g] = 0; m.geom_conaffinity[g] = 0
    bf, bs = m.body("frame_root").id, m.body("stand_root").id; adr = m.jnt_dofadr[m.body_jntadr[bf]]; arm = np.ones(m.nv, bool)
    for b in ("frame_root", "stand_root", "tool_root"): a0 = m.jnt_dofadr[m.body_jntadr[m.body(b).id]]; arm[a0:a0 + 6] = False
    Ri = R(m.body_iquat[bf]); I = Ri @ np.diag(m.body_inertia[bf]) @ Ri.T
    for start in (11.5, 12.0, 12.5, 13.0):
        j = int(np.argmin(abs(np.array(Lc.time) - start))); q0 = np.array(Lc.qpos[j])
        for F in (2, 5, 10, 20, 50):
            d = mujoco.MjData(m); d.qpos[:] = q0; mujoco.mj_forward(m, d); quat0 = d.xquat[bf].copy(); deep = 0.0; hole = False
            for _ in range(int(1 / m.opt.timestep)):
                e = np.zeros(3); mujoco.mju_subQuat(e, quat0, d.xquat[bf])
                w = d.qvel[adr + 3:adr + 6]; Ro = R(d.xquat[bf]); S = 100.0
                d.xfrc_applied[bf, :3] = [0, 0, -F]; d.xfrc_applied[bf, 3:] = Ro @ (I @ (S * S * e - 2 * S * w))
                d.qvel[arm] = 0; d.qpos[:9] = q0[:9]; mujoco.mj_step(m, d)
                for c in range(d.ncon):
                    x = n[d.contact.geom1[c]] + " " + n[d.contact.geom2[c]]
                    if "stand_wall" in x and "frame_" in x and d.contact.efc_address[c] >= 0: deep = max(deep, -1e3 * d.contact.dist[c])
                tip = 1e3 * (R(d.xquat[bs]).T @ (d.xpos[bf] + R(d.xquat[bf]) @ TIP - d.xpos[bs]) - RIM); hole = tip[2] < -5 and abs(tip[:2]).max() < 5
                if tip[2] < -5: break
            assert not d.warning.number.any(), 'unstable'
            out.write(f"{name},{start},{F},{deep:.3f},{tip[2]:.1f},{int(hole)}\n")
out.close(); print(open(sys.argv[3]).read())

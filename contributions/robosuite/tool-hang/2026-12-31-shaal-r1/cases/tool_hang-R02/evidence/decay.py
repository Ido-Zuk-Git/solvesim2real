"""decay.py OUT.csv: the wrench alone (no gravity, no contact), spun at 5 rad/s across its handle, damping as coded and 0; MuJoCo's air model on and off."""
import sys
import mujoco, numpy as np, robosuite
env = robosuite.make("ToolHang", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
env.reset(); m = env.sim.model._model; d = mujoco.MjData(m); q0 = np.array(env.sim.data.qpos)
m.geom_contype[:] = 0; m.geom_conaffinity[:] = 0; m.opt.gravity[:] = 0
v = m.jnt_dofadr[m.joint("tool_joint0").id]; c0 = float(m.dof_damping[v + 3]); rho, mu = m.opt.density, m.opt.viscosity
mujoco.mj_forward(m, d); M = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, M, d.qM); I = np.diag(M)[v + 3:v + 6]
print("mass", round(float(M[v, v]), 5), "inertia", I, "damping as coded", c0, "I/c s", I / 0.0005)
rows = ["axis,damping,air,t_to_1_over_e_s,rate_after_2s,initial_torque_Nm"]
for ax in (1, 2):
    for c in (0.0005, 0.0):
        for air in (1, 0):
            mujoco.mj_resetData(m, d); d.qpos[:] = q0; m.dof_damping[v:v + 6] = c; m.opt.density, m.opt.viscosity = rho * air, mu * air
            d.qvel[v + 3 + ax] = 5.0; mujoco.mj_forward(m, d); tq = float(d.qfrc_passive[v + 3 + ax]); t = ""
            for k in range(1000):
                mujoco.mj_step(m, d)
                if t == "" and abs(d.qvel[v + 3 + ax]) < 5 / np.e: t = round(d.time, 3)
            rows.append(f"{ax},{c},{air},{t},{d.qvel[v + 3 + ax]:.4f},{tq:.3e}")
open(sys.argv[1], "w").write("\n".join(rows) + "\n"); print("\n".join(rows))

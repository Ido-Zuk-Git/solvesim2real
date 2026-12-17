"""Where is the largest robot joint acceleration of envs.py's episode? Prints the dof, the time, and whether
the robot touches anything or sits on a joint limit at that step. Usage: PYTHONPATH=<export> $PY qacc_probe.py ENV ROBOT SEED STEPS"""
import sys
import mujoco
import numpy as np
import robosuite as suite
env_name, robot, seed, steps = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
env = suite.make(env_name, robots=robot, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False,
                 ignore_done=True, horizon=steps + 10, reward_shaping=True, seed=seed)
np.random.seed(seed); env.reset()
m, d = env.sim.model._model, env.sim.data._data
low, high = env.action_spec; rng = np.random.default_rng(seed); n = low.shape[0]
freq = rng.uniform(0.05, 0.6, size=(3, n)); phase = rng.uniform(0, 2 * np.pi, size=(3, n)); amp = rng.uniform(0.1, 0.3, size=(3, n))
centre, half = (high + low) / 2, (high - low) / 2
names = [j for r in env.robots for j in r.robot_joints]
dofs = np.array([m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in names])
robot_bodies = set()
for r in env.robots:
    for b in range(m.nbody):
        nm = m.body(b).name
        if nm.startswith(("robot0_", "gripper0_", "mobilebase0_")):
            robot_bodies.add(b)
best = (0, None, None, None)
per = np.zeros(len(dofs))
for k in range(steps):
    t = k * env.control_timestep
    a = centre + half * np.clip((amp * np.sin(2 * np.pi * freq * t + phase)).sum(0), -1, 1)
    env.step(a)
    q = np.abs(d.qacc[dofs]); per = np.maximum(per, q)
    if q.max() > best[0]:
        cont = []
        for c in range(d.ncon):
            b1, b2 = m.geom_bodyid[d.contact[c].geom1], m.geom_bodyid[d.contact[c].geom2]
            if (b1 in robot_bodies) != (b2 in robot_bodies):
                cont.append(f"{m.body(b1).name}-{m.body(b2).name}")
        lim = [names[list(dofs).index(m.jnt_dofadr[d.efc_id[i]])] for i in range(d.nefc)
               if d.efc_type[i] == mujoco.mjtConstraint.mjCNSTR_LIMIT_JOINT and m.jnt_dofadr[d.efc_id[i]] in dofs]
        qpos = {nm: round(float(d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, nm)]]), 3) for nm in [names[int(q.argmax())]]}
        best = (float(q.max()), names[int(q.argmax())], round(t, 2), "contacts:", cont[:4], "limits active:", lim, "qpos:", qpos)
print("max per robot dof [rad/s^2]:", dict(zip(names, per.round(1))))
print("largest:", best)

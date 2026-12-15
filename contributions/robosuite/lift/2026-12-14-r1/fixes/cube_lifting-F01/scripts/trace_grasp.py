"""Per-control-step trace of the scripted Lift grasp of spread.py (same policy), for diagnosing a grasp.
Records per env.step: phase, object height gain, gripper joint qpos, grasp flag (if the env has _any_grasp),
number of contacts gripper-object, total normal force of those contacts, noslip setting used.
usage: trace_grasp.py --gripper G --seed S --out X.json [--force-noslip N]   (--force-noslip: global setting)"""
import argparse, json, numpy as np, mujoco
p = argparse.ArgumentParser(); p.add_argument("--gripper", default="default"); p.add_argument("--robots", default="Panda"); p.add_argument("--depth", type=float, default=0.0); p.add_argument("--seed", type=int, default=0)
p.add_argument("--offset", type=float, default=0.01); p.add_argument("--force-noslip", type=int, default=None); p.add_argument("--out", required=True)
a = p.parse_args()
import robosuite as suite
kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=a.seed)
if a.gripper != "default": kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make("Lift", **kw); env.reset()
m, d = env.sim.model._model, env.sim.data._data
if a.force_noslip is not None: m.opt.noslip_iterations = a.force_noslip
robot = env.robots[0]; arm = robot.arms[0]; gripper = robot.gripper[arm]; site = robot.eef_site_id[arm]
adim, gdof = env.action_dim, gripper.dof
ob = env.sim.model.body_name2id(env.cube.root_body)
gl = env.sim.model.geom_name2id(gripper.important_geoms["left_fingerpad"][0]); gr = env.sim.model.geom_name2id(gripper.important_geoms["right_fingerpad"][0])
cd = d.geom_xpos[gr] - d.geom_xpos[gl]; cd_site = d.site_xmat[site].reshape(3, 3).T @ (cd / np.linalg.norm(cd)); cd[2] = 0; cd /= np.linalg.norm(cd); perp = np.array([-cd[1], cd[0], 0])
obj0 = d.xpos[ob].copy(); txy = obj0[:2] + a.offset * perp[:2]; dz = a.depth
gq = [m.jnt_qposadr[env.sim.model.joint_name2id(j)] for j in gripper.joints]
root = env.sim.model.body_name2id(gripper.root_body)
def in_gripper(b):
    while b > 0:
        if b == root: return True
        b = m.body_parentid[b]
    return False
gbodies = {b for b in range(m.nbody) if in_gripper(b)}
rows = []
f6 = np.zeros(6)
def step(T, g, phase):
    u = np.zeros(adim); u[:3] = np.clip((T - d.site_xpos[site]) * 20, -1, 1); u[adim - gdof:] = g
    grasp = bool(env._object_held()) if hasattr(env, "_object_held") else None
    env.step(u)
    nc, fn = 0, 0.0
    Rs = d.site_xmat[site].reshape(3, 3); wrel = Rs.T @ (d.cvel[ob][:3] - d.cvel[m.site_bodyid[site]][:3]) if False else None
    vel = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, ob, vel, 0)
    vs = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_SITE, site, vs, 0)
    w_rel_site = Rs.T @ (vel[:3] - vs[:3])
    for i in range(d.ncon):
        c = d.contact[i]; b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
        if (b1 == ob and b2 in gbodies) or (b2 == ob and b1 in gbodies):
            mujoco.mj_contactForce(m, d, i, f6); nc += 1; fn += f6[0]
    rows.append(dict(phase=phase, t=round(float(d.time), 3), h_mm=round(float((d.xpos[ob][2] - obj0[2]) * 1000), 2), grasp=grasp,
                     qgrip=[round(float(d.qpos[i]), 4) for i in gq], ncon_obj=nc, fn_obj=round(fn, 2), w_rel_deg_s=[round(float(x), 3) for x in np.degrees(w_rel_site)]))
hz = int(env.control_freq)
for T, g, n, ph in ((np.r_[txy, obj0[2] + .1], -1, 2 * hz, "above"), (np.r_[txy, obj0[2]], -1, 2 * hz, "descend"),
                    (np.r_[txy, obj0[2]], 1, int(1.5 * hz), "close"), (np.r_[txy, obj0[2] + dz + .15], 1, int(2.5 * hz), "lift"),
                    (np.r_[txy, obj0[2] + dz + .15], 1, 5 * hz, "hold")):
    for _ in range(n): step(T, g, ph)
json.dump(rows, open(a.out, "w"))
print("closing axis in site frame", np.round(cd_site, 3).tolist())
for r in rows[160::10]: print(r)

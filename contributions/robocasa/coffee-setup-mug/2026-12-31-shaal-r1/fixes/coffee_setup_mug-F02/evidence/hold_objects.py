"""hold_objects.py OUT.json CATEGORY SEED: the Panda hand holds one RoboCasa object (the model of that category that SEED draws). Adapted from the Reviewer's holdtest_mass.py,
without its mass factor: the mass is the one that the robocasa on PYTHONPATH gives. The arm rises, the object is put between the open pads (thinnest side along the closing
direction), the hand closes, the object is let go, held 1 s still, shaken sideways 2 s, then released. Squeeze per side from the contacts, motor force, finger opening, deepest contact, slip."""
import contextlib, hashlib, json, sys
import numpy as np
with contextlib.redirect_stdout(sys.stderr):
    import mujoco, robosuite
    out, name, seed = sys.argv[1:4]; kind, robot, grip, seed, hz = 'robocasa', 'PandaOmron', 'PandaGripper', int(seed), 20; np.random.seed(seed)
    kw = dict(has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, control_freq=hz, seed=seed)
    if kind == "robocasa":
        import robocasa
        from robosuite.controllers import load_composite_controller_config
        from robocasa.environments.kitchen.atomic.kitchen_pick_place import PickPlaceCounterToCabinet as K
        o0 = K._get_obj_cfgs
        def o1(self):
            c = o0(self)
            for x in c: x.pop("graspable", None)
            return [x for x in c if x["name"] == "obj"]
        K._get_obj_cfgs = o1  # also objects that RoboCasa does not mark as graspable (cutlery)
        env = robosuite.make("PickPlaceCounterToCabinet", obj_groups=name, robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"), layout_ids=1, style_ids=1, translucent_robot=False, **kw); body = "obj_main"
    else:
        e, body = name.split(":"); env = robosuite.make(e, robots=robot, gripper_types=grip, **kw)
    env.reset()
m, d = env.sim.model._model, env.sim.data._data; r = env.robots[0]; g = r.gripper["right"]; h = hashlib.sha256()
b = m.body(body).id; sub = {i for i in range(m.nbody) if m.body_rootid[i] == m.body_rootid[b]}; j = m.body_jntadr[b]; qa, va = m.jnt_qposadr[j], m.jnt_dofadr[j]
side = [{m.geom(x).id for k, v in g.important_geoms.items() if k.startswith(s) for x in v} for s in ("left", "right")]
gi = r.composite_controller._action_split_indexes["right_gripper"]; acts = [m.actuator(a).id for a in g.actuators]; eef = r.eef_site_id["right"]
pads = lambda: [np.mean([d.geom_xpos[i] for i in s if "pad" in m.geom(i).name or True], 0) for s in side]


def step(z=0.0, x=0.0, grip=-1.0):
    a = np.zeros(env.action_dim); a[gi[0]:gi[1]] = grip; a[2] = z; a[1] = x; env.step(a); h.update(d.qpos.tobytes())


for _ in range(int(0.75 * hz)): step(z=0.6)
for _ in range(int(0.25 * hz)): step()
# collision points of the object in its body frame
P = []
R0, p0 = d.xmat[b].reshape(3, 3).copy(), d.xpos[b].copy()
for i in range(m.ngeom):
    if m.geom_bodyid[i] in sub and (m.geom_contype[i] or m.geom_conaffinity[i]):
        if m.geom_type[i] == 7:
            k = m.geom_dataid[i]; v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
        else:
            s = m.geom_size[i]; s = {6: s, 2: s[[0, 0, 0]], 5: np.array([s[0], s[0], s[1]]), 3: np.array([s[0], s[0], s[0] + s[1]]), 4: s}[int(m.geom_type[i])]; v = np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T * s
        P.append((v @ d.geom_xmat[i].reshape(3, 3).T + d.geom_xpos[i] - p0) @ R0)
P = np.concatenate(P); lo, hi = P.min(0), P.max(0); size = hi - lo; order = np.argsort(size)
p = pads(); c = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); ap = d.site_xpos[eef] - d.xpos[m.site_bodyid[eef]]; ap = d.site_xmat[eef].reshape(3, 3)[:, 2]; ap = ap - c * (ap @ c); ap /= np.linalg.norm(ap)
R = np.zeros((3, 3)); R[:, order[0]] = c; R[:, order[1]] = ap; R[:, order[2]] = np.cross(c, ap)
if np.linalg.det(R) < 0: R[:, order[2]] *= -1
q = np.zeros(4); mujoco.mju_mat2Quat(q, R.ravel())


def put():
    pp = d.site_xpos[eef]; d.qpos[qa:qa + 3] = pp - R @ ((lo + hi) / 2); d.qpos[qa + 3:qa + 7] = q; d.qvel[va:va + 6] = 0; mujoco.mj_forward(m, d)


def contact():
    N = [0.0, 0.0]; deep = 0.0; f = np.zeros(6)
    for k in range(d.ncon):
        a = d.contact[k].geom; o = [m.geom_bodyid[a[0]] in sub, m.geom_bodyid[a[1]] in sub]
        if o[0] != o[1]:
            x = a[1] if o[0] else a[0]
            for s in (0, 1):
                if x in side[s]: mujoco.mj_contactForce(m, d, k, f); N[s] += f[0]; deep = min(deep, d.contact[k].dist)
    return N[0], N[1], deep


def padpad():
    f = np.zeros(6); t = 0.0
    for k in range(d.ncon):
        a = d.contact[k].geom
        if (a[0] in side[0] and a[1] in side[1]) or (a[0] in side[1] and a[1] in side[0]): mujoco.mj_contactForce(m, d, k, f); t += f[0]
    return t


rel = lambda: d.site_xmat[eef].reshape(3, 3).T @ (d.xpos[b] - d.site_xpos[eef])
put()
d.xfrc_applied[b, :3] = -m.opt.gravity * m.body_subtreemass[b]  # weightless until the hand holds it
for t in range(int(1.2 * hz)): step(grip=1)
d.xfrc_applied[b] = 0; r0 = rel(); rec = []
for t in range(hz): step(grip=1); rec.append([*contact(), *(rel() - r0), *d.actuator_force[acts][:2]])
for t in range(2 * hz): step(grip=1, x=0.8 * np.sign(np.sin(2 * np.pi * t / hz))); rec.append([*contact(), *(rel() - r0), *d.actuator_force[acts][:2]])
PP = padpad(); A = np.array(rec); z1 = d.xpos[b][2]; held = bool(A[-1, 0] > .05 and A[-1, 1] > .05); qh = d.qpos[[m.jnt_qposadr[m.actuator_trnid[a, 0]] for a in acts]][:2].copy()
for t in range(hz): step(grip=-1)
res = dict(model=env.objects['obj'].mjcf_path.split('/objects/')[-1], robocasa=robocasa.__file__, opening_mm=round(1e3 * float(qh[0] - qh[1]), 2), padpad_N=round(PP, 1), kind=kind, name=name, robot=robot, gripper=grip, seed=seed, hz=hz, mass_g=round(1e3 * float(m.body_subtreemass[b]), 1), size_mm=(1e3 * size[order]).round(1).tolist(), q_mm=(1e3 * qh).round(2).tolist(), squeeze_N=np.median(A[:hz, :2], 0).round(1).tolist(), motor_N=np.median(np.abs(A[:hz, 6:]), 0).round(1).tolist(),
    deepest_mm=round(-1e3 * A[:, 2].min(), 2), slip_still_mm=round(1e3 * np.linalg.norm(A[hz - 1, 3:6]), 2), slip_shaken_mm=round(1e3 * np.linalg.norm(A[-1, 3:6]), 2), held=held, released=bool(contact()[0] + contact()[1] < 1e-6), warnings=int(sum(w.number for w in d.warning)), finite=bool(np.isfinite(d.qpos).all()), state_hash=h.hexdigest()[:16], tree=robosuite.__file__.split("/")[-3])
json.dump(res, open(out, "w")); print(json.dumps(res))

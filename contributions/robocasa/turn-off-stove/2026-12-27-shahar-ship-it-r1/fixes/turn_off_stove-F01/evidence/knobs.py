"""knobs.py EXPORT OUT.json [KIND ...]: every knob model of RoboCasa with robosuite's Panda hand, no arm and no scene.
For the first knob with a grip bar of each fixture model (loaded through RoboCasa's Stove, Stovetop or Fixture class from EXPORT):
  turn:  the hand grips the bar squarely (20 N limit of the hand) and is turned by 60 deg about the knob's axis in 2 s; angle the knob follows
  pull:  the hand grips and is drawn 30 mm away from the panel in 1 s; largest pull on the knob along its axis
  hold:  no hand; the knob's turning rate after 1 s of half its dry friction torque (a real knob stands still)"""
import sys, json, pathlib
EXPORT, OUT, KINDS = sys.argv[1], sys.argv[2], sys.argv[3:] or ["stoves", "stovetops", "ovens", "toaster_ovens", "toasters", "microwaves", "blenders", "stand_mixers"]
sys.path.insert(0, EXPORT)
import numpy as np, mujoco
import robocasa, robosuite
from robocasa.models.fixtures.fixture import Fixture
from robocasa.models.fixtures.stove import Stove, Stovetop
from robosuite.models.base import MujocoXML
from robosuite.models.grippers import PandaGripper
from robosuite.models.world import MujocoWorldBase
import robosuite.utils.transform_utils as T
assert robocasa.__file__.startswith(str(pathlib.Path(EXPORT).resolve())), robocasa.__file__
import xml.etree.ElementTree as ET
ASSETS = pathlib.Path(robocasa.__file__).parent / "models/assets/fixtures"


def build(path):
    cls = {"stoves": Stove, "stovetops": Stovetop}.get(path.parts[-3])      # the others add nothing to the knobs
    kw = {} if cls else dict(duplicate_collision_geoms=False)
    fx = (cls or Fixture)(xml=str(path.relative_to(ASSETS.parent)), name="fx", **kw)
    w = MujocoWorldBase(); w.merge(fx, merge_body=None); w.worldbody.append(fx.get_obj())
    gr = PandaGripper(idn=0); w.merge(gr, merge_body=None)
    hand = ET.SubElement(w.worldbody, "body", name="hand"); ET.SubElement(hand, "freejoint", name="hand_free")
    for b in gr.worldbody.findall("body"): hand.append(b)
    ET.SubElement(w.worldbody, "body", name="target", mocap="true")
    eq = w.root.find("equality")
    eq = ET.SubElement(w.root, "equality") if eq is None else eq
    ET.SubElement(eq, "weld", body1="hand", body2="target", solref="0.01 1", solimp="0.99 0.99 0.001")
    root = w.root
    for p in list(root.iter()):                      # visuals and textures play no part in contacts
        for g in p.findall("geom"):
            if g.get("class", "").startswith("visual") or g.get("contype") == g.get("conaffinity") == "0" or "material" in g.attrib and g.get("type") == "mesh" and g.get("contype") == "0": p.remove(g)
            else: g.attrib.pop("material", None)
    used = {g.get("mesh") for g in root.iter("geom")}
    for a in root.findall("asset"):
        for e in list(a):
            if e.tag != "mesh" or e.get("name") not in used: a.remove(e)
    for s in root.iter("site"): s.attrib.pop("material", None)
    for a in root.findall("actuator"):               # the hand's motors only
        for e in list(a):
            if not e.get("name", "").startswith("gripper0"): a.remove(e)
    o = root.find("option"); o.set("gravity", "0 0 0"); o.set("timestep", "0.002")
    fl = o.find("flag"); fl = ET.SubElement(o, "flag") if fl is None else fl; fl.set("multiccd", "enable")
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def grip_bar(m):
    for j in range(m.njnt):
        n = mujoco.mj_id2name(m, 3, j) or ""
        if "knob" not in n.lower() or m.jnt_type[j] != mujoco.mjtJoint.mjJNT_HINGE: continue
        gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] == m.jnt_bodyid[j] and m.geom_contype[g]]
        box = [g for g in gs if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX]
        if box: return j, box[0], [g for g in gs if g != box[0]]
    return None


def trial(m, j, box, rest, how):
    d = mujoco.MjData(m); q = m.jnt_qposadr[j]; lo, hi = m.jnt_range[j]
    d.qpos[q] = q0 = lo + min(hi - lo, np.radians(100)) ; hq = m.jnt_qposadr[mujoco.mj_name2id(m, 3, "hand_free")]
    d.qpos[hq:hq + 7] = [0, 0, 5, 1, 0, 0, 0]; mujoco.mj_forward(m, d)
    ax, c, R = d.xaxis[j].copy(), d.geom_xpos[box].copy(), d.geom_xmat[box].reshape(3, 3).copy(); s = m.geom_size[box]
    if how == "hold":
        v = m.jnt_dofadr[j]
        for _ in range(500): d.qfrc_applied[v] = -.5 * m.dof_frictionloss[v]; mujoco.mj_step(m, d)
        return abs(float(np.degrees(d.qvel[v])))
    k = int(np.argmax(abs(R.T @ ax))); others = [i for i in range(3) if i != k]
    base = d.geom_xpos[rest[0]] if rest else m.body_ipos[m.jnt_bodyid[j]] * 0 + d.xanchor[j]
    out = ax if np.dot(c - base, ax) > 0 else -ax    # away from the panel
    thin = min(others, key=lambda i: s[i]); close = R[:, thin]
    # the hand's own axes in its frame: fingers slide along f, the pads lie towards a
    b = lambda n: mujoco.mj_name2id(m, 1, n)
    pads = [g for g in range(m.ngeom) if "pad_collision" in (mujoco.mj_id2name(m, 5, g) or "")]
    hp = d.xpos[b("hand")].copy()
    fj = [i for i in range(m.njnt) if "finger_joint1" in (mujoco.mj_id2name(m, 3, i) or "")][0]
    f = d.xaxis[fj].copy(); p0 = np.mean([d.geom_xpos[g] for g in pads], axis=0) - hp; a = p0 / np.linalg.norm(p0)
    tip = max((m.mesh_vert[m.mesh_vertadr[m.geom_dataid[g]]:][:m.mesh_vertnum[m.geom_dataid[g]]] @ d.geom_xmat[g].reshape(3, 3).T @ a).max() + (d.geom_xpos[g] - hp) @ a
              for g in range(m.ngeom) if m.geom_type[g] == 7 and "finger" in (mujoco.mj_id2name(m, 5, g) or ""))
    M = np.c_[close, np.cross(-out, close), -out] @ np.c_[f, np.cross(a, f), a].T
    axis_pt = d.xanchor[j] + ax * np.dot(c - d.xanchor[j], ax)
    front = max(np.dot(d.geom_xpos[g] - c, out) + (m.geom_size[g][1] if m.geom_type[g] == 5 else 0) for g in rest) if rest else -s[k]
    pos = axis_pt + out * (front + .002) - M @ (a * tip)      # finger ends 2 mm in front of the disc
    quat = np.empty(4); mujoco.mju_mat2Quat(quat, M.flatten())
    d.qpos[hq:hq + 3], d.qpos[hq + 3:hq + 7] = pos, quat; d.mocap_pos[0], d.mocap_quat[0] = pos, quat
    for i in range(m.njnt):
        n = mujoco.mj_id2name(m, 3, i) or ""
        if "finger_joint1" in n: d.qpos[m.jnt_qposadr[i]] = .04
        if "finger_joint2" in n: d.qpos[m.jnt_qposadr[i]] = -.04
    kb, peak, w = m.jnt_bodyid[j], 0.0, np.empty(6)
    n1, move = 250, 1000 if how == "turn" else 500
    for i in range(n1 + move):
        u = max(0, i - n1) / move
        if how == "turn":
            dq = np.empty(4); mujoco.mju_axisAngle2Quat(dq, ax, -np.radians(60) * u); D = np.empty(9); mujoco.mju_quat2Mat(D, dq); D = D.reshape(3, 3)
            d.mocap_pos[0] = axis_pt + D @ (pos - axis_pt); mujoco.mju_mulQuat(d.mocap_quat[0], dq, quat)
        else: d.mocap_pos[0] = pos + out * .03 * u
        d.ctrl[:] = 0; mujoco.mj_step(m, d)
        if how == "pull" and i > n1:
            tot = 0.0
            for ci in range(d.ncon):
                co = d.contact[ci]; g1, g2 = m.geom_bodyid[co.geom1], m.geom_bodyid[co.geom2]
                if kb in (g1, g2):
                    mujoco.mj_contactForce(m, d, ci, w); tot += (1 if g2 == kb else -1) * float(out @ (co.frame.reshape(3, 3).T @ w[:3]))
            peak = max(peak, tot)
    return float(np.degrees(q0 - d.qpos[q])) if how == "turn" else peak


res = {}
for kind in KINDS:
    for p in sorted((ASSETS / kind).glob("*/model.xml")):
        m = build(p); g = grip_bar(m)
        if g is None: continue
        v = m.jnt_dofadr[g[0]]
        res[f"{kind}/{p.parent.name}"] = {"turn_deg": round(trial(m, *g, "turn"), 2), "pull_N": round(trial(m, *g, "pull"), 1), "hold_deg_s": round(trial(m, *g, "hold"), 3),
            "knob_friction": float(m.geom_friction[g[1], 0]), "armature": float(m.dof_armature[v]), "frictionloss": float(m.dof_frictionloss[v])}
json.dump(res, open(OUT, "w"), indent=1)
for kind in KINDS:
    r = [v for k, v in res.items() if k.startswith(kind + "/")]
    if r: print(f"{kind:14s} {len(r):3d} models | " + " | ".join(f"{q} min/median/max " + "/".join(f"{x:.4g}" for x in np.percentile([v[q] for v in r], [0, 50, 100])) for q in ("turn_deg", "pull_N", "hold_deg_s")))

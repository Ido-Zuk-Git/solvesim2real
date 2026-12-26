"""bench.py OUT.md LABEL : no robot. Two box pads of a gripper squeeze a free block with 15 N; a torque about the pads' axis rises until the
block has turned 5 deg. Friction, solver settings and pad size are read from the gripper and object models of the robosuite on PYTHONPATH.
ceiling = 2 pads x sliding friction x 15 N x distance from the pad's centre to its corner. Appends to OUT.md."""
import sys, os, mujoco, numpy as np
from robosuite.models.grippers import gripper_factory
from robosuite.models.objects import xml_objects as xo
from robosuite.models.world import MujocoWorldBase
def model(x, obj):
    w = MujocoWorldBase()
    if obj: w.merge_assets(x); w.worldbody.append(x.get_obj())
    else: w.merge(x)
    return w.get_model(mode="mujoco")
s = lambda v: " ".join(f"{x:.8g}" for x in np.atleast_1d(v)); N = 15.0; rows = []
for g, pad in (("PandaGripper", "finger1_pad_collision"), ("JacoThreeFingerGripper", "index_tip_collision")):
    mg = model(gripper_factory(g), 0); p = [i for i in range(mg.ngeom) if mg.geom(i).name.endswith(pad)][0]; hx, hy, hz = mg.geom_size[p]
    for o in ("SquareNutObject", "RoundNutObject", "MilkObject", "BreadObject", "CerealObject", "CanObject", "LemonObject", "BottleObject"):
        mo = model(getattr(xo, o)(name="o"), 1); h = [i for i in range(mo.ngeom) if mo.geom_contype[i]][0]
        geo = lambda m, i: f'condim="{m.geom_condim[i]}" friction="{s(m.geom_friction[i])}" solref="{s(m.geom_solref[i])}" solimp="{s(m.geom_solimp[i])}"'
        y = 0.015 + hy; P = f'<geom type="box" size="{hx} {hy} {hz}" mass=".11" {geo(mg, p)}/>'
        m = mujoco.MjModel.from_xml_string(f"""<mujoco><option timestep="0.002" gravity="0 0 0" cone="elliptic" impratio="20"/><worldbody>
<body pos="0 {-y} 0"><joint name="a" type="slide" axis="0 1 0" damping="100" armature="1"/>{P}</body><body pos="0 {y} 0"><joint name="b" type="slide" axis="0 -1 0" damping="100" armature="1"/>{P}</body>
<body><freejoint/><geom type="box" size=".03 .015 .03" mass=".02" {geo(mo, h)}/></body></worldbody><actuator><motor joint="a"/><motor joint="b"/></actuator></mujoco>""")
        d = mujoco.MjData(m); d.ctrl[:] = N; cap = 2 * mg.geom_friction[p, 0] * N * np.hypot(hx, hz); hit = None
        for _ in range(500): mujoco.mj_step(m, d)
        while hit is None and d.time < 61:
            d.xfrc_applied[3, 4] = cap / 2 * (d.time - 1); mujoco.mj_step(m, d)
            if abs(2 * np.degrees(np.arcsin(np.clip(d.qpos[7], -1, 1)))) > 5: hit = d.xfrc_applied[3, 4]
        rows.append(f"| {sys.argv[2]} | {g} | {o} | {max(mg.geom_condim[p], mo.geom_condim[h])} | {max(mg.geom_friction[p, 1], mo.geom_friction[h, 1]):g} | {'> %.1f' % (30 * cap) if hit is None else '%.3f' % hit} | {cap:.3f} | {'> 30' if hit is None else '%.2f' % (hit / cap)} |")
new = not os.path.exists(sys.argv[1])
with open(sys.argv[1], "a") as f:
    if new: f.write("| version | pad | block with the friction of | condim of the contact | torsional coefficient that acts (m) | torque at 5 deg (N m) | ceiling (N m) | ratio |\n" + "|---" * 8 + "|\n")
    f.write("\n".join(rows) + "\n")

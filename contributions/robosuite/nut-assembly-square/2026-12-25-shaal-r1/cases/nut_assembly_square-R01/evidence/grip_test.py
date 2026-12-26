"""grip_test.py OUT.md RUN_DIR... : no robot, no controller. Two pads (16 x 8 x 16 mm boxes, as the hand's) squeeze a free block as large as the
nut's handle with a constant force; a torque about the pads' axis rises slowly; the torque at which the block has turned 5 deg is recorded.
Friction, solver settings and time step are read from the compiled model of each run (its log), so each line tests that run's values.
Physical limit for any pressure distribution on two 16 x 16 mm pads: 2 x mu x N x 11.31 mm.  Uniform pressure: 2 x mu x N x 6.12 mm."""
import sys; sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
s = lambda v: " ".join(f"{x:.8g}" for x in np.atleast_1d(v))
lines = ["| friction values of | pad (sliding, twisting) | nut (sliding, twisting) | squeeze N per pad (N) | torque that turns the block 5 deg (N m) | physical limit (N m) | ratio |", "|---|---|---|---|---|---|---|"]
for run in sys.argv[2:]:
    m0 = rlr_log.Log(run).model(); gi = lambda n: mujoco.mj_name2id(m0, mujoco.mjtObj.mjOBJ_GEOM, n)
    p, h = gi("gripper0_right_finger1_pad_collision"), gi("SquareNut_g4"); o = m0.opt
    geo = lambda i: f'condim="4" friction="{s(m0.geom_friction[i])}" solref="{s(m0.geom_solref[i])}" solimp="{s(m0.geom_solimp[i])}"'
    xml = f"""<mujoco><option timestep="{o.timestep}" gravity="0 0 0" cone="elliptic" impratio="{o.impratio}" integrator="{['Euler','RK4','implicit','implicitfast'][o.integrator]}"/><worldbody>
<body name="a" pos="0 -.019875 0"><joint name="a" type="slide" axis="0 1 0" damping="100" armature="1"/><geom type="box" size=".008 .004 .008" mass=".11" {geo(p)}/></body>
<body name="b" pos="0 .019875 0"><joint name="b" type="slide" axis="0 -1 0" damping="100" armature="1"/><geom type="box" size=".008 .004 .008" mass=".11" {geo(p)}/></body>
<body name="n"><freejoint/><geom type="box" size=".02525 .015875 .01" mass=".0158" {geo(h)}/></body></worldbody>
<actuator><motor joint="a"/><motor joint="b"/></actuator></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml)
    for N in (7.8, 15.6, 31.2):
        d = mujoco.MjData(m); d.ctrl[:] = N; hit = None
        for i in range(500): mujoco.mj_step(m, d)
        q0 = d.qpos[2:9].copy(); cap = 2 * m0.geom_friction[p, 0] * N * .0113137; rate = cap / 2.0
        while hit is None and d.time < 61:
            d.xfrc_applied[3, 4] = rate * (d.time - 1.0); mujoco.mj_step(m, d)
            if abs(2 * np.degrees(np.arcsin(np.clip(d.qpos[7], -1, 1)))) > 5: hit = d.xfrc_applied[3, 4]
        lines.append(f"| {run.split('/')[-1]} | {m0.geom_friction[p,0]:g}, {m0.geom_friction[p,1]:g} m | {m0.geom_friction[h,0]:g}, {m0.geom_friction[h,1]:g} m | {N} | {'none up to %.1f' % (rate*60) if hit is None else '%.3f' % hit} | {cap:.3f} | {'-' if hit is None else '%.2f' % (hit/cap)} |")
open(sys.argv[1], "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

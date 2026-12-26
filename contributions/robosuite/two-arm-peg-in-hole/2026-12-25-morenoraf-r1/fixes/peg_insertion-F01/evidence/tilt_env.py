"""tilt_env.py SIDE [...]: no robot.  The peg and plate that TwoArmPegInHole itself makes (seed 3), the peg lying along the plate's solid strip;
how far does it slide in 1 s when the plate is tilted?  (The case's tilt_test.py builds a bare CylinderObject, whose default the fix leaves at 1.)"""
import json, subprocess, sys
from pathlib import Path
if sys.argv[1] != "--child":
    ps = [(s, subprocess.Popen([sys.executable, __file__, "--child", s], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)) for s in sys.argv[1:]]
    print("side,tilt_deg,slide_in_1s_mm,contact_mu"); [print(p.communicate()[0], end="") for s, p in ps]; raise SystemExit
side = sys.argv[2]; sys.path.insert(0, json.load(open(Path(__file__).resolve().parent.parent / "runs/exports.json"))[side])
import mujoco, numpy as np, robosuite
env = robosuite.make("TwoArmPegInHole", robots=["Panda", "Panda"], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=3)
keep = ("type", "size", "pos", "friction", "solref", "solimp", "margin", "density", "condim")
geoms = lambda o: "".join("<geom " + " ".join(f'{k}="{g.get(k)}"' for k in keep if g.get(k)) + "/>" for g in o.get_obj().iter("geom") if (g.get("group") or "0") == "0")
r = env.peg.size[0]
m = mujoco.MjModel.from_xml_string(f"""<mujoco><option timestep="0.002" cone="elliptic" impratio="20"/><worldbody><body>{geoms(env.hole)}</body>
  <body pos="0 0 {r + 0.0105}" euler="90 0 0"><freejoint/>{geoms(env.peg).replace(f'pos="{env.peg.get_obj().get("pos")}"', "")}</body></worldbody></mujoco>"""); d = mujoco.MjData(m)
for a in (20, 26, 27, 35, 44, 46):
    mujoco.mj_resetData(m, d); m.opt.gravity[:] = (0, 0, -9.81)
    for _ in range(250): mujoco.mj_step(m, d)
    y0, mu, t = d.qpos[1], max(c.friction[0] for c in d.contact[:d.ncon]), np.deg2rad(a); m.opt.gravity[:] = (0, -9.81 * np.sin(t), -9.81 * np.cos(t))
    for _ in range(500): mujoco.mj_step(m, d)
    print(f"{side},{a},{1e3 * abs(d.qpos[1] - y0):.1f},{mu}")

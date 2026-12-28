"""joint.py OUT.json: a knob joint alone (MuJoCo, 2 ms, implicit settings of the scene).  creep: turning rate after 1 s under a constant torque
below the joint's dry friction (a real knob stands still); coast: angle turned after release at 52.8 deg/s; breakaway: the smallest torque that
turns it 5 deg in 1 s."""
import json, math, sys
import mujoco
X = """<mujoco><option timestep="0.002" gravity="0 0 0"/><worldbody><body><joint name="k" type="hinge" axis="0 0 1" armature="{I}" frictionloss="{D}" damping="{b}" {s}/>
<geom type="cylinder" size=".0186 .003" mass="0.05"/></body></worldbody></mujoco>"""
def run(p, torque, w0=0.0, T=1.0):
    m = mujoco.MjModel.from_xml_string(X.format(**p)); d = mujoco.MjData(m); d.qvel[0] = math.radians(w0)
    for _ in range(round(T / .002)):
        d.qfrc_applied[0] = torque; mujoco.mj_step(m, d)
    return math.degrees(d.qpos[0]), math.degrees(d.qvel[0])
def breakaway(p):
    lo, hi = 0.0, 3.0
    for _ in range(14):
        c = (lo + hi) / 2
        lo, hi = (lo, c) if run(p, c)[0] > 5 else (c, hi)
    return hi
S = 'solimpfriction="0.9999 0.9999"'
cases = {"stove as is": dict(I=1, D=.75, b=.05, s=""), "stove demo.diff": dict(I=5e-4, D=.75, b=.05, s=""), "stove armature 0.001": dict(I=1e-3, D=.75, b=.05, s=""),
         "stove armature 0.001 + solimpfriction": dict(I=1e-3, D=.75, b=.05, s=S), "stovetop as is": dict(I=.01, D=1, b=.2, s=""),
         "stovetop demo.diff": dict(I=5e-4, D=1, b=.2, s=""), "stovetop armature 0.001 + solimpfriction": dict(I=1e-3, D=1, b=.2, s=S)}
out = {n: {"creep_deg_s_at_half_friction": round(run(p, p["D"] / 2)[1], 3), "coast_deg": round(run(p, 0, 52.84, 3)[0], 3), "breakaway_Nm": round(breakaway(p), 3), "frictionloss_Nm": p["D"]} for n, p in cases.items()}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for n, v in out.items(): print(n, v)

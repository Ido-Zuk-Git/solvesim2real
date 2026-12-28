"""coast.py OUT.json: a knob joint alone (MuJoCo, 2 ms step, the joint values of the stoves' model files), let go while turning.
How far does it coast?  Compared with the closed form for dry friction D and damping b."""
import sys, json, math
import mujoco
XML = """<mujoco><option timestep="0.002" gravity="0 0 0"/><worldbody><body><joint name="k" type="hinge" axis="0 0 1" armature="{I}" frictionloss="{D}" damping="{b}"/>
<geom type="cylinder" size=".0186 .003" mass="{m}"/></body></worldbody></mujoco>"""
def coast(I, D, b, w0, m=.05):
    mo = mujoco.MjModel.from_xml_string(XML.format(I=I, D=D, b=b, m=m)); d = mujoco.MjData(mo); d.qvel[0] = math.radians(w0); n = 0
    while abs(d.qvel[0]) > math.radians(.05) and n < 20000: mujoco.mj_step(mo, d); n += 1
    J = mo.dof_armature[0] + mo.body_inertia[0][2]; w = math.radians(w0)
    exact = J*w/b - J*D/b**2*math.log(1 + b*w/D)
    return {"start_deg_s": w0, "coast_deg": round(math.degrees(d.qpos[0]), 3), "closed_form_deg": round(math.degrees(exact), 3), "time_s": round(n*.002, 3)}
out = {"stove_as_is": [coast(1, .75, .05, w) for w in (20, 40, 52.84, 57, 80)], "stove_corrected": [coast(5e-4, .75, .05, w) for w in (20, 40, 52.84, 57, 80)],
       "stovetop_as_is": [coast(.01, 1, .2, w) for w in (57, 80)], "disc_inertia_50g_18.6mm": .5*.05*.0186**2, "disc_inertia_50g_25mm": .5*.05*.025**2, "disc_inertia_200g_37.5mm": .5*.2*.0375**2}
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out))

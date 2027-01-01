"""restore_published.py OUT.json N: N of RoboCasa's published CoffeeSetupMug recordings (sim/downloads, spread evenly), passed through edit_model_xml and compiled as a playback does:
mass of the mug obj_main. Which robocasa: py.sh TREE."""
import contextlib, glob, gzip, json, re, sys
import numpy as np
with contextlib.redirect_stdout(sys.stderr):
    import mujoco, robocasa, robosuite
    from robosuite.controllers import load_composite_controller_config
    fs = sorted(glob.glob("sim/downloads/*/lerobot/extras/*/model.xml.gz")); assert fs; np.random.seed(0)
    env = robosuite.make(env_name="CoffeeSetupMug", robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"), has_renderer=False,
        has_offscreen_renderer=False, ignore_done=True, use_camera_obs=False, seed=0, obj_instance_split="pretrain", translucent_robot=False); env.reset()
    T = {}
    for f in fs:
        x = gzip.open(f, "rt").read(); T[f] = ('inertiagrouprange="0 0"' in x)
    g = {}
    for f in [fs[i] for i in np.linspace(0, len(fs) - 1, int(sys.argv[2])).astype(int)]:
        m = mujoco.MjModel.from_xml_string(env.edit_model_xml(gzip.open(f, "rt").read())); g[f] = 1e3 * float(m.body("obj_main").mass[0])
json.dump(dict(robocasa=robocasa.__file__, recordings=len(fs), with_inertiagrouprange=sum(T.values()), mug_g=g), open(sys.argv[1], "w"), indent=1)
print(len(fs), "recordings,", sum(T.values()), "keep inertiagrouprange; compiled", len(g), "mugs:", " ".join(f"{v:.1f}" for v in g.values()), "g")

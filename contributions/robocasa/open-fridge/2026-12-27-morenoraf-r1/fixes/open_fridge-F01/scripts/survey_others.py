"""survey_others.py OUT.jsonl: (PYTHONPATH=<export>) compiled mass of every door of the other appliances' model files, collision solids only."""
import glob, json, os, sys
import mujoco, numpy as np
import robocasa
from robocasa.models.fixtures.fixture import Fixture
out = []
root = os.path.join(os.path.dirname(robocasa.__file__), "models/assets/fixtures")
for cat in ("microwaves", "ovens", "dishwashers", "toaster_ovens", "stoves"):
    for f in sorted(glob.glob(f"{root}/{cat}/*/model.xml")):
        try:
            fx = Fixture(xml=f"fixtures/{cat}/" + f.split("/")[-2], name="x", duplicate_collision_geoms=False)
            for e in list(fx.actuator):
                fx.actuator.remove(e)
            m = mujoco.MjModel.from_xml_string(fx.get_xml().replace("<compiler ", '<compiler inertiagrouprange="0 0" ', 1))
        except Exception as e:
            print("SKIP", f, repr(e)[:150]); continue
        for j in range(m.njnt):
            if "door" in m.joint(j).name.lower():
                out.append(dict(cat=cat, model=f.split("/")[-2], joint=m.joint(j).name, mass=round(float(m.body_subtreemass[m.jnt_bodyid[j]]), 2)))
open(sys.argv[1], "w").write("\n".join(map(json.dumps, out)) + "\n")

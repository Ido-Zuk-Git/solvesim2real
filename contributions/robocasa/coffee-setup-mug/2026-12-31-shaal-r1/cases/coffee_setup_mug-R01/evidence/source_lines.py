"""source_lines.py OUT.txt: every line with 'density' in the code and assets that set the mug's mass, in the asset scripts of robocasa that
write such values, and the line of robosuite's base model that says which geom groups count for the mass (inertiagrouprange). No line is left out."""
import sys
R = "sim/robocasa/robocasa/"
O = R + "models/objects/"
FILES = [O + "kitchen_object_utils.py", O + "objects.py", O + "kitchen_objects.py",
         R + "utils/model_zoo/mjcf_gen_utils.py", R + "utils/model_zoo/mjcf_obj.py", R + "scripts/asset_scripts/generate_mesh_coacd.py",
         *(f"sim/assets/objects/objaverse/mug/mug_{n}/model.xml" for n in (4, 5, 7, 8, 9))]
out = []
for f, word in [(f, "density") for f in FILES] + [("sim/robosuite/robosuite/models/assets/base.xml", "inertiagrouprange")]:
    hits = [f"{f}:{i}:{l.rstrip()}" for i, l in enumerate(open(f), 1) if word in l]
    out += hits or [f"{f}: no line with '{word}'"]
open(sys.argv[1], "w").write("\n".join(out) + "\n")

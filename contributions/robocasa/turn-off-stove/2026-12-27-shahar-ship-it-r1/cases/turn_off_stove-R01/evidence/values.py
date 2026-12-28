"""values.py: friction, armature and frictionloss of every burner/oven knob in the 50 stove and stovetop models."""
import glob, xml.etree.ElementTree as ET
from collections import Counter
A = "sim/robocasa/robocasa/models/assets/fixtures/"; n = 0; c = Counter()
for f in sorted(glob.glob(A + "stove*/*/model.xml")):
    n += 1; kind = f.split("/")[-3]
    for b in ET.parse(f).getroot().iter("body"):
        j = b.find("joint")
        if j is None or "knob_" not in (j.get("name") or ""): continue
        c[kind, "joint armature", j.get("armature")] += 1; c[kind, "joint frictionloss", j.get("frictionloss")] += 1
        for g in b.findall("geom"):
            if g.get("class") == "collision": c[kind, "collision geom friction", g.get("friction")] += 1
print(n, "models"); [print(*k, "x", v) for k, v in sorted(c.items())]

"""all_sinks.py OUT.json: the joint values of the lever in every sink model of RoboCasa (reads the XML files only)."""
import sys, json, glob, collections
import xml.etree.ElementTree as ET
c = collections.Counter(); n = 0
for f in sorted(glob.glob("sim/robocasa/robocasa/models/assets/fixtures/sinks/*/model.xml")):
    n += 1
    for j in ET.parse(f).getroot().iter("joint"):
        if j.get("name") in ("handle_joint", "handle_temp_joint"): c[" ".join([j.get("name"), *(f"{k}={j.get(k)}" for k in ("range", "armature", "frictionloss", "damping", "solimpfriction"))])] += 1
json.dump({"sink_models": n, "joints": c}, open(sys.argv[1], "w"), indent=1); print(n, *c.items(), sep="\n")

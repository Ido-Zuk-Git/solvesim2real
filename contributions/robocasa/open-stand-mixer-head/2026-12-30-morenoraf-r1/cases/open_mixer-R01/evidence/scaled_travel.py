"""scaled_travel.py OUT.json: button travel of every mixer at the size RoboCasa gives it, and how the correction classifies it (slide of at most 10 mm: push button).
Run with PYTHONPATH=<export of a run.json>:<its companions[0].export>."""
import json, sys, glob, re
import numpy as np, yaml, robocasa, os
import xml.etree.ElementTree as ET
from robocasa.models.fixtures.stand_mixer import StandMixer
reg = yaml.safe_load(open(os.path.join(robocasa.__path__[0], "models/assets/fixtures/fixture_registry/stand_mixer.yaml")))
out = {}
for k, v in reg.items():
    if not k.startswith("StandMixer"): continue
    cfg = {**reg["default"], **v}; size = cfg.pop("size"); cfg.pop("mirror_placement", None)
    f = StandMixer(xml=cfg["xml"], name="stand_mixer", size=size)
    j = next(e for e in f.root.iter("joint") if (e.get("name") or "").endswith("button_head_lock_joint"))
    r = float(j.get("range").split()[1])
    out[k] = dict(type=j.get("type"), range=r, held_by_correction=j.get("type") == "slide" and r <= 0.01)
out = dict(models=out, held=sorted(k for k, v in out.items() if v["held_by_correction"]), left_free=sorted(k for k, v in out.items() if not v["held_by_correction"]))
json.dump(out, open(sys.argv[1], "w"), indent=1); print(len(out["held"]), "held; left free:", out["left_free"]); print({k: (v["type"], round(v["range"], 5)) for k, v in out["models"].items()})

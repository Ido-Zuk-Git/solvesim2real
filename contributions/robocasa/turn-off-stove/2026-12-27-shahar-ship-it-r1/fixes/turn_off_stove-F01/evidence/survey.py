#!/usr/bin/env python3
"""survey.py ASSETS OUT.md: collision geoms with sliding friction above 2, and joints with large armature (and every knob joint), in the downloaded models."""
import collections, pathlib, re, sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
SIDE = r"_?(front|rear|left|right|center|\d+)"


def read(a):
    f, kind = a
    fr, arm = collections.Counter(), collections.Counter()
    s = open(f, errors="ignore").read()
    try:
        wb = ET.fromstring(s).find("worldbody")
    except ET.ParseError:
        return kind, 0, fr, arm
    for b in (wb.iter("body") if wb is not None else ()):
        for g in b.findall("geom"):
            if g.get("class") == "visual" or g.get("contype") == "0":
                continue
            v = (g.get("friction") or "1").split()
            if float(v[0]) > 2:
                fr[(" ".join(v), re.sub(SIDE, "", b.get("name", "?")))] += 1
        for j in b.findall("joint"):
            x = float(j.get("armature", 0))
            if x > 0.01 or "knob" in j.get("name", ""):
                arm[(f"armature {x:g}, damping {j.get('damping')}, frictionloss {j.get('frictionloss')}", re.sub(SIDE, "", j.get("name", "?")))] += 1
    return kind, 1, fr, arm


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1])
    jobs = [(str(f), "/".join(f.relative_to(root).parts[:2])) for d in ("fixtures", "objects") for f in root.glob(d + "/**/*.xml")]
    n, fr, arm = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    with ProcessPoolExecutor(4) as p:
        for k, c, a, b in p.map(read, jobs, chunksize=50):
            n[k] += c; fr[k] += a; arm[k] += b
    with open(sys.argv[2], "w") as out:
        for title, t in (("collision geoms with sliding friction above 2", fr), ("joints with armature above 0.01, and every knob joint", arm)):
            print(f"## {title}: folder (models) | values | body or joint | count", file=out)
            for k in sorted(t):
                for v, c in t[k].most_common(15):
                    print(f"- {k} ({n[k]}) | {v[0]} | {v[1]} | {c}", file=out)
        print("models read:", sum(n.values()), file=out)

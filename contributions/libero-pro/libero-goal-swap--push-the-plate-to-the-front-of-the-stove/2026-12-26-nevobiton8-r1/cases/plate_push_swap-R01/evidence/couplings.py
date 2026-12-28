"""couplings.py GRIPPER_DIR --out FILE.md : for every gripper model, how many joints have a drive of their own and what each equality ties.
"Drives tied": an equality (directly, or through other equalities) connects joints that belong to different drives, or two joints of one shared drive."""
import argparse, xml.etree.ElementTree as ET
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--out", required=True); a = ap.parse_args(); rows = []
for p in sorted(Path(a.dir).glob("*.xml")):
    r = ET.parse(p).getroot(); ten = {t.get("name"): [j.get("joint") for j in t] for s in r.findall("tendon") for t in s if t.tag == "fixed"}
    drv = [ten[x.get("tendon")] if x.get("tendon") else [x.get("joint")] if x.get("joint") else [] for s in r.findall("actuator") for x in s]
    ties = [(ten[e.get("tendon1")] if e.tag == "tendon" else [e.get("joint1"), e.get("joint2")] if e.tag == "joint" else [e.get("body1"), e.get("body2")], e.tag) for s in r.findall("equality") for e in s]
    comp = {}; find = lambda j: j if comp.setdefault(j, j) == j else find(comp[j])
    for js, kind in ties:
        if kind != "connect":
            for j in js[1:]: comp[find(js[0])] = find(j)
    moved = [j for d in drv for j in d]; roots = [find(j) for j in moved]
    tied = "no driven joint" if not moved else "one driven joint" if len(moved) < 2 else "yes" if len(set(roots)) == 1 else "no" if len(set(roots)) == len(roots) else "some"
    rows.append(f"| {p.name} | {len(drv)} | {'; '.join(' + '.join(d) or 'no joint' for d in drv) if len(drv) < 5 else 'one per joint'} | {'; '.join(' with '.join(js) + (' (loop closure)' if k == 'connect' else '') for js, k in ties) or 'none'} | {tied} |")
Path(a.out).write_text("# What the equality constraints of robosuite's gripper models tie\n\n| model file | drives | joint(s) moved by each drive | tied by an equality | driven joints tied to each other |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n"); print(Path(a.out).read_text())

"""Which of robocasa's fixture model files give a joint a spring (stiffness) or dry friction (frictionloss).  usage: fixture_joints.py OUT.md"""
import re, sys
from pathlib import Path
root = next(Path("sim/.exports").glob("robocasa-*")) / "robocasa/models/assets/fixtures"
rows = ["| fixture folder | model files with a hinge or slide joint | with stiffness > 0 | with frictionloss > 0 |", "|---|---|---|---|"]
for k in ("ovens", "fridges", "dishwashers", "microwaves", "cabinets"):
    n = s = f = 0
    for p in sorted((root / k).rglob("*.xml")):
        j = [x for x in re.findall(r"<joint\b[^>]*>", re.sub(r"(?s)<!--.*?-->", "", p.read_text(errors="ignore")))]
        if not j: continue
        n += 1; s += any(float(v) > 0 for x in j for v in re.findall(r'stiffness="([^"]+)"', x)); f += any(float(v) > 0 for x in j for v in re.findall(r'frictionloss="([^"]+)"', x))
    rows.append(f"| {k} | {n} | {s} | {f} |")
Path(sys.argv[1]).write_text("\n".join(rows) + "\n"); print("\n".join(rows))

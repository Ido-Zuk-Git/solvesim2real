"""first36.py OUT.json FORCES.json ...: pull of the hand (N) while the drawer goes from 0.5 to 36 mm open (after 8.3 s of seed 14), per run."""
import json, sys
out = {}
for f in sys.argv[2:]:
    R = json.load(open(f)); t = R["rows"]; k = max(range(len(t)), key=lambda i: t[i]["opening"]); s = [x for i, x in enumerate(t) if .5 < x["opening"] < 36 and i <= k and x["t"] > 8.3]
    out[f.split("/")[-1]] = dict(max_opening_mm=round(R["max_opening_mm"], 1), samples=len(s), mean_pull_N=round(sum(x["pull"] for x in s) / len(s), 2) if s else None, max_pull_N=max((x["pull"] for x in s), default=None),
        both_fingers=sum(x["normal1"] > .1 and x["normal2"] > .1 for x in s))
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=1))

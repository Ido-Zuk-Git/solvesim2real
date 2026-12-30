"""The flip test's runs read again at other thresholds: nuts fastened at the end per seed and side.  usage: thresholds.py FLIPDIR"""
import json, sys, glob, re
T = {}
for f in glob.glob(sys.argv[1] + "/*/*/seed*_0/run.json"):
    side, s = re.search(r"/([^/]+)/seed(\d+)_0/run.json", f).groups(); r = json.load(open(f)); T.setdefault(int(s), {})[side] = (r["scene_metrics"]["nuts_fastened"], r["scene_metrics"]["success"], len(r["physx_errors"]))
S = ["as_is", "fix", "harmless1", "harmless2"]; print("| seed | " + " | ".join(S) + " |  (nuts fastened; * = full success of the benchmark)\n|---|---|---|---|---|")
for s in sorted(T): print(f"| {s} | " + " | ".join(f"{T[s][x][0]}{'*' if T[s][x][1] else ''}{' PHYSX ERROR' if T[s][x][2] else ''}" if x in T[s] else "-" for x in S) + " |")
for name, ok in (("at least 1 nut", lambda v: v[0] >= 1), ("at least 2 nuts", lambda v: v[0] >= 2), ("at least 3 nuts", lambda v: v[0] >= 3), ("full success", lambda v: v[1] == 1)):
    o = [f"{x} {sum(ok(T[s]['as_is']) and not ok(T[s][x]) for s in T if x in T[s] and 'as_is' in T[s])} down, {sum(ok(T[s][x]) and not ok(T[s]['as_is']) for s in T if x in T[s] and 'as_is' in T[s])} up of {sum(x in T[s] and 'as_is' in T[s] for s in T)}" for x in S[1:]]
    print(f"{name}: as is {sum(ok(T[s]['as_is']) for s in T if 'as_is' in T[s])} pass; flips: " + "; ".join(o))

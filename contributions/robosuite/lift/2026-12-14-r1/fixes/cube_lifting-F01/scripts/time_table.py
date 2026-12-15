"""Summary of time_settings.sh runs: per config, median (quartiles) of process_s, loop_s, hold_s, approach_lift_s and
peak_rss_mb; difference of medians vs the reference config and the paired median (same repetition) in %.
usage: python3 time_table.py OUTDIR REFNAME [REFNAME2:CFG,CFG ...]
  every config is compared with REFNAME, except those listed after REFNAME2: (compared with REFNAME2)."""
import collections
import glob
import json
import os
import re
import sys

import numpy as np

out, ref = sys.argv[1], sys.argv[2]
refs = {}
for spec in sys.argv[3:]:
    r2, cfgs = spec.split(":")
    for c in cfgs.split(","):
        refs[c] = r2
runs = collections.defaultdict(dict)
for f in glob.glob(os.path.join(out, "*_r*.json")):
    mt = re.match(r"(.*)_r(\d+)\.json$", os.path.basename(f))
    runs[mt.group(1)][int(mt.group(2))] = json.load(open(f))
Q = ["process_s", "loop_s", "hold_s", "approach_lift_s", "peak_rss_mb"]
print("| config | quantity | n | median (quartiles) | vs %s medians | paired median | hold_rot_deg | state hashes |" % ref)
print("|---|---|---|---|---|---|---|---|")
for name in sorted(runs, key=lambda n: (n != ref, n)):
    rr = refs.get(name, ref)
    R, X = runs[rr], runs[name]
    for q in Q:
        x = np.array([X[k][q] for k in sorted(X) if q in X[k]])
        if not len(x):
            continue
        r = np.array([R[k][q] for k in sorted(R) if q in R[k]])
        paired = [X[k][q] / R[k][q] - 1 for k in sorted(X) if k in R and q in R[k]]
        rot = sorted({round(X[k].get("hold_rot_deg", float("nan")), 4) for k in X})
        hashes = len({X[k]["state_hash"] for k in X})
        print("| %s | %s | %d | %.3f (%.3f-%.3f) | %+.1f %% (vs %s) | %+.1f %% | %s | %d distinct |" % (
            name, q, len(x), np.median(x), *np.percentile(x, [25, 75]), (np.median(x) / np.median(r) - 1) * 100, rr,
            np.median(paired) * 100, rot, hashes))
fails = os.path.join(out, "failures.txt")
if os.path.exists(fails):
    print("\nfailures:", open(fails).read())

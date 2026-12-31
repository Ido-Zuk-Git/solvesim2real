"""squeeze_table.py SWEEP.jsonl...: per setting, squeeze (contact force of finger 1 / finger 2, N, median 0.2-0.33 s after closing) and
the seeds whose grasp (held by the assist 1.4 s after closing) differs from as is. Data: sweep4.py, first 2.4 s of seeds 0-11."""
import json, sys
R = {}
for f in sys.argv[1:]:
    for d in map(json.loads, open(f)): R[d["config"]] = {r["seed"]: r for r in d["res"]}
A = R["asis"]; S = (1, 3, 9, 0, 4, 6)
print("| setting | " + " | ".join(f"seed {s}" for s in S) + " | held of 12 | seeds that differ |\n|" + "---|" * (len(S) + 3))
for n, r in R.items():
    print(f"| {n} | " + " | ".join("{:.0f} / {:.0f}".format(*r[s]["F"]) for s in S) + f" | {sum(x['held'] for x in r.values())} | " + (", ".join(str(s) for s in r if r[s]["held"] != A[s]["held"]) or "none") + " |")

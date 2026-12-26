"""variants.py OUT.md FLIPDIR VARDIR : results of every variant against the runs as is (seeds 0-19, two placements)."""
import json, sys
from pathlib import Path
out, fl, var = sys.argv[1:4]
S = [(p, s) for p in ("demo", "reset") for s in range(20)]
ok = lambda f: json.loads(Path(f).read_text())["scene_metrics"]["success"] >= 1
lab = {"demo": "scene", "reset": "reset"}
side = lambda x: {(p, s): ok(f"{fl}/{lab[p]}/{x}/seed{s}_0/run.json") for p, s in S}
A = side("as_is"); D = side("fix")
rows = [("as is", "0.3 / 0.05", A), ("corrected (demo.diff)", "0.005 / 0.005", D)]
name = {"nut_only": "0.005 / 0.05", "pads_only": "0.3 / 0.005", "keep_pad": "0.3 m at the pads only", "keep_peg": "0.3 m at the peg only",
        "tw_0": "0 / 0", "tw_0.002": "0.002 / 0.002", "tw_0.01": "0.01 / 0.01", "tw_0.02": "0.02 / 0.02", "tw_0.05": "0.05 / 0.05", "tw_0.1": "0.1 / 0.1"}
for v, n in name.items():
    if not (Path(var) / v).is_dir(): continue
    rows.append((v, n, {(p, s): ok(f"{var}/{v}/{p}-{s}/run.json") for p, s in S if Path(f"{var}/{v}/{p}-{s}/run.json").is_file()}))
L = ["| variant | twisting coefficient nut / pads (m) | successes | results that differ from as is | from corrected | shared with the correction | episodes that differ from as is |", "|---|---|---|---|---|---|---|"]
for v, n, r in rows:
    ch = [k for k in r if r[k] != A[k]]; sh = sum(D[k] != A[k] for k in ch)
    L.append(f"| {v} | {n} | {sum(r.values())} of {len(r)} | {sum(r[k] != A[k] for k in r)} | {sum(r[k] != D[k] for k in r)} | {sh} | {', '.join(f'{p} {s}' for p, s in ch) or 'none'} |")
Path(out).write_text("\n".join(L) + "\n"); print("\n".join(L))

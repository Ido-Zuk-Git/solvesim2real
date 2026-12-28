"""envs_compare.py RUNS OUT.md: each environment without and with the fix (folders RUNS/<env>-<seed>/{without,with} of env.py):
which model values differ (they must all belong to knobs), and how the runs differ."""
import json, pathlib, sys
import numpy as np
rows = ["| environment | seed | knobs in the kitchen | model values that differ, not on knobs | knob values that differ | largest difference of any other joint position after the run | knob moved untouched, without / with (deg) | solver warnings without / with | identical |", "|" + "---|" * 9]
for p in sorted(pathlib.Path(sys.argv[1]).glob("*/with")):
    a, b = (np.load(p.parent / s / "state.npz") for s in ("without", "with")); ra, rb = (json.loads((p.parent / s / "run.json").read_text()) for s in ("without", "with"))
    out = 0; on = []
    for k in a.files:
        if k in ("Q", "nk", "names", "kdof", "kbody", "geom_bodyid", "geom_contype"): continue
        x, y = a[k], b[k]
        if x.shape != y.shape: out += 1; continue
        i = np.nonzero((x != y).reshape(len(x), -1).any(1))[0]
        ok = np.isin(i, a["kdof"]) if k.startswith("dof") else np.isin(a["geom_bodyid"][i], a["kbody"]) if k.startswith("geom") else np.zeros(len(i), bool)
        out += int((~ok).sum())
        if len(i): on.append(f"{k} {int(ok.sum())}")
    dq = np.abs(a["Q"] - b["Q"])[:, a["nk"]].max()
    rows.append(f"| {ra['env']} | {ra['seed']} | {ra['knobs']} | {out} | {', '.join(on) or 'none'} | {dq:.1e} | {ra['knob_moved_max_deg']:.3f} / {rb['knob_moved_max_deg']:.3f} | {ra['warnings'] or 'none'} / {rb['warnings'] or 'none'} | {'yes' if ra['state_hash'] == rb['state_hash'] else 'no'} |")
pathlib.Path(sys.argv[2]).write_text("\n".join(rows) + "\n"); print("\n".join(rows))

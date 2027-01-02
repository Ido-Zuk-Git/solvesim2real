"""survey_compare.py DIR_AS_IS DIR_FIX OUT.md: where the two versions differ, and what the arms do after passing a limit."""
import glob, os, sys
import numpy as np
a, b, out = sys.argv[1:]
rows = ["| case | first past a limit (s): joint | states equal | arm motion after it, as is -> fix (rad) | time past a limit, as is -> fix (s) | solver warnings as is -> fix |", "|---|---|---|---|---|---|"]
bad = 0
for f in sorted(glob.glob(a + "/*.npz")):
    n = os.path.basename(f)[:-4]
    if not os.path.exists(f"{b}/{n}.npz"):
        rows.append(f"| {n} | missing with the fix |"); bad += 1; continue
    x, y = np.load(f), np.load(f"{b}/{n}.npz")
    same = (x["Q"] == y["Q"]).all(1) & (x["V"] == y["V"]).all(1)
    k = int(x["first"]); d = -1 if same.all() else int((~same).argmin() if False else np.argmin(same))
    applies = bool(y["stops"].any())
    dt = 0.002
    if k < 0:
        rows.append(f"| {n} | never | {'all' if d < 0 else f'NO, differ at {d*dt:.3f}'} | | | {int(x['warn'].sum())} -> {int(y['warn'].sum())} |")
        bad += d >= 0
        continue
    j = str(x["names"][x["past"][k].argmax()])
    mv = [float(np.abs(z["Q"][k:, z["adr"]] - z["Q"][k, z["adr"]]).max()) for z in (x, y)]
    pt = [float(z["past"].any(1).sum() * dt) for z in (x, y)]
    ok = (d < 0) if not applies else (d < 0 or d > k)
    bad += not ok
    rows.append(f"| {n} | {k*dt:.3f}: {j} | {'all' if d < 0 else f'until {d*dt:.3f} s'}{'' if ok else ' WRONG'} | {mv[0]:.3f} -> {mv[1]:.4f} | {pt[0]:.2f} -> {pt[1]:.2f} | {int(x['warn'].sum())} -> {int(y['warn'].sum())} |")
rows.append(f"\n{len(rows)-2} cases, {bad} against expectation (a difference before the first crossing, or on a robot the stop does not apply to)")
open(out, "w").write("\n".join(rows) + "\n"); print("\n".join(rows))

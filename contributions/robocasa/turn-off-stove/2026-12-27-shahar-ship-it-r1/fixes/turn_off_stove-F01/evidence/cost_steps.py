"""cost_steps.py COSTDIR: the scene's runs of cost.py again, episode length and wall time per simulated second (an episode ends when the burner is off)."""
import json, pathlib, statistics as st, sys
d = pathlib.Path(sys.argv[1]) / "runs/scene"; L, W, R = [], [], []
for p in sorted(d.glob("without*")):
    q = d / p.name.replace("without", "with")
    if not (q / "run.json").is_file(): continue
    a, b = (json.loads((x / "run.json").read_text()) for x in (p, q)); la, lb = a["scene_metrics"]["duration_s"], b["scene_metrics"]["duration_s"]
    L.append(lb / la); W.append(b["wall_s"] / a["wall_s"]); R.append((b["wall_s"] / lb) / (a["wall_s"] / la))
same = [w for w, l in zip(W, L) if abs(l - 1) < 1e-9]; pct = lambda x: f"{100 * (st.median(x) - 1):+.1f} %"
print(f"{len(L)} pairs: episode length {pct(L)} (max {100 * (max(L) - 1):+.0f} %), wall time {pct(W)}, wall time per simulated second {pct(R)}; "
      f"{len(same)} pairs with equal episode length: wall time {pct(same) if same else 'none'}")

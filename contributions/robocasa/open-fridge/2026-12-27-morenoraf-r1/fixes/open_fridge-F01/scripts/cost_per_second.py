"""cost_per_second.py COST_DIR OUT.md: the runs of cost.py again (no new runs): for the scene's environments, wall time split into episode length and time per simulated second."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, "pjl"); from cost import interval; import statistics as st
d = Path(sys.argv[1]); L = ["| environment | pairs | wall time | simulated length | wall time per simulated second (98 % interval of the median) |", "|---|---|---|---|---|"]
for env in ("scene", "french"):
    W, E = [], []
    for i in range(1000):
        a, b = (d / "runs" / env / f"{s}{i}" / "run.json" for s in ("without", "with"))
        if not b.is_file() or not a.is_file(): break
        a, b = json.loads(a.read_text()), json.loads(b.read_text())
        W.append(math.log(b["wall_s"] / a["wall_s"])); E.append(math.log(b["scene_metrics"]["episode_s"] / a["scene_metrics"]["episode_s"]))
    P = [w - e for w, e in zip(W, E)]; pc = lambda x: f"{100 * (math.exp(x) - 1):+.1f} %"; lo, hi = interval(P)
    L.append(f"| {env} | {len(W)} | {pc(st.median(W))} | {pc(st.mean(E))} (mean; {sum(e > .001 for e in E)} pairs longer) | {pc(st.median(P))} ({pc(lo)} to {pc(hi)}) |")
Path(sys.argv[2]).write_text("\n".join(L) + "\n"); print("\n".join(L))

"""scene_table.py FIX.diff DEMO.diff --out F.md [--extra DIR]: the scene's swap seeds 0-49 from the kept runs (pjl/cache/runs) and DIR's run.json:
as is against the fix (metrics), and the fix against the case's demo correction (state hashes)"""
import argparse, glob, hashlib, json, statistics as st
p = argparse.ArgumentParser(); p.add_argument("fix"); p.add_argument("demo"); p.add_argument("--out", required=True); p.add_argument("--extra"); a = p.parse_args()
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest(); want = {None: "as is", sha(a.fix): "fix", sha(a.demo): "demo"}; R = {"as is": {}, "fix": {}, "demo": {}}
for f in glob.glob("pjl/cache/runs/*.json") + (glob.glob(a.extra + "/**/run.json", recursive=True) if a.extra else []):
    d = json.load(open(f)); d = d.get("run", d); m = d.get("scene_metrics") or {}
    if d.get("base_sha256") is None and m.get("variant") == "swap" and d.get("diff_sha256") in want: R[want[d["diff_sha256"]]][d["seed"]] = d
A, X, D = R["as is"], R["fix"], R["demo"]; S = sorted(set(A) & set(X)); ok = lambda d: d["scene_metrics"]["success"] >= 1; o = []
o.append(f"seeds with both versions: {len(S)}; successes as is {sum(ok(A[s]) for s in S)}, with the fix {sum(ok(X[s]) for s in S)}")
o.append(f"failure to success: {[s for s in S if ok(X[s]) and not ok(A[s])]}; success to failure: {[s for s in S if ok(A[s]) and not ok(X[s])]}")
K = sorted(set(X) & set(D)); o.append(f"fix and demo correction bit-identical (state hash): {sum(X[s]['state_hash'] == D[s]['state_hash'] for s in K)} of {len(K)} seeds")
o += ["", "| metric, median (min to max) | as is | fix |", "|---|---|---|"]
for k in ("goal_distance_mm", "policy_steps", "retries", "plate_tilt_deg", "moved_mm_akita_black_bowl_1", "moved_mm_cream_cheese_1", "moved_mm_wine_bottle_1", "plate_first_move_s"):
    f = lambda Z: (lambda v: f"{st.median(v):.1f} ({min(v):.1f} to {max(v):.1f})" if v else "-")([Z[s]["scene_metrics"][k] for s in S if Z[s]["scene_metrics"].get(k) is not None]); o.append(f"| {k} | {f(A)} | {f(X)} |")
open(a.out, "w").write("\n".join(o) + "\n"); print("\n".join(o))

"""compare_seeds.py BRANCH_DIR OUT.json: every scene seed on the fix branch against (a) the uncorrected baseline (sim/baseline-*.json gives its
hash, pjl/cache/runs its result) and (b) the kept runs of demo.diff (same values, other place): equal state hash?"""
import collections, glob, hashlib, json, sys
sha = hashlib.sha256(open("pjl/cases/turn_on_sink_faucet-R01/demo.diff", "rb").read()).hexdigest()
asis, demo = {}, {}
for f in glob.glob("pjl/cache/runs/*.json") + glob.glob("sim/uplift/**/run.json", recursive=True):
    try: d = json.load(open(f))
    except ValueError: continue
    if not isinstance(d, dict) or "scene_metrics" not in d or d.get("base_sha256"): continue
    k = (d.get("variant") or "scene", d["seed"])
    if d.get("diff_sha256") is None and d.get("matches_baseline"): asis[k] = d
    if d.get("diff_sha256") == sha: demo[k] = d
rows, c = [], collections.Counter()
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    d = json.load(open(f)); k = (d.get("variant") or "scene", d["seed"]); a = asis.get(k); m = demo.get(k); s = d["scene_metrics"]
    c["runs"] += 1; c["success with fix"] += s["success"]
    c["as is known"] += a is not None
    if a: x = a["scene_metrics"]["success"]; c["success as is"] += x; c[f"{'success' if x else 'failure'} to {'success' if s['success'] else 'failure'}"] += 1
    if m: c["demo.diff run kept"] += 1; c["bit-identical to demo.diff"] += m["state_hash"] == d["state_hash"]
    rows.append(dict(set=k[0], seed=k[1], as_is=a and a["scene_metrics"]["success"], fix=s["success"], angle_max=s["handle_angle_max_rad"], track_err_max_mm=s["track_err_max_mm"], steps=s["steps"], steps_as_is=a and a["scene_metrics"]["steps"], same_as_demo=m and m["state_hash"] == d["state_hash"]))
json.dump(dict(counts=c, rows=rows), open(sys.argv[2], "w"), indent=1); print(dict(c)); print("changed:", [(r["set"], r["seed"], r["as_is"], r["fix"]) for r in rows if r["as_is"] is not None and r["as_is"] != r["fix"]])
print("still failing:", [(r["set"], r["seed"], round(r["angle_max"], 3)) for r in rows if not r["fix"]])

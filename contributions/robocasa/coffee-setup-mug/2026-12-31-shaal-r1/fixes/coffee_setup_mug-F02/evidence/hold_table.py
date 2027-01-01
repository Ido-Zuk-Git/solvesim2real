"""hold_table.py DIR OUT.md: tables of hold_objects.sh. Per category the median over its models; then counts, and every model of the thin categories."""
import glob, json, sys
import numpy as np
D, out = sys.argv[1:3]; A = {}
for f in glob.glob(D + "/*.json"):
    t, c, rest = f.split("/")[-1][:-5].split("_", 2); o, s = rest.rsplit("_", 1); A[t, c, o, int(s)] = json.load(open(f))
cats = list(dict.fromkeys(k[2] for k in sorted(A, key=lambda k: k[2]))); L = []
sq = lambda r: float(np.mean(r["squeeze_N"])); deep = lambda r: max(0.0, r["deepest_mm"]); cols = [("asis", "lib"), ("fix", "lib"), ("asis", "f01"), ("fix", "f01")]
def good(o, s):  # the models that are gripped on both sides in every one of the four runs; a plan that misses the object says nothing
    return all((t, c, o, s) in A and A[t, c, o, s]["held"] for t, c in cols)
fm = lambda v: f"{np.median(v):.3g}"
L += ["Squeeze per side, deepest contact and slip after shaking; medians over the models that all four runs hold. lib: the library's masses; F01: the densities of coffee_setup_mug-F01.", "",
 "| category | models | mass g, lib / F01 | squeeze N, lib: as is -> fix | F01: as is -> fix | deepest mm, lib | F01 | slip mm, lib | F01 | pads touch, lib / F01 (fix) |", "|---|---|---|---|---|---|---|---|---|---|"]
for o in cats:
    S = sorted({k[3] for k in A if k[2] == o}); G = [s for s in S if good(o, s)]
    if not G: L.append(f"| {o} | 0 of {len(S)} | - | - | - | - | - | - | - | - |"); continue
    g = lambda t, c, f: fm([f(A[t, c, o, s]) for s in G]); pair = lambda c, f: f"{g('asis', c, f)} -> {g('fix', c, f)}"
    tch = lambda c: sum(A["fix", c, o, s]["padpad_N"] > 0 for s in G)
    L.append(f"| {o} | {len(G)} of {len(S)} | {g('fix','lib',lambda r:r['mass_g'])} / {g('fix','f01',lambda r:r['mass_g'])} | {pair('lib',sq)} | {pair('f01',sq)} | {pair('lib',deep)} | {pair('f01',deep)} | {pair('lib',lambda r:r['slip_shaken_mm'])} | {pair('f01',lambda r:r['slip_shaken_mm'])} | {tch('lib')} / {tch('f01')} |")
L += ["", "Counts over all models:", ""]
K = sorted({k[2:] for k in A})
for c in ("lib", "f01"):
    P = [(A["asis", c, *k], A["fix", c, *k], k) for k in K if ("asis", c, *k) in A and ("fix", c, *k) in A]
    L.append(f"- {c}: {len(P)} pairs; held as is {sum(a['held'] for a, b, k in P)}, with the fix {sum(b['held'] for a, b, k in P)}; held as is and lost with the fix: {[k for a, b, k in P if a['held'] and not b['held']] or 'none'}; lost as is and held with the fix: {[k for a, b, k in P if b['held'] and not a['held']] or 'none'}; solver warnings {sum(a['warnings'] + b['warnings'] for a, b, k in P)}; not finite {sum((not a['finite']) + (not b['finite']) for a, b, k in P)}; let go at the end as is {sum(a['released'] for a, b, k in P)}, fix {sum(b['released'] for a, b, k in P)}")
    H = [(a, b, k) for a, b, k in P if a["held"] and b["held"]]
    L.append(f"  of the {len(H)} held in both: squeeze falls in {[(k, round(sq(a), 1), round(sq(b), 1)) for a, b, k in H if sq(b) < sq(a) - .05] or 'none'}; deepest contact over 3 mm as is {sum(deep(a) > 3 for a, b, k in H)}, fix {sum(deep(b) > 3 for a, b, k in H)}; slip over 3 mm as is {sum(a['slip_shaken_mm'] > 3 for a, b, k in H)}, fix {sum(b['slip_shaken_mm'] > 3 for a, b, k in H)}; fingers less than 6 mm apart as is {sum(a['opening_mm'] < 6 for a, b, k in H)}, fix {sum(b['opening_mm'] < 6 for a, b, k in H)}; squeeze under 27 N with the fix {sum(sq(b) < 27 for a, b, k in H)}, under 15 N {sum(sq(b) < 15 for a, b, k in H)}; pads touch as is {sum(a['padpad_N'] > 0 for a, b, k in H)}, fix {sum(b['padpad_N'] > 0 for a, b, k in H)}")
L += ["", "Every run of the thin categories (opening: distance of the fingers, q1 - q2):", "", "| model | robocasa | robosuite | mass g | opening mm | squeeze N | motor N | deepest mm | slip still mm | slip shaken mm | held | pads touch N |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
thin = {k[2] for k in A if k[0] == "kp30000"}
for k in K:
    if k[0] not in thin: continue
    for t, c in cols + [("kp30000", "f01"), ("m892", "f01")]:
        r = A.get((t, c, *k))
        if r: L.append(f"| {r['model'].split('/')[-2]} ({k[1]}) | {c} | {t} | {r['mass_g']} | {r['opening_mm']} | {r['squeeze_N'][0]}, {r['squeeze_N'][1]} | {r['motor_N'][0]}, {r['motor_N'][1]} | {deep(r)} | {r['slip_still_mm']} | {r['slip_shaken_mm']} | {'yes' if r['held'] else 'no'} | {r['padpad_N']} |")
open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L[: L.index("Every run of the thin categories (opening: distance of the fingers, q1 - q2):")]))

"""grip_force.py OUT.md FLIPDIR GRIPDIR CSV_AS_IS CSV_AS_IS_7 : the test of grip_force.sh. FLIPDIR: flip test at the simulator's own force; GRIPDIR: output of grip_force.sh."""
import csv, json, sys
out, fl, gd, a4, a7 = sys.argv[1:6]
RM = .0113137; REAL = .0127328
def flips(f):
    d = json.load(open(f)); lab = {"scene": "demo", "reset": "reset"}
    return d["line"], {(lab[r["scene"]], r["seed"]) for r in d["results"] if r["as_is"] != r["fix"]}, sum(r["as_is"] for r in d["results"]), sum(r["fix"] for r in d["results"])
name = lambda S: ", ".join(f"{p} {s}" for p, s in sorted(S)) or "none"
base = flips(f"{fl}/flips.json")
L = ["| grip | successes as is / corrected | flip test | changed episodes | shared with the simulator's own force |", "|---|---|---|---|---|"]
for n, (line, S, a, c) in (("simulator's own (about 15 N)", base), ("30 N", flips(f"{gd}/flips30/flips.json")), ("70 N", flips(f"{gd}/flips70/flips.json"))):
    L.append(f"| {n} | {a} / {c} | {line} | {name(S)} | {len(S & base[1])} |")
L += ["", "U = pad torque / (2 N r_max), r_max = 11.31 mm; real tip: r_max = 12.73 mm. While the hand carries the nut (phase 1).", "",
      "| grip | seed | side | pad force, median (N) | largest U | at t (s) | with the real tip | time with a pad above 1 (s) | largest torque of both pads (N m) | force per pad for it at the ceiling (N) | turn in the grip, range (deg) |", "|" + "---|" * 11]
files = [("own", 4, "as is", a4), ("own", 7, "as is", a7)] + [(f"{f} N", s, x.replace("_", " "), f"{gd}/twist{f}_{x}_{s}.csv") for f in (30, 70) for s in (4, 7) for x in ("as_is", "corrected")]
for g, s, x, f in files:
    R = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(f))]; R = [r for r in R if r["phase"] == 1]
    u = lambda r: max(r["use1"], r["use2"]); q = max(R, key=u); N = sorted(r["N" + k] for r in R for k in "12"); M = max(abs(sum(r[a + k] for a in ("Ms", "Mt") for k in "12")) for r in R)
    L.append(f"| {g} | {s} | {x} | {N[len(N)//2]:.1f} | {u(q):.2f} | {q['t']:.2f} | {u(q)*RM/REAL:.2f} | {.002*sum(u(r) > 1 for r in R):.3f} | {M:.3f} | {M/(4*RM):.1f} | {min(r['nut_rot'] for r in R):.1f} to {max(r['nut_rot'] for r in R):.1f} |")
open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L))

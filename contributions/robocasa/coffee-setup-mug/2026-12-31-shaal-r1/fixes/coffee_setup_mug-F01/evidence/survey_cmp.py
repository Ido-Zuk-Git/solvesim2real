"""survey_cmp.py OUT.json RETURNED.json AFTER.json BEFORE.json: is the live mass and inertia of every model as in the returned version (exactly), and does it survive a restore? The same restore ratio for BEFORE."""
import json, statistics as st, sys
g = lambda f: {(m["cat"], m["reg"], m["model"]): m for m in json.load(open(f))["models"]}
O, A, B = (g(f) for f in sys.argv[2:5]); assert O.keys() == A.keys() == B.keys(), (len(O), len(A), len(B))
F = lambda x: [v for r in x for v in sorted(r)]  # sorted: MuJoCo may list the principal axes in another order (their orientation is in body_iquat)
rel = lambda a, b: max([abs(y / x - 1) for x, y in zip(F(a), F(b)) if x > 1e-12] or [0])
q = lambda D: sorted(d["mass_all"] / d["mass"] for d in D.values())
r = dict(models=len(A), live_equal_to_returned=sum(A[k]["mass"] == O[k]["mass"] and A[k]["inertia"] == O[k]["inertia"] and A[k]["density"] == O[k]["density"] for k in A),
    after=dict(restored_over_live_min=q(A)[0], restored_over_live_max=q(A)[-1], inertia_rel_err=max(rel(d["inertia"], d["inertia_all"]) for d in A.values())),
    before=dict(restored_over_live_min=q(B)[0], median=st.median(q(B)), restored_over_live_max=q(B)[-1]))
json.dump(r, open(sys.argv[1], "w"), indent=1); print(json.dumps(r))

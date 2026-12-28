"""seal_law.py SURVEY.jsonl [PRESSURE]: the seal as a pressure on the door's front (torque p w^2 h / 2): the p for which the median hinged door needs 25 N
at the handle, hinge friction included; the spread; and the two doors that Kapadia et al. 2019 measured (Tables 3 and 4, before the test)."""
import json, statistics as st, sys
S = [r for r in map(json.loads, open(sys.argv[1])) if r["joint"].endswith("door_joint") and not (r["fridge"] == "Refrigerator086" and r["joint"].startswith("freezer1"))]
H, D = [r for r in S if r["type"] == "hinge"], [r for r in S if r["type"] != "hinge"]
torque = lambda r, p: p * r["ext"][0] ** 2 * r["ext"][2] / 2
handle = lambda r, p: (torque(r, p) + r["friction"]) / r["arm"]
q = lambda v: f"{min(v):.1f} / {st.median(v):.1f} / {max(v):.1f}"
lo, hi = 0., 1000.
while hi - lo > .001:
    c = (lo + hi) / 2
    if st.median(handle(r, c) for r in H) < 25: lo = c
    else: hi = c
print("p for a 25 N median:", round(lo, 1), "Pa")
P = [2 * f * 4.448 / (h * .695) for h, f in ((1.276, 15.8), (1.276, 14.8), (.508, 6.0), (.508, 5.6))]
print("p that fits Kapadia's doors:", [round(x) for x in P], "Pa, mean", round(st.mean(P)))
for p in [float(x) for x in sys.argv[2:]] or [lo]:
    print(f"p = {p:g} Pa: {len(H)} hinged doors, N at the handle", q([handle(r, p) for r in H]), "| N at the latch edge", q([torque(r, p) / r["ext"][0] for r in H]), "| above 66.7 N at the edge:", sum(torque(r, p) / r["ext"][0] > 66.7 for r in H), "| torque N m", q([torque(r, p) for r in H]), f"| {len(D)} pull-out fronts, N", q([p * r["ext"][0] * r["ext"][2] + r["friction"] for r in D]), "| Kapadia's doors, N at the edge", [round(p * h * .695 / 2, 1) for h in (1.276, .508)])

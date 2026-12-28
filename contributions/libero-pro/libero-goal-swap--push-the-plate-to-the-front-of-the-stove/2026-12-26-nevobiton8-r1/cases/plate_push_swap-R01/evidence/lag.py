"""lag.py FINGERS.json --out FILE.json : from the logged series, h = horizontal distance from the hand's centre to the plate's centre, and the plate's displacement (mm)."""
import argparse, json, math
ap = argparse.ArgumentParser(); ap.add_argument("series"); ap.add_argument("--out", required=True); a = ap.parse_args(); out = {}
for k, v in json.load(open(a.series)).items():
    s = v["series"]; at = lambda t: min(range(len(s["phase_all_t"])), key=lambda i: abs(s["phase_all_t"][i] - t))
    h = lambda t: round(1e3 * math.dist(s["plate"][at(t)], s["ee"][at(t)]), 1); d = lambda key: round(1e3 * math.dist(s[key][at(3.6)], s[key][at(4.4)]), 1)
    out[k.rstrip("/").split("/")[-1]] = {"h_mm": {str(t): h(t) for t in (3.6, 4.4, 6.4)}, "plate_displacement_3.6_to_4.4_s_mm": d("plate"), "hand_displacement_3.6_to_4.4_s_mm": d("ee")}
json.dump(out, open(a.out, "w"), indent=1); print(json.dumps(out))

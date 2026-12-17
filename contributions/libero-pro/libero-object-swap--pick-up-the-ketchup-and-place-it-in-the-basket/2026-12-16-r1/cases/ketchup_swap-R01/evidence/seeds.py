"""Per-seed summary of as-is vs corrected runs.
Usage: python3 seeds.py SEEDS_DIR SEED0_AS_IS SEED0_CORRECTED OUT.csv
SEEDS_DIR holds as_is_sN/ and corrected_sN/ (each with run.json)."""
import glob, json, os, re, statistics, sys

d, a0, c0, out = sys.argv[1:5]
runs = {("as_is", 0): a0, ("corrected", 0): c0}
for p in glob.glob(os.path.join(d, "*_s*")):
    m = re.match(r"(as_is|corrected)_s(\d+)$", os.path.basename(p))
    if m:
        runs[(m.group(1), int(m.group(2)))] = p
seeds = sorted({s for _, s in runs})
rows = ["seed,success_as_is,success_corr,first_step_as_is,first_step_corr,dist_mm_as_is,dist_mm_corr,"
        "kx_as_is,kx_corr,ky_as_is,ky_corr,shift_mm"]
shifts = []
for s in seeds:
    if ("as_is", s) not in runs or ("corrected", s) not in runs:
        continue
    A = json.load(open(os.path.join(runs[("as_is", s)], "run.json")))["scene_metrics"]
    B = json.load(open(os.path.join(runs[("corrected", s)], "run.json")))["scene_metrics"]
    sh = 1000 * ((A["ketchup_x_m"] - B["ketchup_x_m"]) ** 2 + (A["ketchup_y_m"] - B["ketchup_y_m"]) ** 2) ** 0.5
    shifts.append(sh)
    rows.append("%d,%g,%g,%d,%d,%.1f,%.1f,%.4f,%.4f,%.4f,%.4f,%.1f" % (
        s, A["success"], B["success"], A["first_success_step"], B["first_success_step"],
        A["ketchup_to_basket_region_mm"], B["ketchup_to_basket_region_mm"],
        A["ketchup_x_m"], B["ketchup_x_m"], A["ketchup_y_m"], B["ketchup_y_m"], sh))
open(out, "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
print("n=%d final ketchup xy shift mm: min %.1f median %.1f max %.1f" % (
    len(shifts), min(shifts), statistics.median(shifts), max(shifts)))

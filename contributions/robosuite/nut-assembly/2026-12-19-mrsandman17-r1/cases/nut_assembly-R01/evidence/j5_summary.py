"""Summarise j5_stats_*.json. Usage: python3 j5_summary.py EVIDENCE_DIR OUT.txt"""
import json, os, sys, statistics as st
d, out = sys.argv[1], sys.argv[2]
lines = []
for name in ["as_is", "corrected", "armature_franka", "armature_franka_plus_limit", "pr878_inertials", "pr878_inertials_plus_limit"]:
    if not os.path.exists(f"{d}/j5_stats_{name}.json"): continue
    r = json.load(open(f"{d}/j5_stats_{name}.json"))
    if name.startswith("pr878"):
        su = [v["peak_abs_tau5_Nm"] for v in r.values() if v["t_peak_s"] < 0.5 and v["peak_abs_tau5_Nm"] > 12 + 1e-6]
        la = [v["t_peak_s"] for v in r.values() if v["peak_abs_tau5_Nm"] >= 79.999]
        lines.append(f"{name}: start-up peaks >12 Nm (t_peak<0.5 s) in {len(su)} seeds, {min(su, default=0):.1f}-{max(su, default=0):.1f} Nm; seeds at 80 Nm {len(la)}, t_peak {min(la, default=0):.1f}-{max(la, default=0):.1f} s")
    pk = [v["peak_abs_tau5_Nm"] for v in r.values()]; ov = [v["time_over_12_s"] for v in r.values()]
    ar = [v["peak_abs_armature_term_Nm"] for v in r.values()]; qa = [v["peak_abs_qacc5"] for v in r.values()]
    succ = sum(v["success"] for v in r.values()); nuts = sum(v["nuts_on_pegs"] for v in r.values())
    early = sum(1 for v in r.values() if v["t_peak_s"] < 0.01)
    v0 = list(r.values())[0]
    if "peak_abs_tau5_after_0p5s_Nm" in v0:
        pa = [v["peak_abs_tau5_after_0p5s_Nm"] for v in r.values()]; ta = [v["time_over_12_after_0p5s_s"] for v in r.values()]
        lines.append(f"{name} after t=0.5 s: peak|tau5| min/median/max {min(pa):.1f}/{st.median(pa):.1f}/{max(pa):.1f} Nm; seeds >12 Nm {sum(p>12 for p in pa)}; time>12Nm median {st.median(ta):.3f} s")
    lines.append(f"{name}: seeds {len(r)}, armature5 {list(r.values())[0]['armature5']}, ctrlrange5 {list(r.values())[0]['ctrlrange5']}; "
                 f"peak|tau5| min/median/max {min(pk):.1f}/{st.median(pk):.1f}/{max(pk):.1f} Nm; seeds with peak>12 Nm {sum(p>12+1e-6 for p in pk)}; "
                 f"time>12Nm min/median/max {min(ov):.3f}/{st.median(ov):.3f}/{max(ov):.3f} s; seeds at 80 Nm {sum(p>=79.999 for p in pk)}; peak at t<0.01 s in {early} seeds; "
                 f"peak|armature*qacc5| median/max {st.median(ar):.1f}/{max(ar):.1f} Nm; peak|qacc5| median/max {st.median(qa):.1f}/{max(qa):.1f} rad/s^2; success {succ}/{len(r)}, nuts {nuts}/{2*len(r)}")
open(out, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

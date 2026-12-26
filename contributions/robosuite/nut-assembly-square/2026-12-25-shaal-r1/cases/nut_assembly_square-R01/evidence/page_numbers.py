"""page_numbers.py OUT.md CSV_AS_IS CSV_CORRECTED [CSV_AS_IS CSV_CORRECTED ...] : the page's numbers, from the tables of twist.py."""
import csv, sys, math
L = []
for f in sys.argv[2:]:
    R = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(f))]; c = [r for r in R if r["phase"] == 1]
    j = min(R, key=lambda r: abs(r["t"] - 6.65)); rel = min(i for i, r in enumerate(R) if r["phase"] == 2)
    L.append(f"## {f.split('/')[-1]}")
    for k in "12":
        M = j[f"Ms{k}"] + j[f"Mt{k}"]
        L.append(f"- t = 6.65 s, pad {k}: N = {j['N'+k]:.2f} N, torque {M:+.3f} N m (sliding forces {j['Ms'+k]:+.3f}, twisting coefficient {j['Mt'+k]:+.3f}); limit 2 N r_max = {2*j['N'+k]*.0113137:.3f} N m; use {j['use'+k]:.2f}; real tip 17.5 x 18.5 mm (r = 12.73 mm): {abs(M)/(2*j['N'+k]*.01273):.2f}")
    L.append(f"- t = 6.65 s, both pads: {sum(j[a+k] for a in ('Ms','Mt') for k in '12'):.3f} N m of {2*(j['N1']+j['N2'])*.0113137:.3f} N m; torque of the peg {j['Mpeg']:.3f} N m; peg pushes with {j['Npeg']:.1f} N; rotation in the grip {j['nut_rot']:.1f} deg, tilt {j['tilt']:.1f} deg")
    L.append(f"- carry: largest use pad 1 {max(r['use1'] for r in c):.2f}, pad 2 {max(r['use2'] for r in c):.2f}; time with a pad above 1: {.002*sum(r['use1'] > 1 or r['use2'] > 1 for r in c):.3f} s; largest twisting torque of one peg contact {max(r['pegT'] for r in c):.3f} N m, largest torque/force {max(r['pegT_over_N_mm'] for r in c):.0f} mm")
    a = [r for r in c if 5.8 <= r["t"] <= 7.2]
    q = max(a, key=lambda r: max(r["use1"], r["use2"])); L.append(f"- 5.8-7.2 s: largest use {max(q['use1'], q['use2']):.2f} at t = {q['t']:.2f} s (pad 1: sliding {q['Ms1']:+.3f}, twisting {q['Mt1']:+.3f} N m; pad 2: {q['Ms2']:+.3f}, {q['Mt2']:+.3f}); time with a pad above 1: {.002*sum(r['use1'] > 1 or r['use2'] > 1 for r in a):.2f} s")
    L.append(f"- 5.8-7.2 s: rotation in the grip {min(r['nut_rot'] for r in a):.1f} to {max(r['nut_rot'] for r in a):.1f} deg; largest tilt {max(r['tilt'] for r in a):.1f} deg; at release ({R[rel]['t']:.2f} s): rotation {R[rel]['nut_rot']:.1f} deg, tilt {R[rel]['tilt']:.1f} deg, nut {math.hypot(R[rel]['dx'], R[rel]['dy']):.1f} mm from the peg's axis; at the end: height above the table {R[-1]['dz']+130:.1f} mm, {math.hypot(R[-1]['dx'], R[-1]['dy']):.1f} mm from the peg's axis, tilt {R[-1]['tilt']:.1f} deg")
open(sys.argv[1], "w").write("\n".join(L) + "\n"); print("\n".join(L))

"""Inline-SVG plots (CSS classes of explanation.html) from the case's evidence.
usage: plots.py CASEDIR OUTDIR  -> OUTDIR/fig_psi.svg, OUTDIR/fig_toggle.svg, OUTDIR/plot_values.json"""
import json, sys, os, numpy as np
case, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
def axes(W, H, L, R, T, B, x0, x1, y0, y1, xt, yt, xl, yl):
    X = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R); Y = lambda y: H - B - (y - y0) / (y1 - y0) * (H - T - B)
    s = [f'<line class="ax" x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}"/>', f'<line class="ax" x1="{L}" y1="{T}" x2="{L}" y2="{H-B}"/>']
    for v in xt: s += [f'<line class="ax" x1="{X(v):.1f}" y1="{H-B}" x2="{X(v):.1f}" y2="{H-B+5}"/>', f'<text class="up" x="{X(v):.1f}" y="{H-B+20}" text-anchor="middle">{v:g}</text>']
    for v in yt: s += [f'<line class="ax" x1="{L-5}" y1="{Y(v):.1f}" x2="{L}" y2="{Y(v):.1f}"/>', f'<text class="up" x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v:g}</text>']
    s.append(xl.format(x=(L + W - R) / 2, y=H - 4)); s.append(yl.format(x=14, y=(T + H - B) / 2))
    return s, X, Y
def line(X, Y, xs, ys, cls, extra=""):
    return f'<polyline class="{cls}" {extra} points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(xs, ys)) + '"/>'
vals = {}
# Figure: psi vs t, as is vs corrected
A = json.load(open(f"{case}/evidence/forces_as_is.json")); Cc = json.load(open(f"{case}/evidence/forces_corrected.json"))
W, H = 560, 300
s, X, Y = axes(W, H, 56, 150, 16, 46, 5.0, 14.0, 0, 35, [5, 6, 7, 8, 9, 10, 11, 12, 13, 14], [0, 10, 20, 30],
               '<text x="{x}" y="{y}" text-anchor="middle">t <tspan class="up">[s]</tspan></text>',
               '<text x="{x}" y="{y}" transform="rotate(-90 {x} {y})" text-anchor="middle">ψ <tspan class="up">[°]</tspan></text>')
for r, cls in ((A, "f"), (Cc, "ref")):
    pts = [(d["t"], d["psi_deg"]) for d in r if d["t"] >= 5.0]
    s.append(line(X, Y, [p[0] for p in pts], [p[1] for p in pts], cls, 'style="stroke-dasharray:none;stroke-width:2.5"' if cls == "f" else 'style="stroke-width:2.5"'))
    vals["psi_" + ("as_is" if r is A else "corrected")] = {str(round(d["t"], 2)): round(d["psi_deg"], 2) for d in r if round(d["t"], 2) in (5.7, 8.0, 8.85, 11.0, 13.8)}
for tv, lab in ((8.0, "lift"), (8.85, "hold")):
    s += [f'<line class="guide" x1="{X(tv):.1f}" y1="{Y(35):.1f}" x2="{X(tv):.1f}" y2="{Y(0):.1f}"/>', f'<text class="up" x="{X(tv)+3:.1f}" y="{Y(33):.1f}">{lab}</text>']
yA = [d["psi_deg"] for d in A if abs(d["t"] - 13.8) < 0.03][0]; yC = [d["psi_deg"] for d in Cc if abs(d["t"] - 13.8) < 0.03][0]
s += [f'<text class="up" x="{X(14)+6:.1f}" y="{Y(yA)+4:.1f}">as is</text>', f'<text class="up" x="{X(14)+6:.1f}" y="{Y(yC)+4:.1f}">corrected</text>',
      f'<text class="up" x="{X(14)+6:.1f}" y="{Y(yC)+20:.1f}">(noslip on)</text>']
open(f"{out}/fig_psi.svg", "w").write(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Misalignment psi against time t, as is and corrected">' + "\n".join(s) + "</svg>")
# Figure: same-state toggles
on = np.load(f"{case}/evidence/toggle_on.npz"); off = np.load(f"{case}/evidence/toggle_off.npz")
s, X, Y = axes(W, H, 56, 150, 16, 46, 9.0, 14.0, 0, 35, [9, 10, 11, 12, 13, 14], [0, 10, 20, 30],
               '<text x="{x}" y="{y}" text-anchor="middle">t <tspan class="up">[s]</tspan></text>',
               '<text x="{x}" y="{y}" transform="rotate(-90 {x} {y})" text-anchor="middle">ψ <tspan class="up">[°]</tspan></text>')
def ser(z, b):
    t = z[b + "_t"]; p = 180.0 - z[b + "_yaw"]; i = (t >= 9.0); return t[i][::10], p[i][::10]
labs = []
for z, b, cls, st, lab in ((on, "A", "f", "stroke-dasharray:none", "off throughout"), (on, "B", "f", "stroke-dasharray:6 4", "switched on at 10 s"),
                           (off, "A", "ref", "stroke-dasharray:none", "on throughout"), (off, "B", "ref", "", "switched off at 10 s")):
    t, p = ser(z, b); s.append(line(X, Y, t, p, cls, f'style="{st};stroke-width:2.5"')); labs.append((p[-1], lab, cls))
    vals[f"toggle_{'on' if z is on else 'off'}_{b}"] = {"psi_10": float(p[np.argmin(abs(t - 10))]), "psi_end": float(p[-1])}
s += [f'<line class="guide" x1="{X(10):.1f}" y1="{Y(35):.1f}" x2="{X(10):.1f}" y2="{Y(0):.1f}"/>', f'<text class="up" x="{X(10)+3:.1f}" y="{Y(33):.1f}">switch</text>']
labs.sort(key=lambda x: -x[0]); last = -1e9
for p, lab, cls in labs:
    yy = max(Y(p) + 4, last + 16); last = yy
    s.append(f'<text class="up" x="{X(14)+6:.1f}" y="{yy:.1f}">{lab}</text>')
open(f"{out}/fig_toggle.svg", "w").write(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Same-state toggles of noslip">' + "\n".join(s) + "</svg>")
json.dump(vals, open(f"{out}/plot_values.json", "w"), indent=1); print(json.dumps(vals))

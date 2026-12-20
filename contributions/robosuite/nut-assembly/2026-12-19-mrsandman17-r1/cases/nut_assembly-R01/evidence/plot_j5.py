"""Inline-SVG plots of joint 5 from the two seed-0 logs: torque tau_5(t) and angle q_5(t), 0-1 s.
Usage: $PY plot_j5.py AS_IS_RUN CORRECTED_RUN OUT_PREFIX   (writes OUT_PREFIX_tau.svg, OUT_PREFIX_q.svg, OUT_PREFIX.txt)"""
import sys
import numpy as np
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL
a, b = RL.Log(sys.argv[1]), RL.Log(sys.argv[2]); pre = sys.argv[3]
t = a.time; sel = t <= 1.0
W, H, L, R, T, B = 480, 300, 62, 14, 16, 46
def X(x): return L + x * (W - L - R)
def mk(ylo, yhi, series, ylab, hlines, yticks, fname):
    def Y(y): return T + (yhi - y) / (yhi - ylo) * (H - T - B)
    s = [f'<svg viewBox="0 0 {W} {H}" class="plot" xmlns="http://www.w3.org/2000/svg" role="img">']
    s.append(f'<path class="ax" d="M{L} {T} V{H-B} H{W-R}"/>')
    for yv in yticks:
        if not any(abs(yv - h[0]) < 0.1 * (yhi - ylo) for h in hlines): s.append(f'<path class="guide" d="M{L} {Y(yv):.1f} H{W-R}"/>')
        s.append(f'<text class="lab" x="{L-6}" y="{Y(yv)+5:.1f}" text-anchor="end">{yv:g}</text>')
    for xv in [0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        s.append(f'<text class="lab" x="{X(xv):.1f}" y="{H-B+20}" text-anchor="middle">{xv:g}</text>')
    s.append(f'<text class="lab" x="{(L+W-R)/2:.0f}" y="{H-6}" text-anchor="middle">t (s)</text>')
    s.append(f'<text class="lab" x="14" y="{(T+H-B)/2:.0f}" text-anchor="middle" transform="rotate(-90 14 {(T+H-B)/2:.0f})">{ylab}</text>')
    for yv, cls, lab, dy in hlines:
        s.append(f'<path class="{cls}" d="M{L} {Y(yv):.1f} H{W-R}"/>')
        s.append(f'<text class="p" x="{W-R-4}" y="{Y(yv)+dy:.1f}" text-anchor="end" font-size="15">{lab}</text>')
    for y, cls in series:
        pts = " ".join(f"{X(tt):.1f},{Y(yy):.1f}" for tt, yy in zip(t[sel][::2], y[sel][::2]))
        s.append(f'<polyline class="{cls}" points="{pts}"/>')
    s.append("</svg>"); open(fname, "w").write("\n".join(s))
tau_a, tau_b = a.actuator_force[:, 4], b.actuator_force[:, 4]
SB = lambda b, x: f'{b}<tspan baseline-shift="sub" style="font-size:70%">{x}</tspan>'
mk(-80, 20, [(tau_a, "vs"), (tau_b, "rs")], SB("τ", "5") + " (N·m)", [(-12, "pld", "−" + SB("τ", "max") + " = −12", 22), (12, "pld", "+" + SB("τ", "max") + " = +12", -10), (-80, "pld", "−" + SB("τ", "sim") + " = −80", -10)], [-80, -60, -40, -20, 0, 20], pre + "_tau.svg")
qa, qb = a.qpos[:, 4], b.qpos[:, 4]
mk(-0.3, 0.05, [(qa, "vs"), (qb, "rs")], SB("q", "5") + " (rad)", [], [-0.3, -0.2, -0.1, 0], pre + "_q.svg")
i05 = np.searchsorted(t, 0.5); i01 = np.searchsorted(t, 0.1)
txt = (f"seed 0, as is: tau5(t=0) {tau_a[0]:.2f} N m, min over 0-1 s {tau_a[sel].min():.2f}; corrected: tau5(t=0) {tau_b[0]:.2f}\n"
       f"q5 at 0.1 s: as is {qa[i01]:.4f}, corrected {qb[i01]:.4f} rad; at 0.5 s: as is {qa[i05]:.4f}, corrected {qb[i05]:.4f} rad\n"
       f"qvel5 min over 0-0.2 s: as is {a.qvel[t<=0.2,4].min():.3f}, corrected {b.qvel[t<=0.2,4].min():.3f} rad/s\n")
lim = np.abs(np.abs(tau_b) - 12.0) < 1e-6; spells = []; st = None
for k in np.where(sel)[0]:
    if lim[k] and st is None: st = t[k]
    if not lim[k] and st is not None: spells.append((round(float(st), 3), round(float(t[k - 1]), 3), float(tau_b[k - 1]))); st = None
txt += "corrected, 0-1 s: spells at the limit |tau5| = 12 N m (start, end, tau5): " + "; ".join(f"{x0:.3f}-{x1:.3f} s at {v:+.0f}" for x0, x1, v in spells) + "\n"
kb = a.names["key_bodies"]; e = kb.index("gripper0_right_eef"); sq = kb.index("SquareNut_main")
for tt in [0.5, 3.48, 5.86]:
    i = np.searchsorted(t, tt)
    txt += f"t={tt}: eef as is - corrected = {np.round((a.body_xpos[i,e]-b.body_xpos[i,e])*1e3,1).tolist()} mm; square nut z as is {a.body_xpos[i,sq,2]:.3f} m, corrected {b.body_xpos[i,sq,2]:.3f} m\n"
txt += f"square nut max z: as is {a.body_xpos[:,sq,2].max():.3f} m, corrected {b.body_xpos[:,sq,2].max():.3f} m\n"
open(pre + ".txt", "w").write(txt); print(txt)

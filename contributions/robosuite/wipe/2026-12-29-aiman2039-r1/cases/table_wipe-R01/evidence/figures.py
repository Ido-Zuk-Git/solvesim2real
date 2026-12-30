"""figures.py RUN_AS_IS RUN_CORRECTED SLIDE.csv OUTDIR: the drawings of explanation.html as SVG files, from the logs (run with $PY)."""
import sys
from pathlib import Path

sys.path.insert(0, "sim/tools/lib")
import numpy as np
import rlr_log

A, B = rlr_log.Log(sys.argv[1]), rlr_log.Log(sys.argv[2])
slide = np.genfromtxt(sys.argv[3], delimiter=",", names=True)
out = Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
b = A.names["key_bodies"].index("gripper0_right_wiping_gripper")


def text(x, y, s, cls="", size=17, anchor="start"):
    c = f' class="{cls}"' if cls else ""
    up = ";font-style:normal" if "up" in cls else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{c} style="font-size:{size}px{up}">{s}</text>'


def sub(a, i, rest=""):
    return f'{a}<tspan dy="5" style="font-size:15px;font-style:normal">{i}</tspan><tspan dy="-5">{rest}</tspan>'


def arrow(x0, y0, x1, y1, cls="f", dash=False):
    d = np.array([x1 - x0, y1 - y0], float)
    n = np.linalg.norm(d)
    u = d / n
    q = np.array([-u[1], u[0]])
    h = min(12.0, 0.6 * n)
    e = np.array([x1, y1]) - h * u
    pts = [np.array([x1, y1]), e + 5 * q, e - 5 * q]
    st = ' style="stroke-dasharray:6 4"' if dash else ""
    return (f'<line class="{cls}" x1="{x0:.1f}" y1="{y0:.1f}" x2="{e[0]:.1f}" y2="{e[1]:.1f}"{st}/>'
            f'<path class="{cls} head" d="M' + " L".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + ' Z"/>')


def svg(name, w, h, label, body):
    (out / name).write_text(f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">\n'
                            + "\n".join(body) + "\n</svg>\n")


# Figure 1, main view: the table from above, 0.5 unit = 1 mm, x up, y to the left (as in the video)
X = lambda y: 240 - 500 * y
Y = lambda x: 40 + 500 * (0.40 - x)
g = [f'<rect class="ground" x="{X(0.4):.0f}" y="{Y(0.4):.0f}" width="400" height="250"/>']
mk = A.mark_pos if A.mark_pos.ndim == 2 else A.mark_pos[0]
g.append('<g style="fill:var(--muted);opacity:.35">' + "".join(f'<circle cx="{X(q[1]):.1f}" cy="{Y(q[0]):.1f}" r="10"/>' for q in mk) + "</g>")
w = np.flatnonzero(A.phase == 1)[::50]
g.append('<polyline class="v" points="' + " ".join(f"{X(A.body_xpos[j, b, 1]):.1f},{Y(A.body_xpos[j, b, 0]):.1f}" for j in w) + '"/>')
pb = B.body_xpos[5000, b]
g.append(f'<rect class="body" x="{X(pb[1]) - 30:.1f}" y="{Y(pb[0]) - 12.5:.1f}" width="60" height="25" style="fill-opacity:.6"/>')
g += [text(44, 24, "table from above, 0.50 m × 0.80 m", "up", 15),
      text(X(pb[1]) - 36, Y(pb[0]) + 6, "pad", "up", 16, "end"),
      text(436, 262, "grey: the marks, n = 100", "up", 15, "end"), text(436, 281, "green: path of the pad, as is", "up", 15, "end"),
      arrow(70, 270, 70, 225, "ax"), text(78, 234, "x"), arrow(70, 270, 25 + 20, 270, "ax"), text(48, 262, "y", anchor="start")]


# insets (a), (b): the pad from the side at the stuck state, forces at 2 units per N
def inset(y0, title, D, dlabel, dval, limit, corrected):
    h = [f'<line class="guide" x1="0" y1="{y0}" x2="480" y2="{y0}"/>', text(8, y0 + 22, title, "up", 15)]
    top = y0 + 178
    h += [f'<rect class="ground" x="20" y="{top}" width="440" height="26"/>', f'<rect class="body" x="215" y="{top - 30}" width="50" height="30"/>']
    h += [arrow(240, top - 118, 240, top - 118 + 88 - 0, "f"), text(250, top - 100, "W = 47.0 N")]
    h += [arrow(265, top - 15, 265 + 2 * 29.2, top - 15, "f"), text(330, top - 10, "P = 29.2 N")]
    h += [arrow(215, top, 215 - max(2 * D, 9), top, "f"), text(20, top - 12, dlabel + dval)]
    h += [arrow(255, top + 93, 255, top + 0, "f"), text(265, top + 72, "N = 46.6 N " + '<tspan class="meas">◉</tspan>')]
    h += [text(20, top + 50, limit, "p", 17)]
    return h


g += inset(300, "(a) corrected, stuck: the friction balances P", 28.5, "D = 28.5 N ", '<tspan class="meas">◉</tspan>', sub("μ", "r", " = 0.95"), True)
g += [text(20, 300 + 178 + 74, sub("D", "max", " = 44.3 N"), "", 17)]
g += [arrow(410, 440, 455, 440, "ax"), text(458, 434, "x", anchor="middle"), arrow(410, 440, 410, 395, "ax"), text(418, 402, "z")]
g += inset(580, "(b) same push, friction as shipped: it cannot balance P", 1.4, sub("D", "sim", " = 1.40 N"), "", sub("μ", "sim", " = 0.03"), False)
g += [text(20, 580 + 178 + 74, sub("μ", "t", " = 0.03 (table)"), "p", 17), text(20, 580 + 178 + 98, sub("μ", "p", " = 0.001 (pad)"), "p", 17)]
# inset (c): the goal
g += [f'<line class="guide" x1="0" y1="872" x2="480" y2="872"/>', text(8, 894, "(c) the goal the controller pulls the pad to", "up", 15),
      '<circle cx="180" cy="925" r="5" style="fill:var(--fg)"/>', text(170, 930, "pad now", "up", 16, "end"),
      '<circle cx="250" cy="975" r="5" style="fill:none;stroke:var(--ref);stroke-width:2"/>', text(260, 994, "goal", "up", 16),
      '<line class="guide" x1="180" y1="925" x2="250" y2="925"/><line class="guide" x1="250" y1="925" x2="250" y2="975"/>',
      text(215, 918, "s = 7 mm", "p", 17, "middle"), text(260, 956, "p = 5 mm", "p", 17),
      '<circle class="pl" cx="400" cy="945" r="14"/><line class="pl" x1="400" y1="945" x2="400" y2="935"/><line class="pl" x1="400" y1="945" x2="407" y2="949"/>',
      text(424, 951, "t"),
      arrow(300, 915, 345, 915, "ax"), text(350, 920, "x")]
svg("map.svg", 480, 1010, "Scene map: table from above, forces on the pad with real and with simulated friction, controller goal", g)


# plots
def axes(xt, yt, fx, fy, xl, yl):
    p = [f'<line class="ax" x1="60" y1="290" x2="466" y2="290"/>', '<line class="ax" x1="60" y1="290" x2="60" y2="34"/>']
    for v in xt:
        p += [f'<line class="ax" x1="{fx(v):.1f}" y1="290" x2="{fx(v):.1f}" y2="296"/>', text(fx(v), 314, f"{v:g}", "up", 16, "middle")]
    for v in yt:
        p += [f'<line class="ax" x1="54" y1="{fy(v):.1f}" x2="60" y2="{fy(v):.1f}"/>', text(50, fy(v) + 5, f"{v:g}", "up", 16, "end")]
    return p + [text(466, 336, xl, "", 17, "end"), text(8, 20, yl, "", 17)]


fx, fy = lambda v: 60 + 16 * v, lambda v: 290 - 2.4 * v
p = axes([0, 5, 10, 15, 20, 25], [0, 20, 40, 60, 80, 100], fx, fy, "t (s)", "n, marks left")
for L, cls in ((A, "v"), (B, "ref")):
    n = L.mark_visible.sum(1).astype(int)
    if L is A:
        n[-1] = 0  # marks wiped in the last step show one row later (SCENE.md (not included)); run.json: 100 wiped
    pts, last = [], None
    for j in range(0, L.T):
        if n[j] != last:
            if last is not None:
                pts.append((L.time[j], last))
            pts.append((L.time[j], n[j]))
            last = n[j]
    pts.append((L.time[-1], last))
    p.append(f'<polyline class="{cls}" points="' + " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in pts) + '"/>')
p += [text(300, 92, 'corrected: 79 left <tspan class="meas">◉</tspan>', "", 17), text(216, 262, 'as is: 0 at 18.5 s <tspan class="meas">◉</tspan>', "", 17, "end")]
svg("marks.svg", 480, 346, "Marks left on the table against time", p)

fx, fy = lambda v: 60 + 3.9 * v, lambda v: 290 - 31 * v
p = axes([0, 20, 40, 60, 80, 100], [0, 2, 4, 6, 8], fx, fy, "distance wiped (mm)", "force (N)")
for k, st in (("F_n_N", ""), ("F_t_N", ' style="stroke-dasharray:5 4"')):
    p.append(f'<polyline class="f"{st} points="' + " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in zip(slide["travel_mm"], slide[k])) + '"/>')
p += [text(300, 66, sub("F", "n", " (solid) " + '<tspan class="meas">◉</tspan>')), text(200, 190, sub("F", "t", " (dashed) " + '<tspan class="meas">◉</tspan>')),
      f'<line class="ref" x1="60" y1="{fy(0.03 * 5.91):.1f}" x2="450" y2="{fy(0.03 * 5.91):.1f}"/>', text(450, 272, sub("μ", "sim", sub(" F", "n", " = 0.18 N")), "", 17, "end")]
svg("slide.svg", 480, 346, "Normal and friction force measured on a real robot wiping a whiteboard", p)

fx = lambda v: 20 + 8.6 * v
p = [text(20, 24, "force along the table (N), at N = 46.6 N", "up", 16)]
for i, (lab, v, st) in enumerate((("push P", 29.2, "fill:var(--force)"),
                                  (sub("limit with μ", "sim", " = 0.03"), 1.40, "fill:var(--param)"),
                                  ("limit with 0.39 [S5]", 18.2, "fill:var(--param)"),
                                  (sub("limit with μ", "r", " = 0.95: ") + sub("D", "max"), 44.3, "fill:var(--param)"))):
    y = 62 + 66 * i
    p += [text(20, y - 8, lab), f'<rect x="20" y="{y}" width="{8.6 * v:.1f}" height="24" style="{st}"/>', text(28 + 8.6 * v, y + 18, f"{v:g}", "up", 17)]
p.append(f'<line class="ref" x1="{fx(29.2):.1f}" y1="56" x2="{fx(29.2):.1f}" y2="300"/>')
svg("limits.svg", 480, 306, "The pull compared with the largest friction for three coefficients", p)
print("wrote", *sorted(q.name for q in out.glob("*.svg")))

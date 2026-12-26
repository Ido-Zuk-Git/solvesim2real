"""build_page.py OUT.html EVIDENCE_DIR CSV_AS_IS CSV_CORRECTED : writes explanation.html; figures are drawn from balance_as_is.json and the tables of twist.py."""
import csv, json, math, sys
import numpy as np
out, ev, fa, fc = sys.argv[1:5]
tpl = open("pjl/explanation_template.html").read()
style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
B = json.load(open(f"{ev}/balance_as_is.json"))[0]
load = lambda f: [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(f))]
RA, RC = load(fa), load(fc)
f1 = lambda x: f"{x:.1f}"
def sub(b, s, after=""): return f'{b}<tspan dy="5" font-size="15">{s}</tspan>' + (f'<tspan dy="-5">{after}</tspan>' if after else "")
def T(x, y, s, cls="", anchor=""): return f'<text x="{f1(x)}" y="{f1(y)}"' + (f' text-anchor="{anchor}"' if anchor else "") + (f' class="{cls}"' if cls else "") + f">{s}</text>"
def L(x1, y1, x2, y2, cls): return f'<line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}" class="{cls}"/>'
def head(x, y, dx, dy, cls, s=11):
    n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
    return f'<path d="M{f1(x)},{f1(y)} L{f1(x-s*dx-.42*s*dy)},{f1(y-s*dy+.42*s*dx)} L{f1(x-s*dx+.42*s*dy)},{f1(y-s*dy-.42*s*dx)} Z" class="{cls} head"/>'
def A(x1, y1, x2, y2, cls):
    n = math.hypot(x2-x1, y2-y1); return L(x1, y1, x2-9*(x2-x1)/n, y2-9*(y2-y1)/n, cls) + head(x2, y2, x2-x1, y2-y1, cls)
def dim(x1, y1, x2, y2): return L(x1, y1, x2, y2, "dim") + head(x1, y1, x1-x2, y1-y2, "dim", 8) + head(x2, y2, x2-x1, y2-y1, "dim", 8)
def poly(P, cls): return '<polygon points="' + " ".join(f"{f1(x)},{f1(y)}" for x, y in P) + f'" class="{cls}"/>'
def arc(cx, cy, r, a0, a1, cls):  # degrees, counter-clockwise as seen on the page, from a0 to a1, head at a1
    p = lambda a: (cx + r*math.cos(math.radians(a)), cy - r*math.sin(math.radians(a))); (x0, y0), (x1, y1) = p(a0), p(a1); d = 1 if a1 > a0 else -1
    h = p(a1 - d*math.degrees(5/r)); tx, ty = x1-h[0], y1-h[1]
    return f'<path d="M{f1(x0)},{f1(y0)} A{r},{r} 0 {1 if abs(a1-a0) > 180 else 0} {0 if d > 0 else 1} {f1(h[0])},{f1(h[1])}" class="{cls}"/>' + head(x1, y1, tx, ty, cls, 10)
def svg(w, h, label, body, cls="inset"): return f'<svg viewBox="0 0 {w} {h}" class="{cls}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">\n' + "\n".join(body) + "\n</svg>"
dot = lambda x, y, r=4: f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}" style="fill:var(--fg)"/>'
ME = ' <tspan class="meas">◉</tspan>'
# ---- Figure 1(a): side view along the pads' axis (world y), to scale
n = np.array(B["pad_axes"])[:, 1]; O = np.array(B["pad_centre"]); e1 = np.array([1., 0, 0]) - n * n[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(e1, n); S = 3000.
ox, oy = 100., 222.
P2 = lambda p: (ox + S * float((np.array(p) - O) @ e1), oy - S * float((np.array(p) - O) @ e2))
w, x, y, z = B["nut_quat"]; R = np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]]); c0 = np.array(B["nut_pos"])
NB = lambda u, v, y=0: P2(c0 + R @ np.array([u, y, v]))
pad = np.array(B["pad_axes"]); PC = lambda a, b: P2(O + pad[:, 0] * a + pad[:, 2] * b)
F = np.array(B["parts"]["peg"]["F"]); Fp = P2(B["parts"]["peg"]["pos"]); fx, fz = F @ e1, F @ e2; Fm = math.hypot(fx, fz); ux, uy = fx / Fm, -fz / Fm
a = [T(8, 22, "(a) side view along the pads’ axis", "lab")]
a.append(poly([PC(.010, -.055), PC(-.010, -.055), PC(-.010, .010), PC(.010, .010)], "body"))
a.append(poly([NB(-.04375, .01), NB(.07925, .01), NB(.07925, -.01), NB(-.04375, -.01)], "ground"))
a.append(poly([P2([.214, .1, .95]), P2([.246, .1, .95]), P2([.246, .1, .896]), P2([.214, .1, .896])], "body")); a.append(poly([PC(.008, -.008), PC(-.008, -.008), PC(-.008, .008), PC(.008, .008)], "pad"))
px, py = P2([.23, .1, .918]); a.append(T(px, py - 6, "peg", "lab", "middle")); wx0, wy = P2([.214, .1, .9035]); wx1, _ = P2([.246, .1, .9035]); a.append(dim(wx0, wy, wx1, wy)); a.append(T(px, wy - 9, "32 mm", "lab", "middle")); a.append(T(ox + 14, oy - 146, "finger", "lab"))
a.append(T(NB(-.028, .0)[0]+48, NB(-.02, .01)[1] - 26, "nut", "lab"))
hx, hy = P2(B["parts"]["peg"]["pos"]); tx, ty = hx + 2.0 * Fm * ux, hy + 2.0 * Fm * uy
a.append(A(hx, hy, tx, ty, "f")); a.append(T(tx + 6, ty - 12, "F = 40.0 N" + ME, "ft"))
s0 = (ox - hx) * ux + (oy - hy) * uy; qx, qy = hx + s0 * ux, hy + s0 * uy   # foot of the perpendicular from O
a.append(L(tx, ty, qx, qy, "guide")); a.append(dim(ox, oy, qx, qy)); mx, my = (ox + qx) / 2, (oy + qy) / 2; a.append(T(qx + 14, qy + 2, "ℓ = 56.3 mm" + ME, "lab"))
ex, ey = (qx - ox) / math.hypot(qx - ox, qy - oy), (qy - oy) / math.hypot(qx - ox, qy - oy); q = 9
a.append(f'<path d="M{f1(qx-q*ex)},{f1(qy-q*ey)} L{f1(qx-q*ex-q*ux)},{f1(qy-q*ey-q*uy)} L{f1(qx-q*ux)},{f1(qy-q*uy)}" class="dim"/>')
a.append(dot(ox, oy)); a.append(T(ox - 10, oy + 6, "O", "", "end")); a.append(arc(ox, oy, 46, 250, 135, "f")); a.append(T(8, 310, sub("M", "1", " + ") + sub("M", "2", " + ") + sub("M", "b", " = 1.88 N m") + ME, "ft"))
a.append(arc(420, 74, 26, -60, 240, "v")); a.append(T(420, 80, "+θ", "vt", "middle"))
X, Y = 60, 390; a += [A(X, Y, X + 46, Y, "ax"), A(X, Y, X, Y - 46, "ax"), T(X + 52, Y + 6, "x"), T(X - 6, Y - 48, "z", "", "end")]
a.append(arc(hx, hy + 24, 17, 235, 80, "f")); a.append(T(375, hy + 40, sub("T", "p", " ="), "ft")); a.append(T(375, hy + 64, "0.37 N m" + ME, "ft"))
figa = svg(480, 404, "Figure 1a: side view of hand, nut and peg", a)
# ---- (b) the pads seen from the front
b = [T(8, 22, "(b) the grip, seen along the handle", "lab")]; k = 5.0; cx, cy = 240, 130; hw, hh, pd = 15.875*k, 10*k, 8*k
b.append(poly([(cx-hw, cy-hh), (cx+hw, cy-hh), (cx+hw, cy+hh), (cx-hw, cy+hh)], "ground")); b.append(T(cx, cy - 22, "handle", "lab", "middle"))
for sgn, i, v in ((-1, 1, "15.1"), (1, 2, "12.6")):
    x0 = cx + sgn*hw; b.append(poly([(x0, cy-pd), (x0+sgn*8*k, cy-pd), (x0+sgn*8*k, cy+pd), (x0, cy+pd)], "pad")); b.append(T(x0 + sgn*4*k, cy - pd - 10, f"pad {i}", "lab", "middle"))
    b.append(A(x0 + sgn*118, cy, x0 + sgn*4, cy, "f")); b.append(T(240 + sgn*230, cy + pd + 28, sub("N", str(i), f" = {v} N") + ME, "ft", "end" if sgn > 0 else ""))
b += [L(60, cy, 420, cy, "guide"), T(462, cy - 12, "axis O", "lab", "end"), T(cx, cy + hh + 26, "μ = 2", "p", "middle")]
figb = svg(480, 215, "Figure 1b: the two pads squeeze the handle", b)
# ---- (c) pad face
def padface(cx, cy, k, forces):
    c = []; h = 8*k; c.append(poly([(cx-h, cy-h), (cx+h, cy-h), (cx+h, cy+h), (cx-h, cy+h)], "pad"))
    if forces:
        for u in (-6, -2, 2, 6):
            for v in (-6, -2, 2, 6):
                r = math.hypot(u, v); q = 1.15*k; X, Y = cx+u*k, cy-v*k; dx, dy = v/r, u/r   # clockwise as seen: force (v,-u)/r, page y down
                c.append(A(X - q*dx, Y - q*dy, X + q*1.3*dx, Y + q*1.3*dy, "f"))
    return c
c = [T(8, 22, "(c) one pad’s face, to scale", "lab")]; cx, cy, k = 130, 150, 11.0; c += padface(cx, cy, k, False); h = 8*k
c += [dim(cx, cy, cx+h, cy-h), T(cx + 20, cy - 52, sub("r", "max"), "", "end"), dot(cx, cy), T(cx - 9, cy + 20, "O", "", "end"), dim(cx-h, cy+h+18, cx+h, cy+h+18), T(cx, cy+h+42, "16 mm", "lab", "middle"), dot(cx + 7.9*k, cy - 4.2*k, 5), dot(cx + 7.9*k, cy + 8.0*k, 5), arc(cx, cy, 56, 330, 190, "f"), T(cx - 4, cy + 80, sub("M", "k"), "ft", "middle"), T(236, 84, sub("r", "max", " = 11.3 mm"), "lab"), L(300, 118, 300, 118, "dim")]
c += [T(250, 122, "twisting coefficients:", "lab"), T(250, 150, sub("β", "nut", " = 0.3 m"), "p"), T(250, 178, sub("β", "pad", " = 0.05 m"), "p"), T(250, 206, "β = 0.3 m (larger)", "p"), T(250, 234, "dots: points, twist T", "ft")]
figc = svg(480, 286, "Figure 1c: face of one pad", c)
# ---- plots
def plot(ylab, series, y0, y1, yt, extra, t0=5.8, t1=7.2, label=""):
    X = lambda t: 60 + 400*(t-t0)/(t1-t0); Y = lambda v: 290 - 240*(v-y0)/(y1-y0); g = [L(60, 290, 460, 290, "ax"), L(60, 50, 60, 290, "ax")]
    for t in (5.8, 6.2, 6.6, 7.0): g += [L(X(t), 290, X(t), 295, "ax"), T(X(t), 312, f"{t:.1f}", "lab", "middle")]
    for v in yt: g += [L(55, Y(v), 60, Y(v), "ax"), T(51, Y(v)+5, f"{v:g}", "lab", "end")]
    g += [T(460, 334, "t (s)", "", "end"), T(8, 26, ylab)]
    for R_, fn, cls in series: g.append('<polyline points="' + " ".join(f"{f1(X(r['t']))},{f1(Y(fn(r)))}" for i, r in enumerate(R_) if t0 <= r["t"] <= t1 and True) + f'" class="{cls}" fill="none"/>')
    return svg(480, 342, label, g + extra(X, Y), "plot")
p1 = plot("θ (°)", [(RA, lambda r: -r["nut_rot"], "vs"), (RC, lambda r: -r["nut_rot"], "rs")], -10, 80, (0, 20, 40, 60, 80), lambda X, Y: [T(X(7.18), Y(4), "as is" + ME, "vt", "end"), T(X(6.62), Y(36), "corrected" + ME, "rt", "end"), L(X(6.65), 60, X(6.65), 290, "guide"), T(X(6.64), 66, "Figure 1", "lab", "end")], label="turning angle in the grip against time")
um = lambda r: max(r["use1"], r["use2"])
p2 = plot("U (larger of the two pads)", [(RA, um, "vs"), (RC, um, "rs")], 0, 3.2, (0, 1, 2, 3), lambda X, Y: [L(60, Y(1), 460, Y(1), "ref"), T(X(5.84), Y(1.62), "dashed: physical limit, U = 1", "rt"), T(X(6.76), Y(2.6), "as is" + ME, "vt"), T(X(5.84), Y(.32), "corrected" + ME, "rt"), L(X(6.65), 60, X(6.65), 290, "guide"), T(X(6.64), 66, "Figure 1", "lab", "end")], label="use of the pads' friction against time")
# ---- Figure 4 physics
d = [T(8, 22, "friction of the pad on the nut", "lab")]; cx, cy, k = 140, 158, 12.0; d += padface(cx, cy, k, True); h = 8*k
d += [dot(cx, cy, 5), T(cx + 9, cy + 18, "O"), dim(cx, cy, cx+h, cy-h), T(cx+h+6, cy-h+2, sub("r", "max")), T(262, 120, "each small force:", "lab"), T(262, 144, "at most μ × its share of", "lab"), T(262, 168, sub("N", "k", ", at an arm of at"), "lab"), T(262, 192, sub("most r", "max"), "lab")]
fig4 = svg(480, 268, "friction forces over the face of a pad", d)
# ---- Figure 5 algorithm
g = []; bx = lambda x, y, w, h, l1, l2, cls: [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="body"/>', T(x+w/2, y+24, l1, "lab", "middle"), T(x+w/2, y+48, l2, cls, "middle")]
g += bx(10, 10, 200, 60, "nut’s model file", sub("β", "nut", " = 0.3 m"), "p") + bx(270, 10, 200, 60, "hand’s model file", sub("β", "pad", " = 0.05 m"), "p") + bx(130, 112, 220, 60, "MuJoCo takes the larger", "β = 0.3 m", "p") + bx(90, 214, 300, 60, "each contact point may give", "|T| ≤ β × its normal force", "ft")
g += [A(110, 70, 190, 112, "ax"), A(370, 70, 290, 112, "ax"), A(240, 172, 240, 214, "ax")]
fig5 = svg(480, 284, "how the twisting coefficient is chosen and used", g, "plot")
# ---- page
var = open(f"{ev}/variants.md").read().splitlines()[2:]; V = {r.split("|")[1].strip(): [q.strip() for q in r.split("|")[2:-1]] for r in var}
GR = [[q.strip() for q in l.split("|")[1:-1]] for l in open(f"{ev}/grip_force.md") if l.startswith("|")]
gf = {x[0]: x for x in GR if len(x) == 5}; gl = {(x[0], x[1], x[2]): x for x in GR if len(x) == 11}
gn = lambda f, i=None: gf[f][2].split(" of 40")[0] if i is None else gf[f][i]                       # results that the correction changes at force f
gh = lambda f: gf[f][2].split("flips ")[1].split(" of ")[0]; gu = lambda f, s_, x="as is": gl[f, s_, x][4]
v = lambda k, i: V[k][i].replace(" of 40", "") if k in V else "?"
m = lambda s: s  # MathML is written out below
mi = lambda s: f"<mi>{s}</mi>"; mo = lambda s: f"<mo>{s}</mo>"; mn = lambda s: f"<mn>{s}</mn>"; ms = lambda a_, b_: f"<msub><mi>{a_}</mi><mi>{b_}</mi></msub>"
fr = lambda a_, b_: f"<mfrac><mrow>{a_}</mrow><mrow>{b_}</mrow></mfrac>"; ab = lambda s: mo("|") + s + mo("|")
rmax = "<msub><mi>r</mi><mi>max</mi></msub>"
def step(i, claim, math_, why, logic, num, det="", bg=""):
    return f'<div class="step" id="s{i}">\n<p class="claim">Step {i}. {claim}</p>\n<div class="eq"><math display="block">{math_}</math><span class="n">({i})</span>\n<span class="why">{why}</span>\n' + (f'<span class="dir">{logic}</span>\n' if logic else "") + f'<span class="num">{num}</span>\n</div>\n' + (f'<details class="steps"><summary>Show every step</summary>\n<ol class="lines">\n' + "\n".join(f"<li>{q}</li>" for q in det) + "\n</ol></details>\n" if det else "") + bg + "</div>\n"
i_ = lambda s, b_="": f"<var>{s}</var>" + (f"<sub>{b_}</sub>" if b_ else "")
M1, M2, Mb, Mk, N1, N2, Nk, Tp, Rm, bn, bp = i_("M", "1"), i_("M", "2"), i_("M", "b"), i_("M", "k"), i_("N", "1"), i_("N", "2"), i_("N", "k"), i_("T", "p"), i_("r", "max"), i_("β", "nut"), i_("β", "pad")
be, mu, U, th, l_, F_, t_, T_ = map(i_, "βμUθℓFtT")
r_ = lambda s: f' <span class="r">— {s}</span>'
row = lambda *c: "<tr>" + f'<td class="sym">{c[0]}</td>' + "".join(f"<td>{q}</td>" for q in c[1:]) + "</tr>"
meas = '<span class="meas">◉</span>'
BG1 = f"""<details class="bg"><summary>Background: Coulomb friction, and why a pad can resist twisting at all</summary>
<p>Press a rubber eraser on a table and push it sideways: it stays until the push exceeds {mu} times the pressing force. That is Coulomb’s law; {mu} depends on the two materials.</p>
<p>Now press the eraser down and twist it. Every point of its face would have to slide along a circle, and friction opposes each of these small motions. The torque is the sum of friction times distance from the centre. A pencil tip pressed equally hard hardly resists twisting, since all its friction acts close to the centre. So twisting resistance grows with the size of the contact, and is a torque: a coefficient that turns force into torque is a length.</p>
</details>
"""
BG2 = """<details class="bg"><summary>Background: contact points in a physics engine</summary>
<p>An engine cannot follow the pressure at every spot of a rubber pad. It finds a few points where two shapes touch and computes one force for each. A single point has no width, so its friction cannot resist twisting. To model a soft fingertip with one point, the engine lets that point also give a torque about the contact’s normal. Its limit is a length times the normal force, and the length stands for the width of the patch that the point replaces. Box-shaped pads touch at several points, so most of the width is already represented by the points’ positions.</p>
</details>
"""
H = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>nut_assembly_square-R01 explanation</title>
{style}
</head>
<body>
<main class="pjl">
<h1>Simulated finger pads resist the twisting of a held nut with almost three times the torque that friction can give pads of their size at the simulated grip force</h1>
<p class="lede">When the nut lands crooked on the peg, it stays rigid in the simulated grip and still drops into place. The two finger pads then resist twisting with up to 2.9 times the largest torque that friction can give a 16 mm pad pressed as hard as the simulated hand presses it (about 15 N per pad), because the number that sets how strongly a contact resists twisting is 0.3 m, a length that fits a contact 300 mm wide. With 0.005 m the pads give at most 0.99 times that largest torque, the nut turns in the grip, and 8 of 40 simulated attempts (episodes) change between success and failure.</p>
<p class="lede"><small>nut_assembly_square-R01 · robot simulator robosuite 1.5.2 (commit 5ce6643f) · physics engine MuJoCo 3.9.0 · episode shown: seed 4 (the seed is the number of a starting situation) · the simulated hand models the Franka Hand of the Panda robot, which this page calls “the real hand”</small></p>
<section id="map"><h2>1. The scene</h2>
<figure id="fig1">
{figa}
{figb}
{figc}
<figcaption>Figure 1. The scene map at {t_} = 6.65 s of seed 4, as is (no correction). A robot hand holds a square nut by its handle and lowers it over a square peg; one side of the nut has landed on the peg’s top. <b>(a)</b> Side view along the axis through both pads, drawn to scale (the peg is 32 mm wide) from the log, the simulator’s record of every position and force; <var>x</var> and <var>z</var> (up) are the world axes. The peg pushes on the nut with {F_}, whose line of action (dashed) passes the axis O at the distance {l_}. Curved red arrows: torques on the nut about the axis O; the hand’s torques act clockwise and hold the nut against {F_}. Green: the positive sense, counter-clockwise, of the angle {th} by which the nut has turned in the hand since it was gripped. <b>(b)</b> The two pads squeeze the handle with {N1} and {N2} (bodies to scale, arrows not). <b>(c)</b> The face of one pad, to scale, with the torque {Mk} it puts on the nut (<var>k</var> = 1, 2 is the pad’s number) and the model’s twisting coefficients. Black dots: the two points where the simulator lets pad 1 touch the nut at this time (on one edge, because the nut is slightly tilted against the pad); each carries a twisting torque {T_}. {meas} = read from the log. Red: forces and torques; green: motion; purple: model parameters; grey: geometry. Data [E1], [E2].</figcaption>
</figure>
<div class="scroll"><table>
<thead><tr><th>Symbol</th><th>Meaning</th><th>Unit</th><th>Value in this scene</th><th>Where in Figure 1</th><th>Source</th></tr></thead>
<tbody>
{row("<var>x</var>, <var>z</var>", "world axes; <var>z</var> is up", "–", "–", "(a)", "[E2]")}
{row(t_, "simulation time", "s", "6.65 for Figure 1", "caption; plot axes", "[E1]")}
{row("O", "the axis through the centres of both pads", "–", "–", "(a), (b), (c)", "[E2]")}
{row(F_, "force of the peg on the nut", "N", f"40.0 {meas}", "(a)", "[E2]")}
{row(l_, "distance from the axis O to the line of action of "+F_, "mm", f"56.3 {meas}", "(a)", "[E2]")}
{row(M1+", "+M2+" ("+Mk+")", "torque of pad 1 and pad 2 on the nut about O, clockwise in (a)", "N m", f"0.643, 0.576 {meas}", "(a), (c)", "[E2]")}
{row(Mb, "torque of the two finger bodies, which touch the handle beside the pads, about O, clockwise", "N m", f"0.657 {meas}", "(a)", "[E2]")}
{row(Tp, "twisting torque at the point where the nut’s side touches the peg, about O, clockwise", "N m", f"0.371 {meas}", "(a)", "[E2]")}
{row(N1+", "+N2+" ("+Nk+")", "normal force of pad 1 and pad 2", "N", f"15.09, 12.58 {meas}", "(b)", "[E2]")}
{row(mu, "sliding friction coefficient, pad on nut", "1", "2", "(b)", "[E6]")}
{row(Rm, "largest distance of a point of the pad from its centre", "mm", "11.3", "(c)", "eq. (2)")}
{row(bn+", "+bp, "twisting coefficients in the nut’s and the hand’s model files", "m", "0.3, 0.05; corrected 0.005, 0.005", "(c)", "[E6]")}
{row(be, "twisting coefficient that the contact uses", "m", "0.3; corrected 0.005", "(c)", "eq. (4)")}
{row(T_, "twisting torque that the simulator adds at one contact point", "N m", f"0.24 at each of the two points of pad 1 {meas}", "(c)", "eq. (5), [E2]")}
{row(U, "use of a pad’s friction: its torque divided by the largest possible one", "1", "1.88, 2.02", "eq. (3)", "eq. (3)")}
{row(th, "angle by which the nut has turned in the hand since the grasp, counter-clockwise in (a)", "°", f"−1.0 as is (a small settling in the grip before the peg is reached); 18.7 corrected, at 6.65 s {meas}", "(a)", "[E1]")}
</tbody></table></div>
</section>
<section id="roadmap"><h2>2. The argument in five steps</h2>
<figure class="roadmap"><ol>
<li>Pushed by the peg, the simulated nut does not turn in the grip; with a twisting coefficient of 0.005 m instead of 0.3 m it turns by 67°. <a href="#see">§3</a></li>
<li>Friction on a pad can resist twisting only up to {mu} × {Nk} × {Rm}; the simulated pads, with their own {Nk}, give 1.9 and 2.0 times that at 6.65 s, and up to 2.9 times at 6.69 s. <a href="#physics">§4</a></li>
<li>The simulator adds a twisting torque of up to {be} times the normal force, and {be} is 0.3 m. <a href="#algorithm">§5</a></li>
<li>That allowance is 13 times the friction limit (the ceiling) of step 2, for any grip force: the push used 2.9 times the limit, and the simulator would have allowed far more. <a href="#gap">§6</a></li>
<li>With {be} = 0.005 m the pads stay below their limit, the nut turns, and 8 of 40 results change. <a href="#fix">§8</a></li>
</ol>
<figcaption>Figure 2. The argument. Each box names the section that proves it.</figcaption></figure>
</section>
<section id="see"><h2>3. What is observed</h2>
<figure>
<video src="evidence/key.mp4" poster="evidence/key_poster.png" controls muted loop playsinline preload="metadata"></video>
<figcaption>Video 1. Left: as is. Right: corrected (twisting coefficients 0.005 m). Same start and same control program, seen from the side of the peg; run time 5.8–8.0 s, played 4 times slower. The picture shown before it plays is run time 7.10 s (5.2 s into the 8.8 s video; “run time” is the clock printed in the picture). Watch the nut in the fingers from run time 6.65 s (3.4 s into the video): on the left it stays fixed in the grip and drops around the peg when the fingers open at 7.20 s; on the right it turns in the grip, by 67° at the release, and ends leaning beside the peg. The angle is measured in Figure 3 [E1].</figcaption>
</figure>
<figure>
{p1}
<figcaption>Figure 3. Angle {th} by which the nut has turned in the hand since the grasp, seed 4, from the logs [E1]. Green: as is; blue: corrected. From 5.8 s to 7.2 s, {th} stays between −1.2° and −1.0° as is, and grows from 4.7° to 67.5° with the correction. In the corrected run the peg touches the nut until 6.38 s and again from 6.58 s; {th} grows only while it does. Dashed line: the time of Figure 1.</figcaption>
</figure>
<p>As is, the nut and the hand move as one rigid body although the peg pushes with 40 N far from the grip. The episode counts as a success: the nut ends flat around the peg. With the correction the same episode fails.</p>
</section>
<section id="physics"><h2>4. What a real pad can do</h2>
<figure>
{fig4}
<figcaption>Figure 4. Friction on the face of one pad when the nut starts to turn about O. Each small part of the face pushes against the motion, at right angles to the line from O. No part is farther from O than {Rm}, the distance to a corner. Red arrows: directions only.</figcaption>
</figure>
<p>How hard must the grip resist the peg, and how hard can it? Steps 1 to 3 answer with the balance of torques and Coulomb’s law of friction.</p>
{step(1, "To keep the nut from turning, the grip must balance the torque of the peg’s push.",
 ms("M","1")+mo("+")+ms("M","2")+mo("+")+ms("M","b")+mo("+")+ms("T","p")+mo("=")+mi("F")+mi("ℓ"),
 "Newton’s second law for rotation about O: the torques on the nut add up to zero, so the clockwise ones (left side) equal the counter-clockwise one (right side). The torque of a force is its size times the distance of its line of action, read from Figure 1(a).",
 "Assumed: the nut does not turn in the hand and is too light (16 g) for its weight or inertia to matter much. Follows: the torque that the hand and the peg’s side contact together must supply.",
 "Here: 0.643 + 0.576 + 0.657 + 0.371 = 2.247 N m, and 40.05 N × 0.05628 m = 2.254 N m; the difference, 0.007 N m, is the clockwise torque of the nut’s weight, 0.155 N at an arm of 47 mm, which (1) leaves out because it is only 0.3 % [E2]. Units: N m = N × m.",
 [f"Counter-clockwise torque: {F_} acts at the arm {l_}: {F_}{l_} = 40.05 × 0.05628 = 2.254 N m."+r_("definition of torque, Figure 1(a)"),
  f"Clockwise torques: pads {M1} + {M2} = 0.643 + 0.576 = 1.219 N m; finger bodies {Mb} = 0.194 + 0.462 = 0.657 N m (rounded); peg’s side contact {Tp} = 0.371 N m."+r_("logged contact forces [E2]"),
  "Weight: 0.0158 kg (16 g) × 9.81 m/s² = 0.155 N. Its line of action is the vertical through the nut’s centre of mass, which lies 47 mm to the right of O: 0.007 N m, clockwise."+r_("too small to draw in Figure 1(a)"),
  "Clockwise 2.247 + 0.007 = 2.254 N m equals counter-clockwise 2.254 N m."+r_("the angular acceleration is negligible")])}
{step(2, "A pad’s friction can resist twisting only up to a torque set by the grip force, however the pressure is spread.",
 ab(ms("M","k"))+mo("≤")+mi("μ")+ms("N","k")+rmax,
 f"Coulomb’s law for each small part of the face: friction at most {mu} times its share of the normal force [S3], at an arm of at most {Rm} (Figure 4). The parts add up to the whole pad.",
 "Assumed: only that twisting is resisted by friction, which is proportional to pressure and acts on the pad’s face. Follows: a ceiling for every material with this "+mu+" and every pressure pattern. A real pad reaches less, because most of its face is nearer to O than the corner.",
 f"Here, with half the pad’s side, 8 mm: {Rm} = √(8² + 8²) mm = 11.3 mm. Pad 1: 2 × 15.09 N × 0.01131 m = 0.341 N m; pad 2: 2 × 12.58 N × 0.01131 m = 0.285 N m. Units: N × m.",
 [f"Divide the face into small parts; part <var>i</var> carries the normal force <var>n</var><sub>i</sub> at the distance <var>r</var><sub>i</sub> from O, and the <var>n</var><sub>i</sub> add up to {Nk}."+r_("definition; local symbols"),
  f"Its friction is at most {mu}<var>n</var><sub>i</sub>."+r_("Coulomb’s law"),
  f"Its torque about O is at most {mu}<var>n</var><sub>i</sub><var>r</var><sub>i</sub>."+r_("largest when the friction is at right angles to the arm, as in Figure 4"),
  f"|{Mk}| ≤ sum of {mu}<var>n</var><sub>i</sub><var>r</var><sub>i</sub> ≤ {mu}{Rm} × sum of <var>n</var><sub>i</sub> = {mu}{Nk}{Rm}."+r_(f"every <var>r</var><sub>i</sub> ≤ {Rm}"),
  f"For evenly spread pressure the average distance on a 16 mm square is 6.1 mm, so the real limit would be about half the ceiling."+r_("average of √(<var>u</var>² + <var>v</var>²) for <var>u</var>, <var>v</var> from −8 to 8 mm; the integral gives 0.3826 times the side; <var>u</var>, <var>v</var> are local")], BG1)}
{step(3, "At this moment the simulated pads give about twice what this ceiling allows.",
 mi("U")+mo("=")+fr(ab(ms("M","k")), mi("μ")+ms("N","k")+rmax)+mo("≤")+mn("1"),
 "Equation (2) divided by its right-hand side; the first equality defines "+U+", the use of a pad’s friction.",
 f"Required of every real pad: {U} ≤ 1. {Mk} is everything the simulated pad gives, friction and any added torque together; a real pad has only friction. The numbers below use the simulated normal forces, 12.58 N and 15.09 N. They are lower than the 30 to 70 N with which the real hand grips [S6]; a harder grip raises the ceiling (2) in proportion, and section 7 tests what then remains. The converse is false: {U} ≤ 1 alone does not make a grip realistic.",
 f"Here: 0.643/0.341 = 1.88 for pad 1 and 0.576/0.285 = 2.02 for pad 2 [E1]: both break (3). The real hand’s rubber tip is 17.5 × 18.5 mm [S2]; with its corner distance of √(8.75² + 9.25²) = 12.7 mm the ratios are still 1.67 and 1.80.",
 [f"Pad 1: {U} = 0.643 N m / 0.341 N m = 1.88."+r_("eq. (1) and (2) numbers"), f"Pad 2: {U} = 0.576 / 0.285 = 2.02."+r_("the same"), "Real tip: √(8.75² + 9.25²) mm = 12.73 mm; 1.88 × 11.31/12.73 = 1.67 and 2.02 × 11.31/12.73 = 1.80."+r_("only the size changes")])}
</section>
<section id="algorithm"><h2>5. What the simulator computes</h2>
<figure><pre>&lt;!-- square-nut.xml, the nut --&gt;
friction="0.95 0.3 0.1" condim="4"

&lt;!-- panda_gripper.xml, a pad --&gt;
friction = "2 0.05 0.0001"</pre>
<figcaption>Listing 1. The friction settings of the nut and of the finger pads [E6]. The nut is built from five rectangular blocks; four read exactly so, and the fifth differs only in the third number. The three numbers are the sliding, twisting and rolling coefficients. The third resists rolling, like a soft tyre; condim="4" is the simulator’s setting for the kinds of friction a contact has: it switches the twisting one on and leaves the third unused. The second numbers are {bn} and {bp}.</figcaption></figure>
<figure>
{fig5}
<figcaption>Figure 5. How the twisting coefficient of a pad–nut contact is found and used [S1]. The nut’s 0.3 m is larger than the pad’s 0.05 m, so it counts; if only the nut’s value were corrected, the pad’s 0.05 m would take over.</figcaption>
</figure>
<p>MuJoCo, the physics engine, replaces a pad by a few contact points, here two to four. Friction at points spread over the face already resists twisting as in Figure 4. On top of that, each point may add a twisting torque {T_} of its own.</p>
{step(4, "The contact uses the larger of the two coefficients.",
 mi("β")+mo("=")+mi("max")+mo("(")+ms("β","nut")+mo(",")+ms("β","pad")+mo(")"),
 "MuJoCo’s rule for two bodies in contact: the larger value, coefficient by coefficient [S1]. (A model file can set a “priority” to change this; none here does.) Listing 1 gives both values.",
 "Holds for everything that touches the nut: also the finger bodies and the peg, whose own values are 0.005 m [E6], get 0.3 m from the nut’s file. For sliding, the same rule gives "+mu+" = max(0.95, 2) = 2.",
 "Here: max(0.3 m, 0.05 m) = 0.3 m, as logged at every pad contact [E2].")}
{step(5, "Each contact point may then resist twisting with 0.3 m times its normal force.",
 ab(mi("T"))+mo("≤")+mi("β")+mo("×")+"<mtext>(normal force at the point)</mtext>",
 "MuJoCo’s contact model for condim 4 [S1]. Its documentation says that the coefficient is a length that “can be interpreted as the diameter of the surface contact patch”. A force times a length is a torque, just as in (2), where the length is "+mu+Rm+"; here the length is "+be+" itself.",
 f"Follows from (4) for all points of a pad together: up to {be}{Nk}, added to the friction of Figure 4. So 0.3 m describes a contact 300 mm wide; the pad is 16 mm wide.",
 "Here: pad 1 may add 0.3 m × 15.09 N = 4.53 N m. It uses 0.484 N m of this (0.242 N m at each of its two points); sliding friction gives the other 0.159 N m of its 0.643 N m. The log records the two separately for every point [E2].",
 [f"Pad 1 touches at two points with 7.17 N and 7.92 N."+r_("log [E2]"), f"Their limits: 0.3 × 7.17 = 2.15 N m and 0.3 × 7.92 = 2.37 N m, together 4.53 N m."+r_("eq. (5) at each point (rounded)"),  "How the length compares with a real patch: a round patch of radius <var>a</var> with evenly spread pressure resists twisting with 2/3 × "+mu+" × <var>a</var> × normal force. Setting this equal to 0.3 m × normal force with "+mu+" = 2 gives <var>a</var> = 225 mm, a patch 450 mm wide."+r_("integral of friction × distance over the disc; the letter <var>a</var> is used only in this line. MuJoCo’s reading, 300 mm, is the milder one"), "A point that slides and twists at once cannot reach both limits: MuJoCo requires (sliding friction / its limit)² + (twisting torque / its limit)² ≤ 1. So the sum of the two limits, used in step 8, is an upper bound that is not reached."+r_("MuJoCo’s contact rule, called the elliptic friction cone, because the allowed pairs fill an ellipse [S1]"), "How much of the allowance a point uses is set by the load: friction supplies what is needed to stop the motion, up to its limit. Here the balance (1) is met with 0.242 N m at each point."+r_("the “sliding coefficient” "+mu+" also limits the friction of a pad that does not slide, as in the Background of step 2")], BG2)}
</section>
<section id="gap"><h2>6. Where they part ways</h2>
<figure>
{p2}
<figcaption>Figure 6. The larger use {U} of the two pads against time, seed 4 [E1]. Green: as is, up to 2.88 (at 6.69 s). Blue: corrected, never above 0.99. Blue dashed line: the ceiling of equation (3), which no real pad pressed with the same force can pass. As is, at least one pad is above it for 0.60 s of the 1.4 s shown.</figcaption>
</figure>
{step(6, "The simulator’s twisting allowance is 13 times what the pad could physically give.",
 fr(mi("β")+ms("N","k"), mi("μ")+ms("N","k")+rmax)+mo("=")+fr(mi("β"), mi("μ")+rmax),
 "The allowance of (5) for a whole pad, divided by the ceiling of (2); the normal force cancels.",
 "Follows: this ratio is the same for every grip force. It is what the simulator permits; the ratio "+U+" of (3) is what this push made it use, up to 2.88. It depends only on the coefficients and the size of the pad, not on this robot’s motion.",
 "Here: 0.3 m / (2 × 0.01131 m) = 13.3 as is. With 0.05 m it is 2.2, still above 1; with 0.005 m it is 0.22. Units: m/m.")}
{step(7, "If these pads, pressed with the simulated force, obeyed their ceiling, this push would turn the nut.",
 "<mi>μ</mi>"+mo("(")+ms("N","1")+mo("+")+ms("N","2")+mo(")")+rmax+mo("&lt;")+ms("M","1")+mo("+")+ms("M","2"),
 "Equation (2) summed over the two pads, against the torque that the two pads must supply in (1).",
 "Assumed: the finger bodies and the peg’s side contact supply no more than they do as is; they too use 0.3 m, by (4). Follows: real pads pressed with the simulated 15.09 N and 12.58 N could not hold the nut at this moment, so it would turn counter-clockwise, toward positive "+th+", until the peg’s push has become small enough for the grip to balance. That is what the corrected run does (Figure 3). For a real hand that grips harder this conclusion does not follow: two pads at 30 N each have a joint ceiling of "+mu+" × (30 + 30) N × "+Rm+" = 2 × 60 N × 0.01131 m = 1.36 N m, more than the 1.219 N m supplied here (grip-force test, section 7).",
 "Here: 2 × (15.09 + 12.58) N × 0.01131 m = 0.626 N m, but the pads supply 1.219 N m. In the corrected run, also at 6.65 s, the pads press with 16.24 N and 14.40 N, so their ceiling is 2 × 30.64 N × 0.01131 m = 0.693 N m, and they supply 0.613 N m. The peg’s push is itself a reaction: it grows only as far as the grip holds the nut against the peg. In the corrected run the whole hand gives 0.637 N m (pads 0.613, finger bodies 0.024); with the weight’s 0.008 N m this balances a push of only 11.2 N at an arm of 57.4 mm [E2].")}
<p>The same coefficient acts where the nut touches the peg: there a single point gives up to 0.80 N m of twisting torque, and the ratio of twisting torque to normal force reaches 0.299 m [E1]. By the same argument as in (2), the 32 mm wide peg could reach at most 1 × 0.023 m: the sliding friction of nut on peg, max(0.95, 1) = 1 [E6], times the distance to its corner. So the peg contact exceeds its own limit too, 13 times.</p>
</section>
<section id="alternatives"><h2>7. Other explanations, and how each was ruled out</h2>
<div class="scroll"><table>
<thead><tr><th>Alternative</th><th>If it were true, we would see</th><th>Test and result</th><th>Verdict</th></tr></thead>
<tbody>
<tr><td>Intended or documented behaviour</td><td>a stated reason for 0.3 m, or MuJoCo advising such values</td><td>MuJoCo describes the number as the patch’s diameter and uses 0.005 m by default [S1]. robosuite’s documentation, code and issue tracker give no reason for 0.3 m; it is in the file since the commit “robosuite initial release” of 2018 [S4].</td><td>refuted</td></tr>
<tr><td>An artefact of this scene, controller or recording</td><td>a grip within the ceiling once this robot, its motion and its program are left out</td><td>Two pads and the handle alone, squeezed with 15.6 N per pad with a twisting torque that rises slowly until the handle has turned by 5°: this takes 3.96 N m as is, against a ceiling of 2 pads × 2 × 15.6 N × 0.01131 m = 0.71 N m; corrected it takes 0.31 N m. The excess is there without the scene [E3].</td><td>refuted</td></tr>
<tr><td>A real pad pressed with the same force would hold as firmly</td><td>a pad large enough, or enough friction</td><td>{U} = 2.88 would need {mu} = 2 × 2.88 = 5.8, or a pad 16 mm × 2.88 = 46 mm wide. Solids on rubber have {mu} from 1.0 to 4.0 [S5], and the real tip is 17.5 × 18.5 mm [S2]. Both at their best still give 2.88 × (2/4) × (11.3/12.7) = 1.28, above 1. This compares pads at the simulated force; the next row tests the force.</td><td>refuted</td></tr>
<tr><td>The real hand grips harder, and then holds as firmly</td><td>no pad above its ceiling, and no changed results, once the hand grips with its real force of 30 to 70 N [S6]</td><td>The simulated hand was given 30 N and then 70 N per pad, with its two fingers linked as in the real hand [S2], [E7]. <b>Pads:</b> seed 4 reaches {U} = {gu("30 N", "4")} at 30 N but only {gu("70 N", "4")} at 70 N, so there a real hand could hold the nut. A second episode, seed 7, still reaches {gu("30 N", "7")} at 30 N and {gu("70 N", "7")} at 70 N, far above 1. <b>Results:</b> the correction changes {gn("30 N")} of 40 at 30 N and {gn("70 N")} of 40 at 70 N, against 8 at the simulated force; moving the coefficients by only 5 % changes {gh("30 N")} of 80 at 30 N and {gh("70 N")} of 80 at 70 N. Against that comparison 6 changes are statistically significant and 2 are not (Fisher’s exact test, limit 5 %). By (6) the allowance stays 13.3 times the ceiling at every force.</td><td>refuted for the excess torque, which remains over the whole real range; at 70 N the effect on results is too small to be established</td></tr>
<tr><td>The pads’ few contact points need the extra torque</td><td>too little resistance without it</td><td>The points lie at the pad’s edge (Figure 1c), so their arm is nearly {Rm}, and sliding friction alone can come close to the ceiling. In the corrected run {U} reaches 0.99; at that moment sliding gives 0.323 N m and the added twisting torque 0.017 N m [E1].</td><td>refuted</td></tr>
<tr><td>Another small value would give other results than 0.005 m</td><td>results that depend on the small value chosen</td><td>0, 0.002 and 0.005 m give the same result in all 40 episodes. 0.01 m also changes 8 results against as is, but not the same 8: 7 are shared, and 2 results differ from the corrected run [E4].</td><td>refuted</td></tr>
<tr><td>Any small change of the model changes these results</td><td>changed results after moving the coefficients by only 5 %</td><td>Compared with the run as is, 0 of 80 results change (40 episodes with all twisting coefficients 5 % higher, 40 with them 5 % lower); with the correction 8 of 40 do [E5].</td><td>refuted</td></tr>
<tr><td>Only the nut–peg contact matters, not the grip</td><td>all 8 changes when only the peg contact is corrected; none when only the pad contacts are</td><td>Only the peg contact corrected ({be} = 0.3 m left at the pads): {v("keep_pad",2)} results differ from as is, {v("keep_pad",4)} of them among the 8. Only the pad contacts corrected ({be} = 0.3 m left at the peg): {v("keep_peg",2)} differ, {v("keep_peg",4)} of them among the 8 [E4]. So correcting the pads alone gives most of the 8 changes, but not all: the peg contact contributes too, and one of the 8 needs both.</td><td>refuted</td></tr>
</tbody></table></div>
</section>
<section id="fix"><h2>8. The correction and why it works</h2>
<figure><pre>  square-nut.xml, 5 boxes
- friction="0.95 0.3 0.1"
+ friction="0.95 0.005 0.1"

  panda_gripper.xml, 2 pads
- friction = "2 0.05 0.0001"
+ friction = "2 0.005 0.0001"</pre>
<figcaption>Listing 2. The demonstration correction, shortened to the changed attribute [E6]. Only the twisting coefficients change, to MuJoCo’s default. The twisting torque that a point should add is close to zero, because the contact points already lie at the pad’s edge; every value from 0 to 0.005 m gives the same results (table below).</figcaption></figure>
{step(8, "With the small coefficient, a pad can hardly exceed its physical ceiling.",
 fr(ab(ms("M","k")), mi("μ")+ms("N","k")+rmax)+mo("≤")+mn("1")+mo("+")+fr(mi("β"), mi("μ")+rmax),
 "Sliding friction gives at most the ceiling (2), and the twisting coefficient adds at most "+be+Nk+", eq. (5); divide by the ceiling as in (6).",
 "Follows: an upper bound for the simulated pad (sliding and twisting cannot both be at their limits, so it is not reached). It is close to the physical bound of 1 only when "+be+" is small compared with "+mu+Rm+" = 22.6 mm.",
 "Here: 1 + 0.22 = 1.22 with 0.005 m, against 1 + 13.3 = 14.3 as is. Logged maxima from 5.8 s to 7.2 s: 0.99 corrected, 2.88 as is [E1].",
 [f"|{Mk}| ≤ {mu}{Nk}{Rm} + {be}{Nk}."+r_("sliding part (2) plus twisting part (5)"), f"Divide by {mu}{Nk}{Rm}: the first term gives 1, the second {be}/({mu}{Rm})."+r_("as in (6)"), "Numbers: 0.005/0.02263 = 0.22; 0.3/0.02263 = 13.3."+r_("arithmetic")])}
<div class="scroll"><table>
<thead><tr><th>Twisting coefficient, nut / pads (m)</th><th>Successes in 40 episodes</th><th>Results that differ from as is</th><th>Results that differ from corrected</th></tr></thead>
<tbody>
<tr><td>0.3 / 0.05 (as is)</td><td>{v("as is",1)}</td><td>–</td><td>{v("as is",3)}</td></tr>
<tr><td>0.005 / 0.05 (nut only)</td><td>{v("nut_only",1)}</td><td>{v("nut_only",2)}</td><td>{v("nut_only",3)}</td></tr>
<tr><td>0.1 / 0.1</td><td>{v("tw_0.1",1)}</td><td>{v("tw_0.1",2)}</td><td>{v("tw_0.1",3)}</td></tr>
<tr><td>0.05 / 0.05</td><td>{v("tw_0.05",1)}</td><td>{v("tw_0.05",2)}</td><td>{v("tw_0.05",3)}</td></tr>
<tr><td>0.02 / 0.02</td><td>{v("tw_0.02",1)}</td><td>{v("tw_0.02",2)}</td><td>{v("tw_0.02",3)}</td></tr>
<tr><td>0.01 / 0.01</td><td>{v("tw_0.01",1)}</td><td>{v("tw_0.01",2)}</td><td>{v("tw_0.01",3)}</td></tr>
<tr><td><b>0.005 / 0.005 (corrected)</b></td><td>{v("corrected (demo.diff)",1)}</td><td>{v("corrected (demo.diff)",2)}</td><td>{v("corrected (demo.diff)",3)}</td></tr>
<tr><td>0.002 / 0.002</td><td>{v("tw_0.002",1)}</td><td>{v("tw_0.002",2)}</td><td>{v("tw_0.002",3)}</td></tr>
<tr><td>0 / 0</td><td>{v("tw_0",1)}</td><td>{v("tw_0",2)}</td><td>{v("tw_0",3)}</td></tr>
</tbody></table></div>
<p>An episode is one attempt from picking up the nut to letting it go. The table covers 40 of them: 20 start with the robot and the nut placed as in recordings of a person steering the robot, 20 from random positions [E4]. Of the 8 changed results, 7 turn from success to failure and one from failure to success. Correcting the nut alone changes fewer results, because the pads’ 0.05 m then takes over at the pads by equation (4); at the peg, 0.005 m counts.</p>
</section>
<section id="open"><h2>9. What remains open</h2>
<div class="scroll"><table>
<thead><tr><th>Open point</th><th>Bearing on the result</th></tr></thead>
<tbody>
<tr><td>The real friction of the hand’s rubber tip on a nut is not published; the model’s {mu} = 2 lies within the 1.0 to 4.0 of solids on rubber [S5].</td><td>A smaller {mu} lowers the ceiling (2) and makes the excess larger; at the simulated grip force even 4.0 does not remove it (section 7).</td></tr>
<tr><td>The corrected grip turns 5° at 0.31 N m in the bench test, 0.8 times the 0.38 N m that two pads with evenly spread pressure would give (2 × 2 × 15.6 N × 6.1 mm; 6.1 mm is the average distance from O, expander of step 2) [E3].</td><td>Evenly spread pressure is the likely real case, the ceiling of 0.71 N m the extreme one. The corrected grip resists 20 % less than the likely case; as is, it resists 10 times more.</td></tr>
<tr><td>The simulated hand grips with 12.6 to 15.1 N per pad at 6.65 s; the real hand grips with 30 to 70 N [S6]. The manual does not say whether this is the force of each finger or of both together; the test takes it per finger, the case less favourable to the claim.</td><td>It decides how many results change: 8 of 40 at the simulated force, {gn("30 N")} at 30 N and {gn("70 N")} at 70 N ({gf["30 N"][4]} and {gf["70 N"][4]} of them among the 8) [E7]. The 13.3 of (6) does not depend on it.</td></tr>
<tr><td>The program that moves the hand does not react to a turning nut; a person or a better program might.</td><td>It affects how many results change, not the torque that breaks (3).</td></tr>
<tr><td>Seven other objects of the simulator carry the same 0.3 m (bottle, bread, can, cereal, lemon, milk, round nut), and the three-finger Jaco hand has 0.5 m [E6].</td><td>Not tested here; a general correction must cover them.</td></tr>
</tbody></table></div>
</section>
<section id="sources"><h2>Sources</h2>
<p><b>References</b> (numbers as in the case)</p>
<ul class="src">
<li>[S1] MuJoCo 3.9.0 documentation. Computation, “Contact”, condim = 4: “Torsional friction coefficients have units of length which can be interpreted as the diameter of the surface contact patch”, https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/computation/index.rst ; XML reference, geom/friction, default "1 0.005 0.0001", https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/XMLreference.rst ; Modeling, “Contact parameters”: “the element-wise maximum of each friction coefficient over the two geoms is used”, https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/modeling.rst</li>
<li>[S2] Franka Robotics, official description of the Franka Hand, franka_hand.xacro, collision box “rubber tip with which to grasp”: 17.5 × 15.2 × 18.5 mm (the gripping face is 17.5 × 18.5 mm), https://raw.githubusercontent.com/frankaemika/franka_ros/develop/franka_description/robots/common/franka_hand.xacro</li>
<li>[S3] M. Ciocarlie, C. Lackner, P. Allen, “Soft Finger Model with Adaptive Contact Geometry for Grasping and Manipulation Tasks”, appendix, eq. (14): each contact point contributes its distance from the centre times {mu} times its pressure to the largest frictional moment, https://roam.me.columbia.edu/sites/default/files/content/papers/haptics07_contact.pdf</li>
<li>[S4] robosuite repository, https://github.com/ARISE-Initiative/robosuite : history of square-nut.xml (0.3 since commit db4a44ff, 2018-10-26) and of panda_gripper.xml (0.05 since commit 770ee4fd, 2020-02-08); documentation and issues searched for torsional friction, no rationale found.</li>
<li>[S5] TeachEngineering (New York University), table of friction coefficients, row “Solids – Rubber”: static 1.0 to 4.0, https://www.teachengineering.org/content/nyu_/activities/nyu_heavy/nyu_heavy_activity1_coftable.pdf</li>
<li>[S6] Franka Emika, Product Manual Franka Hand, April 2022, section 5 “Technical specifications”, mechanical data, page 12: “Grasping (continuous) force [N] adjustable: 30-70”, https://download.franka.de/documents/220010_Product%20Manual%20Franka%20Hand_1.0_EN.pdf</li>
</ul>
<p><b>Evidence</b> (paths in the case directory)</p>
<ul class="src">
<li>[E1] evidence/twist.py and evidence/page_numbers.md: torques, use {U} and angle {th} at every step of runs/as_is and runs/corrected (seed 4).</li>
<li>[E2] evidence/balance.py, evidence/balance_as_is.json, evidence/balance_corrected.json: every force and torque on the nut at 6.65 s.</li>
<li>[E3] evidence/grip_test.py and evidence/grip_test.md: the bench test without a robot.</li>
<li>[E4] evidence/variants.py and evidence/variants.md: results for other coefficients.</li>
<li>[E5] evidence/flips.md: the comparison with harmless changes.</li>
<li>[E6] demo.diff and the model files at the pinned commit: robosuite/models/assets/objects/square-nut.xml lines 9–13, robosuite/models/assets/grippers/panda_gripper.xml lines 35 and 45 (finger bodies: lines 32 and 42); the peg: robosuite/models/assets/arenas/pegs_arena.xml line 46; the Jaco hand: robosuite/models/assets/grippers/jaco_three_finger_gripper.xml line 77.</li>
<li>[E7] evidence/mkgrip.sh, evidence/grip_force.sh, evidence/grip_force.py and evidence/grip_force.md: the correction at 30 N and 70 N per pad, 40 episodes each with harmless controls, and the pads’ torques in seeds 4 and 7.</li>
</ul>
</section>
</main>
</body>
</html>
'''
open(out, "w").write(H); print("written", out, len(H), "missing" if "?" in "".join(v(k, 1) for k in ("tw_0.1", "tw_0.05", "tw_0.02", "tw_0.01")) else "all variants in")

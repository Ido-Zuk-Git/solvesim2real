"""The figures of explanation.html, drawn from the evidence files.  usage: build_figures.py EVIDENCEDIR OUT.json"""
import json
import math
import sys

from draw import *  # noqa: F403

E, out = sys.argv[1], sys.argv[2]
J = lambda f: json.load(open(E + "/" + f))  # noqa: E731
H, W, G, K = J("hand_alone.json"), J("opening_law.json"), J("run_grip.json"), J("run_contacts.json")["corrected"]["grip"]
A, C = G["as_is"]["rows"], G["corrected"]["rows"]
at = lambda R, t: min(R, key=lambda r: abs(r["t"] - t))  # noqa: E731
F = {}
T1, T2 = 6.9, 8.5
a, c = at(A, T1), at(C, T1)
a2, b2 = 11.7, 7.7  # half width and half depth of the bar


B2 = b2


def bar(P0, k, r, yt):
    """the bar's section where it crosses the middle of the fingers; u from the fingers' end, v from the grip plane"""
    th = math.radians(r["turn"])
    o = (P0 + k * r["v"], yt - k * r["u"])
    b2 = B2 / math.cos(math.radians(r["tilt"][0]))  # the leaning bar cut by the plane of the drawing
    q = [(x * math.cos(th) + y * math.sin(th), -x * math.sin(th) + y * math.cos(th)) for x, y in ((-a2, -b2), (a2, -b2), (a2, b2), (-a2, b2))]
    return pg([(o[0] + k * x, o[1] + k * y) for x, y in q], "barx"), o


# ---- Figure 1 (a), (b): the two hands at 6.9 s
def panel(tag, name, real, r):
    k, cx, yt = 4.0, 210, 268
    mount = H[name]["mount_mm"]
    b, P, palm = hand(cx, yt, k, real, r["opening"], mount)
    s = [tx(8, 20, tag), pg([(70, palm - 34), (350, palm - 34), (350, palm), (70, palm)], "ground"), tx(210, 42, "palm of the hand", a="middle"), ln(210, 47, 210, palm - 16, "guide")]
    s += b
    sec, o = bar(cx, k, r, yt)
    s += [sec, tx(o[0], o[1] - 4, "handle bar", a="middle")]
    zp = 36.0 if real else 33.0
    yb = P(0, zp)[1]
    X = 392
    s += [ln(P(14, zp)[0], yb, X + 6, yb, "guide"), ln(350, palm, X + 6, palm, "guide"), dim(X, palm, X, yb), tx(X + 8, palm + (yb - palm) * 0.3 + 5, "c", "")]
    X2 = 452
    s += [ln(P(14, 53.9)[0], yt, X2 + 6, yt, "guide"), ln(o[0] + 4, o[1], X2 + 6, o[1], "guide"), dim(X2, o[1], X2, yt), tx(X2 - 8, (o[1] + yt) / 2 + 24, "u", "", "end")]
    xl, xr = P(0, 50, -1)[0] - (k * -0.0), P(0, 50)[0]
    s += [ln(xl, yt, xl, yt + 26, "guide"), ln(xr, yt, xr, yt + 26, "guide"), dim(xl, yt + 20, xr, yt + 20), tx((xl + xr) / 2, yt + 42, "w " + '<tspan class="meas">◉</tspan>', "", "middle")]
    s += [ar(P(33, 44, -1)[0], P(0, 44)[1], P(16, 44, -1)[0], P(0, 44)[1]), tx(P(33, 44, -1)[0], P(0, 44)[1] - 8, "Q", "ft")]
    s += [tx(P(22, 44, -1)[0], yt + 20, "finger 2", a="middle"), tx(P(22, 50)[0], yt + 20, "finger 1", a="middle")]
    if abs(r["v"]) > 1:  # the bar's middle beside the grip plane
        y = P(0, 33.2)[1]
        s += [ln(cx, palm + 4, cx, yt, "guide"), ln(o[0], o[1] + 4, o[0], y + 4, "guide"), ar(cx + 22, y, cx, y, "dim", 7), ar(o[0] - 18, y, o[0], y, "dim", 7), tx(cx + 26, y + 5, "e", "")]
    return svg(480, 318, s, tag, "inset")


F["f1a"] = panel("(a) as is, 6.9 s", "as_is", False, a)
F["f1b"] = panel("(b) corrected, 6.9 s", "corrected", True, c)
# ---- Figure 1 (c): one finger, every length
k, x0, y0 = 4.6, 150, 300
Z = lambda z: y0 - k * (53.9 - z)  # noqa: E731
S = lambda s: x0 + k * s  # noqa: E731
b = [tx(8, 20, "(c) finger 1 alone: real outline, wedge dashed"), ln(x0, Z(-3), x0, y0 + 16, "guide"), tx(x0 - 6, y0 + 34, "grip plane", a="middle")]
for poly in REAL: b.append(pg([(S(s), Z(z)) for s, z in poly], "body"))
for poly in REAL_PAD: b.append(pg([(S(s), Z(z)) for s, z in poly], "pad"))
b.append(pg([(S(s), Z(z)) for s, z in SIM[0]], "ref"))
b += [ar(x0 + 150, Z(0), x0 + 150, Z(16), "ax"), tx(x0 + 158, Z(14), "z", ""), ln(S(26.3), Z(0.1), x0 + 158, Z(0.1), "guide"), tx(x0 + 164, Z(0) + 5, "0: mount")]
zz = 27
b += [dim(x0, Z(zz), S(17.4 - (zz - 18) * 9.4 / 18), Z(zz)), tx(x0 + 20, Z(zz) - 7, "s", "")]
b += [ln(x0 - 40, Z(36), x0, Z(36), "guide"), ln(x0 - 40, Z(0), x0, Z(0), "guide"), dim(x0 - 34, Z(0), x0 - 34, Z(36)), tx(x0 - 42, Z(18), "z" + ub("p"), "", "end")]
b += [ln(x0 - 94, Z(53.9), x0, Z(53.9), "guide"), ln(x0 - 94, Z(0), x0 - 40, Z(0), "guide"), dim(x0 - 88, Z(0), x0 - 88, Z(53.9)), tx(x0 - 96, Z(27), "L", "", "end")]
b += [tx(S(20), Z(53), "pad, μ", "p"), ln(S(6), Z(51), S(19.5), Z(52), "guide"), tx(S(19), Z(46), "bend (the hollow)"), ln(S(18.5), Z(45), S(13), Z(31), "guide")]
F["f1c"] = svg(480, 342, b, "one finger with its lengths", "inset")
# ---- Figure 1 (d): bar and forces when the hand is told to open
k, cx, yt = 5.0, 215, 318
b = [tx(8, 20, "(d) a bar behind the fingertips: forces on finger 2")]
P = lambda s, z: (cx - k * s, yt - k * (53.9 - z))  # noqa: E731
for poly in REAL: b.append(pg([P(s, z) for s, z in poly], "body"))
for poly in REAL_PAD: b.append(pg([P(s, z) for s, z in poly], "pad"))
bx, by = cx + 2, P(0, 36)[1]
b += [pg([(bx - k * 6, by - 2 * k * b2), (bx - k * 6 + 2 * k * a2, by - 2 * k * b2), (bx - k * 6 + 2 * k * a2, by), (bx - k * 6, by)], "barx"), tx(bx + 30, by - 32, "handle bar", a="middle")]
b += [ln(bx - k * 6, by - 2 * k * b2 - 6, bx - k * 6, by - 2 * k * b2 - 20, "guide"), ln(bx - k * 6 + 2 * k * a2, by - 2 * k * b2 - 6, bx - k * 6 + 2 * k * a2, by - 2 * k * b2 - 20, "guide"), dim(bx - k * 6, by - 2 * k * b2 - 14, bx - k * 6 + 2 * k * a2, by - 2 * k * b2 - 14), tx(bx - k * 6 + k * a2, by - 2 * k * b2 - 20, "2a", "", "middle")]
xb = bx - k * 6 + 2 * k * a2 + 18
b += [dim(xb, by - 2 * k * b2, xb, by), tx(xb + 8, by - k * b2 + 5, "2b", "")]
px = cx - k * 3
b += [ar(px, by, px, by + 62), tx(px - 7, by + 58, "N", "ft", "end"), ar(px, by + 7, px + 74, by + 7), tx(px + 80, by + 14, "friction, at most μN", "ft"), ar(cx - k * 15, P(0, 47)[1], cx - k * 15 - 70, P(0, 47)[1]), tx(cx - k * 15 - 76, P(0, 47)[1] - 10, "Q" + ub("o"), "ft", "middle")]
b += [tx(cx - k * 15 - 104, P(0, 47)[1] + 22, "opening", "ft")]
b += [ci(430, 60, 12, "pl"), ln(430, 60, 430, 52, "pl"), ln(430, 60, 436, 63, "pl"), tx(412, 65, "t", "", "end")]
F["f1d"] = svg(480, 332, b, "forces on a finger hooked behind the bar", "inset")
# ---- Figure 1 (e): door from above
hx, hy, R0 = 70, 70, 250
th = math.radians(a["door"][0])
b = [tx(8, 20, "(e) the door from above"), pg([(hx, hy - 34), (hx + R0 + 30, hy - 34), (hx + R0 + 30, hy - 6), (hx, hy - 6)], "ground"), tx(hx + 130, hy - 15, "cabinet", a="middle"), ln(hx, hy, hx + R0, hy, "ref"), tx(hx + R0 + 6, hy + 6, "shut", "rt lab")]
e = (hx + R0 * math.cos(th), hy + R0 * math.sin(th))
b += [ln(hx, hy, *e, "body", 'style="stroke-width:7"'), tx(e[0] + 10, e[1] + 6, "door"), ci(hx, hy, 5, "", 'style="fill:var(--fg)"'), tx(hx - 8, hy + 24, "hinge", a="middle"), arc(hx, hy, 120, 0, th, "dim"), tx(hx + 130, hy + 42, "θ " + '<tspan class="meas">◉</tspan>', "")]
F["f1e"] = svg(480, 214, b, "the door from above", "inset")
# ---- Figure 1 (f): distances from the flange, as is and real
k, y0 = 2.3, 52
Yf = lambda h: y0 + k * h  # noqa: E731
b = [tx(8, 20, "(f) distances from the flange: left as is, right real"), ln(50, y0, 430, y0, "body"), tx(240, y0 - 8, "flange: the hand is bolted to the arm here", a="middle")]
b += [pg([(50, Yf(0)), (430, Yf(0)), (430, Yf(66)), (50, Yf(66))], "ground"), tx(250, Yf(24), "hand", a="middle"), tx(240, Yf(66) + 20, "palm", a="middle")]
for x, hm, polys, pads in ((120, 52.4, SIM, SIM_PAD), (330, 58.4, REAL, REAL_PAD)):
    for poly, c_ in [(p, "body") for p in polys] + [(p, "pad") for p in pads]: b.append(pg([(x + k * q, Yf(hm + z)) for q, z in poly], c_))
    b += [dim(x - 14, Yf(0), x - 14, Yf(hm)), ln(x - 20, Yf(hm), x + 6, Yf(hm), "guide"), tx(x - 20, Yf(24), "h" + ub("m"), "", "end"), tx(x + 2, Yf(20), f"{hm} mm")]
b += [dim(215, Yf(0), 215, Yf(66)), tx(223, Yf(48), "h" + ub("p"), ""), tx(243, Yf(48), "66.0 mm")]
F["f1f"] = svg(480, 322, b, "distances from the flange", "inset")
# ---- Figure 1 (g): the lean of the bar, finger 2 seen from the grip plane, corrected, 6.9 s
k, cx, y0 = 5.0, 235, 44
X, Z = (lambda x: cx + k * x), (lambda z: y0 + k * z)  # noqa: E731
q, zc, d, ze = math.radians(K["phi"]), 53.9 - K["u"], K["eq_2b"]["d"], K["eq_2b"]["z_e"]
ax_ = lambda x: zc - x * math.tan(q)  # noqa: E731
h = b2 / math.cos(q)
b = [tx(8, 20, "(g) finger 2 seen from the grip plane, corrected, 6.9 s")]
b += [pg([(X(x), Z(z)) for x, z in ((-10.5, 0.1), (10.5, 0.1), (10.5, 19), (9, 36), (-9, 36), (-10.5, 19))], "body"), pg([(X(x), Z(z)) for x, z in ((-9, 36), (9, 36), (9, 54), (-9, 54))], "pad"), tx(X(0), Z(46), "pad", a="middle")]
b += [pg([(X(x), Z(ax_(x) + o)) for x, o in ((-24, -h), (24, -h), (24, h), (-24, h))], "barx"), ln(X(-24), Z(ax_(-24)), X(24), Z(ax_(24)), "guide"), tx(X(-31), Z(16.5), "handle bar")]
b += [ln(X(-d) - 6, Z(zc), X(39), Z(zc), "guide"), dim(X(-d), Z(zc), X(-d), Z(ax_(-d))), tx(X(-d) - 6, Z(26.2), "d tan φ", "", "end"), arc(X(0), Z(zc), 100, 0, -q, "dim"), tx(X(21.5), Z(zc) - 12, "φ", "")]
b += [dim(X(36), Z(zc), X(36), Z(53.9)), ln(X(9), Z(53.9), X(39), Z(53.9), "guide"), tx(X(37.5), Z(40), "u", "")]
b += [dim(X(14), Z(ax_(14)), X(14), Z(ax_(14) + h)), tx(X(13), Z(ax_(14) + h) + 19, "b/cos φ", "")]
b += [ln(X(-36), Z(0), X(-10.5), Z(0), "guide"), ln(X(-36), Z(ze), X(-d), Z(ze), "guide"), dim(X(-34), Z(0), X(-34), Z(ze)), tx(X(-35.5), Z(17), "z" + ub("edge"), "", "end")]
b += [ci(X(-d), Z(ze), 5, "", 'style="fill:var(--force)"'), ln(X(-d) - 3, Z(ze) + 5, X(-13), Z(44), "guide"), tx(X(-12), Z(47.5), "touches here", "ft", "end")]
b += [ln(X(0), Z(zc), X(0), Z(58), "guide"), ln(X(-d), Z(ze), X(-d), Z(58), "guide"), dim(X(-d), Z(57), X(0), Z(57)), tx(X(-d / 2), Z(57) + 19, "d", "", "middle")]
F["f1g"] = svg(480, 356, b, "the leaning bar seen along the closing direction", "inset")


def curve(R, X, Y, key, t0, t1):
    f = (lambda r: r["door"][0]) if key == "door" else (lambda r: r[key])
    return [(X(r["t"]), Y(f(r))) for r in R if t0 <= r["t"] <= t1 and f(r) is not None]


# ---- Figure 3: door angle, Figure 4: opening
t0, t1 = 5.0, 14.2
X, Y, b = axes(t0, t1, 0, 90, range(5, 15), (0, 30, 60, 90), "t (s)", "θ (°)")
b += [ln(X(t0), Y(81), X(t1), Y(81), "guide"), tx(X(5.1), Y(81) - 6, "counts as open: 81°"), ln(X(7.65), Y(0), X(7.65), Y(74), "guide"), tx(X(7.55), Y(66), "told to open", a="end"),
      pl(curve(A, X, Y, "door", t0, t1), "vs"), pl(curve(C, X, Y, "door", t0, t1), "rs"), tx(X(9.6), Y(64), "as is ◉", "vt"), tx(X(10.6), Y(35), "corrected ◉", "rt")]
F["f3"] = svg(480, 330, b, "door angle against time")
t1 = 12.0
X, Y, b = axes(t0, t1, 0, 90, range(5, 13), (0, 20, 40, 60, 80), "t (s)", "w (mm)")
b += [ln(X(t0), Y(2 * a2), X(t1), Y(2 * a2), "pl"), tx(X(10.95), Y(25.5), "bar: 2a = 23.4", "p", "end"), ln(X(7.65), Y(0), X(7.65), Y(84), "guide"), tx(X(7.55), Y(66), "told to open", a="end"),
      pl(curve(A, X, Y, "opening", t0, t1), "vs"), pl(curve(C, X, Y, "opening", t0, t1), "rs"), tx(X(8.6), Y(82), "as is ◉", "vt"), tx(X(9.0), Y(8), "corrected ◉", "rt")]
F["f4"] = svg(480, 330, b, "opening of the fingers against time")
# ---- Figure 5: opening against depth, gripper alone
X, Y, b = axes(0, 40, 0, 30, (0, 10, 20, 30, 40), (0, 10, 20, 30), "u (mm)", "w (mm)")
for name, cl, lab in (("as_is", "vs", "vt"), ("corrected", "rs", "rt")):
    law = W[name]["11.7x7.7"]
    umax = H[name]["palm_to_tip_mm"] - b2
    b.append(pl([(X(float(u)), Y(v["law_mm"])) for u, v in law.items() if float(u) <= umax], cl))
    for u, v in H[name]["bar"]["11.7x7.7"].items():
        if v: b.append(ci(X(float(u)), Y(v["opening_mm"]), 3.6, "vd" if name == "as_is" else "", "" if name == "as_is" else 'style="fill:var(--ref)"'))
    b += [ln(X(umax), Y(0), X(umax), Y(3.2 if name == "as_is" else 9), "guide")]
b += [tx(X(3), Y(26), "wedge: always stopped by the bar", "vt"), tx(X(24.6), Y(12), "real shape:", "rt", "end"), tx(X(24.6), Y(8.6), "closes behind it", "rt", "end")]
F["f5"] = svg(480, 330, b, "opening at which the fingers stop against depth of the bar")
# ---- Figure 6: inner surface
X, Y, b = axes(0, 54, -2, 20, (0, 18, 36, 54), (0, 5, 10, 15, 20), "z (mm)", "s (mm)")
b += [ln(X(0), Y(0), X(54), Y(0), "guide"), ln(X(0), Y(a2), X(54), Y(a2), "pl"), tx(X(53.5), Y(a2) - 6, "half the bar: a = 11.7", "p", "end")]
for name, cl in (("as_is", "vs"), ("corrected", "rs")):
    f = H[name]["finger"]
    b.append(pl([(X(z), Y(s)) for z, s in zip(f["z_mm"], f["inner_mm"]["x=4"]) if s is not None], cl))
b += [tx(X(7), Y(3.4), "wedge, as is", "vt"), tx(X(25), Y(16.5), "real shape", "rt")]
F["f6"] = svg(480, 330, b, "distance of the finger's inner surface from the grip plane")
json.dump(F, open(out, "w"))

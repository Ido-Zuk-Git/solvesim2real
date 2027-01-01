"""The figures of explanation.html, drawn from the evidence files.  usage: build_figures.py CASEDIR OUT.json   (prints nothing else)"""
import csv, json, math, sys
C = sys.argv[1]; E = C + "/evidence/"
J = lambda f: json.load(open(E + f))
G, A, R = J("geometry.json"), J("door_alone.json"), J("run_door.json")
jain = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(E + "jain_cabinet.csv"))]
def ln(x1, y1, x2, y2, c="ax", ex=""): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{c}" {ex}/>'
def tx(x, y, s, c="lab", a="start"): return f'<text x="{x:.1f}" y="{y:.1f}" class="{c}" text-anchor="{a}">{s}</text>'
def ub(s): return f'<tspan dy="4" style="font-size:12px">{s}</tspan><tspan dy="-4">&#8203;</tspan>'
def pl(p, c): return '<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in p) + f'" class="{c}"/>'
def pg(p, c): return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in p) + f'" class="{c}"/>'
def head(x, y, a, c, n=11):
    d = lambda b, l: (x - l * math.cos(a + b), y - l * math.sin(a + b)); return pg([(x, y), d(.42, n), d(-.42, n)], c + " head")
def ar(x1, y1, x2, y2, c="f"): return ln(x1, y1, x2, y2, c) + head(x2, y2, math.atan2(y2 - y1, x2 - x1), c)
def arc(cx, cy, r, a0, a1, c, tip=True):
    p = [(cx + r * math.cos(a0 + (a1 - a0) * i / 24), cy + r * math.sin(a0 + (a1 - a0) * i / 24)) for i in range(25)]
    return pl(p, c) + (head(*p[-1], math.atan2(p[-1][1] - p[-3][1], p[-1][0] - p[-3][0]), c) if tip else "")
def svg(w, h, body, lab, cls="plot"): return f'<svg viewBox="0 0 {w} {h}" class="{cls}" role="img" aria-label="{lab}" xmlns="http://www.w3.org/2000/svg">\n' + "\n".join(body) + "\n</svg>"
def axes(x0, x1, y0, y1, xt, yt, xl, yl, W=480, H=330, L=58, Rr=18, T=34, B=48):
    X = lambda v: L + (v - x0) / (x1 - x0) * (W - L - Rr); Y = lambda v: H - B - (v - y0) / (y1 - y0) * (H - T - B)
    b = [ln(L, H - B, W - Rr, H - B), ln(L, T, L, H - B)]
    for v in xt: b += [ln(X(v), H - B, X(v), H - B + 5), tx(X(v), H - B + 21, f"{v:g}", a="middle")]
    for v in yt: b += [ln(L - 5, Y(v), L, Y(v)), tx(L - 9, Y(v) + 5, f"{v:g}", a="end")]
    return X, Y, b + [tx(W - Rr, H - 6, xl, "", "end"), tx(6, 18, yl, "")]
S = json.load(open(E + "scene_numbers.json"))
th = math.radians(S["theta_r"]); F = {}
# ---- Figure 1(a): top view, to scale
k = 0.5; hx, hy = 392, 262; front = hy - k * (G["T_hinge_to_door_back_mm"] + G["c_gap_door_back_to_carcass_mm"])
q = lambda x, y, a: (hx + k * (x * math.cos(a) - y * math.sin(a)), hy - k * (x * math.sin(a) + y * math.cos(a)))   # x right, y into the cabinet, turned by the opening angle
w, e, T, r = G["door_width_mm"], G["e_hinge_to_door_edge_mm"], G["T_hinge_to_door_back_mm"], G["handle_radius_mm"]
xl, xr = hx - k * 526, hx + k * 15; back = front - k * 201 * 2; t30 = 15
b = [tx(8, 20, "(a) from above, to scale"), pg([(xl, front), (xl, back + 0), (xr, back + 0), (xr, front), (xr - t30, front), (xr - t30, back + t30), (xl + t30, back + t30), (xl + t30, front)], "ground"),
     tx((xl + xr) / 2, back + 60, "cabinet (carcass)", a="middle"),
     pg([q(e - w, 1, 0), q(e, 1, 0), q(e, T, 0), q(e - w, T, 0)], "ref"), tx(xl + 24, front - 8, "door shut", "rt lab")]
D = lambda x, y: q(x, y, th)
b += [pg([D(e - w, 1), D(e, 1), D(e, T), D(e - w, T)], "body")]
hp = D(-r, -30); b += [pg([D(-r - 14, -27), D(-r + 14, -27), D(-r + 14, -33), D(-r - 14, -33)], "pad")]
nx, ny = -math.sin(th), math.cos(th)            # direction of opening on the page (door's free end moves toward the viewer): perpendicular to the door
nx = math.sin(th); fo = (hp[0] + 46 * nx, hp[1] + 46 * ny); b += [ar(*hp, *fo), tx(fo[0] + 8, fo[1] + 4, "F" + ub("o"), "ft")]
b += [arc(hx, hy, 150, math.pi, math.pi - th, "dim"), ln(hx - 148, hy + 12, hx - 120, hy - 38, "guide"), tx(hx - 118, hy - 42, "θ", "")]
o = 30; p1 = (hx + o * nx, hy + o * ny); p2 = (hx - k * r * math.cos(th) + o * nx, hy + k * r * math.sin(th) + o * ny)
b += [ln(hx, hy, *p1, "guide"), ln(*D(-r, 0), *p2, "guide"), ln(*p1, *p2, "dim"), tx((p1[0] + p2[0]) / 2 + 20, (p1[1] + p2[1]) / 2 + 20, f"r = {r/1000:.3f} m", "")]
cm = D(e - w / 2, T / 2); b += [f'<circle cx="{cm[0]:.1f}" cy="{cm[1]:.1f}" r="4" style="fill:var(--param)"/>', ln(cm[0], cm[1], cm[0], hy + 112, "guide"), tx(cm[0], hy + 130, "m, σ", "p", "middle")]
b += [f'<circle cx="{hx}" cy="{hy}" r="4.5" style="fill:var(--fg)"/>', tx(hx + 12, hy + 6, "H", ""), tx(hx + 8, hy + 30, "I, b", "p"),
      f'<circle class="pl" cx="28" cy="{hy+30}" r="12"/>', ln(28, hy + 30, 28, hy + 22, "pl"), ln(28, hy + 30, 34, hy + 33, "pl"), tx(46, hy + 35, "t", "")]
F["f1a"] = svg(480, 420, b, "top view of the cabinet with its door open", "inset")
# ---- Figure 1(b): torques about H on the free door
cx, cy = 372, 60; L = 300; an = math.radians(20); tip = (cx - L * math.cos(an), cy + L * math.sin(an))
b = [tx(8, 20, "(b) torques about H on the door"), ln(cx, cy, *tip, "body", 'style="stroke-width:7"'), f'<circle cx="{cx}" cy="{cy}" r="5" style="fill:var(--fg)"/>', tx(cx + 12, cy + 6, "H", "")]
def tq(rr, s, op, c="f"):                       # op: +1 turns the door open (counter-clockwise on the page: free end moves down)
    a = math.pi - an; return arc(cx, cy, rr, a + op * .16, a - op * .17, c) + s
b += [arc(cx, cy, 262, math.pi - an - .05, math.pi - an - .22, "v"), tx(cx - 262 * math.cos(an + .22) + 14, cy + 262 * math.sin(an + .22) + 4, "ω, θ increasing", "vt"), tx(300, 116, "red: toward shut", "ft")]
for rr, s, op, c in ((215, "τ" + ub("s"), -1, "f"), (155, "τ" + ub("f") + ", bω", -1, "f"), (95, "τ" + ub("c"), -1, "f")):
    aa = math.pi - an - op * .17; ex = (cx + rr * math.cos(aa), cy + rr * math.sin(aa)); b += [arc(cx, cy, rr, math.pi - an + op * .17, aa, c), tx(ex[0] - 4, ex[1] - 8, s, "ft", "middle")]
F["f1b"] = svg(480, 214, b, "torques on the door about its hinge", "inset")
# ---- Figure 1(c): the hinge corner at the largest overlap
k2 = 7.6; hx, hy = 250, 316; a = math.atan2(e, T); c = G["c_gap_door_back_to_carcass_mm"]
q2 = lambda x, y, a: (hx + k2 * (x * math.cos(a) - y * math.sin(a)), hy - k2 * (x * math.sin(a) + y * math.cos(a)))
fy = hy - k2 * (T + c)
b = [tx(8, 20, f"(c) hinge corner, θ = {math.degrees(a):.0f}°"), pg([(hx - k2 * 15, 34), (hx + k2 * 15, 34), (hx + k2 * 15, fy), (hx - k2 * 15, fy)], "ground"), tx(hx + 20, 52, "carcass side", a="start"),
     pg([q2(-27, 1, a), q2(e, 1, a), q2(e, T, a), q2(-27, T, a)], "body"), ln(hx - k2 * 15, fy, hx + k2 * 15, fy, "ax"),
     f'<circle cx="{hx}" cy="{hy}" r="5" style="fill:var(--fg)"/>', tx(hx - 8, hy + 22, "H", "", "end")]
cr = q2(e, T, a); b += [ln(hx, hy, hx, fy, "guide"), ln(hx, hy, *q2(0, T, a), "dim"), tx(q2(0, T * .45, a)[0] - 12, q2(0, T * .45, a)[1], "T", "", "end"), ln(*q2(0, T, a), *cr, "dim", 'style="stroke-width:4"'), tx(q2(e * .5, T * .86, a)[0], q2(e * .5, T * .86, a)[1] + 4, "e", "", "middle"),
     ln(cr[0], cr[1], hx + 175, cr[1], "guide"), ln(hx + k2 * 15, fy, hx + 175, fy, "guide"), tx(hx + 180, (cr[1] + fy) / 2 + 5, "δ", ""), arc(hx, hy, 150, -math.pi / 2, -math.pi / 2 - a, "dim", False), tx(hx - 12, hy - 118, "θ", "", "end"),
     ln(hx + 150, fy, hx + 150, hy, "dim"), ln(hx, hy, hx + 158, hy, "guide"), tx(hx + 158, (fy + hy) / 2 + 30, "T + c", "")]
F["f1c"] = svg(480, 350, b, "the door's back edge inside the carcass", "inset")
# ---- Figure 3: angle against time
rows = {s: list(R[s]["doors"].values())[S["door"]]["rows"] for s in R}; t0, t1 = S["t0"], S["t1"]
X, Y, b = axes(t0, t1, 0, 90, range(int(math.ceil(t0)), int(t1) + 1), (0, 30, 60, 90), "t (s)", "θ (°)")
ok = math.degrees(.9 * 1.57); b += [ln(X(t0), Y(ok), X(t1), Y(ok), "guide"), tx(X(t0) + 6, Y(ok) - 6, "counts as open: 81°")]
b += [pl([(X(x[0]), Y(max(0, x[1]))) for x in rows[s] if t0 <= x[0] <= t1], c) for s, c in (("as_is", "vs"), ("corrected", "rs"))]
b += [ln(X(v), Y(0), X(v), Y(48), "guide") for v in (S["rel_as"], S["touch_as"])] + [tx(X((S["rel_as"] + S["touch_as"]) / 2), Y(50), "hand off the door", a="middle"), tx(X(S["lab_as"][0]), Y(S["lab_as"][1]), "as is ◉", "vt"), tx(X(S["lab_fix"][0]), Y(S["lab_fix"][1]), "corrected ◉", "rt")]
F["f3"] = svg(480, 330, b, "door angle against time, as is and corrected")
# ---- Figure 4: the measured force
X, Y, b = axes(0, 60, 0, 12, (0, 10, 20, 30, 40, 50, 60), (0, 2, 4, 6, 8, 10, 12), "θ (°)", "F" + ub("o") + " (N)")
b += [pg([(X(p["angle_deg"]), Y(p["force_max_N"])) for p in jain] + [(X(p["angle_deg"]), Y(p["force_min_N"])) for p in jain[::-1]], "pad")]
b += [pl([(X(p["angle_deg"]), Y(p["force_median_N"])) for p in jain], "rs"), ln(X(0), Y(1.4), X(60), Y(1.4), "pl"), tx(X(59), Y(.35), "F" + ub("f") + " = 1.4 N", "p", "end"), ln(X(0), Y(2.8), X(60), Y(2.8), "rsd"), tx(X(59), Y(3.2), "2 F" + ub("f") + " = 2.8 N", "rt", "end"),
      ln(X(23), Y(0), X(23), Y(6.4), "guide"), tx(X(24), Y(6.0), "θ" + ub("c") + " = 23°", "")]
F["f4"] = svg(480, 330, b, "measured force to open a real kitchen cabinet door")
# ---- Figure 6: torque needed, simulator, corrected
X, Y, b = axes(0, 60, 0, 10, (0, 10, 20, 30, 40, 50, 60), (0, 2, 4, 6, 8, 10), "θ (°)", "τ" + ub("o") + " (N m)")
b += [pl([(X(x), Y(t)) for x, t in A["as_is"]["opening_torque_Nm"]], "vs"), pl([(X(p["angle_deg"]), Y(.4 * p["force_median_N"])) for p in jain], "rsd"), pl([(X(x), Y(t)) for x, t in A["corrected"]["opening_torque_Nm"]], "rs"),
      tx(X(33.5), Y(7.0), "simulator, as is", "vt"), tx(X(46), Y(2.9), "corrected", "rt"), tx(X(46), Y(2.1), "real: dashed", "rt")]
F["f6"] = svg(480, 330, b, "torque needed to open the door")
# ---- Figure 5: overlap
X, Y, b = axes(0, 60, -1, 2.5, (0, 10, 20, 30, 40, 50, 60), (-1, 0, 1, 2), "θ (°)", "δ (mm)", H=280)
b += [ln(X(0), Y(0), X(60), Y(0), "guide"), pl([(X(o["deg"]), Y(o["formula_mm"])) for o in G["overlap"] if o["formula_mm"] >= -1], "vs"), tx(X(25), Y(2.05), f"largest: {max(o['formula_mm'] for o in G['overlap']):.2f} mm at 25°", "vt", "middle"), tx(X(25), Y(.45), "door edge inside the carcass", a="middle")]
F["f5"] = svg(480, 280, b, "overlap of door and carcass")
json.dump(F, open(sys.argv[2], "w"))

"""Figure 1 (a) side view, (b) top view, (c) joint-5 axis view, drawn to scale from the logged state of seed 0 at t = 0.
Usage: $PY fig1.py AS_IS_RUN OUT_PREFIX   (writes OUT_PREFIX_side.svg, _top.svg, _axis.svg, OUT_PREFIX.txt with the numbers)
Positions: the run's compiled model (log/*.mjb.gz) with the logged qpos at t = 0, mj_forward."""
import sys, math
import numpy as np, mujoco
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL

a = RL.Log(sys.argv[1]); pre = sys.argv[2]
m = a.model(); d = mujoco.MjData(m); d.qpos[:] = a.qpos[0]; mujoco.mj_forward(m, d)
bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
J = {k: d.xanchor[jid(f"robot0_joint{k}")].copy() for k in range(1, 8)}
ax5 = d.xaxis[jid("robot0_joint5")].copy()
B = {n: d.xpos[bid(n)].copy() for n in ["robot0_base", "robot0_right_hand", "gripper0_right_eef", "SquareNut_main",
                                       "RoundNut_main", "peg1", "peg2", "gripper0_right_finger_joint1_tip",
                                       "gripper0_right_finger_joint2_tip"]}
gtab = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "table_collision")
table_top = d.geom_xpos[gtab][2] + m.geom_size[gtab][2]; table_half = m.geom_size[gtab][:2].copy()
tau0 = a.actuator_force[0, 4]; i05 = np.searchsorted(a.time, 0.5); q05 = a.qpos[i05, 4] if False else None
# q5 from the joint's qpos address
q5adr = m.jnt_qposadr[jid("robot0_joint5")]; q05 = a.qpos[i05, q5adr]; q00 = a.qpos[0, q5adr]
def geoms_of(body):
    out = []
    for g in range(m.ngeom):
        if m.geom_bodyid[g] == bid(body) and m.geom_type[g] in (5, 6):
            out.append((int(m.geom_type[g]), m.geom_size[g].copy(), d.geom_xpos[g].copy(), d.geom_xmat[g].reshape(3, 3).copy()))
    return out

S = 360.0                     # SVG units per metre
FS = 19                       # font size, user units (viewBox width 480: >= 15 required)
def T(x, y, s, cls="lab", anchor="start", size=FS):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}" style="font-size:{size}px">{s}</text>'
def sub(base, s): return f'{base}<tspan baseline-shift="sub" style="font-size:70%">{s}</tspan>'
TAU5, Q5 = sub("τ", "5"), sub("q", "5"); A5 = sub("â", "5")
def arrow(x0, y0, x1, y1, cls, w=9):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    bx, by = x1 - ux * w * 1.4, y1 - uy * w * 1.4
    return (f'<path class="{cls}" d="M{x0:.1f} {y0:.1f} L{bx:.1f} {by:.1f}"/>'
            f'<path class="{cls} head" d="M{x1:.1f} {y1:.1f} L{bx - uy * w * .6:.1f} {by + ux * w * .6:.1f} L{bx + uy * w * .6:.1f} {by - ux * w * .6:.1f} Z"/>')

# ---------- (a) side view x-z ----------
X0, X1, Z0, Z1 = -0.80, 0.50, 0.62, 1.70
W = 480; top = 34
H = int(top + (Z1 - Z0) * S + 60)
X = lambda x: 10 + (x - X0) * S * (W - 20) / ((X1 - X0) * S)
sx = (W - 20) / (X1 - X0)        # actual units per metre, same for z
Z = lambda z: top + (Z1 - z) * sx
s = [f'<svg viewBox="0 0 {W} {H}" class="inset" role="img" aria-label="Figure 1 (a): side view to scale" xmlns="http://www.w3.org/2000/svg">']
s.append(T(8, 24, "(a) side view (looking along +y), to scale"))
# pedestal and table
s.append(f'<rect class="ground" x="{X(-0.76):.1f}" y="{Z(0.942):.1f}" width="{0.36*sx:.1f}" height="{Z(Z0)-Z(0.942):.1f}"/>')
s.append(T(X(-0.75), Z(0.70), "pedestal"))
s.append(f'<rect class="ground" x="{X(-table_half[0]):.1f}" y="{Z(table_top):.1f}" width="{2*table_half[0]*sx:.1f}" height="{0.05*sx:.1f}"/>')
s.append(T(X(0.0), Z(table_top) + 0.05 * sx + 22, f"table top, z = {table_top:.2f} m", anchor="middle"))
# pegs (both at the same x)
for pg in ["peg1"]:
    x = B[pg][0]
    s.append(f'<rect class="body" x="{X(x-0.016):.1f}" y="{Z(0.95):.1f}" width="{0.032*sx:.1f}" height="{Z(table_top)-Z(0.95):.1f}"/>')
s.append(T(X(B["peg1"][0]), Z(0.95) - 10, "pegs 1, 2", anchor="middle"))
# nuts (both near the same x, drawn as one band)
xs = [g[2][0] for n in ["SquareNut_main", "RoundNut_main"] for g in geoms_of(n)]
nx0, nx1 = min(xs) - 0.025, max(xs) + 0.025
s.append(f'<rect class="pad" x="{X(nx0):.1f}" y="{Z(B["SquareNut_main"][2]+0.01):.1f}" width="{(nx1-nx0)*sx:.1f}" height="{0.02*sx:.1f}"/>')
s.append(T(X(nx0) - 8, Z(B["SquareNut_main"][2]) + 7, "nuts", anchor="end"))
# arm: links through the joint anchors, then hand and gripper
pts = [B["robot0_base"], J[1], J[3], J[4], J[5], J[7], B["robot0_right_hand"], B["gripper0_right_eef"]]
s.append(f'<rect class="body" x="{X(-0.65):.1f}" y="{Z(1.10):.1f}" width="{0.18*sx:.1f}" height="{Z(0.912)-Z(1.10):.1f}"/>')
s.append('<polyline class="body" style="fill:none;stroke-width:7;stroke-linejoin:round" points="' + " ".join(f"{X(p[0]):.1f},{Z(p[2]):.1f}" for p in pts) + '"/>')
tipz = B["gripper0_right_finger_joint1_tip"][2]
s.append(f'<rect class="body" x="{X(B["gripper0_right_eef"][0]-0.02):.1f}" y="{Z(B["robot0_right_hand"][2]):.1f}" width="{0.04*sx:.1f}" height="{Z(tipz)-Z(B["robot0_right_hand"][2]):.1f}"/>')
s.append(T(X(B["gripper0_right_eef"][0]) + 16, Z(B["robot0_right_hand"][2]) + 2, "gripper"))
lab = {1: ("1, 2", -12, 6, "end"), 3: ("3", -6, -12, "end"), 4: ("4", 8, -12, "start"), 7: ("7", 12, -6, "start")}
for k in [1, 3, 4, 7]:
    p = J[k]; s.append(f'<circle class="body" cx="{X(p[0]):.1f}" cy="{Z(p[2]):.1f}" r="7"/>')
    t, dx, dy, an = lab[k]; s.append(T(X(p[0]) + dx, Z(p[2]) + dy, t, anchor=an))
p5 = J[5]; s.append(f'<circle class="body" cx="{X(p5[0]):.1f}" cy="{Z(p5[2]):.1f}" r="9" style="stroke:var(--force);stroke-width:3"/>')
s.append(T(X(p5[0]) - 14, Z(p5[2]) + 4, "5, 6", anchor="end"))
# joint-5 axis, positive direction
a0 = p5 - 0.33 * ax5; a1 = p5 + 0.16 * ax5
s.append(f'<path class="f" style="stroke-dasharray:6 4;stroke-width:2" d="M{X(a0[0]):.1f} {Z(a0[2]):.1f} L{X(p5[0]):.1f} {Z(p5[2]):.1f}"/>')
s.append(arrow(X(p5[0]), Z(p5[2]), X(a1[0]), Z(a1[2]), "f"))
s.append(T(X(a1[0]) - 8, Z(a1[2]) + 26, f"joint-5 axis {A5}", cls="ft", anchor="end"))
# world axes
ox, oz = 0.12, 1.40
s.append(arrow(X(ox), Z(oz), X(ox + 0.15), Z(oz), "ax")); s.append(T(X(ox + 0.15) + 6, Z(oz) + 6, "x"))
s.append(arrow(X(ox), Z(oz), X(ox), Z(oz + 0.15), "ax")); s.append(T(X(ox) - 6, Z(oz + 0.15) - 4, "z", anchor="end"))
s.append(f'<circle class="ax" cx="{X(ox):.1f}" cy="{Z(oz):.1f}" r="6"/><path class="ax" d="M{X(ox)-4:.1f} {Z(oz)-4:.1f} l8 8 M{X(ox)+4:.1f} {Z(oz)-4:.1f} l-8 8"/>')
s.append(T(X(ox) + 10, Z(oz) + 26, "y into page"))
# scale bar 0.2 m
yb = H - 14
s.append(f'<path class="dim" d="M{X(0.10):.1f} {yb} H{X(0.30):.1f} M{X(0.10):.1f} {yb-6} V{yb+6} M{X(0.30):.1f} {yb-6} V{yb+6}"/>')
s.append(T(X(0.10) - 8, yb + 6, "0.2 m", anchor="end"))
s.append("</svg>"); open(pre + "_side.svg", "w").write("\n".join(s))

# ---------- (b) top view x-y ----------
Y0, Y1 = -0.45, 0.45
H2 = int(top + (Y1 - Y0) * sx + 40)
Y = lambda y: top + (Y1 - y) * sx
s = [f'<svg viewBox="0 0 {W} {H2}" class="inset" role="img" aria-label="Figure 1 (b): top view to scale" xmlns="http://www.w3.org/2000/svg">']
s.append(T(8, 24, "(b) top view (looking down −z), same scale"))
s.append(f'<rect class="ground" x="{X(-table_half[0]):.1f}" y="{Y(table_half[1]):.1f}" width="{2*table_half[0]*sx:.1f}" height="{2*table_half[1]*sx:.1f}"/>')
s.append(T(X(table_half[0]) - 6, Y(-table_half[1]) - 8, "table", anchor="end"))
s.append(f'<circle class="ground" cx="{X(-0.58):.1f}" cy="{Y(0):.1f}" r="{0.18*sx:.1f}"/>')
s.append(T(X(-0.58), Y(-0.18) + 20, "pedestal", anchor="middle"))
def poly_box(size, pos, mat):
    c = []
    for sx_, sy_ in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
        p = pos + mat @ np.array([sx_ * size[0], sy_ * size[1], 0]); c.append(f"{X(p[0]):.1f},{Y(p[1]):.1f}")
    return '<polygon class="pad" points="' + " ".join(c) + '"/>'
for n in ["SquareNut_main", "RoundNut_main"]:
    for typ, size, pos, mat in geoms_of(n):
        if typ == 6: s.append(poly_box(size, pos, mat))
s.append(T(X(B["SquareNut_main"][0]), Y(B["SquareNut_main"][1] + 0.075), "square nut", anchor="middle"))
s.append(T(X(B["RoundNut_main"][0]), Y(B["RoundNut_main"][1] - 0.075) + 16, "round nut", anchor="middle"))
p1, p2 = B["peg1"], B["peg2"]
s.append(f'<rect class="body" x="{X(p1[0]-0.016):.1f}" y="{Y(p1[1]+0.016):.1f}" width="{0.032*sx:.1f}" height="{0.032*sx:.1f}"/>')
s.append(f'<circle class="body" cx="{X(p2[0]):.1f}" cy="{Y(p2[1]):.1f}" r="{0.02*sx:.1f}"/>')
s.append(T(X(p1[0]), Y(p1[1]) - 14, "peg 1 (square)", anchor="middle"))
s.append(T(X(p2[0]), Y(p2[1]) + 28, "peg 2 (round)", anchor="middle"))
pts = [B["robot0_base"], J[1], J[3], J[4], J[5], J[7], B["robot0_right_hand"], B["gripper0_right_eef"]]
s.append('<polyline class="body" style="fill:none;stroke-width:7;stroke-linejoin:round" points="' + " ".join(f"{X(p[0]):.1f},{Y(p[1]):.1f}" for p in pts) + '"/>')
s.append(T(X(-0.30), Y(0) + 26, "arm", anchor="middle"))
oy = -0.33; ox = -0.75
s.append(arrow(X(ox), Y(oy), X(ox + 0.15), Y(oy), "ax")); s.append(T(X(ox + 0.15) + 6, Y(oy) + 6, "x"))
s.append(arrow(X(ox), Y(oy), X(ox), Y(oy + 0.15), "ax")); s.append(T(X(ox) + 8, Y(oy + 0.15) + 2, "y"))
s.append("</svg>"); open(pre + "_top.svg", "w").write("\n".join(s))

# ---------- (c) joint-5 axis view ----------
H3 = 310; cx, cy, r = 110, 165, 50
def P(rr, th): return cx + rr * math.cos(th), cy - rr * math.sin(th)   # th counter-clockwise on screen
def arc(rr, th0, th1, cls):
    x0, y0 = P(rr, th0); x1, y1 = P(rr, th1); large = 1 if abs(th1 - th0) > math.pi else 0
    sweep = 0 if th1 > th0 else 1
    out = f'<path class="{cls}" d="M{x0:.1f} {y0:.1f} A{rr} {rr} 0 {large} {sweep} {x1:.1f} {y1:.1f}"/>'
    sgn = 1 if th1 > th0 else -1; tx, ty = -math.sin(th1) * sgn, -math.cos(th1) * sgn   # screen tangent
    w = 9; bx, by = x1 - tx * w * 1.4, y1 - ty * w * 1.4
    out += f'<path class="{cls} head" d="M{x1:.1f} {y1:.1f} L{bx - ty * w * .6:.1f} {by + tx * w * .6:.1f} L{bx + ty * w * .6:.1f} {by - tx * w * .6:.1f} Z"/>'
    return out
s = [f'<svg viewBox="0 0 480 {H3}" class="inset" role="img" aria-label="Figure 1 (c): joint 5 seen along its axis" xmlns="http://www.w3.org/2000/svg">']
s.append(T(8, 24, f"(c) joint 5 seen along its axis: {A5} points at you"))
s.append(T(8, 48, "(view from the hand towards the elbow)"))
s.append(f'<circle class="body" cx="{cx}" cy="{cy}" r="{r}"/>')
s.append(f'<circle class="f" cx="{cx}" cy="{cy}" r="7"/><circle class="f head" cx="{cx}" cy="{cy}" r="2.5"/>')
s.append(T(cx + 12, cy + 22, A5, cls="ft"))
# reference mark q5 = 0 at 12 o'clock and the as-is q5 at 0.5 s (negative = clockwise)
th0 = math.pi / 2
xa, ya = P(r, th0); xb, yb = P(r + 22, th0); s.append(f'<path class="ax" d="M{xa:.1f} {ya:.1f} L{xb:.1f} {yb:.1f}"/>')
s.append(T(xb, yb - 6, f"{Q5} = 0", anchor="middle"))
xa, ya = P(r - 14, th0 + q05); xb, yb = P(r + 14, th0 + q05); s.append(f'<path class="v" style="stroke-dasharray:none;stroke-width:3" d="M{xa:.1f} {ya:.1f} L{xb:.1f} {yb:.1f}"/>')
# positive sense (CCW) on the left, measured torque (CW) on the right
s.append(arc(r + 30, math.radians(150), math.radians(250), "v"))
s.append(T(8, 298, f"green arc: +{TAU5}, +{Q5}", cls="vt"))
s.append(arc(r + 30, math.radians(40), math.radians(-60), "f"))
xs_, ys_ = P(r + 36, math.radians(-10))
for k, (txt_, cls_) in enumerate([("positive sense:", "lab"), ("counter-clockwise", "lab"),
        (f"{TAU5} ◉ = −72.98 N·m", "ft"), ("at t = 0: clockwise", "ft"),
        (f"{Q5} ◉ = {q05:.3f} rad", "vt"), ("at t = 0.5 s (as is)", "vt")]):
    s.append(T(222, 96 + 26 * k + 16 * (k // 2), txt_, cls=cls_))
s.append("</svg>"); open(pre + "_axis.svg", "w").write("\n".join(s))

txt = (f"seed 0, t = 0, logged qpos through the compiled model (mj_forward); scale {sx:.1f} SVG units per metre\n"
       f"table top z {table_top:.3f} m, half sizes {table_half.round(3).tolist()} m\n"
       + "".join(f"joint{k} anchor {np.round(J[k],3).tolist()}\n" for k in range(1, 8))
       + f"joint5 axis (world) {np.round(ax5,3).tolist()}\n"
       + "".join(f"{n} {np.round(v,3).tolist()}\n" for n, v in B.items())
       + f"tau5(t=0) {tau0:.2f} N m; q5(t=0) {q00:.4f} rad; q5(t=0.5 s) {q05:.4f} rad\n")
open(pre + ".txt", "w").write(txt); print(txt)

"""Writes explanation.html from the template's CSS, the logged numbers (forces_as_is.json at t = 11.0 s) and the plot SVGs.
usage: build_explanation.py CASEDIR"""
import json, math, re, sys
case = sys.argv[1]
tpl = open("pjl/explanation_template.html").read()
css = re.search(r"<style>.*?</style>", tpl, re.S).group(0)
A = json.load(open(f"{case}/evidence/forces_as_is.json"))
d = [r for r in A if abs(r["t"] - 11.0) < 1e-6][0]
f1, f2 = d["finger1"], d["finger2"]; psi = d["psi_deg"]
fig_psi = open(f"{case}/evidence/plots/fig_psi.svg").read(); fig_tog = open(f"{case}/evidence/plots/fig_toggle.svg").read()
RC = json.load(open(f"{case}/evidence/review_checks.json")); RA = RC["as_is"]; R11 = RA["at_11.0"]
SV = RC["solver_at_11.0"]["finger1_pad_contacts"][0]; FR = RC["finger1_slide_rate"]
PR = RA["hold_pad_ratio_range_t_ge_8.85"]

def arrow(x1, y1, x2, y2, cls="f", hl=10, hw=5):
    dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    bx, by = x2 - ux * hl, y2 - uy * hl; px, py = -uy * hw, ux * hw
    return (f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}"/>'
            f'<path class="{cls} head" d="M{x2:.1f},{y2:.1f} L{bx+px:.1f},{by+py:.1f} L{bx-px:.1f},{by-py:.1f} Z"/>')
def arc(cx, cy, r, a0, a1, cls="ax", ccw=True):
    # angles in degrees, screen: math angle with y up; draws from a0 to a1 with head at a1
    P = lambda a: (cx + r * math.cos(math.radians(a)), cy - r * math.sin(math.radians(a)))
    x0, y0 = P(a0); x1, y1 = P(a1); sweep = 0 if ccw else 1; large = 1 if abs(a1 - a0) > 180 else 0
    s = f'<path class="{cls}" d="M{x0:.1f},{y0:.1f} A{r},{r} 0 {large} {sweep} {x1:.1f},{y1:.1f}"/>'
    t = math.radians(a1); tx, ty = (-math.sin(t), -math.cos(t)) if ccw else (math.sin(t), math.cos(t))
    bx, by = x1 - tx * 9, y1 - ty * 9; px, py = -ty * 4.5, tx * 4.5
    return s + f'<path class="{cls} head" d="M{x1:.1f},{y1:.1f} L{bx+px:.1f},{by+py:.1f} L{bx-px:.1f},{by-py:.1f} Z"/>'

# ---------- Figure 3: free-body diagram, top view, cube frame, to scale ----------
k = 5.0; F = 4.0; cx, cy = 270, 240; hx, hy = 21.024, 21.901
h = f1["h_mm"]; s1, s2 = f1["s_mm"], f2["s_mm"]; N1, N2, T1, T2 = f1["N"], f2["N"], f1["T_abs"], f2["T_abs"]
sp, cp = math.sin(math.radians(psi)), math.cos(math.radians(psi))
P1 = (cx + h * k, cy + s1 * k); P2 = (cx - h * k, cy - s2 * k)
u = (sp, -cp); n = (cp, sp)  # screen: pad face direction (up-right) and pad outward normal for finger 1
def pad(P, sg):
    a = P; b = (P[0] + sg * 16 * k * u[0], P[1] + sg * 16 * k * u[1]); c = (b[0] + sg * 8 * k * n[0], b[1] + sg * 8 * k * n[1]); e = (P[0] + sg * 8 * k * n[0], P[1] + sg * 8 * k * n[1])
    return f'<polygon class="ground" points="{a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f} {c[0]:.1f},{c[1]:.1f} {e[0]:.1f},{e[1]:.1f}"/>', b, c
pad1, b1, c1 = pad(P1, 1); pad2, b2, c2 = pad(P2, -1)
fbd = [f'<svg class="lg" viewBox="0 116 520 368" style="max-width:560px" role="img" aria-label="Free-body diagram of the cube seen from above">',
       f'<rect class="body" x="{cx-hx*k:.1f}" y="{cy-hy*k:.1f}" width="{2*hx*k:.1f}" height="{2*hy*k:.1f}"/>',
       pad1, pad2,
       f'<text class="up" x="{c1[0]+6:.1f}" y="{c1[1]+4:.1f}">finger 1</text>', f'<text class="up" x="{c2[0]-6:.1f}" y="{c2[1]+4:.1f}" text-anchor="end">finger 2</text>',
       f'<circle cx="{cx}" cy="{cy}" r="3.5" fill="currentColor"/>', f'<text x="{cx+8}" y="{cy+20}">C, I<tspan font-size="12" dy="4">C</tspan></text>',
       # z_c out of page, positive sense ccw, actual omega clockwise
       f'<circle class="ax" cx="{cx}" cy="{cy}" r="9"/>',
       arc(cx, cy, 30, 200, 300, "ax", True), f'<text x="{cx+26}" y="{cy+44}">+</text>',
       arc(cx, cy, 48, 120, 30, "v", False), f'<text x="{cx+40}" y="{cy-40}">ω</text>',
       # forces to scale
       arrow(P1[0], P1[1], P1[0] - N1 * F, P1[1]), f'<text x="{P1[0]-N1*F-6:.1f}" y="{P1[1]+20:.1f}">N<tspan font-size="12" dy="4">1</tspan></text>',
       arrow(P1[0], P1[1], P1[0], P1[1] - T1 * F), f'<text x="{P1[0]-36:.1f}" y="{P1[1]-T1*F+8:.1f}">T<tspan font-size="12" dy="4">1</tspan></text>',
       arrow(P2[0], P2[1], P2[0] + N2 * F, P2[1]), f'<text x="{P2[0]+N2*F-14:.1f}" y="{P2[1]-10:.1f}">N<tspan font-size="12" dy="4">2</tspan></text>',
       arrow(P2[0], P2[1], P2[0], P2[1] + T2 * F), f'<text x="{P2[0]+8:.1f}" y="{P2[1]+T2*F+2:.1f}">T<tspan font-size="12" dy="4">2</tspan></text>',
       f'<circle cx="{P1[0]:.1f}" cy="{P1[1]:.1f}" r="3" fill="currentColor"/>', f'<circle cx="{P2[0]:.1f}" cy="{P2[1]:.1f}" r="3" fill="currentColor"/>',
       f'<text x="{P1[0]+8:.1f}" y="{P1[1]+22:.1f}">P<tspan font-size="12" dy="4">1</tspan></text>', f'<text x="{P2[0]-38:.1f}" y="{P2[1]-8:.1f}">P<tspan font-size="12" dy="4">2</tspan></text>',
       f'<line class="guide" x1="{P1[0]+2:.1f}" y1="{P1[1]+4:.1f}" x2="{P1[0]+40:.1f}" y2="{P1[1]+52:.1f}"/>',
       f'<text x="{P1[0]+30:.1f}" y="{P1[1]+70:.1f}">μ<tspan font-size="12" dy="4">p</tspan><tspan dy="-4">, μ</tspan><tspan font-size="12" dy="4">b</tspan></text>',
       # axes
       arrow(40, 440, 95, 440, "ax", 9, 4.5), f'<text x="100" y="445">x<tspan font-size="12" dy="4">c</tspan></text>',
       arrow(40, 440, 40, 385, "ax", 9, 4.5), f'<text x="30" y="375">y<tspan font-size="12" dy="4">c</tspan></text>',
       f'<circle class="ax" cx="40" cy="440" r="6"/><circle cx="40" cy="440" r="2" fill="currentColor"/>', f'<text x="14" y="466">z<tspan font-size="12" dy="4">c</tspan></text>',
       # scale bars
       f'<line class="f" x1="380" y1="452" x2="{380+10*F}" y2="452"/><text class="up" x="{386+10*F}" y="456">10 N</text>',
       f'<line class="dim" x1="380" y1="470" x2="{380+10*k}" y2="470"/><text class="up" x="{386+10*k}" y="474">10 mm</text>',
       "</svg>"]
fbd = "\n".join(fbd).replace('font-size="12"', 'font-size="15"')

# ---------- Figure 4: construction for finger 1 (lever arms, psi) ----------
k4 = 9.0; ox, oy = 150, 120
Cc = (ox, oy); Fp = (ox + h * k4, oy); Pp = (ox + h * k4, oy + s1 * k4)
u4 = (sp, -cp); n4 = (cp, sp)
padA = Pp; padB = (Pp[0] + 16 * k4 * u4[0], Pp[1] + 16 * k4 * u4[1])
con = ['<svg class="lg" viewBox="14 22 446 302" style="max-width:480px" role="img" aria-label="Construction of the lever arms h and s1 and the angle psi at finger 1">',
       f'<line class="body" x1="{Fp[0]:.1f}" y1="{oy-90}" x2="{Fp[0]:.1f}" y2="{oy+190}"/>', f'<text class="up" x="{Fp[0]-118:.1f}" y="{oy-76}">gripped face</text>',
       f'<line class="ground" x1="{padA[0]:.1f}" y1="{padA[1]:.1f}" x2="{padB[0]:.1f}" y2="{padB[1]:.1f}" style="stroke-width:3"/>', f'<text class="up" x="{padB[0]+8:.1f}" y="{padB[1]+4:.1f}">pad face</text>',
       f'<circle cx="{Cc[0]}" cy="{Cc[1]}" r="3.5" fill="currentColor"/>', f'<text x="{Cc[0]-22}" y="{Cc[1]-8}">C</text>',
       f'<line class="dim" x1="{Cc[0]}" y1="{Cc[1]}" x2="{Fp[0]:.1f}" y2="{Fp[1]}"/>', f'<text x="{(Cc[0]+Fp[0])/2-6:.1f}" y="{oy-8}">h</text>',
       f'<line class="dim" x1="{Fp[0]:.1f}" y1="{Fp[1]}" x2="{Pp[0]:.1f}" y2="{Pp[1]:.1f}"/>', f'<text x="{Fp[0]-30:.1f}" y="{Fp[1]+34:.1f}">s<tspan font-size="12" dy="4">1</tspan></text>',
       f'<path class="dim" d="M{Fp[0]-10:.1f},{Fp[1]} L{Fp[0]-10:.1f},{Fp[1]+10} L{Fp[0]:.1f},{Fp[1]+10}"/>', f'<text x="{Fp[0]-26:.1f}" y="{Fp[1]-8}">F<tspan font-size="12" dy="4">1</tspan></text>',
       f'<circle cx="{Pp[0]:.1f}" cy="{Pp[1]:.1f}" r="3" fill="currentColor"/>', f'<text x="{Pp[0]+10:.1f}" y="{Pp[1]+22:.1f}">P<tspan font-size="12" dy="4">1</tspan></text>',
       # line of action of N1 (horizontal through P1) and perpendicular from C
       f'<line class="guide" x1="{Cc[0]-60}" y1="{Pp[1]:.1f}" x2="{Pp[0]:.1f}" y2="{Pp[1]:.1f}"/>', f'<line class="guide" x1="{Cc[0]}" y1="{Cc[1]}" x2="{Cc[0]}" y2="{Pp[1]:.1f}"/>',
       f'<path class="dim" d="M{Cc[0]+10},{Pp[1]:.1f} L{Cc[0]+10},{Pp[1]-10:.1f} L{Cc[0]},{Pp[1]-10:.1f}"/>',
       f'<text x="{Cc[0]-28}" y="{(Cc[1]+Pp[1])/2+6:.1f}">s<tspan font-size="12" dy="4">1</tspan></text>',
       arrow(Pp[0], Pp[1], Pp[0] - 70, Pp[1]), f'<text x="{Pp[0]-96:.1f}" y="{Pp[1]+22:.1f}">N<tspan font-size="12" dy="4">1</tspan></text>',
       arrow(Pp[0], Pp[1], Pp[0], Pp[1] + 0.01 - 0, "f") if False else arrow(Pp[0], Pp[1], Pp[0] - 0.001, Pp[1] - 0.001) if False else "",
       ]
# T1 drawn slightly inside along the face (line of action = the face line, lever arm h)
con.append(arrow(Pp[0] - 1, Pp[1], Pp[0] - 1, Pp[1] - 44))
con.append(f'<text x="{Pp[0]-32:.1f}" y="{Pp[1]-34:.1f}">T<tspan font-size="12" dy="4">1</tspan></text>')
# psi between face (vertical) and pad face at P1
r = 70; a_face = (Pp[0], Pp[1] - r); a_pad = (Pp[0] + r * u4[0], Pp[1] + r * u4[1])
con.append(f'<path class="dim" d="M{a_face[0]:.1f},{a_face[1]:.1f} A{r},{r} 0 0 1 {a_pad[0]:.1f},{a_pad[1]:.1f}"/>')
con.append(f'<text x="{Pp[0]+r*math.sin(math.radians(psi/2))+10:.1f}" y="{Pp[1]-r*math.cos(math.radians(psi/2))+14:.1f}">ψ</text>')
# turning senses legend
con.append(arc(40, 270, 12, 60, 300, "f", False) + '<text class="up" x="72" y="276">N<tspan font-size="10" dy="3">1</tspan><tspan dy="-3">: clockwise (−)</tspan></text>')
con.append(arc(40, 306, 12, 300, 60, "f", True) + '<text class="up" x="72" y="312">T<tspan font-size="10" dy="3">1</tspan><tspan dy="-3">: counter-clockwise (+)</tspan></text>')
con.append("</svg>")
con = "\n".join(x for x in con if x).replace('font-size="12"', 'font-size="15"').replace('font-size="10"', 'font-size="13"')

# ---------- Figure 5: one friction row of the solver at P1 ----------
def dashpot(y):
    return (f'<line class="ax" x1="100" y1="{y}" x2="150" y2="{y}"/>'
            f'<path class="ax" d="M150,{y-14} L188,{y-14} M150,{y+14} L188,{y+14} M150,{y-14} L150,{y+14}"/>'
            f'<line class="ax" x1="166" y1="{y-8}" x2="166" y2="{y+8}"/><line class="ax" x1="166" y1="{y}" x2="300" y2="{y}"/>')
sch = ['<svg class="lg" viewBox="0 0 480 458" style="max-width:520px" role="img" aria-label="Schematic of the solver rows of one contact: Coulomb lock versus damped soft rows">',
       '<text class="up" x="10" y="22">(a) Coulomb: sticking contact</text>',
       # (a)
       '<rect class="ground" x="30" y="40" width="70" height="130"/>', '<rect class="body" x="100" y="40" width="110" height="130"/>',
       '<text class="up" x="44" y="194">pad</text>', '<text class="up" x="134" y="194">cube</text>',
       '<path class="dim" d="M90,92 L110,102 L90,112 L110,122" style="stroke-width:2.5"/>', '<text class="up" x="116" y="70">lock</text>',
       arrow(170, 140, 170, 66), '<text x="178" y="80">T<tspan font-size="15" dy="4">1</tspan></text>',
       '<text x="112" y="160">v = 0</text>',
       arrow(420, 170, 420, 110, "ax", 9, 4.5), '<text x="430" y="118">y<tspan font-size="15" dy="4">c</tspan></text>',
       # (b)
       '<text class="up" x="10" y="232">(b) MuJoCo: soft rows of the same contact</text>',
       '<rect class="ground" x="30" y="250" width="70" height="180"/>', '<rect class="body" x="300" y="250" width="150" height="180"/>',
       '<text class="up" x="44" y="452">pad</text>',
       # friction row (along y_c) and normal row (along x_c)
       dashpot(300), '<text x="108" y="278">b, d, R = R<tspan font-size="15" dy="4">n</tspan><tspan dy="-4">/ρ</tspan></text>',
       '<text class="up" x="196" y="324">friction row</text>',
       dashpot(392), '<text x="108" y="370">R<tspan font-size="15" dy="4">n</tspan></text>',
       '<text class="up" x="196" y="416">normal row</text>',
       arrow(325, 340, 325, 266), '<text x="333" y="282">T<tspan font-size="15" dy="4">1</tspan></text>',
       arrow(380, 268, 380, 330, "v"), '<text x="390" y="336">v, a<tspan font-size="15" dy="4">1</tspan></text>',
       arrow(380, 360, 380, 400, "ax"), '<text x="390" y="400">a<tspan font-size="15" dy="4">0</tspan></text>',
       '<text x="312" y="420">Â</text>', '<text class="up" x="336" y="420">cube</text>',
       "</svg>"]
sch = "\n".join(sch)

M = lambda x: f"<math><mi>{x}</mi></math>"
sub = lambda a, b: f"<var>{a}</var><sub>{b}</sub>"
html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>cube_lifting-R01 explanation</title>
{css}
<style>.pjl .eq {{ grid-template-columns: minmax(0, 1fr) auto; }} .pjl figure {{ min-width: 0; }} .pjl ul.src {{ overflow-wrap: anywhere; }} .pjl svg.lg text {{ font-size: 21px; }} .pjl svg.lg text.up {{ font-size: 17px; }}</style>
</head>
<body>
<main class="pjl">
<h1>A cube held in a closed, motionless gripper turns at three degrees per second</h1>
<p class="lede">cube_lifting-R01 · robosuite 1.5.2, commit 5ce6643f3092 + no fixes, MuJoCo 3.9.0 · seed 1 · why the cube should stay put, why the simulator lets it turn, and the setting that stops it.</p>

<section id="symbols">
<h2>Notation</h2>
<div class="scroll"><table>
<thead><tr><th>Symbol</th><th>Meaning</th><th>Unit</th><th>Value in this scene</th></tr></thead>
<tbody>
<tr><td>{sub('x','c')}, {sub('y','c')}, {sub('z','c')}</td><td>cube axes: {sub('x','c')} normal to the two gripped faces, {sub('y','c')} along them, {sub('z','c')} vertical, up, out of the page; positive rotation about {sub('z','c')} is counter-clockwise as drawn (arc “+”)</td><td>–</td><td>Figures 3, 4, 5</td></tr>
<tr><td><var>t</var></td><td>simulation time</td><td>s</td><td>axes of Figures 1, 6</td></tr>
<tr><td><var>C</var>, {sub('I','C')}</td><td>centre of mass of the cube; its moment of inertia about {sub('z','c')} through <var>C</var></td><td>–, kg m<sup>2</sup></td><td>{sub('I','C')} = 2.30 × 10<sup>−5</sup> [E2]; Figure 3</td></tr>
<tr><td><var>ψ</var></td><td>misalignment: angle from the pad face to the gripped cube face, positive counter-clockwise about {sub('z','c')}</td><td>°</td><td>{psi:.2f} at <var>t</var> = 11.0 s, as is [E1]; Figure 4</td></tr>
<tr><td><var>ω</var>, <math><mover accent="true"><mi>ω</mi><mo>˙</mo></mover></math></td><td>angular velocity of the cube relative to the hand about {sub('z','c')} (<var>ω</var> = d<var>ψ</var>/d<var>t</var>), and its rate of change</td><td>° s<sup>−1</sup>, ° s<sup>−2</sup></td><td><var>ω</var> = −{-d['omega_deg_s']:.2f} as is, −0.01 corrected, at 11.0 s [E1]; Figure 3</td></tr>
<tr><td><var>k</var></td><td>finger index, 1 or 2; {sub('P','k')} is the point where finger <var>k</var> presses on the cube (its pad and finger-body contacts lie within 1 mm of each other in this view)</td><td>–</td><td>Figure 3</td></tr>
<tr><td>{sub('N','k')}, {sub('T','k')}</td><td>normal force and friction force (along ±{sub('y','c')}) of finger <var>k</var> on the cube, summed over its contacts</td><td>N</td><td>{N1:.2f}, {T1:.2f} for <var>k</var> = 1 and 2 [E1]; Figure 3</td></tr>
<tr><td><var>N</var>, <var>T</var></td><td>common value of {sub('N','1')} and {sub('N','2')}, and of {sub('T','1')} and {sub('T','2')}, eq. (2a)</td><td>N</td><td>{R11['N1']:.2f}, {R11['T1']:.2f} [E5]</td></tr>
<tr><td><var>h</var></td><td>distance from <var>C</var> to the plane of a gripped face, along {sub('x','c')}</td><td>mm</td><td>{h:.2f} [E1]; Figure 4</td></tr>
<tr><td>{sub('s','k')}</td><td>distance along {sub('y','c')} from the foot {sub('F','k')} of that perpendicular to {sub('P','k')} (normal-force-weighted over the contacts)</td><td>mm</td><td>{s1:.2f}, {s2:.2f} [E1]; Figure 4</td></tr>
<tr><td>{sub('μ','p')}, {sub('μ','b')}</td><td>friction coefficient of the pad–cube and of the finger-body–cube contacts at {sub('P','k')}</td><td>1</td><td>2 and 1 (model) [E2]; Figure 3</td></tr>
<tr><td><math><msub><mover><mi>μ</mi><mo>‾</mo></mover><mi>k</mi></msub></math></td><td>mean friction coefficient of finger <var>k</var>, weighted by the normal forces of its two contact types, eq. (3)</td><td>1</td><td>{R11['mubar'][0]:.3f}, {R11['mubar'][1]:.3f} at 11.0 s; ≥ {RA['min_mubar']:.3f} for <var>t</var> ≥ 5.7 s [E5]</td></tr>
<tr><td>{sub('N','p,k')}, {sub('N','b,k')}, {sub('T','p,k')}</td><td>shares of {sub('N','k')} carried by the pad and by the finger body of finger <var>k</var>, both at {sub('P','k')}: {sub('N','k')} = {sub('N','p,k')} + {sub('N','b,k')}, eq. (3); magnitude of the friction force of the pad of finger <var>k</var></td><td>N</td><td>{sub('N','p,1')} = {f1['pad_N']:.2f}, {sub('N','b,1')} = {f1['N']-f1['pad_N']:.2f} at 11.0 s [E1]</td></tr>
<tr><td><var>v</var></td><td>slip speed of the cube's surface past the pad at {sub('P','1')}, along {sub('y','c')}</td><td>mm s<sup>−1</sup></td><td>{f1['pad_v_mm_s']:.2f} as is, 0.02 corrected [E1]; Figure 5</td></tr>
<tr><td>{sub('a','0')}, {sub('a','1')}</td><td>slip acceleration at {sub('P','1')} that would occur without the friction row, and the one the solver produces</td><td>m s<sup>−2</sup></td><td>Figure 5; eq. (6)</td></tr>
<tr><td><var>d</var>, <var>b</var>, <var>R</var>, <var>Â</var></td><td>solver quantities of the friction row at {sub('P','1')}: impedance (0 &lt; <var>d</var> &lt; 1), damping of the reference acceleration, regulariser, and the diagonal estimate of the inverse inertia seen by the row</td><td>1, s<sup>−1</sup>, m s<sup>−2</sup> N<sup>−1</sup>, m s<sup>−2</sup> N<sup>−1</sup></td><td><var>R</var> = {SV['R_friction']:.4f}, <var>Â</var> = {SV['A_hat'][1]:.3f}, <var>d</var> = {SV['A_hat'][1]/(SV['A_hat'][1]+SV['R_friction']):.3f} at 11.0 s [E5]; Figure 5; eqs. (6)–(8) [S3, S4]</td></tr>
<tr><td>{sub('R','n')}</td><td>regulariser of the normal row of the same contact</td><td>m s<sup>−2</sup> N<sup>−1</sup></td><td>{SV['R_n']:.3f} at 11.0 s [E5]; Figure 5; eq. (8)</td></tr>
<tr><td><var>ρ</var></td><td>MuJoCo's <code>impratio</code>: ratio of normal to friction regulariser</td><td>1</td><td>20 (robosuite) [E2]; logged {sub('R','n')}/<var>R</var> = {SV['R_n_over_R_friction']:.2f} [E5]; Figure 5; eq. (8)</td></tr>
</tbody>
</table></div>
</section>

<section id="see">
<h2>1. What is observed</h2>
<figure>{fig_psi}
<figcaption>Figure 1. Misalignment <var>ψ</var> against <var>t</var>, seed 1: as is (solid) and with the demonstration correction (dashed). The gripper has closed by 5.0 s (afterwards, as the cube turns, the finger slide creeps at {-FR[0]['endpoints_mm_s']:.2f} mm s<sup>−1</sup> from 5.7 to 8.85 s and {-FR[1]['endpoints_mm_s']:.2f} mm s<sup>−1</sup> in the hold [E5]); the cube leaves the table at 8.0 s; from 8.85 s the last command is held. Sampled every 0.05 s from the state logs [E1].</figcaption></figure>
<p>As is, the cube turns from <var>ψ</var> = 27.3° to 2.9° between 5.7 s and 13.8 s, at a nearly constant −3° s<sup>−1</sup>, while hand and fingers are commanded to stay still. With MuJoCo's no-slip pass switched on, <var>ψ</var> stays at 28.8° ± 0.1°.</p>
<figure><video src="evidence/key.mp4" controls muted loop playsinline></video>
<figcaption>Figure 2. Camera above the cube, looking down between the fingers, <var>t</var> = 5.0–13.85 s at real speed: as is (left), corrected (right) [E1].</figcaption></figure>
</section>

<section id="physics">
<h2>2. The physics, from first principles</h2>
<figure>{fbd}
<figcaption>Figure 3. Free-body diagram of the cube seen from above at <var>t</var> = 11.0 s, as is, drawn in the cube's frame: lengths at 5 px per mm, forces at 4 px per N (bars), values from the log [E1]. Each finger presses on the cube at {sub('P','k')} with {sub('N','k')} along ∓{sub('x','c')} and {sub('T','k')} along ±{sub('y','c')}; the pads (grey) are turned by <var>ψ</var> relative to the cube, so the pad's edge touches the cube face at {sub('P','k')}, where the pad's and the finger body's contacts act ({sub('N','k')} = {sub('N','p,k')} + {sub('N','b,k')}, eq. (3)). The weight and the vertical friction that carries it act along {sub('z','c')} and have no moment about it. Arc “+”: positive sense; dashed arc <var>ω</var>: the observed turning, clockwise (<var>ω</var> &lt; 0).</figcaption>
</figure>
<figure>{con}
<figcaption>Figure 4. Construction for eq. (1), finger 1, at 9 px per mm. {sub('F','1')} is the foot of the perpendicular from <var>C</var> to the gripped face (right angle at {sub('F','1')}), so <var>C</var>{sub('F','1')} = <var>h</var> and {sub('F','1')}{sub('P','1')} = {sub('s','1')}. The line of action of {sub('N','1')} (dashed, through {sub('P','1')} parallel to {sub('x','c')}) passes at distance {sub('s','1')} from <var>C</var>; that of {sub('T','1')} is the face itself, at distance <var>h</var>. The angle <var>ψ</var> lies between the face and the pad face at {sub('P','1')}. Finger 2 is the mirror image through <var>C</var>, with {sub('s','2')}.</figcaption>
</figure>
<div class="eq"><math display="block"><msub><mi>I</mi><mtext>C</mtext></msub><mover accent="true"><mi>ω</mi><mo>˙</mo></mover><mo>=</mo><munder><mo>∑</mo><mrow><mi>k</mi><mo>=</mo><mn>1</mn><mo>,</mo><mn>2</mn></mrow></munder><mo>(</mo><msub><mi>T</mi><mi>k</mi></msub><mi>h</mi><mo>−</mo><msub><mi>N</mi><mi>k</mi></msub><msub><mi>s</mi><mi>k</mi></msub><mo>)</mo></math><span class="n">(1)</span><span class="why">Law of rotation about {sub('z','c')} through <var>C</var>, counter-clockwise positive; lever arms <var>h</var> and {sub('s','k')} and turning senses read from Figure 4.</span></div>
<p>Assume the cube is held still: <var>ω</var> = 0 at all times, hence <math><mover accent="true"><mi>ω</mi><mo>˙</mo></mover></math> = 0, hence the moments balance. The converse is false, since a cube turning at a constant rate also balances them.</p>
<div class="eq"><math display="block"><msub><mi>N</mi><mn>1</mn></msub><mo>=</mo><msub><mi>N</mi><mn>2</mn></msub><mo>≡</mo><mi>N</mi><mo>,</mo><mspace width="1em"/><msub><mi>T</mi><mn>1</mn></msub><mo>=</mo><msub><mi>T</mi><mn>2</mn></msub><mo>≡</mo><mi>T</mi></math><span class="n">(2a)</span><span class="why">Newton's second law along {sub('x','c')} and along {sub('y','c')}: <var>C</var> does not accelerate in the horizontal plane (hand still), and the forces of Figure 3 are the only horizontal ones, opposite in direction. Logged at 11.0 s: {sub('N','1')} = {R11['N1']:.4f}, {sub('N','2')} = {R11['N2']:.4f} N; {sub('T','1')} = {R11['T1']:.4f}, {sub('T','2')} = {R11['T2']:.4f} N; within {100*RA['max_rel_dN']:.1f} % for <var>t</var> ≥ 5.7 s [E5].</span></div>
<div class="eq"><math display="block"><mfrac><mi>T</mi><mi>N</mi></mfrac><mo>=</mo><mfrac><mrow><msub><mi>s</mi><mn>1</mn></msub><mo>+</mo><msub><mi>s</mi><mn>2</mn></msub></mrow><mrow><mn>2</mn><mi>h</mi></mrow></mfrac></math><span class="n">(2b)</span><span class="why">Eq. (2a) inserted in eq. (1) with <math><mover accent="true"><mi>ω</mi><mo>˙</mo></mover></math> = 0: 2<var>T</var><var>h</var> = <var>N</var>({sub('s','1')} + {sub('s','2')}). Assumed: the cube sticks; this is the friction ratio it then requires. Only the sum balances, not each finger: {sub('T','1')}<var>h</var> = {R11['T1h']:.1f} but {sub('N','1')}{sub('s','1')} = {R11['N1s1']:.1f} N mm. Logged at 11.0 s: <var>T</var>/<var>N</var> = {R11['T_over_N'][0]:.4f}, ({sub('s','1')} + {sub('s','2')})/(2<var>h</var>) = {R11['required_ratio']:.4f} [E5].</span></div>
<p>Coulomb's law allows a sticking contact any friction force up to its coefficient times its normal force. Summed over the pad (p) and the finger body (b) of finger <var>k</var>:</p>
<div class="eq"><math display="block"><mo>|</mo><msub><mi>T</mi><mi>k</mi></msub><mo>|</mo><mo>≤</mo><msub><mi>μ</mi><mtext>p</mtext></msub><msub><mi>N</mi><mrow><mtext>p</mtext><mo>,</mo><mi>k</mi></mrow></msub><mo>+</mo><msub><mi>μ</mi><mtext>b</mtext></msub><msub><mi>N</mi><mrow><mtext>b</mtext><mo>,</mo><mi>k</mi></mrow></msub><mo>≡</mo><msub><mover><mi>μ</mi><mo>‾</mo></mover><mi>k</mi></msub><msub><mi>N</mi><mi>k</mi></msub><mo>,</mo><mspace width="1em"/><msub><mi>N</mi><mi>k</mi></msub><mo>=</mo><msub><mi>N</mi><mrow><mtext>p</mtext><mo>,</mo><mi>k</mi></mrow></msub><mo>+</mo><msub><mi>N</mi><mrow><mtext>b</mtext><mo>,</mo><mi>k</mi></mrow></msub></math><span class="n">(3)</span><span class="why">Coulomb's law of static friction at each contact of finger <var>k</var> (both at {sub('P','k')}, Figure 3), added over the two contact types; the second relation splits {sub('N','k')} between them. The vertical friction carrying the 0.73 N weight changes the bound by less than 0.1 % and is neglected. The first relation defines the mean coefficient <math><msub><mover><mi>μ</mi><mo>‾</mo></mover><mi>k</mi></msub></math>.</span></div>
<div class="eq"><math display="block"><mfrac><mrow><msub><mi>s</mi><mn>1</mn></msub><mo>+</mo><msub><mi>s</mi><mn>2</mn></msub></mrow><mrow><mn>2</mn><mi>h</mi></mrow></mfrac><mo>≤</mo><msub><mover><mi>μ</mi><mo>‾</mo></mover><mi>k</mi></msub><mspace width="0.6em"/><mo>(</mo><mi>k</mi><mo>=</mo><mn>1</mn><mo>,</mo><mn>2</mn><mo>)</mo><mspace width="1em"/><mo>:</mo><mspace width="1em"/><mn>{RA['max_required_ratio']:.3f}</mn><mo>≤</mo><mn>{RA['min_mubar']:.3f}</mn></math><span class="n">(4)</span><span class="why">Eqs. (2a) and (2b) inserted in (3). Necessary for sticking: a sticking cube must carry the <var>T</var> of (2b). Sufficient for a sticking state to exist: that <var>T</var>, split between pad and finger body within their bounds, satisfies (1), (2a) and (3). The converse fails: (4) allows sticking but does not force it. Worst case over <var>t</var> ≥ 5.7 s as is: largest ({sub('s','1')} + {sub('s','2')})/(2<var>h</var>) {RA['max_required_ratio']:.3f}, smallest <math><msub><mover><mi>μ</mi><mo>‾</mo></mover><mi>k</mi></msub></math> {RA['min_mubar']:.3f} [E5].</span></div>
<p>A Coulomb cube can therefore stay put at every instant from 5.7 s on. If it slides instead, Coulomb's law fixes the friction at each sliding contact:</p>
<div class="eq"><math display="block"><mi>v</mi><mo>≠</mo><mn>0</mn><mspace width="0.6em"/><mo>⇒</mo><mspace width="0.6em"/><msub><mi>T</mi><mrow><mtext>p</mtext><mo>,</mo><mn>1</mn></mrow></msub><mo>=</mo><msub><mi>μ</mi><mtext>p</mtext></msub><msub><mi>N</mi><mrow><mtext>p</mtext><mo>,</mo><mn>1</mn></mrow></msub></math><span class="n">(5)</span><span class="why">Coulomb's law of sliding friction at the pad of finger 1. Necessary for sliding, not sufficient. Logged at 11.0 s: <var>v</var> = {f1['pad_v_mm_s']:.2f} mm s<sup>−1</sup> but {sub('T','p,1')}/({sub('μ','p')}{sub('N','p,1')}) = {f1['pad_ratio']:.2f}; {sub('T','p,k')}/({sub('μ','p')}{sub('N','p,k')}) over the hold (<var>t</var> ≥ 8.85 s, both fingers) {PR[0]:.2f}–{PR[1]:.2f} [E1, E5].</span></div>
</section>

<section id="algorithm">
<h2>3. What the simulator computes</h2>
<figure>
<pre>&lt;option impratio="20" cone="elliptic" density="1.2" viscosity="0.00002"/&gt;</pre>
<figcaption>Listing 1. robosuite/models/assets/base.xml:4 at the pinned commit, the global options of every robosuite model. The attribute noslip_iterations is absent, so MuJoCo's default 0 applies: the no-slip pass is off [S2].</figcaption>
</figure>
<figure>{sch}
<figcaption>Figure 5. The solver rows of one contact of the pad at {sub('P','1')}. (a) Coulomb: below the bound (3) the contact is locked and <var>v</var> = 0. (b) MuJoCo: the contact gives the solver a normal row (along {sub('x','c')}, regulariser {sub('R','n')}) and friction rows; the friction row along {sub('y','c')} is a soft constraint with impedance <var>d</var>, damping <var>b</var> and regulariser <var>R</var> = {sub('R','n')}/<var>ρ</var>, eq. (8); <var>Â</var> is the inverse inertia this row sees at the cube; {sub('a','0')} is the slip acceleration the other forces would cause, {sub('a','1')} the one that results; {sub('T','1')} is the force on the cube [S3, S4, S5]. Values at 11.0 s: {sub('R','n')} = {SV['R_n']:.3f}, <var>R</var> = {SV['R_friction']:.4f}, <var>Â</var> = {SV['A_hat'][1]:.3f} m s<sup>−2</sup> N<sup>−1</sup> [E5].</figcaption>
</figure>
<div class="eq"><math display="block"><msub><mi>a</mi><mn>1</mn></msub><mo>+</mo><mi>d</mi><mi>b</mi><mi>v</mi><mo>=</mo><mo>(</mo><mn>1</mn><mo>−</mo><mi>d</mi><mo>)</mo><msub><mi>a</mi><mn>0</mn></msub></math><span class="n">(6)</span><span class="why">MuJoCo's constraint dynamics, Modeling chapter eq. (1) [S3], with the position term zero because friction rows have no position residual [S4]. Approximate: exact when the row decouples from the others.</span></div>
<div class="eq"><math display="block"><mi>v</mi><mo>=</mo><mfrac><mrow><mn>1</mn><mo>−</mo><mi>d</mi></mrow><mi>d</mi></mfrac><mfrac><msub><mi>a</mi><mn>0</mn></msub><mi>b</mi></mfrac><mo>=</mo><mfrac><mrow><mi>R</mi><msub><mi>a</mi><mn>0</mn></msub></mrow><mrow><mi>Â</mi><mi>b</mi></mrow></mfrac></math><span class="n">(7)</span><span class="why">Assumed: steady slip, so {sub('a','1')} = 0 (<var>ω</var> constant for 8 s, Figure 1). Eq. (6) solved for <var>v</var>; then <var>R</var> = (1 − <var>d</var>)<var>Â</var>/<var>d</var>, Computation chapter eq. (12) [S4]. Hence <var>v</var> ≠ 0 whenever {sub('a','0')} ≠ 0 and <var>R</var> &gt; 0, whatever the bound (3).</span></div>
<div class="eq"><math display="block"><mi>R</mi><mo>=</mo><mfrac><msub><mi>R</mi><mtext>n</mtext></msub><mi>ρ</mi></mfrac><mspace width="0.6em"/><mo>⇒</mo><mspace width="0.6em"/><mi>v</mi><mo>∝</mo><mfrac><mn>1</mn><mi>ρ</mi></mfrac></math><span class="n">(8)</span><span class="why">MuJoCo source: friction rows of an elliptic cone get the normal row's regulariser {sub('R','n')} divided by <var>ρ</var> [S5]; inserted in (7) with {sub('a','0')}, <var>b</var>, <var>Â</var> fixed. Logged {sub('R','n')}/<var>R</var> = {SV['R_n_over_R_friction']:.2f} at 11.0 s [E5]. Test, same state at 10.0 s: <var>ρ</var> 20 → 100 lowers |<var>ω</var>| from 2.84 to 0.62 ° s<sup>−1</sup>, a factor 4.6 against 5 predicted [E3].</span></div>
<p>The friction force thus behaves like a damper in series with Coulomb's bound: it grows with slip speed and never locks. MuJoCo documents this as a property of its regularised model and names the remedies [S1, S3].</p>
</section>

<section id="gap">
<h2>4. Where they part ways</h2>
<figure>{fig_tog}
<figcaption>Figure 6. Misalignment <var>ψ</var> against <var>t</var>, seed 1, four runs that are bit-identical until <var>t</var> = 10.0 s, where only noslip_iterations is switched. Solid red: off throughout (as is); dashed red: switched on. Solid blue: on throughout (corrected); dashed blue: switched off. From the toggle runs [E3].</figcaption>
</figure>
<div class="scroll"><table>
<thead><tr><th>From one state at <var>t</var> = 10.0 s</th><th><var>ω</var> over 10.5–13.85 s</th><th>change of <var>ψ</var>, 10.0–13.85 s</th></tr></thead>
<tbody>
<tr><td>no-slip pass off throughout (as is)</td><td>−2.84 ° s<sup>−1</sup></td><td>−11.03°</td></tr>
<tr><td>off → on</td><td>0.000 ° s<sup>−1</sup></td><td>−0.02°</td></tr>
<tr><td>on throughout (corrected)</td><td>−0.008 ° s<sup>−1</sup></td><td>−0.03°</td></tr>
<tr><td>on → off</td><td>−3.23 ° s<sup>−1</sup></td><td>−12.64°</td></tr>
</tbody></table></div>
<p>The turning starts and stops with the no-slip pass, in both directions, from identical states. As is, the cube slides while its pad friction uses only a quarter of the bound, which eq. (5) forbids; eq. (4) shows the grasp could hold it.</p>
</section>

<section id="alternatives">
<h2>5. Other explanations, and how each was ruled out</h2>
<div class="scroll"><table>
<thead><tr><th>Alternative</th><th>If it were true, one would observe</th><th>Observed</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Intended or documented behaviour</td><td>robosuite documenting that a held object may turn, or choosing to leave the no-slip pass off</td><td>MuJoCo: slow slip is expected behaviour of its soft model; Newton with elliptic cones and a large impratio is the recommended reduction, the no-slip pass the means of stronger suppression, which may make the simulation less robust [S1, S3, S6]. robosuite follows the recommended route (Newton, elliptic, <var>ρ</var> = 20) [E2, E5], but documents no choice about the 2.84 ° s<sup>−1</sup> that remains [S7]</td><td>refuted</td></tr>
<tr><td>An artefact of this scene, controller or recording</td><td>turning that depends on the commands or the hand moving</td><td>the hand turns at most 0.11 ° s<sup>−1</sup> in the hold; the commands are identical in all four runs of Figure 6; seed 0 also turns 3.28° in the hold, −0.12° with no-slip [E1, E3, E4]</td><td>refuted</td></tr>
<tr><td>The real system would do the same</td><td>a steady turn at constant rate within the Coulomb bound</td><td>eq. (4) allows sticking; if a real cube's friction were below <var>s<sub>k</sub></var>/<var>h</var> it would snap round in about 20 ms (estimate: eq. (1) with a 10 % moment excess) and stop where eq. (4) is met [S10]</td><td>refuted</td></tr>
<tr><td>No-slip acts through the finger joints' friction loss, not the contacts</td><td>no effect of no-slip once that friction loss is zero</td><td>friction loss 0: 14.64° in the hold; plus no-slip: 0.04° [E4]</td><td>refuted</td></tr>
<tr><td>The pads' soft contact parameters cause it</td><td>stiffer contact removes the turn</td><td>pad time constant 0.02 s: 2.25 ° s<sup>−1</sup>; 0.004 s: 1.93 ° s<sup>−1</sup> [E3, E4]</td><td>refuted</td></tr>
<tr><td>Too small a value of <var>ρ</var> is the whole cause</td><td>a value of <var>ρ</var> that stops it</td><td><var>ρ</var> = 1000: still 0.074 ° s<sup>−1</sup>; <var>ρ</var> = 1: the cube slips 13.8° within 0.5 s [E3, E4]</td><td>refuted</td></tr>
</tbody></table></div>
</section>

<section id="fix">
<h2>6. The correction and why it works</h2>
<div class="eq"><math display="block"><mi>R</mi><mo>→</mo><mn>0</mn><mspace width="0.6em"/><mo>⇒</mo><mspace width="0.6em"/><mi>v</mi><mo>→</mo><mn>0</mn></math><span class="n">(9)</span><span class="why">The no-slip pass re-solves only the friction rows with <var>R</var> = 0 after the main solver [S4]; eq. (7) then gives <var>v</var> = 0, and the friction force is bounded only by (3), as in Coulomb's law.</span></div>
<p>The demonstration adds noslip_iterations = 10 to the global options of Listing 1. Measured with it: <var>ω</var> = −0.01 ° s<sup>−1</sup>, <var>v</var> = 0.02 mm s<sup>−1</sup>, and the cube is still lifted to 99.8 mm [E1].</p>
</section>

<section id="open">
<h2>7. What remains open</h2>
<div class="scroll"><table>
<thead><tr><th>Open point</th><th>Bearing on the result</th></tr></thead>
<tbody>
<tr><td>No-slip also hardens joint and tendon friction loss [S4]; side effects on other robots and grippers untested</td><td>for the fix, not the cause (the friction-loss row above)</td></tr>
<tr><td>Run-time cost; MuJoCo warns no-slip can destabilise complex contact [S1, S4]</td><td>seed 1: 19.6 s with, 21.9 s without (one run each) [E1]</td></tr>
<tr><td>Eq. (7) predicts <var>v</var> ∝ the contact time constant; the pad test gives the opposite trend</td><td>rows are coupled; the <var>ρ</var> scaling of (8) holds</td></tr>
<tr><td>Real fingertip friction is not documented by the maker [S8]; the model's {sub('μ','p')} = 2 is questioned separately</td><td>does not change (4)–(5): steady turning is not Coulomb behaviour for any coefficient</td></tr>
</tbody></table></div>
</section>

<section id="sources">
<h2>Sources</h2>
<p><b>References</b></p>
<ul class="src">
<li>[S1] MuJoCo documentation, Overview, “Softness and slip”, https://mujoco.readthedocs.io/en/stable/overview.html#soft — gradual contact slip “cannot be avoided”; “using the Newton solver with elliptic friction cones and large value of impratio is the recommended way of reducing slip”; NoSlip “for situations where stronger slip suppression is required”, with which “the simulation may become less robust”.</li>
<li>[S2] MuJoCo XML reference, option/noslip_iterations and option/impratio, https://mujoco.readthedocs.io/en/stable/XMLreference.html — default 0 disables no-slip; impratio reduces slow slippage without guaranteeing sticking.</li>
<li>[S3] MuJoCo documentation, Modeling, “Solver parameters” eq. (1) and “Slow slippage”, https://mujoco.readthedocs.io/en/stable/modeling.html#csolver — a persistent tangential load gives a nonzero steady slip velocity: “This is expected behavior”.</li>
<li>[S4] MuJoCo documentation, Computation, “Constraint solver”: eq. (12), reference acceleration for friction rows, and “NoSlip post-processing pass”, https://mujoco.readthedocs.io/en/stable/computation/index.html</li>
<li>[S5] MuJoCo source, src/engine/engine_core_constraint.c, “set R[1] = R[0]/impratio”, https://github.com/google-deepmind/mujoco/blob/3.3.0/src/engine/engine_core_constraint.c</li>
<li>[S6] MuJoCo issue #3328, a pinched object creeping inside the friction cone; maintainer: “This is WAI” (working as intended), https://github.com/google-deepmind/mujoco/issues/3328</li>
<li>[S7] robosuite repository, https://github.com/ARISE-Initiative/robosuite — issues, pull requests and documentation searched: no mention of noslip; impratio="20" in base.xml since the initial release (git log -S impratio: commit db4a44ff).</li>
<li>[S8] Franka Hand product manual R50010 v1.2, §5.1, https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf — no fingertip material stated.</li>
<li>[S10] K. Y. Goldberg, “Orienting polygonal parts without sensors”, Algorithmica 10 (1993) 201–225, §3, https://goldberg.berkeley.edu/Orienting-Polygonal-Parts-without-Sensors-Algorithmica-1993.pdf — a squeezed part rotates to reduce its diameter; with friction it can stay wedged.</li>
</ul>
<p><b>Evidence</b> (in the case directory)</p>
<ul class="src">
<li>[E1] runs/as_is and runs/corrected, seed 1: state logs; evidence/forces_as_is.json, evidence/forces_corrected.json (scripts/forces.py); evidence/key.mp4.</li>
<li>[E2] robosuite/models/assets/base.xml:4 and robosuite/models/assets/grippers/panda_gripper.xml:32–45 at the pinned commit; the compiled model of the run (cube inertia, friction).</li>
<li>[E3] evidence/toggle_on.json, evidence/toggle_off.json, evidence/probes/toggle_*.json: same-state switches at 10.0 s (scripts/toggle.py).</li>
<li>[E4] evidence/probes/s*_*.json: whole-episode probes (scripts/probe.py).</li>
<li>[E5] evidence/review_checks.json (scripts/review_checks.py): eqs. (2a)–(4) and the pad friction ratios from the force series; the finger slide rate (qpos[7]); the solver rows of finger 1's pad contact at 11.0 s recomputed with mj_forward from the logged state (<var>R</var>, {sub('R','n')}, <var>Â</var>; solver Newton, elliptic cone, noslip_iterations 0).</li>
</ul>
</section>
</main>
</body>
</html>
"""
open(f"{case}/explanation.html", "w").write(html)
print("written", len(html))

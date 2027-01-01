"""explanation.html from its text (here), its figures (build_figures.py), the flip tables and the template's style.
usage: build_page.py EVIDENCEDIR FIGURES.json OUT.html"""
import json
import re
import sys

E, F, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
t = open("pjl/explanation_template.html").read()
css = t[t.index("<style>") : t.index("</style>")] + ".pjl svg .barx { fill: var(--param); fill-opacity: .25; stroke: var(--param); stroke-width: 2; }\n</style>"
v = lambda a, b="": f"<var>{a}</var>" + (f"<sub>{b}</sub>" if b else "")  # noqa: E731


def M(s):  # tiny MathML writer: tokens separated by spaces; a_b is a subscript; |br| starts a new row
    o = []
    for k in s.split():
        if k == "|br|":
            o.append("BR")
        elif "_" in k:
            a, b = k.split("_")
            o.append(f"<msub><mi>{a}</mi><mtext>{b}</mtext></msub>")
        elif re.fullmatch(r"[0-9.]+", k):
            o.append(f"<mn>{k}</mn>")
        elif len(k) > 1 and k.isalpha():
            o.append(f"<mtext>&#160;{k}&#160;</mtext>")
        elif k.isalpha():
            o.append(f"<mi>{k}</mi>")
        else:
            o.append(f"<mo>{k}</mo>")
    rows = "".join(o).split("BR")
    return '<math display="block">' + (rows[0] if len(rows) == 1 else '<mtable columnalign="left">' + "".join(f"<mtr><mtd><mrow>{r}</mrow></mtd></mtr>" for r in rows) + "</mtable>") + "</math>"


def step(n, claim, eq, why, dr, num, lines, bg=None):
    s = f'<div class="step" id="s{n}">\n<p class="claim">Step {n}. {claim}</p>\n<div class="eq">{M(eq)}<span class="n">({n})</span>\n<span class="why">{why}</span>\n' + (f'<span class="dir">{dr}</span>\n' if dr else "") + f'<span class="num">{num}</span>\n</div>\n'
    s += '<details class="steps"><summary>Show every step</summary><ol class="lines">' + "".join(f'<li>{a} <span class="r">({b})</span></li>' for a, b in lines) + "</ol></details>\n"
    return s + (f'<details class="bg"><summary>Background: {bg[0]}</summary>{bg[1]}</details>\n' if bg else "") + "</div>\n"


def fig(b, c): return f"<figure>\n{b}\n<figcaption>{c}</figcaption></figure>\n"
def table(h, rows): return '<div class="scroll"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in h) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table></div>\n"
def sec(i, h, b): return f'<section id="{i}"><h2>{h}</h2>\n{b}</section>\n'


def flip(name):
    """('8 of 26', '0 of 52') from a flip table"""
    s = open(f"{E}/{name}.md").read().splitlines()[0]
    a = re.match(r"(\d+ of \d+) results change \((\d+) success to failure, (\d+) failure to success\); a harmless change flips (\d+ of \d+): (.*)", s)
    return dict(fix=a[1], sf=a[2], fs=a[3], harm=a[4], verdict=a[5])


def pushes(name):
    return {r.split("|")[1].strip(): [x.strip() for x in r.split("|")[2:6]] for r in open(f"{E}/{name}.md") if r.startswith("| ") and not r.startswith("| push")}


main, pooled, g30, g70, p892, p893, p893b = (flip(k) for k in ("flips", "flips_pooled", "grip30", "grip70", "pr892", "pr893", "pr893_pooled"))
parts, franka = pushes("parts"), pushes("franka_boxes")
n_of = lambda p: f"{int(p[1]) + int(p[2])} of {p[0]}"  # noqa: E731
m = '<span class="meas">◉</span>'
th, a, b, u, w, s, z, L, zp, c, Q, N, mu, Qo = v("θ"), v("a"), v("b"), v("u"), v("w"), v("s"), v("z"), v("L"), v("z", "p"), v("c"), v("Q"), v("N"), v("μ"), v("Q", "o")
smin = v("s", "min")
off, d, phi, ze, se = v("e"), v("d"), v("φ"), v("z", "edge"), v("s", "edge")
K = json.load(open(f"{E}/run_contacts.json"))["corrected"]
first, judge = pushes("first_third_parts"), pushes("judge_parts")
jflips = flip("judge_flips")
def total(*t): return f"{sum(int(p[1]) + int(p[2]) for p in t)} of {sum(int(p[0]) for p in t)}"  # noqa: E704
n3 = {k: total(parts[k], first[k], judge[k]) for k in ("no_mount", "no_hollow", "no_tip", "mount_only")}
n2 = {k: total(parts[k], judge[k]) for k in ("hollow_only", "tip_only")}
pair = lambda *t: f"{sum(int(x.split(' of ')[0]) for x in t)} of {sum(int(x.split(' of ')[1]) for x in t)}"  # noqa: E731
all3, harm3 = pair(pooled["fix"], jflips["fix"]), pair(pooled["harm"], jflips["harm"])
hm, hp = v("h", "m"), v("h", "p")
P = []
P.append(f"""<h1>The simulated robot finger is a solid wedge: it pinches a cabinet handle where the real, bent finger closes behind it</h1>
<p class="lede">A robot hand pulls a cabinet door open by its handle. In the simulator the closed fingers stop at 24.3 mm, against the sides of a bar 23.4 mm wide; with the shape of the real finger they close to 14.6 mm, behind the bar, as one hooks bent fingers around a handle. As is, the door ends open and the task succeeds; corrected, the hand stays hooked (its fingertips cannot slide back out past the bar), drags the door shut and the task fails. Over many kitchens the correction changes {main['fix']} results, and a harmless change of the same parts {main['harm']}.</p>
<p class="lede"><small>open_cabinet-R02 · RoboCasa 1.0.1 (simulated kitchens, commit 8471065f) on robosuite 1.5.2 (the robot simulator, commit 5ce6643f, with an earlier, already accepted correction of the door hinges, open_cabinet-F01, which makes doors shut themselves like real ones and is in both versions compared here) and MuJoCo 3.3.1 (the physics engine) · task OpenCabinet, kitchen set “target”, seed 18 · the robot arm repeats a person's recorded motion</small></p>""")
nt = [
    (z, "position along a finger: 0 at its mount, positive toward its end", "mm", "0 to 53.9", "(c)", "[E2]"),
    (L, "length of a finger", "mm", "53.9", "(c)", "[E2]; 54 in [S1]"),
    (s, "distance from the grip plane (dotted line in (c): where the two fingertips meet when closed) to the finger's inner surface at " + z, "mm", "at " + z + " = 27: 0.9 as is, 12.7 real shape", "(c)", "[E2]"),
    (zp, "where the gripping pad begins", "mm", "33.0 as is; 36.0 real shape", "(c)", "[E2], [S1]"),
    (hm, "distance from the flange to the finger's mount", "mm", "52.4 as is; 58.4 real", "(f)", "[E3], [S2]"),
    (hp, "distance from the flange to the surface of the palm", "mm", "66.0", "(f)", "[E2]"),
    (c, "free room between the palm and the pad", "mm", "19.4 as is; 28.4 real shape", "(a), (b)", "eq. (1)"),
    (a + ", " + b, "half the width and half the depth of the handle bar", "mm", "11.7, 7.7", "(d)", "[E1]"),
    (u, "distance from the fingers' end to the middle of the bar", "mm", f"23.8 as is; 31.9 corrected {m}", "(a), (b), (g)", "[E1]"),
    (off, "distance of the middle of the bar from the grip plane, positive toward finger 2", "mm", f"0.08 as is; 4.45 corrected {m}", "(b)", "[E1]"),
    (phi, "lean of the bar: angle between the bar and the finger's width, positive when its lower end is nearer the fingers' end", "°", f"23.4 in both {m}", "(g)", "[E1]"),
    (d, "half the width of the finger where the bar touches it", "mm", "9.1 corrected", "(g)", "[S1], [E1]"),
    (ze + ", " + se, "the largest " + z + " that the bar reaches, at the edge of the finger, and " + s + " at that place", "mm", "34.4, 8.84 corrected", "(g): " + ze + ", and " + se + " is measured at the red dot", "eq. (2b)"),
    (w, "opening: distance between the two fingertips", "mm", f"24.3 as is; 14.6 corrected {m}", "(a), (b)", "[E1]"),
    (smin, "smallest " + s + " over the depth of the bar", "mm", "−0.5 as is; 11.3 real shape", "eq. (2)", "eq. (2)"),
    (Q, "force with which the motor closes each finger", "N", "at most 20 as is; 15 to 35 real", "(a), (b)", "[E3], [S1]"),
    (Qo, "force with which the motor opens a finger", "N", "at most 20 as is", "(d)", "[E3]"),
    (mu, "friction coefficient of the pad", "1", "2 in the simulator; 0.85 real (estimate)", "(c), on the pad", "[E3], estimate"),
    (N, "force of the bar on finger 2, square to the surface (finger 1 does not touch the bar at 8.1 s)", "N", f"588 at 8.1 s, 3218 at 9.9 s, corrected {m}", "(d)", "[E1]"),
    (th, "opening angle of the door: 0 shut, positive open", "°", f"30.5 as is, 30.6 corrected {m}", "(e)", "[E1]"),
    (v("t"), "time in the run", "s", "6.9 in (a), (b), (e)", "(d), clock", "[E1]"),
]
P.append(sec("map", "1. The scene", fig("".join(F[k] for k in ("f1a", "f1b", "f1c", "f1d", "f1e", "f1f", "f1g")), f"""Figure 1. The scene map. <b>(a), (b)</b> The hand cut through the middle of its two fingers, at the same moment of the same recorded motion, 6.9 s into the run, while it pulls the door open; drawn to scale from the log (the fingers are 53.9 mm long). Grey: the gripping pads; purple: the handle bar in section. The fingers slide left and right along the palm. In (b) the bar seems to touch nothing: it leans, and it touches finger 2 at the finger's edge, 9.1 mm away from this section, as (g) shows. <b>(c)</b> One finger alone, to scale: solid, the shape of the real finger; blue dashed, the wedge that the simulator uses for contact. <b>(d)</b> Forces on finger 2 when the bar sits behind the fingertip, that is, on its palm side, and the hand is told to open; schematic. <b>(e)</b> The door from above, {th} to scale. <b>(f)</b> Where the finger is mounted, measured from the flange; to scale. <b>(g)</b> The lean of the bar, to scale: finger 2 alone, seen from the grip plane, so that the closing direction points into the page. The bar leans by {phi} within this view: its lower end lies nearer the fingers' end, its upper end nearer the palm. It does not lean toward either finger (at most 0.4° into the page). Red: forces; purple: parameters; grey: lengths and axes; blue: reference; {m}: measured in the run.""")
    + table(("Symbol", "Meaning", "Unit", "Value at 6.9 s, or as stated", "Where in Figure 1", "Source"), nt)))
P.append(sec("roadmap", "2. The argument in five steps", '<figure class="roadmap"><ol>' + "".join(f'<li>{x} <a href="#{i}">§{n}</a></li>' for x, i, n in (
    ("With the same commands, the simulated hand lets go of the handle when told to; a hand with the real finger shape stays hooked on it for 3.5 s and pulls the door shut again.", "see", 3),
    ("A real finger is bent: behind its pad there is a hollow in which this bar fits, so the fingertips can close behind it.", "physics", 4),
    ("The simulator's finger is a wedge without the hollow, its pad is too small and too far back, and it is mounted 6 mm too close to the flange, so 6 mm less of it sticks out of the hand.", "algorithm", 5),
    ("So wherever the bar lies between palm and fingertips, the simulated fingers stop on the sides of the bar, and releasing is as easy as opening a little.", "gap", 6),
    (f"With the real shape, {main['fix']} results change in kitchens not used before; a harmless change of the same parts changes {main['harm']}.", "fix", 8))) + "</ol><figcaption>Figure 2. The argument. Each box names the section that proves it.</figcaption></figure>"))
P.append(sec("see", "3. What is observed", f"""<figure><video src="evidence/key.mp4" poster="evidence/key_poster.png" controls muted loop playsinline preload="metadata"></video>
<figcaption>Video 1. The same recorded motion in both halves, seen from above and in front of the cabinet: left as is, right corrected. Run time 5.0 to 12.4 s, in real time, until the as-is run ends with success; the corrected run goes on, and its door is shut at 13.8 s (Figure 4). The still is run time 10.5 s (5.5 s into the video). Watch the door from 2.7 s of the video on, when the hand is told to let go: on the left the hand leaves and the door stays at 58°; on the right the hand is still hooked on the handle and drags the door back, to 24° in the still [E1].</figcaption></figure>
""" + fig(F["f4"], f"Figure 3. Opening {w} of the fingers against time [E1]. Green: as is; blue: corrected; purple line: width of the bar, 2{a}. A hand that holds the bar by its sides cannot close below the purple line. The dashed line marks 7.65 s, when the recorded commands begin to open the hand.")
    + fig(F["f3"], f"Figure 4. Opening angle {th} of the door against time [E1], same colours. The task counts the door as open from 81°, which is 90 % of its range of 90°.")
    + "<p>As is, the fingers close to 24.3 mm or more, just outside the bar's width, and are more than 40 mm apart 0.4 s after the command. Corrected, they close to 14.6 mm, and stay closer than the bar is wide for 3.5 s after the command. The corrected hand pulls the door back and it ends shut: that task fails, while the as-is run passes 81° and succeeds.</p>"))
P.append(sec("physics", "4. What the real system does", fig(F["f6"], f"Figure 5. Distance {s} from the grip plane to the finger's inner surface, along the finger [E2]. Green: the simulator's wedge with its pad. Blue: the real shape, as the correction models it from the maker's drawings [S1]; the small peak at 45 mm is a groove of the pad. Purple: half the width of the bar. Where the curve lies above the purple line, a closed finger leaves room for half the bar; where it lies below, the finger touches the bar before it is closed.")
    + step(1, "Along the finger there is room for this bar between the palm and the pad, in the real hand and in the simulated one.", "c = ( h_m + z_p ) − h_p |br| c > 2 b",
        f"Measured from the flange, Figure 1(f), the pad begins at {hm} + {zp} and the palm ends at {hp}; {c} is the difference. {hm} is from the maker's description file [S2], {zp} from its drawing [S1], {hp} from the hand's shape [E2].",
        f"Assumed: the bar lies across the fingers. If {c} &gt; 2{b} there is a depth at which no part of the bar is between the pads. The bar fits in both hands, so this room is not what separates them. Whether the fingers can close behind the bar depends on the room sideways, the hollow: steps 2 and 3.",
        f"Real: 58.4 + 36.0 − 66.0 = 28.4 mm. Simulator as is: 52.4 + 33.0 − 66.0 = 19.4 mm. Both are more than 2{b} = 15.4 mm. Units: mm.",
        [("The fingertip covers the last 18 mm of a finger 54 mm long, so it begins at 54 − 18 = 36 mm (the simulator's finger is 53.9 mm long).", "drawing, Figure 5.6 of [S1]"), (f"{hm} = 58.4 mm.", "[S2], joint origin 0.0584 m"), (f"{hp} = 66.0 mm.", "the hand's collision shape [E2]"), (f"{c} = 58.4 + 36.0 − 66.0 = 28.4 mm.", "subtract; as is 52.4 + 33.0 − 66.0 = 19.4 mm"), ("A check: from palm to fingertip this gives 58.4 + 53.9 − 66.0 = 46.3 mm, and 40.3 mm as is. In the maker's drawing of the whole hand, 326 pixels are 127 mm and the finger sticks out by 120 pixels: 120/326 × 127 = 47 mm, which agrees with 46.3 mm to the accuracy of the drawing and not with 40.3 mm.", "measured on Figure 5.2 of [S1]")])
    + step(2, "The fingers stop where the bar first touches them; with the bar in the hollow they close almost completely.", "w = 2 ( a − s_min ) |br| w = 0 if s_min ≥ a",
        f"Figure 1(c): a finger whose tip is {w}/2 from the middle has its inner surface at {w}/2 + {s}. It touches the bar where this equals {a}, first at the depth where {s} is smallest. {smin} is the smallest {s} for {z} between {L} − {u} − {b} and {L} − {u} + {b}, the depth range of the bar. If the room beside the finger is as wide as half the bar, nothing stops the fingers and they meet: {w} = 0.",
        f"Assumed: the bar is centred and straight across the fingers, as in the test of Figure 6, and both are rigid. In the run it leans and lies off centre, which (2b) adds.",
        f"Real shape, {u} = 31.9 mm: the bar spans {z} = 14.3 to 29.7 mm, {smin} = 11.3 mm, {w} = 2 × (11.7 − 11.3) = 0.8 mm. If the bar lies between the pads instead, {smin} = 0 (Figure 5, beyond 36 mm) and {w} = 23.4 mm. Units: mm.",
        [(f"Middle of the bar: {z} = {L} − {u} = 53.9 − 31.9 = 22.0 mm.", "Figure 1(b), (c)"), (f"Its range: 22.0 ± 7.7 mm, that is 14.3 to 29.7 mm.", f"half depth {b}"), (f"The real finger has {s} = 11.5 mm up to {z} = 18 mm. There {s} jumps to 17.4 mm and then falls along a straight line to 8.0 mm at 36 mm: {s} = 17.4 − ({z} − 18) × 9.4/18.", "Figure 5"), (f"At the far side of the bar, 29.7 mm, this is 17.4 − 11.7 × 9.4/18 = 11.3 mm, less than 11.5 mm, so {smin} = 11.3 mm.", "insert"), (f"Touching: {w}/2 + {smin} = {a}, so {w} = 2({a} − {smin}).", "solve for the opening"), ("The opening cannot be negative: if the hollow is deeper than the bar is wide, the fingertips meet.", "two solid fingers")])
    + step("2b", "In the run the bar leans and lies off centre, so finger 2 touches it earlier and the fingers stop at 14.6 mm, still well below the bar's width.", "w = 2 ( a + e − s_edge ) |br| z_edge = L − u + d tan φ + b / cos φ",
        f"First line: as (2), but the middle of the bar lies {off} nearer to finger 2, Figure 1(b), so its side is {a} + {off} from the grip plane. Second line, Figure 1(g): the lean brings the bar nearest to the fingers' end at the edge of the finger, {d} from its middle; there its axis lies {d} tan {phi} deeper (right triangle with the side {d} and the angle {phi}). Its side is {b} from the axis measured square to the bar, hence {b}/cos {phi} measured along the finger.",
        f"Assumed: the real shape, and a bar that touches on the oblique part of finger 2, where {s} falls toward the fingertip; so the deepest point of the bar touches first. The lean moves the bar along the finger; it does not make it wider in the closing direction.",
        f"{ze} = 53.9 − 31.9 + 9.1 × tan 23.4° + 7.7/cos 23.4° = 34.4 mm, {se} = 8.84 mm, {w} = 2 × (11.7 + 4.45 − 8.84) = 14.6 mm. The run has 14.6 mm and a single contact, on finger 2 at {z} = 34.4 mm, 9.1 mm from its middle {m} [E1]. Units: mm.",
        [("9.1 × tan 23.4° = 3.9 mm and 7.7/cos 23.4° = 8.4 mm.", "Figure 1(g)"), (f"{ze} = 22.0 + 3.9 + 8.4 = 34.4 mm, with unrounded terms.", "add"), (f"{se} = 17.4 − (34.4 − 18) × 9.4/18 = 8.84 mm.", "the straight line of step 2"), (f"Finger 2 has its surface at {w}/2 + {se} from the grip plane and the bar its side at {a} + {off}. They touch when these are equal: {w} = 2({a} + {off} − {se}).", "solve for the opening"), ("Without the offset it would be 2 × (11.7 − 8.84) = 5.7 mm: lean and offset both matter.", "insert"), (f"From 6.6 to 7.3 s, (2b) agrees with the run within 2.1 mm.", "[E1]")]))
)
P.append(sec("algorithm", "5. What the simulator computes", """<figure><pre>&lt;body name="leftfinger" pos="0 0 0.0524" ...&gt;
  ...
  &lt;geom type="mesh" mesh="finger"
        name="finger1_collision" .../&gt;
  &lt;body name="finger_joint1_tip" pos="0 0.0085 0.056"&gt;
    &lt;geom type="box" size="0.008 0.004 0.008"
          pos="0 -0.005 -0.015"
          name="finger1_pad_collision" .../&gt;</pre>
<figcaption>Listing 1. The finger in robosuite's panda_gripper.xml (lines 28 to 35, shortened and re-wrapped) [E3]. Lengths are in metres; the three numbers of a position are across the finger, toward the other finger, and along the finger; a box is given by its half sides. A “geom” is a shape used for drawing or for contact, a “body” a rigid part. The first line is the mount, 52.4 mm from the flange. The mesh “finger” is a surface of 32 triangles that encloses a solid wedge. The box is the pad: 56 − 15 − 8 = 33 mm to 49 mm along the finger.</figcaption></figure>
"""
    + table(("Part of the finger", "Simulator", "Real hand", "Source"), [("Inner side behind the pad", f"filled: {s} ≤ 2.5 mm", f"hollow: {s} up to 17 mm", "[E2], [S1]"), ("Pad along the finger", "33 to 49 mm, flat", "36 to 54 mm, with two crossed grooves 1.95 mm deep", "[E2], [S1]"), ("Mount, from the flange", "52.4 mm", "58.4 mm", "[E3], [S2]")])
    + step(3, "The wedge touches the bar at every depth the palm allows, so the simulated fingers can never close behind it.", "s_min ≤ 2.5 mm < a |br| ⇒ w ≥ 2 ( a − 2.5 mm )",
        f"Figure 5: on the wedge {s} is nowhere more than 2.5 mm; insert this in (2). A negative {s} means that the surface lies beyond the grip plane: the pads stick out by 0.5 mm.", f"Follows for every {u}: {w} is at most 5 mm below the bar's width. For any bar wider than 2 × 2.5 = 5 mm the opening is above zero, so the fingertips cannot meet behind it.",
        f"2 × (11.7 − 2.5) = 18.4 mm at the very least. At {u} = 23.8 mm the pad touches, {smin} = −0.5 mm, and (2) gives {w} = 24.4 mm; the run has 24.3 mm {m}. The lean changes nothing here, because the pad is flat.",
        [(f"The wedge's inner side runs from {s} = 2.5 mm at the mount to −0.1 mm near the end; the pad stands at −0.5 mm.", "Figure 5"), (f"So {smin} ≤ 2.5 mm for every depth of the bar.", "largest value of the green curve"), (f"{w} = 2({a} − {smin}) ≥ 2({a} − 2.5 mm).", "eq. (2)"), (f"At {u} = 23.8 mm the bar spans {z} = 22.4 to 37.8 mm. It overlaps the pad from 33.0 to 37.8 mm, so {smin} = −0.5 mm.", "Figure 1(a)"), (f"{w} = 2 × (11.7 + 0.5) = 24.4 mm.", "arithmetic")],
        ("the shape a simulator sees", "<p>A simulated body has two shapes. One is drawn on the screen; the other, usually simpler, decides what it touches. MuJoCo's contact shapes must be convex, which means without hollows, so a bent part has to be built from several convex pieces fixed to one body, as its documentation says [S4]. robosuite draws the bent finger but gives the contact calculation a single wedge.</p>"))))
P.append(sec("gap", "6. Where they part ways", fig(F["f5"], f"Figure 6. The gripper alone, without arm or door, closing on a fixed bar like the handle, for several depths {u} [E2]. Dots: simulated, green as is, blue corrected; lines: eq. (2) [E2]. The short dashed lines mark the depth at which the bar's near side, 7.7 mm from its middle, touches the palm: 40.3 − 7.7 = 32.6 mm as is, 46.3 − 7.7 = 38.6 mm corrected, from the palm-to-fingertip lengths of step 1. Dots of the corrected hand near 1 mm, where (2) gives 0.4 to 0.7 mm: friction in the finger joints stops them just before.")
    + "<p>No controller and no recorded motion take part in this test. Beyond 25.6 mm (derived in step 5) the two fingers do different things: the wedge stops at an opening of 22 mm or more, the real shape closes behind the bar to 7 mm or less. In the run the bar sits at 31.9 mm.</p>"
    + step(4, "A bar held by its sides is free after a small opening; a bar behind the fingertips is free only after an opening wider than the bar.", "sides : w > 2 a + 1 mm |br| behind : w > 2 a and Q_o > μ N",
        f"Held by its sides, the bar is let go as soon as the pads, which stick out 0.5 mm from each finger, leave it. Behind the tips, the finger must first slide out along the bar while the bar presses on its back with {N}: Figure 1(d), friction at most {mu}{N} against the motor's {Qo}.",
        f"Assumed for the second line: the bar lies flat against the back of the fingertip. If {Qo} &lt; {mu}{N} the finger stays, whatever the command. In the run finger 2 is held this way; finger 1 (not drawn in (d)) cannot move outward because its outer side already presses on the door panel.",
        f"Simulator: {Qo}/{mu} = 20 N / 2 = 10 N is the largest {N} on one finger against which it opens. For the real hand the manual gives no opening force; taken equal to its largest closing force, 35 N for each finger, and with {mu} = 0.85, the limit is 35/0.85 = 41 N. At 8.1 s the run has 588 N {m}, all of it on finger 2, because the arm keeps pulling along its recorded path; 520 N of it act on the back of the fingertip and the rest on the inner side of the hollow. Finger 1 does not touch the handle; it presses on the door panel with 514 N {m} [E1].",
        [(f"Forces on finger 2 along its sliding direction: {Qo} outward, friction inward.", "Figure 1(d)"), (f"Friction at rest takes any value up to {mu}{N}.", "Coulomb's law"), (f"The finger moves only if {Qo} &gt; {mu}{N}, that is {N} &lt; {Qo}/{mu}.", "Newton's second law at rest"), ("20/2 = 10 N; 35/0.85 = 41 N.", "arithmetic"), ("The pair of fingers squeezes with the manual's 30 to 70 N; each motor side is taken as half of it, 15 to 35 N.", "reading of [S1]; the manual could also mean 30 to 70 N for each finger. Section 7 tests that reading, which makes opening easier: 70/0.85 = 82 N, still far below 588 N")],
        ("friction at rest", "<p>Dry friction at rest is not a fixed push. It takes whatever value prevents motion, up to a limit: the friction coefficient times the force that presses the surfaces together. The harder a hook is pulled, the harder it is to slide it off sideways.</p>"))))
alts = [
    ("Intended or documented behaviour", "a stated reason for the wedge or for the mount at 52.4 mm", "None in robosuite's documentation, issues or history; both values date from the first Panda model (February 2020) [S5]. On the screen robosuite shows the bent finger, not the wedge used for contact. MuJoCo's documentation asks for several convex pieces [S4].", "refuted"),
    ("An artefact of this scene's recorded motion or control", "no difference without them", "Gripper alone, no arm, no recording: at 26 mm depth 24.4 mm as is, 6.9 mm with the real shape (Figure 6) [E2].", "refuted"),
    ("The real hand would do the same", "a real finger without a hollow", f"The maker's drawing shows the bend [S1], and the maker's own contact model of the finger consists of separate boxes, one named “diagonal finger” [S2]. The widely used model [S3] does fill part of the hollow, because it takes the whole metal finger as one shape without hollows; even with such a finger and the real tip and mount, 6 of 26 results change in a test by the Judge (the independent reviewer of this case), harmless {jflips['harm']} [E7].", "refuted"),
    ("The changed results come from an error of our correction", "they vanish with another model of the real finger", f"The maker's own boxes instead of our pieces: {n_of(franka['franka_boxes'])} results change; a fingertip without grooves: {n_of(parts['flat_tip'])} [E5].", "refuted"),
    ("The simulated grip is too weak or too sticky", "with a realistic grip nothing changes", f"Real force and friction 0.85 on the pads: {g30['fix']} at 30 N and {g70['fix']} at 70 N; harmless {g30['harm']} and {g70['harm']} [E6].", "refuted"),
    ("Corrections already proposed to robosuite remove it", "the fingers close alike once they are applied", f"Both leave the wedge. With 893 the gripper alone still stops at 24.3 mm at 26 mm depth, and at 6.3 mm with the real shape [E2]. Changed results with proposal 892 (the two fingers always move together): {p892['fix']}, harmless {p892['harm']}; with 893 (more resistance to motion in the finger joints, so they move more slowly, and a delay of each command): {p893['fix']}, harmless {p893['harm']}, and over 52 episodes {p893b['fix']}, harmless {p893b['harm']}: too few to decide (Section 9) [E6].", "refuted"),
]
P.append(sec("alternatives", "7. Other explanations, and how each was ruled out", table(("Alternative", "What we would see if it were true", "Test", "Result"), alts) + "<p>An episode is one kitchen with its recorded motion. Each is run with and without the correction; “8 of 26” means that 8 of 26 episodes changed between success and failure. There are two harmless changes, explained in Section 8, so their counts are out of twice as many runs; each row repeats them under its own conditions.</p>"))
P.append(sec("fix", "8. The correction and why it works", """<figure><pre>&lt;body name="leftfinger" pos="0 0 0.0584" ...&gt;
  ...
  &lt;geom mesh="finger_body0" .../&gt;  foot
  &lt;geom mesh="finger_body1" .../&gt;  root
  &lt;geom mesh="finger_body2" .../&gt;  oblique part
  &lt;geom mesh="finger_body3" .../&gt;  fingertip's seat
  &lt;body name="finger_joint1_tip" ...&gt;
    &lt;geom mesh="finger_tip0" .../&gt;  fingertip
    ... finger_tip1 to finger_tip4     its four faces</pre>
<figcaption>Listing 2. The demonstration correction, shortened, with remarks at the right [E4]. Nine convex pieces for each finger replace the wedge and the box; their corners follow the maker's drawings [S1]. The mount moves to 58.4 mm [S2]. The recording lists, for every moment, where one point between the fingertips must be and whether the hand is to open or close. This point moves out by the same 6 mm, as the fingertips do, so the arm is steered with the fingertips at the same place as before. Friction, softness, mass and motors are unchanged.</figcaption></figure>
"""
    + step(5, "With the real shape the same bar lies beside the hollow, and the fingertips pass behind it.", "u > L + b − z_p |br| ⇒ bar behind the pads",
        f"The bar's side nearer the fingertips is at {z} = {L} − {u} + {b}; it is behind the pad if this is less than {zp}, Figure 1(c).", "Follows: for these depths the pads cannot hold the bar by its sides. With the hollow of Figure 5 they then close behind it, by (2); with the wedge they cannot, by (3).",
        f"Corrected: 53.9 + 7.7 − 36.0 = 25.6 mm, and {u} = 31.9 mm {m} is larger. With the lean the bar reaches {ze} = 34.4 mm at the edge of the finger, by (2b), which is still before the pad at 36.0 mm. As is: 53.9 + 7.7 − 33.0 = 28.6 mm, and {u} = 23.8 mm {m} is smaller: pads and bar overlap by 4.8 mm.",
        [(f"Side of the bar nearer the fingertips: {L} − {u} + {b}.", "Figure 1(b), (c)"), (f"Behind the pad: {L} − {u} + {b} &lt; {zp}.", "definition of " + zp), (f"Solve for {u}: {u} &gt; {L} + {b} − {zp}.", "algebra"), ("As is, overlap with the pad: 53.9 − 23.8 + 7.7 − 33.0 = 4.8 mm.", "arithmetic")])
    + table(("Episodes", "Results that change with the correction", "Results that change with a harmless change"), [
        ("26 not used before (kitchens 16–31 of the set “target”, 10–19 of the set “pretrain”)", f"{main['fix']}: {main['sf']} from success to failure, {main['fs']} from failure to success", main["harm"]),
        ("52, together with the 26 on which the correction was settled", f"{pooled['fix']}: {pooled['sf']} from success to failure, {pooled['fs']} from failure to success", pooled["harm"])])
    + "<p>In 4 of the 8 changed episodes the corrected hand still presses on the handle 4.8 to 10 s after it is told to open, against at most 0.25 s as is: it is hooked, as in the key run [E6]. The other 4 change without such a hang: the fingers touch the handle at other places than as is, and the door then moves differently.</p>"
    + "<p>“Harmless” means the finger as it is, with the pad 5 % larger or smaller and the mount moved by 1 mm, which is 5 % of the 19.4 mm between palm and pad. The recordings were made by a person steering the simulated wedge fingers, and they are published to train robot programs. Such a program learns to let go of a handle by opening the hand a little, which can leave the real hand hooked.</p>"))
P.append(sec("open", "9. What remains open", table(("Open point", "Bearing on the result"), [
    ("The pad's friction on real handles was not found in a source; 0.85 is an estimate.", "The opening of the closed fingers, eq. (2), does not depend on it."),
    (f"The corrected run reaches {N} = 3218 N at 9.9 s, later than the 588 N of Section 6, because the arm keeps following its recording while hooked. A real arm would stop first.", "A stopped arm does not open the door either, so the corrected run fails in any case; the force itself is not a prediction."),
    ("A person who saw the real fingers would perhaps release differently.", "A changed result shows that the recorded motion no longer fits the real hand, not that the task is impossible."),
    (f"Which part matters most: the hollow. Over all 78 episodes, the Judge's 26 included, {all3} results change with the full correction, {n3['no_mount']} when everything but the mount is corrected, {n3['no_tip']} when everything but the pad is, but only {n3['no_hollow']} when everything but the hollow is. Correcting the mount alone changes {n3['mount_only']}; the hollow alone changes {n2['hollow_only']} and the pad alone {n2['tip_only']} (these two were run on 52 of the 78); a harmless change {harm3} [E5], [E7].", "The missing hollow carries the changed results. Pad and mount are real errors of the same finger, but each alone changes no more than a harmless change does. They are corrected together because the hollow, the tip and the mount are dimensions of one drawing; they could also be sent separately."),
    ("In 4 of the 8 changed episodes the hand does not stay hooked; which detail of the contact decides them was not traced. Two of them (pretrain 18 and 19) change with almost any version of the correction.", "They show that the finger's shape matters, not that the hook of step 4 caused them."),
    ("With proposal 893 applied, the slower fingers hold the bar of the kitchen of Section 3 (target, seed 18) by its sides in both versions (24.7 mm as is, 23.5 mm corrected at 6.9 s), and both succeed. The number of changed results is no longer clearly above that of a harmless change [E6].", "The wrong shape remains, but if 893 is accepted its effect on these episodes may be small."),
    ("Nine pieces for each finger take more computing time than one.", "To be measured for the final correction.")])))
src = [
    ("S1", "Franka Robotics, Product Manual Franka Hand R50010/1.2/EN, https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf: section 5.1 (continuous grasping force 30–70 N), Figure 5.2 (outer dimensions, 127 mm), section 5.2.4 (finger length 54 mm), Figure 5.6 (bent finger; fingertip on the last 18 mm), Figure 5.7 (fingertip 18 × 18 mm, grooves 1.95 mm deep, 110°)."),
    ("S2", "Franka Robotics, franka_ros, franka_hand.xacro, https://github.com/frankaemika/franka_ros/blob/develop/franka_description/robots/common/franka_hand.xacro: finger joints at 0.0584 m; finger contact shape of four boxes, with the comments “screw mount”, “cartriage sledge”, “diagonal finger”, “rubber tip with which to grasp”."),
    ("S3", "MuJoCo Menagerie, franka_emika_panda/hand.xml, https://github.com/google-deepmind/mujoco_menagerie/blob/main/franka_emika_panda/hand.xml: fingers at 0.0584 m; fingertip contact shape with a groove, made of five boxes; the whole metal finger (“finger_0”) is used as one contact mesh, which MuJoCo replaces by its convex hull, so this model fills part of the hollow too."),
    ("S4", "MuJoCo documentation, Computation, “Convex decomposition”, https://mujoco.readthedocs.io/en/stable/computation/index.html: “the user must decompose it into a union of convex geoms … and attach them to the same body”."),
    ("S5", "robosuite repository, https://github.com/ARISE-Initiative/robosuite: history of panda_gripper.xml (commit 770ee4fd, 2020-02-08), documentation, issues and pull requests searched for “panda finger”, “fingertip”, “0.0584”, “gripper collision mesh”; pull requests 855, 878, 888, 892 and 893 read: none changes the finger's shape or mount."),
]
ev = [
    ("E1", "runs/as_is and runs/corrected (target seed 18); evidence/run_grip.json, from run_grip.py: door, opening, place of the bar, forces every 0.05 s; evidence/run_contacts.json, from run_contacts.py: lean and offset of the bar, where it touches, eq. (2b) against the run, forces on each finger at 8.1 s; evidence/key.mp4."),
    ("E2", "evidence/hand_alone.json, from hand_alone.py: the gripper alone; its shape by rays; evidence/opening_law.json, from opening_law.py: eq. (2) against that test; evidence/hand_alone_pr893.json: the same test with proposal 893."),
    ("E3", "robosuite/models/assets/grippers/panda_gripper.xml at commit 5ce6643f, lines 10, 11, 28–46."),
    ("E4", "demo.diff, written by evidence/make_diffs.py."),
    ("E5", "evidence/parts.md and evidence/franka_boxes.md: other versions of the correction, 26 episodes not used before."),
    ("E6", "evidence/flips.md, flips_pooled.md, grip30.md, grip70.md, pr892.md, pr893.md, pr893_pooled.md: the tests of changed results; evidence/run_grip_pr893.json: the key kitchen with proposal 893; evidence/flipped.md: what happened in each changed episode."),
    ("E7", "the Judge's own tests on 26 further episodes (target 32–47, pretrain 20–29): evidence/judge_flips.md, evidence/judge_parts.md, and evidence/judge_hull_body.diff (the metal finger as one convex hull); evidence/first_third_parts.md: the parts on the 26 episodes on which the correction was settled."),
]
li = lambda x: "".join(f"<li>[{i}] {y}</li>" for i, y in x)  # noqa: E731
P.append('<section id="sources"><h2>Sources</h2><p><b>References</b></p><ul class="src">' + li(src) + '</ul><p><b>Evidence</b> (paths in the case directory)</p><ul class="src">' + li(ev) + "</ul></section>")
open(out, "w").write('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>open_cabinet-R02 explanation</title>\n' + css + '\n</head>\n<body>\n<main class="pjl">\n' + "\n".join(P) + "\n</main>\n</body>\n</html>\n")

"""Writes the correction (demo.diff), its variants and the harmless changes, from a clean clone made by $CLONE.
usage: make_diffs.py CLONE OUTDIR [PULL.diff ...]     (every diff is OUTDIR/<name>.diff; the clone is reset before and after each)"""
import math
import subprocess
import sys
from pathlib import Path

CLONE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
F = "robosuite/models/assets/grippers/panda_gripper.xml"
OUT.mkdir(parents=True, exist_ok=True)


def git(*a):
    return subprocess.run(["git", "-C", str(CLONE), *a], check=True, capture_output=True, text=True).stdout


def prism(profile, hw):
    """convex solid: profile [(y, z)] in mm in the finger's plane, half width hw(z) along x"""
    return [(s * hw(z), y, z) for y, z in profile for s in (-1, 1)]


def half_width(z):  # Figure 5.6 of the manual: 21 mm at the root, 18 mm at the tip
    return 10.5 if z <= 19 else 10.5 - 1.5 * min(1.0, (z - 19) / 17)


# the finger's body: sections of robosuite's own visible finger (finger_vis.stl), mm
BODY = [
    prism([(2.5, 0.1), (26.3, 0.1), (26.3, 4.0), (2.5, 4.0)], half_width),  # foot, screwed to the hand
    prism([(11.5, 4.0), (25.2, 4.0), (25.2, 19.0), (11.5, 19.0)], half_width),  # root
    prism([(17.4, 18.0), (25.2, 19.0), (15.7, 36.0), (8.0, 36.0)], half_width),  # the oblique part
    prism([(9.5, 36.0), (14.4, 36.0), (14.4, 53.9), (9.5, 53.9)], half_width),  # the seat of the fingertip
]
G = 1.95  # depth of the V grooves, mm (manual, Figure 5.7)
W = G * math.tan(math.radians(55))  # half width of a groove at the surface: 110 degrees
ZC, H = 45.0, 9.0  # centre of the fingertip along the finger, half its side
R = 5.0 * (2 - math.sqrt(2))  # cut that stands for the R5 corners (same middle point)


def tip(groove=True, flat_y=0.0):
    def section(y, a):  # one quarter at depth y, inner corner at distance a from the groove lines
        q = {}
        for sx in (-1, 1):
            q[sx, -1] = [(sx * a, y, ZC - a), (sx * H, y, ZC - a), (sx * H, y, ZC - H), (sx * a, y, ZC - H)]
            q[sx, 1] = [(sx * a, y, ZC + a), (sx * H, y, ZC + a), (sx * H, y, ZC + H - R), (sx * (H - R), y, ZC + H), (sx * a, y, ZC + H)]
        return q

    lo = [(-H, ZC - H), (H, ZC - H), (H, ZC + H - R), (H - R, ZC + H), (R - H, ZC + H), (-H, ZC + H - R)]
    if not groove:
        return [[(x, y, z) for x, z in lo for y in (flat_y, 9.5)]]
    top, bot = section(0.0, W), section(G, 0.0)
    return [[(x, y, z) for x, z in lo for y in (G, 9.5)]] + [top[k] + bot[k] for k in top]


def verts(v, off=(0, 0, 0)):
    return "  ".join("%.5f %.5f %.5f" % tuple((a - b) / 1e3 for a, b in zip(p, off)) for p in v)


TIP_OFF = (0, 8.5, 56)  # position of the body finger_joint?_tip in the finger
HULL = {i: '<geom %stype="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger%d_collision"/>' % (q, i) for i, q in ((1, ""), (2, 'quat="0 0 0 1" '))}
PAD = {i: '<geom size="0.008 0.004 0.008" pos="0 %s0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger%d_pad_collision"/>' % (s, i) for i, s in ((1, "-"), (2, ""))}
ASSET = '        <mesh name="finger" file="meshes/panda_gripper/finger.stl" />\n'


def sub(t, a, b, n=1):
    assert t.count(a) == n, (a, t.count(a))
    return t.replace(a, b)


def pieces(t, kind, solids, old, off):
    t = sub(t, ASSET, ASSET + "".join('        <mesh name="finger_%s%d" vertex="%s" />\n' % (kind, k, verts(v, off)) for k, v in enumerate(solids)))
    for i in (1, 2):
        geoms = []
        for k in range(len(solids)):
            g = old[i].replace("finger%d_%scollision" % (i, "pad_" if kind == "tip" else ""), "finger%d_%s%scollision" % (i, "pad_" if kind == "tip" else "", "" if k == 0 else "%d_" % k))
            if kind == "tip":
                head, tail = g.split(' type="box"')
                g = '<geom %stype="mesh" mesh="finger_tip%d"%s' % ("" if i == 1 else 'quat="0 0 0 1" ', k, tail)
            else:
                g = g.replace('mesh="finger"', 'mesh="finger_body%d"' % k)
            geoms.append(g)
        ind = " " * (20 if kind == "tip" else 16)
        t = sub(t, old[i], ("\n" + ind).join(geoms))
    return t


def P1(t):  # the finger's body keeps its bend
    return pieces(t, "body", BODY, HULL, (0, 0, 0))


def P2(t, **k):  # the real fingertip
    return pieces(t, "tip", tip(**k), PAD, TIP_OFF)


def P3(t, dz=6.0, site=True):  # the fingers' mount
    t = sub(t, 'finger" pos="0 0 0.0524"', 'finger" pos="0 0 %.4f"' % (0.0524 + dz / 1e3), 2)
    return sub(t, 'name="eef" pos="0 0 0.097"', 'name="eef" pos="0 0 %.4f"' % (0.097 + dz / 1e3)) if site else t


def harmless(t, s):
    for i in (1, 2):
        t = sub(t, PAD[i], PAD[i].replace("0.008 0.004 0.008", "%.4f 0.004 %.4f" % (0.008 * s, 0.008 * s)))
    return P3(t, 20 * (s - 1))  # 1 mm: 5 % of the 19.8 mm between palm and pad


def franka_boxes(t):
    """the maker's own collision shape: the four boxes of franka_hand.xacro (centre y, z; sides; turn about x), and its mount"""
    box = [(18.5, 11, (22, 15, 20), 0), (6.8, 2.2, (22, 8.8, 3.8), 0), (15.9, 28.35, (17.5, 7, 23.5), 30), (7.58, 45.25, (17.5, 15.2, 18.5), 0)]
    for i, s in ((1, 1), (2, -1)):
        geoms = []
        for k, (y, z, side, turn) in enumerate(box):
            tip, a = k == 3, math.radians(s * turn) / 2
            old = PAD[i] if tip else HULL[i]
            pos = (0, s * (y - (TIP_OFF[1] if tip else 0)) / 1e3, (z - (TIP_OFF[2] if tip else 0)) / 1e3)
            shape = '<geom type="box" size="%.5f %.5f %.5f" pos="%g %.5f %.5f" quat="%.6f %.6f 0 0" ' % (*[x / 2e3 for x in side], *pos, math.cos(a), math.sin(a))
            tail = old[old.index('group="0"') :].replace('mesh="finger" ', "").replace("finger%d_collision" % i, "finger%d_%scollision" % (i, "%d_" % k if k else ""))
            geoms.append(shape + tail)
        t = sub(t, HULL[i], "\n                ".join(geoms[:3]))
        t = sub(t, PAD[i], geoms[3])
    return P3(t)


V = {
    "demo": lambda t: P3(P2(P1(t))),
    "no_mount": lambda t: P2(P1(t)),
    "no_hollow": lambda t: P3(P2(t)),
    "no_tip": lambda t: P3(P1(t)),
    "hollow_only": P1,
    "tip_only": P2,
    "mount_only": P3,
    "flat_tip": lambda t: P3(P2(P1(t), groove=False)),
    "franka_boxes": franka_boxes,
    "site_fixed": lambda t: P3(P2(P1(t)), site=False),
    "harmless_up5": lambda t: harmless(t, 1.05),
    "harmless_dn5": lambda t: harmless(t, 0.95),
}



def grip(t, newton):
    """the real hand's continuous force (manual, 5.1) and a finger friction of rubber and metal (estimates 0.85 and 0.4)"""
    for i, r in ((1, "0.0 0.04"), (2, "-0.04 0.0")):
        t = sub(t, 'joint="finger_joint%d" kp="1000"' % i, 'joint="finger_joint%d" kp="10000"' % i)
    t = sub(t, 'damping="100"', 'damping="410"', 2)  # so that the stiffer position loop does not close faster than the hand
    t = sub(t, 'forcerange="-20 20"', 'forcerange="-%d %d"' % (newton, newton), 2)
    t = t.replace('friction = "2 0.05 0.0001"', 'friction="0.85 0.05 0.0001" priority="1"')
    return t.replace('friction="1 0.005 0.0001" condim="4"', 'friction="0.4 0.005 0.0001" priority="1" condim="4"')


def write(name, text):
    (OUT / (name + ".diff")).write_text(text)


def reset():
    git("reset", "-q", "--hard", "pjl-base")
    git("clean", "-q", "-f", "-d")


def bases(pulls):
    """for each other version of the hand: its cumulative diff (--base) and the correction and harmless changes on top of it"""
    p = CLONE / F
    todo = {"grip30": lambda: p.write_text(grip(p.read_text(), 30)), "grip70": lambda: p.write_text(grip(p.read_text(), 70))}
    for d in pulls:
        todo[Path(d).stem] = lambda d=d: git("apply", "--3way", str(Path(d).resolve()))
    for name, change in todo.items():
        reset()
        orig = p.read_text()
        change()
        git("add", "-A")
        write("base_" + name, git("diff", "--cached", "pjl-pinned"))
        tree = git("write-tree").strip()
        now = p.read_text()
        for k in ("demo", "harmless_up5", "harmless_dn5"):
            p.write_text(grip(V[k](orig), int(name[4:])) if name.startswith("grip") else V[k](now))
            git("add", "-A")
            write(k + "_on_" + name, git("diff", "--cached", tree))
    reset()


if __name__ == "__main__":
    for name, f in V.items():
        reset()
        p = CLONE / F
        p.write_text(f(p.read_text()))
        git("add", "-A")
        write(name, git("diff", "--cached", "pjl-base"))
    bases(sys.argv[3:])
    print("wrote", len(list(OUT.glob("*.diff"))), "diffs to", OUT)

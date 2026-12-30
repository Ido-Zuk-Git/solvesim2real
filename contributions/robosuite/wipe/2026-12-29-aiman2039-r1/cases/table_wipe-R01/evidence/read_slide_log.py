"""read_slide_log.py FIGURE.svg OUT.csv: read the curves of figure A4(c) of arXiv 2611.21099 (a vector drawing) as numbers.

The drawing's own axis ticks give the scale (force: 0 and 3 N at y = 18.453543 and 35.46142; time: 0 and 10 s at
x = 22.407874 and 50.494329; travel, right axis: 0 and 30 mm at y = 21.159342 and 37.37791).
"""
import re
import sys

svg = open(sys.argv[1]).read()
svg = svg[svg.rfind("</defs>"):]


def curve(colour, dash):
    """The longest path with this stroke colour, dashed or not: [(x, y)] in drawing units."""
    best = []
    for tag in re.findall(r"<path\b[^>]*>", svg):
        if f'stroke="{colour}"' not in tag or ("stroke-dasharray" in tag) != dash:
            continue
        d = re.search(r'\bd="([^"]*)"', tag).group(1)
        assert not re.search("[CcQqSsAal]", d), "only straight segments expected"
        x = y = None
        pts = []
        for op, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
            v = [float(q) for q in re.findall(r"-?\d*\.?\d+", args)]
            if op == "H":
                for x in v:
                    pts.append((x, y))
            elif op == "V":
                for y in v:
                    pts.append((x, y))
            else:
                for x, y in zip(v[::2], v[1::2]):
                    pts.append((x, y))
        if len(pts) > len(best):
            best = pts
    return best


def at(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return float("nan")


sec = lambda x: (x - 22.407874) * 10 / (50.494329 - 22.407874)
newton = lambda y: (y - 18.453543) * 3 / (35.46142 - 18.453543)
mm = lambda y: (y - 21.159342) * 30 / (37.37791 - 21.159342)
fn, ft, tr = curve("#1e7f76", False), curve("#135e57", True), curve("#1e467a", False)
rows = [(sec(x), newton(y), newton(at(ft, x)), mm(at(tr, x))) for x, y in fn]
rows = [r for r in rows if all(q == q for q in r)]
with open(sys.argv[2], "w") as f:
    f.write("time_s,F_n_N,F_t_N,travel_mm\n" + "".join("%.3f,%.3f,%.3f,%.2f\n" % r for r in rows))
end = rows[-1][3]
s = [r for r in rows if 0.1 * end < r[3] < 0.95 * end]
n, t = (sum(r[k] for r in s) / len(s) for k in (1, 2))
print(f"points {len(rows)}, travel {end:.1f} mm in {rows[-1][0]:.1f} s; while sliding (10-95 % of the travel, {len(s)} points): "
      f"mean F_n {n:.2f} N, mean F_t {t:.2f} N, mu = {t / n:.2f}, point by point {min(r[2]/r[1] for r in s):.2f} to {max(r[2]/r[1] for r in s):.2f}")

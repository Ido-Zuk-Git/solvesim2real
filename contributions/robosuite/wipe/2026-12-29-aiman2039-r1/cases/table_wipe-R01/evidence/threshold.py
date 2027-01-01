"""threshold.py OUT.md OUT.svg TITLE=DIR [TITLE=DIR ...]: runs lost against the friction coefficient, from flip.py --push.

Each DIR holds pushes.json with pushes named muNNN (coefficient x 100).  The table has one row per program (scene label);
the figure one line per TITLE (the programs of that DIR pooled), in per cent of the runs that succeed as shipped.
"""
import json
import statistics
import sys
from pathlib import Path

md = ["# Runs that turn from success to failure, against the table's friction coefficient (evidence/threshold.py)", ""]
lines, head = [], None
for a in sys.argv[3:]:
    title, _, d = a.partition("=")
    J = json.loads((Path(d) / "pushes.json").read_text())
    assert not J["errors"], J["errors"]
    mus = [int(q["push"][2:]) / 100 for q in J["pushes"]]
    if head is None:
        head = mus
        md += ["| program | " + " | ".join(f"{m:g}" for m in mus) + " |", "|---" * (len(mus) + 1) + "|"]
    n = J["pairs"] // len(J["scenes"])
    for s in J["scenes"]:
        md.append(f"| {title}: {s} | " + " | ".join(f"{len(q['changed_seeds'].get(s, []))} of {n}" for q in J["pushes"]) + " |")
    md.append(f"| **{title}, together** | " + " | ".join(f"**{q['success_to_failure']} of {J['pairs']}**" for q in J["pushes"]) + " |")
    md_back = sum(q["failure_to_success"] for q in J["pushes"])
    lines.append((title, mus, [100 * q["success_to_failure"] / J["as_is_successes"] for q in J["pushes"]]))
    ends = [json.loads(f.read_text())["scene_metrics"]["end_time_s"] for f in Path(d).glob("*/as_is/*/run.json")]
    assert len(ends) == J["pairs"]
    md_note = f"{title}: {J['as_is_successes']} of {J['pairs']} succeed as shipped (0.03); failure to success: {md_back}; median time to finish as shipped {statistics.median(ends):.1f} s"
    lines[-1] += (md_note,)
md += [""] + [q[3] for q in lines]
Path(sys.argv[1]).write_text("\n".join(md) + "\n")

X, Y = (lambda v: 60 + 390 * v), (lambda v: 290 - 2.4 * v)


def text(x, y, s, cls="up", size=16, anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{cls}" style="font-size:{size}px;font-style:normal{extra}">{s}</text>'


o = ['<line class="ax" x1="60" y1="290" x2="466" y2="290"/>', '<line class="ax" x1="60" y1="290" x2="60" y2="40"/>']
for v in (0, 0.2, 0.4, 0.6, 0.8, 1):
    o += [f'<line class="ax" x1="{X(v):.1f}" y1="290" x2="{X(v):.1f}" y2="296"/>', text(X(v), 314, f"{v:g}", anchor="middle")]
for v in (0, 50, 100):
    o += [f'<line class="ax" x1="54" y1="{Y(v):.1f}" x2="60" y2="{Y(v):.1f}"/>', text(50, Y(v) + 5, f"{v}", anchor="end")]
o += [text(466, 336, "friction coefficient", anchor="end"), text(8, 20, "runs that fail (%)")]
style = ["stroke:var(--force)", "stroke:var(--motion);stroke-dasharray:9 4", "stroke:var(--fg);stroke-dasharray:3 3"]
for (title, mus, pc, _), st in zip(lines, style):
    xy = [(X(0.03), Y(0))] + [(X(m), Y(p)) for m, p in zip(mus, pc)]
    o.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in xy)}" style="fill:none;stroke-width:3;{st}"/>')
    o += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4" style="fill:{st.split(":")[1].split(";")[0]}"/>' for a, b in xy]
# key above the plot area, then the sourced values as a strip under the axis label
for i, ((title, *_), st) in enumerate(zip(lines, style)):
    y = 362 + 24 * i
    o += [f'<line x1="20" y1="{y}" x2="64" y2="{y}" style="stroke-width:3;{st}"/>', text(74, y + 5, title)]
h = 362 + 24 * len(lines)
Path(sys.argv[2]).write_text(f'<svg viewBox="0 0 480 {h}" role="img" aria-label="Share of runs that fail against the friction coefficient" '
                             'xmlns="http://www.w3.org/2000/svg">\n' + "\n".join(o) + "\n</svg>\n")
print("\n".join(md))

"""mkdiffs.py OUTDIR: diffs/full.diff with other friction and damping values (N m, N m s/rad), joints j0..j6."""
import sys, os, re
here = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(here, "diffs", "full.diff")).read()
F, D = [5, 2, 2, .5, 1, .5, .5], [10, 5, 5, 1, 2, 1, 1]
V = {f"x{k}": ([k * f for f in F], [k * d for d in D]) for k in (0.25, 0.75)}
V["menagerie"] = ([.3, .3, .3, .3, .1, .1, .1], [.1] * 7)
for n, (f, d) in V.items():
    t = re.sub(r'(frictionloss", values=np.array\()\[.*?\]', lambda m: m[1] + str(f), src)
    t = re.sub(r'(damping", values=np.array\()\[.*?\]', lambda m: m[1] + str(d), t)
    open(os.path.join(sys.argv[1], n + ".diff"), "w").write(t)

"""transitions.py OUTDIR OUT.md NAME=RoboDojo.diff|none ...: the command path's transitions (transitions_child.py) per version, as a table"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "sim/tools"))
import simlib as s
H, O = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
v, r = s.version(), {}
for x in sys.argv[3:]:
    name, f = x.split("=", 1); out = O / name; out.mkdir(parents=True, exist_ok=True)
    if not (out / "child.json").is_file():
        sim, dojo = s.exports(v, None, None, s.read_diff(f))
        code, _, _, text = s.start(v, H / "transitions_child.py", ["--scene-dir", str(s.CASE), "--layout", str(s.CASE / "layouts/0/2.json"), "--out", str(out)], sim, dojo, out)
        (out / "sim.txt").write_text(text)
        if code or s.physx_errors(text): sys.exit(f"{name}: exit {code}\n{text[-2500:]}")
    r[name] = json.loads((out / "child.json").read_text())
L = ["Joint 2 / joint 6: largest |angle - target| at the end of a command, and in brackets the signed rest at the end of the phase (rad)", ""]
for n in next(iter(r.values())):
    L += [f"{n} physics steps per command ({250 / int(n):g} Hz)", "", "| phase | " + " | ".join(r) + " |", "|---" * (len(r) + 1) + "|"]
    for p in r[name][n]:
        L.append(f"| {p} | " + " | ".join("{0[0]:.3f} / {0[1]:.3f} ({1[0]:+.3f} / {1[1]:+.3f})".format(r[k][n][p]["largest"], r[k][n][p]["last"]) for k in r) + " |")
    L.append("")
Path(sys.argv[2]).write_text("\n".join(L)); print("\n".join(L))

"""make_controller.py OUTDIR NAME: a copy of the scene's run.py with one controller setting changed (the scene itself is not edited)."""
import sys
from pathlib import Path
V = {
    "deep120": [("DEEP, DEEP_STEPS = 0.140, 40", "DEEP, DEEP_STEPS = 0.120, 40")],
    "gain06": [("GAIN_POS, GAIN_ORI = 1.0, 1.0", "GAIN_POS, GAIN_ORI = 0.6, 0.6")],
    "nowait": [("WAIT_STEPS = 40 ", "WAIT_STEPS = 0 ")],
}
out, name = Path(sys.argv[1]), sys.argv[2]
src = Path("cases/tool_hang").resolve()
t = (src / "run.py").read_text()
for a, b in V[name]:
    assert t.count(a) == 1, a
    t = t.replace(a, b)
out.mkdir(parents=True, exist_ok=True)
(out / "run.py").write_text(t)
if not (out / "demos").exists():
    (out / "demos").symlink_to(src / "demos")

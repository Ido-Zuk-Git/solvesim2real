"""make_fix.py FIXDIR   fix.md from runs/fix.tmpl.md: {DIFF}, {COST_TABLE} filled in"""
import sys
from pathlib import Path
d = Path(sys.argv[1]); t = (d / "runs/fix.tmpl.md").read_text(); c = d / "evidence/cost.md"
t = t.replace("{DIFF}", (d / "fix.diff").read_text().rstrip()).replace("{COST_TABLE}", c.read_text().split("\n\n", 1)[1].strip())
(d / "fix.md").write_text(t)

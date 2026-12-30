"""collect.py OUT.md TITLE=DIR [TITLE=DIR ...]: joins the pushes.md tables that pjl/flip.py --push wrote into one file."""
import re
import sys
from pathlib import Path

out = ["# Probes: other coefficients, paces and press control (pjl/flip.py --push)", ""]
for a in sys.argv[2:]:
    title, _, d = a.partition("=")
    body = re.sub(r"\n\d+ of \d+ runs were taken.*", "", (Path(d) / "pushes.md").read_text()).strip()
    out += [f"## {title}", "", body, ""]
Path(sys.argv[1]).write_text("\n".join(out))

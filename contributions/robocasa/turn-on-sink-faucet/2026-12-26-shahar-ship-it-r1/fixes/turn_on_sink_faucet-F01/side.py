"""side.py with|without SCRIPT args...: run a scene tool with RoboCasa from the fix branch (with) or from sim/robocasa (without)."""
import os, sys
from pathlib import Path
if sys.argv[1] not in ("with", "without"): sys.exit(__doc__)
if sys.argv[1] == "with": os.environ["PJL_VERSION"] = str(Path(__file__).resolve().parent / "version_fixed.json")
else: os.environ.pop("PJL_VERSION", None)
os.execv(sys.executable, [sys.executable, *sys.argv[2:]])

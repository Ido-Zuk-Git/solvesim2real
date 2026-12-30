#!/usr/bin/env python3
"""Replays recorded policy episode N (recorded/layout-N.states.jsonl) on layout N; same options as sim/tools/run.py."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(W / "sim/tools"))
import run
run.SCENE = Path(__file__).resolve().parent
if "--nuts" not in sys.argv: sys.argv += ["--nuts", "3"]
try: run.main()
except run.LoopError as e:
    print(f"replay: {e}", file=sys.stderr); sys.exit(e.code)

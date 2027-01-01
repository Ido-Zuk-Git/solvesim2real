#!/usr/bin/env bash
# tree.sh REV DEST [AIGEN_DIR]: robocasa at REV (commit or branch of pjl/fixes/runs/robocasa) in DEST with the workspace's assets linked in
# (and the pack aigen_objs, when given). Use: PYTHONPATH=<robosuite export>:DEST
set -e
git -C pjl/fixes/runs/robocasa rev-parse --verify -q "$1^{commit}" >/dev/null; [ ! -e "$2" ]; mkdir -p "$2"
git -C pjl/fixes/runs/robocasa archive "$1" | tar x -C "$2"
python3 - "$2" "${3:-}" <<'P'
import sys, importlib.util; from pathlib import Path
s = importlib.util.spec_from_file_location("r", "sim/tools/run.py"); r = importlib.util.module_from_spec(s); s.loader.exec_module(r)
d = Path(sys.argv[1]) / "robocasa/models/assets"; (d / "objects").mkdir(parents=True, exist_ok=True); r.link_tree(Path("sim/assets").resolve(), d)
if sys.argv[2]: (d / "objects/aigen_objs").symlink_to(Path(sys.argv[2]).resolve())
P

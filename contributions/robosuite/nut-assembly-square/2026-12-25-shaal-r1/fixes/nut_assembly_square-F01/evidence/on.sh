#!/bin/bash
# on.sh EXPORT_DIR SCRIPT ARGS... : run a script of ours with robosuite loaded from EXPORT_DIR, in the workspace's environment
X=$(cd "$1" && pwd); shift
exec env PYTHONPATH="$X" MUJOCO_GL=cgl CAP=${CAP:-4G} bash pjl/capped.sh sim/env-5ce6643f3092/bin/python "$@"

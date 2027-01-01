#!/usr/bin/env bash
# py.sh TREE SCRIPT [ARGS]: SCRIPT with robocasa from TREE (made by tree.sh) and the pinned robosuite (or EXPORT)
T=$(cd "$1" && pwd); shift
export PYTHONPATH="${EXPORT:-$PWD/sim/.exports/robosuite-5ce6643f3092-pinned-nodiff}:$T" MUJOCO_GL="${MUJOCO_GL:-disabled}" PYTHONHASHSEED=0 CAP="${CAP:-8G}"
exec pjl/capped.sh sim/env-5ce6643f3092/bin/python -W ignore "$@"

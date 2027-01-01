#!/usr/bin/env bash
# py2.sh ROBOSUITE_TREE ROBOCASA_TREE SCRIPT [ARGS...]: like py.sh, with robocasa from a tree too ("lib" = the pinned robocasa; a tree of F01's branch: evidence/tree.sh of F01)
T="$(cd "$1" && pwd)" || exit 1; C="$PWD/sim/.exports/robocasa-8471065f52d0"; [ "$2" = lib ] || C="$(cd "$2" && pwd)" || exit 1; shift 2
export PYTHONPATH="$T:$C" MUJOCO_GL="${MUJOCO_GL:-disabled}" PYTHONHASHSEED=0 CAP="${CAP:-${PJL_CAP_SIM:-4G}}"
exec pjl/capped.sh sim/env-5ce6643f3092/bin/python -W ignore "$@"

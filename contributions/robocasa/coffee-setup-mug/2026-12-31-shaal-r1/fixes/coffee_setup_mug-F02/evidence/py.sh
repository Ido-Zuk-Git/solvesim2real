#!/usr/bin/env bash
# py.sh ROBOSUITE_TREE SCRIPT [ARGS...]: run a script with the environment's interpreter on a given robosuite tree
T="$(cd "$1" && pwd)" || exit 1; shift
EXPORT="$T" exec bash sim/tools/pyrun.sh "$@"

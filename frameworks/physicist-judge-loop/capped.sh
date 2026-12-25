#!/usr/bin/env bash
# Run a command with a memory cap, so that one runaway job cannot exhaust the machine.
# Usage: [CAP=8G] pjl/capped.sh <command> [args...]
#
# Settings (environment):
#   CAP            cap for this command (default 8G); a number with G or M
#   PJL_CAP_MAX    refuse any CAP above this (default 12G); set it to what your machine can spare
#   PJL_CAP_SWAP   swap allowed on top of CAP (default 2G)
#   PJL_CAP_MODE   systemd (default): a transient `systemd-run --user --scope` with MemoryMax/MemorySwapMax
#                  none: no cap at all (for machines without a systemd user session); the job runs bare
set -euo pipefail
CAP="${CAP:-8G}"
MAX="${PJL_CAP_MAX:-12G}"
SWAP="${PJL_CAP_SWAP:-2G}"
MODE="${PJL_CAP_MODE:-systemd}"
to_mb() {
  if [[ ! "$1" =~ ^([0-9]+)([GgMm])$ ]]; then
    echo "capped.sh: $2 must look like 8G or 4096M (got '$1')" >&2; return 2
  fi
  local n="${BASH_REMATCH[1]}" u="${BASH_REMATCH[2]}"
  case "$u" in G|g) echo $((n*1024));; *) echo "$n";; esac
}
mb=$(to_mb "$CAP" CAP) || exit 2
max_mb=$(to_mb "$MAX" PJL_CAP_MAX) || exit 2
to_mb "$SWAP" PJL_CAP_SWAP >/dev/null || exit 2
if (( mb > max_mb )); then
  echo "capped.sh: refusing CAP=$CAP (> PJL_CAP_MAX=$MAX)" >&2; exit 2
fi
if (( $# == 0 )); then echo "usage: capped.sh <command> [args...]" >&2; exit 2; fi
case "$MODE" in
  systemd)
    if ! command -v systemd-run >/dev/null 2>&1; then
      echo "capped.sh: systemd-run not found; set PJL_CAP_MODE=none to run without a memory cap" >&2; exit 2
    fi
    exec systemd-run --user --scope -q -p MemoryMax="$CAP" -p MemorySwapMax="$SWAP" "$@" ;;
  none) echo "capped.sh: PJL_CAP_MODE=none, running without a memory cap" >&2; exec "$@" ;;
  *) echo "capped.sh: PJL_CAP_MODE must be systemd or none (got '$MODE')" >&2; exit 2 ;;
esac

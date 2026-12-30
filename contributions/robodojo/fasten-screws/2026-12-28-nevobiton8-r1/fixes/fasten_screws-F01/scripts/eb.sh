#!/bin/bash
# eb.sh LIBDIR JOBS (at most 2: GPU memory) "ARGS" ...   engine_bench runs (ARGS: ITERS NUT_RES MARGIN BOLT_RES SEED PARTITIONS), JOBS at a time, sorted output; TILT from the environment
cd "$(dirname "$0")/../runs/eng/$1"; J=$2; shift 2; export LD_LIBRARY_PATH=.; printf '%s\n' "$@" | xargs -P $J -I{} bash -c 'timeout 100 ../engine_bench .. $1 2>/dev/null || echo "FAILED $1"' _ {} | sed -E "/err([2-9]|[0-9]{2,}) /s/ \|.*/ | INVALID (PhysX errors)/" | sort -V

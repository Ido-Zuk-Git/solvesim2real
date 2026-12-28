#!/usr/bin/env python3
"""Validate the registry and the results folders (stdlib only; the CI check of every pull request).

    python3 tools/validate.py [--root DIR] [--strict]

Checks registry/benchmarks/*.json (benchmark.schema.json; permissive), frameworks/*/framework.json (the framework
contract: phases, agent signature, readme), registry/progress/*/*.json (progress.schema.json; benchmark and case exist;
file name = case slug; phases and agent slots belong to the run's framework; human verdict after a 'bug' ruling; fixes
of accepted cases; approved fixes: reviewer approve with every answer yes, run-time cost <= 5 %; an upstream PR needs an
approved fix and the contributor's GitHub handle; links exist), and contributions/<benchmark>/<case>/<run>/ (belongs to
a run; the files its framework requires; no raw runs, transcripts, binary logs or generated pages; at most 3 MB per
file and 20 MB per folder; no machine-specific paths).  Prints errors and warnings; exit 1 on any error (with
--strict also on warnings).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ss2r_registry as R


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--root", type=Path, default=R.ROOT, help="repository root (default: this checkout)")
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    a = ap.parse_args(argv)
    reg = R.Registry(a.root).load()
    errors, warnings = R.validate(reg)
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    n_cases = sum(len(reg.cases(b)) for b in reg.benchmarks)
    print(
        f"{len(reg.benchmarks)} benchmarks ({n_cases} cases), {len(reg.frameworks)} frameworks, "
        f"{len(reg.progress)} progress records: {len(errors)} errors, {len(warnings)} warnings"
    )
    return 1 if errors or (a.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())

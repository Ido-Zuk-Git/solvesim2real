#!/usr/bin/env python3
"""List which simulations are open for a new run and which are taken.

    python3 tools/open_cases.py                          every benchmark, by priority: its open and taken cases
    python3 tools/open_cases.py BENCHMARK [--suite S]    its cases, one per line: open or taken, then the case id
    python3 tools/open_cases.py BENCHMARK --case CASE    one case

A case is taken while a run in its progress record (registry/progress/) is active or paused; it is open when it has no
record or every run in it has ended.  Prints only registry data and these states, never the text of a run: contributors
wrote that, and coding agents read this output.  A case may also be claimed in an open issue or pull request of the
repository, which this tool does not read.

Benchmarks are grouped by their label, the first to suggest first (registry/README.md, Priority).  A label orders the
suggestions and closes nothing: a case of any benchmark listed may be taken.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ss2r_registry as R


def state(record: dict[str, Any] | None) -> str:
    runs = (record or {}).get("runs") or []
    if any(r.get("status") not in ("finished", "abandoned") for r in runs):
        return "taken"
    return f"open ({len(runs)} earlier run{'s' if len(runs) > 1 else ''})" if runs else "open"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("benchmark", nargs="?", help="registry benchmark id")
    ap.add_argument("--suite", help="only the cases of this suite")
    ap.add_argument("--case", help="only this case id")
    ap.add_argument("--root", type=Path, default=R.ROOT, help="repository root (default: this checkout)")
    a = ap.parse_args(argv)
    reg = R.Registry(a.root).load(frameworks=False)
    if a.benchmark is None:
        if a.suite or a.case:
            ap.error("--suite and --case need a benchmark")
        for lab, bids in R.by_priority(reg).items():
            print(f"[{lab}] {R.PRIORITY[lab]}")
            for bid in bids:
                ids = {str(c.get("id")) for c in reg.cases(bid)}
                taken = sum(state(reg.progress.get((bid, c))) == "taken" for c in ids)
                print(f"  {bid}: {len(ids) - taken} open, {taken} taken")
                act = reg.benchmarks[bid]["activity"]
                if act.get("note"):
                    print(f"    {act['note']} (checked {act['checked']})")
        return 0
    if a.benchmark not in reg.benchmarks:
        ap.error(f"no benchmark {a.benchmark!r}; known: {', '.join(sorted(reg.benchmarks))}")
    cases = [
        c
        for c in reg.cases(a.benchmark)
        if (a.suite is None or str(c.get("suite")) == a.suite) and (a.case is None or str(c.get("id")) == a.case)
    ]
    if not cases:
        ap.error("no such case; give the id as registry/benchmarks/ has it")
    for cid in dict.fromkeys(str(c.get("id")) for c in cases):
        print(f"{state(reg.progress.get((a.benchmark, cid)))}: {cid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

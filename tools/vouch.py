#!/usr/bin/env python3
"""For maintainers: record that you have read the finding texts of a run, so that new runs' agents may get them.

    python3 tools/vouch.py                  the runs whose texts nobody has read, or that changed since
    python3 tools/vouch.py RUN [RUN ...]    print their titles and claims; changes nothing
    python3 tools/vouch.py --read RUN ...   after reading them: record them in registry/vouched.json

RUN is <benchmark>/<case slug>/<run id>, as the first form prints it.  Read the texts yourself: contributors wrote them, and
tools/init_workspace.py hands them to agents that can run commands.  They should only describe the physics.  Letters
outside plain English are printed as \\u codes, so that nothing in a text can hide.  The record holds a hash of the texts:
when one changes, the run counts as unread again.
"""

from __future__ import annotations

import argparse
import json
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
    ap.add_argument("run", nargs="*", help="<benchmark>/<case slug>/<run id>")
    ap.add_argument("--read", action="store_true", help="record these runs as read")
    ap.add_argument("--root", type=Path, default=R.ROOT, help="repository root (default: this checkout)")
    a = ap.parse_args(argv)
    reg = R.Registry(a.root).load(frameworks=False)
    if reg.load_errors:
        print("\n".join(reg.load_errors), file=sys.stderr)
        return 1
    runs = reg.runs()
    unknown = [x for x in a.run if x not in runs]
    if unknown or (a.read and not a.run):
        ap.error(f"no such run: {', '.join(unknown)}" if unknown else "--read needs the runs you have read")
    if not a.run:
        for name, run in runs.items():
            if not reg.has_read(name, run):
                print(f"{'changed since it was read' if name in reg.vouched else 'not read'}: {name}")
        return 0
    for name in a.run:
        print(name)
        for f in runs[name].get("findings") or []:
            print("  " + json.dumps({k: f.get(k) for k in ("id", "title", "claim")}, indent=2).replace("\n", "\n  "))
    if a.read:
        for name in a.run:
            reg.vouched[name] = R.texts_hash(runs[name])
        R.dump_json(reg.reg / "vouched.json", {"runs": dict(sorted(reg.vouched.items()))})
        print(f"recorded as read: {len(a.run)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

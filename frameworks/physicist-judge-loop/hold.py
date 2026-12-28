#!/usr/bin/env python3
"""The human replied HOLD and named what to change: open the approved fix again, without using up its one return.

    python3 pjl/hold.py --fix <fix id>

Run from the workspace root, once the reply is in pjl/fixes/<fix id>/send_verdict.md (its last SEND/HOLD line is
`HOLD <fix id>: <what to change>`).  It keeps the reviewed version in pjl/fixes/<fix id>/held/NN/ (fix_review.md,
send_verdict.md, fix.md, fix.diff, send.diff, current.diff), writes the human's words to hold.md, and puts pjl/current.diff back
to the case's base.diff when it holds this fix.  With the review gone the Corrector answers hold.md, a fresh Reviewer
reviews the changed fix like a new one, and the human sees a new card.  The words stay in the workspace: they are never
published.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

KEEP = ("fix.md", "fix.diff", "send.diff", "current.diff", "send_card.html")  # copied; the review and the reply are moved


def hold(pjl: Path, fix: str) -> int:
    """-> the number of this hold; ValueError when the fix is not held with a reason."""
    fd = Path(pjl) / "fixes" / fix
    if not re.fullmatch(r"[\w.-]+-F\d\d", fix) or not fd.is_dir():
        raise ValueError(f"no fix '{fix}' in pjl/fixes/")
    reply, review = fd / "send_verdict.md", fd / "fix_review.md"
    if not reply.is_file() or not review.is_file():
        raise ValueError(f"{fix} needs both fix_review.md and send_verdict.md: only an approved fix can be held")
    said = [
        m
        for m in (
            re.match(r"(SEND|HOLD)\s+\S+\s*(?::\s*(.*))?$", line.strip())
            for line in reply.read_text(encoding="utf-8").splitlines()
        )
        if m
    ]
    if not said or said[-1].group(1) != "HOLD":
        raise ValueError(f"the last reply in {fix}/send_verdict.md is not a HOLD")
    if not (said[-1].group(2) or "").strip():
        raise ValueError(f"the HOLD of {fix} does not say what to change: ask the human, and add it after a colon")
    base = Path(pjl) / "cases" / re.sub(r"-F(\d\d)$", r"-R\1", fix) / "base.diff"
    current, mine = Path(pjl) / "current.diff", fd / "current.diff"
    applied = current.is_file() and mine.is_file() and current.read_bytes() == mine.read_bytes()
    if applied and not base.is_file():
        raise ValueError(f"{base} is missing: pjl/current.diff cannot be put back")
    n = 1 + max((int(p.name) for p in (fd / "held").glob("[0-9][0-9]")), default=0)
    old = fd / "held" / f"{n:02d}"
    old.mkdir(parents=True)
    for name in KEEP:
        if (fd / name).is_file():
            shutil.copy2(fd / name, old / name)
    (fd / "hold.md").write_text(f"# Hold {n} of {fix}\n\n## change\n{said[-1].group(2).strip()}\n", encoding="utf-8")
    if applied:
        shutil.copyfile(base, current)
    elif current.is_file() and mine.is_file():
        print(
            "hold.py: warning: pjl/current.diff is not this fix's current.diff (another round has started?), left as it is",
            file=sys.stderr,
        )
    shutil.move(review, old / review.name)
    shutil.move(reply, old / reply.name)
    return n


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--fix", required=True, help="fix id, e.g. <scene>-FNN")
    a = ap.parse_args()
    if not Path("pjl/fixes").is_dir():
        sys.exit("hold.py: no pjl/fixes/ here (run from the workspace root, the folder that contains pjl/)")
    try:
        n = hold(Path("pjl"), a.fix)
    except ValueError as e:
        sys.exit(f"hold.py: {e}")
    case = re.sub(r"-F(\d\d)$", r"-R\1", a.fix)
    print(
        f"hold {n} of {a.fix}: read pjl/fixes/{a.fix}/hold.md, then\n  python3 pjl/launch.py corrector --case {case}\n"
        f"  python3 pjl/launch.py reviewer --fix {a.fix}"
    )


if __name__ == "__main__":
    main()

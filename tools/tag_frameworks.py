#!/usr/bin/env python3
"""Tag each version of a framework, so that a version number names one state of its files.

    python3 tools/tag_frameworks.py [--all] [--push]

The tag <framework id>-v<version> is put on the commit of the main branch that brought this version into
frameworks/<id>/framework.json.  Without --all: the present version of each framework; with it: earlier ones too.
Prints the missing tags; with --push it makes them and pushes them to origin.  A tag that exists is never moved.
Changes that do not raise the version come after its tag: a run made with them is told apart by the commit it records.
Used by .github/workflows/tag-frameworks.yml.  Needs the whole history and its tags.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = re.compile(r"[0-9]+(\.[0-9]+)*")


def missing(git: Callable[..., str], every: bool = False) -> list[tuple[str, str]]:
    """-> [(tag, commit)], oldest first in each framework"""
    have = set(git("tag", "--list").split())
    out: list[tuple[str, str]] = []
    for path in git("ls-files", "frameworks/*/framework.json").splitlines():
        first: dict[str, str] = {}  # version -> the commit that brought it
        for commit in git("log", "--first-parent", "--reverse", "--format=%H", "--diff-filter=AM", "--", path).split():
            try:
                version = str(json.loads(git("show", f"{commit}:{path}"))["version"])
            except (ValueError, KeyError):
                continue  # an unreadable manifest names no version
            first.setdefault(version, commit)
        now = str(json.loads(git("show", f"HEAD:{path}"))["version"])
        out += [
            (f"{Path(path).parent.name}-v{v}", c)
            for v, c in first.items()
            if (every or v == now) and VERSION.fullmatch(v) and f"{Path(path).parent.name}-v{v}" not in have
        ]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--all", action="store_true", help="earlier versions too")
    ap.add_argument("--push", action="store_true", help="make the tags and push them to origin")
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this checkout)")
    a = ap.parse_args(argv)

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=a.root, check=True, stdout=subprocess.PIPE, text=True).stdout

    for tag, commit in missing(git, a.all):
        if a.push:
            git("push", "origin", f"{commit}:refs/tags/{tag}")
        print(f"{'tagged' if a.push else 'missing'}: {tag} {commit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

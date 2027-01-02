#!/usr/bin/env python3
"""reproduce.py CASEDIR [--out DIR] [--tol REL] [--force] [--dry-run]: does `## reproduce` really make the case's evidence?

Runs the block of CASEDIR/case.md once, from the workspace root, in a copy of the case that has no runs/ folder: what an
earlier run left there cannot help.  The copy is DIR/case (default DIR: CASEDIR/runs/reproduce; --force replaces an existing
copy), every mention of the case's folder in the block points to it, and RUN, CLONE, VIDEO, UPSTREAM and PY are set as
`## commands` of SCENE.md sets them.  The block runs under `bash -e`: the first command that fails ends it.  Then every file
that the block wrote is compared with the case's own: text and JSON number by number (relative difference up to --tol, default
1e-6; flip.py's reused-run footer line is ignored), other files byte by byte.

Run it before you hand the case over, in the background: it takes as long as the block does.  Its simulations wait for the
machine's slot like any other; runs that flip.py kept are not made again.
Prints what differs, what the evidence list names but the block did not make (hand-written scripts/diffs and cited Judge files
are recorded as static inputs rather than failures), and scripts named like a standard Python module (`import` then finds the
wrong file).  Writes DIR/reproduce.json and DIR/reproduce.log.  A video or picture that differs is listed under `look`: compare
it by eye.  Exit 0 when the block ran and nothing else differs, 1 when something does, 2 on bad arguments.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

COMMANDS = ("RUN", "CLONE", "VIDEO", "UPSTREAM", "PY")
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
PICTURES = (".mp4", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".pdf")
CACHE_LINE = re.compile(
    r"^\d+( of \d+ runs were taken from earlier tests)(?:: not an independent repeat \(--fresh makes them again\))?(?=\r?$)",
    re.M,
)
INPUT_EXTS = (".py", ".sh", ".diff", ".patch")
JUDGE_NAME = re.compile(r"(?:^|[/._-])judge(?:[/._-]|$)", re.I)
JUDGE_DESC = re.compile(r"(?:made by (?:the )?judge\b|(?:the )?judge['’]s\b)", re.I)


def section(f: Path, name: str) -> str:
    """The text under `## name` of a markdown file, or ""."""
    m = re.search(
        rf"^##[ \t]+{name}[ \t]*$(.*?)(?=^##[ \t]|\Z)", f.read_text(encoding="utf-8") if f.is_file() else "", re.M | re.S
    )
    return m.group(1) if m else ""


def block(text: str) -> str:
    """The commands of the ```bash blocks in text."""
    return "\n".join(re.findall(r"^```(?:bash|sh)[ \t]*\n(.*?)^```", text, re.M | re.S))


def script_of(ws: Path, case: Path, copy: Path) -> str:
    """The block as a script that works on the copy; ValueError when the case has none."""
    commands = block(section(case / "case.md", "reproduce"))
    if not commands.strip():
        raise ValueError(f"{case / 'case.md'} has no ```bash block under ## reproduce")
    old, new = (os.path.relpath(p, ws) for p in (case, copy))
    moved = re.sub(re.escape(old) + r"(?![\w-])", lambda _: new, commands.replace(str(case), old))
    if moved == commands:
        raise ValueError(f"the block never names {old}: its outputs cannot be kept apart from the case's own")
    scene = [
        ln.strip() for ln in section(ws / "SCENE.md", "commands").splitlines() if re.match(rf"\s*({'|'.join(COMMANDS)})=", ln)
    ]
    return "\n".join([*scene, moved])


def normalize_text(text: str) -> str:
    """Ignore flip.py's dynamic cache-count prefix and suffix while keeping the total run count."""
    return CACHE_LINE.sub(r"0\1", text)


def same_text(a: str, b: str, tol: float) -> bool:
    """Equal but for numbers that differ by at most tol, relatively, and flip.py's cache-count footer?"""
    a, b = normalize_text(a), normalize_text(b)
    if NUMBER.split(a) != NUMBER.split(b):
        return False
    return all(
        x == y or math.isclose(float(x), float(y), rel_tol=tol, abs_tol=tol * 1e-6)
        for x, y in zip(NUMBER.findall(a), NUMBER.findall(b), strict=True)
    )


def compare(old: Path, new: Path, names: tuple[str, str], tol: float) -> str:
    """-> "same", "differs" or "look" (a picture or video with other bytes).  names: (folder of the copy, the case's own)."""
    a, b = old.read_bytes(), new.read_bytes()
    if a == b:
        return "same"
    if new.suffix.lower() in PICTURES:
        return "look"
    try:
        return "same" if same_text(a.decode(), b.decode().replace(*names), tol) else "differs"
    except UnicodeDecodeError:
        return "differs"


def is_static_evidence(name: str, line: str) -> bool:
    """True for an ## evidence entry that is a hand-written input (script/diff), `other | none`, or a cited Judge file."""
    if Path(name).suffix.lower() in INPUT_EXTS or JUDGE_NAME.search(name):
        return True
    parts = [p.strip() for p in line[2:].split("|")]
    if len(parts) >= 3 and parts[1].lower() == "other" and parts[2].lower() == "none":
        return True
    return len(parts) >= 2 and bool(JUDGE_DESC.match(parts[-1]))


def classify_evidence(case: Path, made: set[str]) -> tuple[list[str], list[str]]:
    """-> (not_made, static) among existing files listed in ## evidence that the block did not write."""
    listed = {
        m: ln
        for ln in section(case / "case.md", "evidence").splitlines()
        if ln.startswith("- ")
        for m in [ln[2:].split("|")[0].strip().strip("`")]
        if (case / "evidence" / m).is_file()
    }
    unwritten = sorted(m for m in listed if f"evidence/{m}" not in made)
    static = [m for m in unwritten if is_static_evidence(m, listed[m])]
    not_made = [m for m in unwritten if not is_static_evidence(m, listed[m])]
    return not_made, static


def validate_paths(ws: Path, case: Path, out: Path) -> None:
    """Verify workspace root, case directory, and --out safety; raises ValueError otherwise."""
    if not (ws / "pjl").is_dir() or ws not in case.parents or ws not in out.parents:
        raise ValueError("run it from the workspace root, with the case and --out inside the workspace")
    if out == case or out in case.parents or (case in out.parents and out.relative_to(case).parts[0] != "runs"):
        raise ValueError("--out must be a folder of its own; inside the case only under its runs/")


def remove_copy(copy: Path) -> None:
    """Remove an existing out/case copy safely without following a symlink."""
    if copy.is_symlink() or copy.is_file():
        copy.unlink()
    elif copy.is_dir():
        shutil.rmtree(copy)


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("casedir", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--tol", type=float, default=1e-6)
    ap.add_argument("-f", "--force", action="store_true", help="remove an existing DIR/case before running")
    ap.add_argument("--dry-run", action="store_true", help="print the script, run nothing")
    a = ap.parse_args()
    ws, case = Path.cwd().resolve(), a.casedir.resolve()
    out = (a.out or case / "runs/reproduce").resolve()
    copy = out / "case"
    has_copy = copy.exists() or copy.is_symlink()
    try:
        validate_paths(ws, case, out)
        script = script_of(ws, case, copy)
        if has_copy and not a.force:
            raise ValueError(f"{copy} exists: pass --force to replace it, or give another --out")
        if has_copy and not (out / "reproduce.sh").is_file():
            raise ValueError(f"{copy} exists, but {out / 'reproduce.sh'} is missing: refusing --force on an unrelated folder")
    except ValueError as e:
        print(f"reproduce.py: {e}", file=sys.stderr)
        return 2
    if a.dry_run:
        print(script)
        return 0
    if a.force:
        remove_copy(copy)
        (out / "reproduce.json").unlink(missing_ok=True)
    shutil.copytree(case, copy, ignore=lambda d, _names: ["runs"] if Path(d) == case else [])
    before = {}
    for f in (p for p in copy.rglob("*") if p.is_file()):
        os.utime(f, (0, 0))  # whatever the block writes gets a new time, also when the content is the same
        before[f] = f.stat().st_mtime_ns
    (out / "reproduce.sh").write_text(script + "\n", encoding="utf-8")
    with (out / "reproduce.log").open("w") as log:
        code = subprocess.run(
            ["bash", "-e", str(out / "reproduce.sh")], cwd=ws, stdout=log, stderr=subprocess.STDOUT, check=False
        ).returncode
    names = (os.path.relpath(copy, ws), os.path.relpath(case, ws))
    written = [
        f
        for f in sorted(copy.rglob("*"))
        if f.is_file()
        and f.relative_to(copy).parts[0] != "runs"
        and f.stat().st_mtime_ns != before.get(f)
        and "__pycache__" not in f.parts
    ]
    result: dict[str, Any] = {"exit": code, "same": [], "differs": [], "look": [], "not_in_the_case": []}
    for f in written:
        rel = f.relative_to(copy).as_posix()
        mine = case / rel
        result[compare(mine, f, names, a.tol) if mine.is_file() else "not_in_the_case"].append(rel)
    made = {f.relative_to(copy).as_posix() for f in written}
    result["not_made"], result["static"] = classify_evidence(case, made)
    lib = Path(os.__file__).parent  # Python 3.9 has no sys.stdlib_module_names
    std = getattr(sys, "stdlib_module_names", None) or {p.stem for p in lib.glob("*.py")} | {
        p.parent.name for p in lib.glob("*/__init__.py")
    }
    result["shadows"] = sorted(p.relative_to(case).as_posix() for p in (case / "evidence").rglob("*.py") if p.stem in std)
    (out / "reproduce.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    said = {
        "differs": "differs from the case",
        "look": "other bytes: compare by eye",
        "not_in_the_case": "written, but not in the case",
        "not_made": "in ## evidence, but no command of the block writes it",
        "static": "not made by the block: taken as a hand-written input or a Judge file",
        "shadows": "has the name of a standard Python module: rename it",
    }
    if code:
        print(f"the block failed (exit {code}); the end of {os.path.relpath(out / 'reproduce.log', ws)}:")
        print("\n".join("  " + ln for ln in (out / "reproduce.log").read_text(errors="replace").splitlines()[-8:]))
    print(f"{len(result['same'])} of {len(written)} files written are the same as the case's")
    for k, text in said.items():
        for x in result[k]:
            print(f"- {x}: {text}")
    return 1 if code or result["differs"] or result["shadows"] or result["not_made"] else 0


if __name__ == "__main__":
    sys.exit(main())

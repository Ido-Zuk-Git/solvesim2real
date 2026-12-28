"""What a kept run depends on besides its command and diff: used by flip.py and cost.py to know when to run again."""

import hashlib
import os
import shlex
from collections.abc import Iterable
from pathlib import Path

BIG = 1 << 20


def _add(h: "hashlib._Hash", name: str, p: Path) -> None:
    st = p.stat()
    h.update(f"{name}\0{st.st_size}\0{st.st_mtime_ns if st.st_size > BIG else ''}\0".encode())
    if st.st_size <= BIG:
        h.update(p.read_bytes())


def digest(ws: Path | str, commands: Iterable[str], files: Iterable[Path | str] = ()) -> str:
    """sha256 over the pinned version, the scenes (cases/), the scene commands (sim/tools/), every file or folder that a
    command names (also as --option=path), PYTHONPATH, and `files`.  Files over 1 MB count by size and date."""
    ws, h = Path(ws), hashlib.sha256()
    words = {t for c in commands for t in shlex.split(c)}
    named = {t for t in words | {w.partition("=")[2] for w in words} if t}
    h.update(os.environ.get("PYTHONPATH", "").encode())
    folders = [t for t in sorted(named) if (ws / t).is_dir() and (ws / t).resolve() not in (ws.resolve(), *ws.resolve().parents)]
    for f in sorted({os.environ.get("PJL_VERSION") or "sim/version.json", *named, *map(str, files)}):
        if (ws / f).is_file():
            _add(h, f, ws / f)
    for top in ("cases", "sim/tools", *folders):
        for d, dirs, names in os.walk(ws / top):
            dirs[:] = sorted(x for x in dirs if x not in ("__pycache__", ".git"))
            for n in sorted(names):
                if (Path(d) / n).is_file():
                    _add(h, os.path.relpath(Path(d) / n, ws), Path(d) / n)
    return h.hexdigest()

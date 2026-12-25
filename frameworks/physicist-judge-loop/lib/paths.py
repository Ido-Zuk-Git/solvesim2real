"""Path-alias helpers for scrubbing workspace and home paths (resolved and symlinked) in export.py and improve.py."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path


def _resolve(p: Path) -> Path | None:
    try:
        return p.resolve()
    except OSError:
        return None


def path_aliases(path: Path, *extra: Path | str | None) -> list[str]:
    """Every spelling of `path` (resolved, unresolved, via PWD, home/temp symlink or /private) that resolves to it,
    longest first so a shorter alias cannot match only part of a longer one."""
    real = path.resolve()
    cands = [real, Path(os.path.abspath(path)), *(Path(os.path.abspath(x)) for x in extra if x)]
    if (pwd := os.environ.get("PWD")) and os.path.isabs(pwd):
        p_raw = Path(os.path.normpath(pwd))
        if p_real := _resolve(p_raw):
            cands += [p_raw / b.relative_to(p_real) for b in list(cands) if b.is_relative_to(p_real)]
            cands += [a for a in (p_raw, *p_raw.parents) if _resolve(a) == real]
            if _resolve(Path.cwd()) == p_real:
                cands += [Path(os.path.normpath(os.path.join(pwd, str(x))))
                          for x in extra if x and not os.path.isabs(x)]
    roots = [Path.home(), Path(tempfile.gettempdir())] + [Path(os.environ[k]) for k in ("HOME", "TMPDIR") if os.environ.get(k)]
    prefixes = [(r, a) for raw in roots if (r := _resolve(a := Path(os.path.abspath(raw)))) and a != r]
    out = {str(real).rstrip("/")} - {""}
    for c in cands:
        s = str(c)
        vs = [c] + ([Path(s[len("/private"):])] if s.startswith("/private/")
                    else [Path("/private" + s)] if s.startswith("/") else [])
        for r, a in prefixes:
            for v in list(vs):
                if v.is_relative_to(r):
                    vs.append(a / v.relative_to(r))
                elif v.is_relative_to(a):
                    vs.append(r / v.relative_to(a))
        out.update(sv for v in vs if _resolve(v) == real and (sv := str(v).rstrip("/")))
    return sorted(out, key=len, reverse=True)

#!/usr/bin/env python3
"""flip.py --out DIR --fix F.diff --harmless H1.diff [--harmless H2.diff] --seeds 0-9: does correcting this change the overall
result?
flip.py --out DIR --push NAME=P.diff [--push ...] --seeds 0-9: which of these changes decide the result at all?
flip.py --pool DIR1 DIR2 [DIR3 ...] [--out DIR]: pool non-overlapping flip output folders into one verdict.
flip.py --out DIR --stop: stop a running flip.py that holds DIR/.lock (and its child processes).

With --fix it runs the scene as is, with the correction and with each harmless change, on the same seeds, and counts the seeds
whose result flips (success to failure, or failure to success; both count the same).  A correction matters only if it flips
clearly more results than a harmless change does: one-sided Fisher exact test, p < 0.05, and at least 3 flips.  A harmless
change moves the same parameters around their as-is (uncorrected) value — never around the corrected value — by an amount
within their real uncertainty (about 5 %, one diff up and one down), so it shows how easily this scene flips for no good
reason.

  --seeds 0-9,12        the seeds.  With --fix it looks after every 10 pairs per scene and stops as soon as the answer is `flips`
                        at the stricter p < 0.005 (false alarms stay under 5 %), or, before any harmless run, when the
                        correction left the first 10 pairs of every scene bit-identical (`no effect`); --all runs every seed
  --push NAME=P.diff    no verdict, only a count per change, bit-identical pairs, and the seeds it changed: the scene as is and
                        with each change (to compare corrections, or to search)
  --base B              passed to the run command (default: its own default, the current version)
  --scene LABEL=CMD     a scene to run, repeatable: CMD is a run command that takes --seed, --out, --diff and --no-log
                        (default: scene=$RUN of SCENE.md; add its variants here).  LABEL=CMD@0-6,9 gives it seeds of its own
                        instead of --seeds: one pooled verdict over variants whose unused seeds differ
  --success EXPR        METRIC>=X or METRIC<=X on scene_metrics (default success>=1)
  --repeats N           runs per seed and side, the majority decides (default 1; `repeats` of pjl/config.json when
                        sim/version.json says the simulator is not deterministic)
  --jobs N              runs at once (default $PJL_SLOTS, else 1)
  --fresh               make every run again: for a check of someone else's test.  Otherwise a run that any role has already
                        finished (same command, seed, diff, base, scene code and simulator version) is taken from
                        pjl/cache/runs/; the result says how many were
  --fresh-side SIDE     make only one arm fresh (repeatable: base/as_is, fix, harmless, or a side/push name) while keeping
                        cached runs for the other arms
  --fresh-fix           shorthand for --fresh-side fix
  --pool DIR [DIR ...]  combine two or more existing flip.py --fix output folders over non-overlapping seeds into one verdict
  --stop                stop the running flip.py that holds --out/.lock (or clear a stale lock)

Run it from the workspace root.  The diffs are copied to DIR/inputs/ first and the copies are run, so they may be edited
meanwhile;
when the scene's code or the base changes during the test, the runs it touches are errors.
Writes DIR/flips.json and DIR/flips.md (--push: pushes.json, pushes.md), and prints the result.
Verdict: `flips`, `does not flip` (no more flips
than a harmless change, on at least 10 pairs), `unclear` (add seeds), `no effect` (the correction left every run
bit-identical: it edits something these scenes do not use, so it was not tested), `no control` (it flips results, but every
harmless change left every run bit-identical, e.g. 5 % on a limit that never binds: pass one that moves the same physical
quantity through another parameter; with several scenes, those without a control are not counted), `incomplete` (a run
failed: `errors`).
Exit 0 with a verdict, 1 when incomplete, 2 on bad arguments or when another flip.py is writing to DIR, 129 on SIGHUP, 130 on
SIGINT, 143 on SIGTERM.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Collection, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import FrameType
from typing import Any, NamedTuple, TextIO

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from common import HELD_BACK, held_back
from inputs import digest

MIN_PAIRS, MIN_FLIPS, ALPHA, ALPHA_EARLY = 10, 3, 0.05, 0.005
STORE = Path(__file__).resolve().parent / "cache" / "runs"
Results = dict[tuple[str, int], dict[str, bool | None]]  # {(scene, seed): {side: success, None = a run failed}}

_PROCS_LOCK = threading.Lock()
_ACTIVE_PROCS: dict[subprocess.Popen[str], int] = {}  # proc -> pgid
_INTERRUPTED = threading.Event()
_PATCH_ERROR_RE = re.compile(
    r"^(?:error: patch failed:|error: .*: patch does not apply|error: corrupt patch\b)",
    re.I | re.M,
)
_NUMERIC_ASSIGN_RE = re.compile(r"""\b([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)\s*["']?(-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)["']?""")
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")
_NON_PARAM_WORDS = frozenset(
    {"return", "if", "else", "elif", "for", "while", "def", "class", "try", "except", "finally", "with", "lambda", "default"}
)


class _Terminated(BaseException):
    """Raised by the SIGTERM/SIGHUP handler so cleanup runs in the main thread's finally blocks."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"terminated by signal {signum}")
        self.signum = signum


def _pgid_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _kill_proc_group(proc: subprocess.Popen[str], pgid: int | None = None, grace: float = 0.5) -> None:
    """Terminate a child process and its entire process group cleanly, including grandchildren outliving the leader."""
    gid = proc.pid if pgid is None else pgid
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        os.killpg(gid, signal.SIGTERM)
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline and _pgid_alive(gid):
        time.sleep(0.02)
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        os.killpg(gid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired, OSError):
        proc.wait(timeout=1.0)


def _terminate_active(grace: float = 0.5) -> None:
    """Terminate all active child process groups in parallel, escalating to SIGKILL on every recorded group."""
    with _PROCS_LOCK:
        items = list(_ACTIVE_PROCS.items())
    if not items:
        return
    for _, pgid in items:
        with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
            os.killpg(pgid, signal.SIGTERM)
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline and any(_pgid_alive(pgid) for _, pgid in items):
        time.sleep(0.02)
    for proc, pgid in items:
        with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
            os.killpg(pgid, signal.SIGKILL)
        with contextlib.suppress(subprocess.TimeoutExpired, OSError):
            proc.wait(timeout=1.0)


def _run_child(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run cmd in its own process group so signals can terminate its entire child tree."""
    if _INTERRUPTED.is_set():
        return subprocess.CompletedProcess(cmd, -signal.SIGINT, "", "interrupted")
    with _PROCS_LOCK:
        if _INTERRUPTED.is_set():
            return subprocess.CompletedProcess(cmd, -signal.SIGINT, "", "interrupted")
        proc = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        pgid = proc.pid
        _ACTIVE_PROCS[proc] = pgid
    try:
        stdout, stderr = proc.communicate()
    except BaseException:
        _kill_proc_group(proc, pgid)
        raise
    finally:
        if _INTERRUPTED.is_set():
            _kill_proc_group(proc, pgid, grace=0.1)
        with _PROCS_LOCK:
            _ACTIVE_PROCS.pop(proc, None)
    return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)


def _install_signal_handlers() -> dict[signal.Signals, Any]:
    """Install SIGINT/SIGTERM (and SIGHUP unless ignored) handlers on the main thread."""
    if threading.current_thread() is not threading.main_thread():
        return {}
    prev: dict[signal.Signals, Any] = {}

    def on_signal(signum: int, _frame: FrameType | None) -> None:
        _INTERRUPTED.set()
        if signum == signal.SIGINT:
            raise KeyboardInterrupt
        raise _Terminated(signum)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        cur = signal.getsignal(sig)
        if sig in (signal.SIGINT, signal.SIGHUP) and cur is signal.SIG_IGN:
            continue
        prev[sig] = cur
        signal.signal(sig, on_signal)
    return prev


def _restore_signal_handlers(prev: dict[signal.Signals, Any]) -> None:
    for sig, handler in prev.items():
        signal.signal(sig, handler)


def _read_lock_holder(text: str) -> tuple[str | None, int | None]:
    """Parse '<hostname> <pid>' (or legacy '<pid>') from .lock -> (hostname, pid)."""
    parts = text.strip().split()
    if not parts:
        return None, None
    if len(parts) == 1:
        try:
            pid = int(parts[0])
        except ValueError:
            return None, None
        return None, pid if pid > 0 else None
    try:
        pid = int(parts[1])
    except ValueError:
        return parts[0], None
    return parts[0], pid if pid > 0 else None


def _pid_command(pid: int) -> tuple[bool, str | None]:
    """Return (ps_ran, command) for pid; ps_ran is False if /bin/ps could not execute."""
    try:
        r = subprocess.run(["/bin/ps", "-o", "command=", "-p", str(pid)], text=True, capture_output=True, check=False)
    except OSError:
        return False, None
    if r.returncode != 0:
        return True, None
    return True, r.stdout.strip() or None


def _acquire_out_lock(out: Path) -> TextIO | None:
    """Acquire an exclusive non-blocking lock on out/.lock and record this host and PID."""
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / ".lock").open("a+", encoding="utf-8")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.seek(0)
        host, holder = _read_lock_holder(lock.read())
        lock.close()
        who = f" (pid {holder}{f' on {host}' if host and host != socket.gethostname() else ''})" if holder is not None else ""
        hint = f", or stop it with --out {out} --stop" if holder is not None else ""
        print(
            f"flip.py: another flip.py is writing to {out}{who}: give this test an --out of its own{hint}",
            file=sys.stderr,
        )
        return None
    lock.seek(0)
    lock.truncate()
    lock.write(f"{socket.gethostname()} {os.getpid()}\n")
    lock.flush()
    return lock


def _release_out_lock(lock: TextIO) -> None:
    with contextlib.suppress(OSError):
        lock.seek(0)
        lock.truncate()
        lock.flush()
    with contextlib.suppress(OSError):
        fcntl.flock(lock, fcntl.LOCK_UN)
    with contextlib.suppress(OSError):
        lock.close()


def _try_clear_lock(lock: TextIO) -> bool:
    """Try acquiring the lock non-blocking; if acquired, truncate and release it and return True."""
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    lock.seek(0)
    lock.truncate()
    lock.flush()
    fcntl.flock(lock, fcntl.LOCK_UN)
    return True


def _verify_stop_target(out: Path, lock: TextIO) -> tuple[int | None, int]:
    """Read and validate the holder recorded in a held lock -> (pid, 0) or (None, exit_code)."""
    lock.seek(0)
    host, pid = _read_lock_holder(lock.read())
    if pid is None:
        print(f"flip.py: {out} is locked, but no holder PID was recorded in {out / '.lock'}", file=sys.stderr)
        return None, 1
    local_host = socket.gethostname()
    if host is not None and host != local_host:
        print(f"flip.py: {out} is locked by pid {pid} on host {host} (this host is {local_host})", file=sys.stderr)
        return None, 1
    if pid == os.getpid():
        print(f"flip.py: refusing to stop current process (pid {pid})", file=sys.stderr)
        return None, 2
    ps_ok, cmd = _pid_command(pid)
    if not ps_ok:
        print(f"flip.py: cannot verify pid {pid} (ps unavailable); refusing to signal", file=sys.stderr)
        return None, 1
    if cmd is not None and "flip.py" not in cmd:
        print(f"flip.py: refusing to signal pid {pid}: command does not look like flip.py ({cmd})", file=sys.stderr)
        return None, 1
    return pid, 0


def stop_run(out: Path, timeout: float = 5.0) -> int:
    """Stop the flip.py process holding out/.lock (via SIGTERM) or clear a stale lock."""
    lock_path = out / ".lock"
    if not lock_path.is_file():
        print(f"flip.py: no active run in {out}", file=sys.stderr)
        return 0
    with lock_path.open("a+", encoding="utf-8") as lock:
        if _try_clear_lock(lock):
            print(f"flip.py: no active run in {out} (cleared stale lock)", file=sys.stderr)
            return 0
        pid, err_rc = _verify_stop_target(out, lock)
        if pid is None:
            return err_rc
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            if _try_clear_lock(lock):
                print(f"flip.py: holder pid {pid} already exited", file=sys.stderr)
                return 0
            print(f"flip.py: pid {pid} no longer exists, but {lock_path} is still held by another process", file=sys.stderr)
            return 1
        except OSError as e:
            print(f"flip.py: cannot signal pid {pid}: {e}", file=sys.stderr)
            return 1
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if _try_clear_lock(lock):
                print(f"flip.py: stopped run (pid {pid}) in {out}")
                return 0
            time.sleep(0.05)
        print(f"flip.py: sent SIGTERM to pid {pid}, still running in {out}", file=sys.stderr)
        return 1


def is_patch_error(returncode: int, output: str) -> bool:
    """True when a command failed because a base or diff failed to apply."""
    return returncode == 4 or bool(_PATCH_ERROR_RE.search(output))


class DiffTargets(NamedTuple):
    """Files, hunk line spans, modified numeric parameter names, and numeric edits extracted from a unified diff."""

    files: set[str]
    hunks: dict[str, list[tuple[int, int]]]
    params: dict[str, set[str]]
    numeric: dict[tuple[str, str], tuple[float, float]]
    added_numeric: dict[tuple[str, str], tuple[float, ...]]


def _flush_diff_block(
    path: str | None,
    removed: list[str],
    added: list[str],
    params: dict[str, set[str]],
    numeric: dict[tuple[str, str], tuple[float, float]],
    added_numeric: dict[tuple[str, str], tuple[float, ...]],
) -> None:
    if path is None or (not removed and not added):
        removed.clear()
        added.clear()
        return
    names = params.setdefault(path, set())
    for line in (*removed, *added):
        for name, _ in _NUMERIC_ASSIGN_RE.findall(line):
            if len(name) >= 2 and name not in _NON_PARAM_WORDS:
                names.add(name)
    if len(removed) == len(added):
        for old_line, new_line in zip(removed, added, strict=True):
            old_m = _NUMERIC_ASSIGN_RE.findall(old_line)
            new_m = _NUMERIC_ASSIGN_RE.findall(new_line)
            if len(old_m) == 1 and len(new_m) == 1 and old_m[0][0] == new_m[0][0]:
                numeric[path, old_line.strip()] = (float(old_m[0][1]), float(new_m[0][1]))
    elif not removed:
        for new_line in added:
            stripped = new_line.strip()
            nums = tuple(float(m.group(0)) for m in _NUM_RE.finditer(stripped))
            if nums:
                added_numeric[path, _NUM_RE.sub("<N>", stripped)] = nums
    removed.clear()
    added.clear()


def _strip_diff_prefix(raw: str, prefix: str) -> str:
    return raw.split("\t", 1)[0].strip().removeprefix(prefix)


def parse_diff_targets(text: str) -> DiffTargets:
    """Extract touched files, old-side hunk ranges, modified numeric parameter names, and numeric edits from a unified diff."""
    files: set[str] = set()
    hunks: dict[str, list[tuple[int, int]]] = {}
    params: dict[str, set[str]] = {}
    numeric: dict[tuple[str, str], tuple[float, float]] = {}
    added_numeric: dict[tuple[str, str], tuple[float, ...]] = {}
    current: str | None = None
    pending_old: str | None = None
    removed: list[str] = []
    added: list[str] = []
    for line in text.splitlines():
        if line.startswith("--- "):
            _flush_diff_block(current, removed, added, params, numeric, added_numeric)
            old_p = _strip_diff_prefix(line[4:], "a/")
            pending_old = None if old_p == "/dev/null" else old_p
        elif line.startswith("+++ "):
            _flush_diff_block(current, removed, added, params, numeric, added_numeric)
            new_p = _strip_diff_prefix(line[4:], "b/")
            current = pending_old if new_p == "/dev/null" else new_p
            pending_old = None
            if current:
                files.add(current)
        elif line.startswith("@@ ") and current is not None:
            _flush_diff_block(current, removed, added, params, numeric, added_numeric)
            m = _HUNK_RE.match(line)
            if m:
                start = int(m.group(1))
                count = int(m.group(2)) if m.group(2) is not None else 1
                hunks.setdefault(current, []).append((start, start + max(count, 1) - 1))
        elif line.startswith("-") and current is not None:
            removed.append(line[1:])
        elif line.startswith("+") and current is not None:
            added.append(line[1:])
        else:
            _flush_diff_block(current, removed, added, params, numeric, added_numeric)
    _flush_diff_block(current, removed, added, params, numeric, added_numeric)
    return DiffTargets(files=files, hunks=hunks, params=params, numeric=numeric, added_numeric=added_numeric)


def _hunks_overlap(a: list[tuple[int, int]], b: list[tuple[int, int]]) -> bool:
    return any(x0 <= y1 and y0 <= x1 for x0, x1 in a for y0, y1 in b)


def _check_single_control(name: str, fix_info: DiffTargets, info: DiffTargets) -> list[str]:
    warnings: list[str] = []
    shared = sorted(fix_info.files & info.files)
    if not shared:
        warnings.append(
            f"{name} touches no files in common with fix ({', '.join(sorted(fix_info.files))}); "
            "verify it perturbs the same parameter(s) around the as-is (uncorrected) value"
        )
        return warnings
    overlaps = any(
        _hunks_overlap(fix_info.hunks.get(f, []), info.hunks.get(f, []))
        or bool(fix_info.params.get(f, set()) & info.params.get(f, set()))
        for f in shared
    )
    if not overlaps:
        warnings.append(
            f"{name} edits disjoint hunk/parameter targets from fix in {', '.join(shared)}; "
            "verify it perturbs the same parameter(s) around the as-is (uncorrected) value"
        )
    for (f, old_line), (base_v, fix_v) in fix_info.numeric.items():
        if (f, old_line) not in info.numeric:
            continue
        _, h_v = info.numeric[f, old_line]
        scale_b, scale_f = max(abs(base_v), 1e-12), max(abs(fix_v), 1e-12)
        if abs(fix_v - base_v) > 0.2 * scale_b and abs(h_v - base_v) > 0.2 * scale_b and abs(h_v - fix_v) <= 0.1 * scale_f:
            warnings.append(
                f"{name} appears to perturb around the corrected value ({fix_v:g} -> {h_v:g}) "
                f"instead of the as-is (uncorrected) value ({base_v:g}) in {f}"
            )
    for (f, tmpl), fix_nums in fix_info.added_numeric.items():
        if (f, tmpl) not in info.added_numeric:
            continue
        h_nums = info.added_numeric[f, tmpl]
        if (
            len(fix_nums) == len(h_nums)
            and h_nums != fix_nums
            and all(abs(hv - fv) <= 0.15 * max(abs(fv), 1e-12) for fv, hv in zip(fix_nums, h_nums, strict=True))
        ):
            warnings.append(
                f"{name} appears to perturb around the corrected added line ({fix_nums} -> {h_nums}) "
                f"instead of the as-is (uncorrected) value in {f}"
            )
    return warnings


def check_harmless_controls(fix_path: Path, harmless_paths: dict[str, Path]) -> list[str]:
    """Heuristic warnings when harmless control diffs look misaligned with fix_path (never blocks valid controls)."""
    fix_info = parse_diff_targets(fix_path.read_text(encoding="utf-8", errors="replace"))
    if not fix_info.files:
        return []
    parsed: dict[str, DiffTargets] = {
        name: parse_diff_targets(p.read_text(encoding="utf-8", errors="replace")) for name, p in harmless_paths.items()
    }
    warnings: list[str] = []
    for name, info in parsed.items():
        if info.files:
            warnings.extend(_check_single_control(name, fix_info, info))
    non_empty = [info for info in parsed.values() if info.files]
    if non_empty:
        all_h_files: set[str] = set().union(*(info.files for info in non_empty))
        missing_files = sorted(fix_info.files - all_h_files)
        if missing_files and not fix_info.files.isdisjoint(all_h_files):
            warnings.append(f"harmless controls do not touch file(s) modified by fix: {', '.join(missing_files)}")
        for f in sorted(fix_info.files & all_h_files):
            fix_p = fix_info.params.get(f, set())
            h_p: set[str] = set().union(*(info.params.get(f, set()) for info in non_empty))
            missing_p = sorted(fix_p - h_p)
            if missing_p and fix_p & h_p:
                warnings.append(f"harmless controls leave out parameter(s) modified by fix in {f}: {', '.join(missing_p)}")
    return warnings


def resolve_fresh_sides(fresh_sides: list[str], fresh_fix: bool, sides: dict[str, Path | None], is_push: bool) -> set[str]:
    """Resolve --fresh-side and --fresh-fix into the set of internal side names to force fresh."""
    if fresh_fix and is_push:
        raise ValueError("--fresh-fix requires --fix")
    requested = [*fresh_sides, *(["fix"] if fresh_fix else [])]
    resolved: set[str] = set()
    harmless_names = [s for s in sides if s.startswith("harmless")]
    for raw in requested:
        key = "as_is" if raw == "base" else raw
        if key == "harmless" and not is_push:
            resolved.update(harmless_names)
        elif key in sides:
            resolved.add(key)
        else:
            valid = ["base", *sides.keys()] + (["harmless"] if not is_push else [])
            raise ValueError(f"unknown --fresh-side '{raw}': choose from {', '.join(dict.fromkeys(valid))}")
    return resolved


def parse_seeds(text: str) -> list[int]:
    out: list[int] = []
    for part in text.split(","):
        p = part.strip()
        if not p:
            continue
        a, sep, b = p.partition("-")
        lo, hi = int(a), int(b) if sep else int(a)
        if lo > hi:
            raise ValueError(f"empty seed range '{p}'")
        out += range(lo, hi + 1)
    if not out:
        raise ValueError("--seeds must not be empty")
    return sorted(set(out))


def parse_scene(text: str, seeds: list[int] | None) -> tuple[str, str, list[int]]:
    """LABEL=CMD or LABEL=CMD@SEEDS -> (label, command, seeds)."""
    label, _, cmd = text.partition("=")
    m = re.fullmatch(r"(.*\S)\s*@([\d,\s-]+)", cmd)
    if m:
        cmd, seeds = m.group(1), parse_seeds(m.group(2))
    if not label or not cmd:
        raise ValueError(f"no run command in --scene '{text}': give LABEL=CMD")
    if seeds is None:
        raise ValueError(f"no seeds for scene {label}: give --seeds, or --scene {label}=CMD@0-9")
    return label, cmd, seeds


def rounds_of(seeds: dict[str, list[int]]) -> list[list[tuple[str, int]]]:
    """{scene: [seeds]} -> [[(scene, seed), ...]]: round i holds the i-th seed of every scene that has one."""
    return [[(s, v[i]) for s, v in seeds.items() if i < len(v)] for i in range(max(map(len, seeds.values())))]


def parse_success(text: str) -> tuple[str, str, float]:
    m = re.fullmatch(r"\s*([\w.]+)\s*(>=|<=)\s*(-?[\d.eE+-]+)\s*", text)
    if not m:
        raise ValueError(f"--success must look like METRIC>=X or METRIC<=X (got '{text}')")
    return m.group(1), m.group(2), float(m.group(3))


def fisher(f: int, n: int, g: int, m: int) -> float:
    """P(at least f of the flips fall on the fix side | f+g flips in n+m pairs), one-sided."""
    k, total = f + g, math.comb(n + m, f + g)
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(f, min(n, k) + 1) if k - i <= m) / total


def decide(f: int, n: int, g: int, m: int) -> tuple[str, float | None]:
    """-> (verdict, p): f flips in n pairs with the correction, g in m pairs with a harmless change."""
    if not n or not m:
        return "incomplete", None
    p = fisher(f, n, g, m)
    if f >= MIN_FLIPS and p < ALPHA:
        return "flips", p
    if n >= MIN_PAIRS and f / n <= g / m:
        return "does not flip", p
    return "unclear", p


def scene_md_run(ws: Path) -> str | None:
    """$RUN as `## commands` of SCENE.md defines it."""
    f = ws / "SCENE.md"
    m = re.search(r'^RUN=(["\']?)(.+?)\1\s*(?:#.*)?$', f.read_text(encoding="utf-8"), re.M) if f.is_file() else None
    return m.group(2) if m else None


def sha(p: Path | None) -> str | None:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if p else None


def job_key(job: dict[str, Any]) -> str:
    """What the run's result depends on: not its folder, nor the names of the diff and base files."""
    return hashlib.sha256(json.dumps([job["run"], job["seed"], job["rep"], sha(job["diff"]), job["inputs"]]).encode()).hexdigest()


def finished(key: str) -> dict[str, Any] | None:
    """The record of the same run made earlier by any role, or None."""
    try:
        rec: dict[str, Any] = json.loads((STORE / f"{key}.json").read_text())
        return rec
    except (OSError, ValueError):
        return None


def run_one(job: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """-> (record, None) or (None, error).  A run is kept only once it has ended well, on the inputs its key names."""
    key = job_key(job)
    d, old = job["dir"], None if job["fresh"] else finished(key)
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").unlink(missing_ok=True)
    if old is not None:
        (d / "run.json").write_text(json.dumps(old))
        job["reused"] = True
        return old, None
    try:
        r = _run_child(job["cmd"])
    except OSError as e:
        job["start_error"] = str(e)
        return None, f"cannot start: {e}"
    if r.returncode or not (d / "run.json").is_file():
        detail = (r.stderr or r.stdout).strip()[-500:]
        msg = f"exit {r.returncode}: {detail}"
        if r.returncode and is_patch_error(r.returncode, detail):
            job["patch_error"] = msg
        return None, msg
    if "now" in job and job["now"]() != job["inputs"]:
        return None, "the scene's code or the base changed during the test: run it again"
    rec = json.loads((d / "run.json").read_text())
    if "metric" in job and job["metric"] not in rec.get("scene_metrics", {}):
        return rec, None
    STORE.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=STORE, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        f.write(json.dumps(rec))
    Path(tmp).replace(STORE / f"{key}.json")
    return rec, None


def summarise(results: Results, harmless: list[str], inert: Collection[tuple[str, str]] = ()) -> dict[str, Any]:
    """results: {(scene, seed): {side: True/False/None}} -> the counts and the verdict (None = a run failed).
    inert: the (side, scene) whose every run has the state hash of the run as is.  A scene where the correction or every
    harmless change is inert proves nothing about it, so only the other scenes are compared."""

    def count(side: str, scenes: list[str]) -> dict[str, int]:
        up = down = n = 0
        for (scene, _), r in results.items():
            if scene not in scenes or r.get("as_is") is None or r.get(side) is None:
                continue
            n += 1
            up += bool(r[side] and not r["as_is"])
            down += bool(r["as_is"] and not r[side])
        return {"pairs": n, "flips": up + down, "success_to_failure": down, "failure_to_success": up}

    scenes = list(dict.fromkeys(k[0] for k in results))
    live = {s: [h for h in harmless if (h, s) not in inert] for s in scenes}
    tested = [s for s in scenes if ("fix", s) not in inert]
    controlled = [s for s in tested if live[s]]
    bare = [s for s in tested if not live[s]]
    fix = count("fix", controlled or bare or scenes)
    harm = {h: count(h, [s for s in controlled if h in live[s]]) for h in harmless}
    g, m = sum(h["flips"] for h in harm.values()), sum(h["pairs"] for h in harm.values())
    if controlled:
        verdict, p = decide(fix["flips"], fix["pairs"], g, m)
        if verdict != "flips" and count("fix", bare)["flips"]:
            verdict = "no control"
    else:
        verdict, p = ("no control" if fix["flips"] else "does not flip" if fix["pairs"] >= MIN_PAIRS else "unclear"), None
    if any(v is None for r in results.values() for v in r.values()):
        verdict = "incomplete"
    elif not tested:
        verdict = "no effect"
    line = (
        f"{fix['flips']} of {fix['pairs']} results change ({fix['success_to_failure']} success to failure, "
        f"{fix['failure_to_success']} failure to success); a harmless change flips {g} of {m}: {verdict}"
    )
    where = "" if len(scenes) == 1 else " in {}"
    line += "".join(
        f" ({h} changes nothing at all{where.format(s)}: not a control)"
        for s in tested or scenes
        for h in harmless
        if h not in live[s]
    )
    if controlled and len(controlled) < len(scenes):
        line += "".join(
            f" (not counted: {s}, "
            + (f"no control, {count('fix', [s])['flips']} flips" if s in bare else "the correction does nothing there")
            + ")"
            for s in scenes
            if s not in controlled
        )
    return {"verdict": verdict, "p": p, "line": line, "fix": fix, "harmless": harm}


def inert_sides(hashes: dict[tuple[str, str], list[str | None]]) -> list[tuple[str, str]]:
    """The (side, scene) pairs whose non-empty, complete state hashes match `as_is`."""
    return [
        (s, c)
        for s, c in hashes
        if s != "as_is" and hashes[s, c] and None not in hashes[s, c] and hashes[s, c] == hashes.get(("as_is", c))
    ]


def _pair_is_identical(pair_hashes: dict[tuple[str, int], dict[str, list[str | None]]], key: tuple[str, int], side: str) -> bool:
    base_h = pair_hashes.get(key, {}).get("as_is", [])
    side_h = pair_hashes.get(key, {}).get(side, [])
    return bool(base_h) and len(base_h) == len(side_h) and None not in base_h and None not in side_h and base_h == side_h


def _format_flips_md(
    line: str,
    side_names: list[str],
    results: Results,
    errors: list[str],
    footer: str,
) -> str:
    word = {True: "success", False: "failure", None: "error"}
    rows = [
        f"| {k[0]} | {k[1]} | "
        + " | ".join("not run" if s not in r else word[r[s]] + ("" if r[s] == r.get("as_is") else " (flip)") for s in side_names)
        + " |"
        for k, r in results.items()
    ]
    return (
        "\n".join(
            [
                line,
                "",
                "| scene | seed | " + " | ".join(side_names) + " |",
                "|---" * (len(side_names) + 2) + "|",
                *rows,
                *(f"- error: {e}" for e in errors),
                "",
                footer,
            ]
        )
        + "\n"
    )


def _is_valid_flip_json(data: object) -> bool:
    return isinstance(data, dict) and isinstance(data.get("results"), list) and isinstance(data.get("diffs"), dict)


def _load_flip_dir(folder: Path) -> dict[str, Any]:
    path = folder / "flips.json"
    if not path.is_file():
        raise ValueError(f"{folder}: no flips.json found")
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"{folder}/flips.json: cannot read ({e})") from None
    if not _is_valid_flip_json(data):
        raise ValueError(f"{folder}/flips.json: not a valid flip.py --fix output")
    return dict(data)


def _side_shas(folder: Path, data: dict[str, Any]) -> dict[str, str]:
    diffs: dict[str, Any] = data["diffs"]
    out: dict[str, str] = {}
    for side, meta in diffs.items():
        digest_val = meta.get("sha256") if isinstance(meta, dict) else None
        if not isinstance(digest_val, str) or not digest_val:
            raise ValueError(f"{folder}/flips.json: missing sha256 for diff '{side}'")
        out[str(side)] = digest_val
    if "fix" not in out:
        raise ValueError(f"{folder}/flips.json: missing fix diff sha256")
    return out


def _extract_folder_inert(folder: Path, data: dict[str, Any]) -> set[tuple[str, str]]:
    if "inert" not in data or type(data["inert"]) is not list:
        raise ValueError(f"{folder}/flips.json: missing 'inert' metadata (re-run with current flip.py to pool safely)")
    out: set[tuple[str, str]] = set()
    for item in data["inert"]:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError(f"{folder}/flips.json: malformed 'inert' entry {item!r}")
        out.add((str(item[0]), str(item[1])))
    return out


def _norm_cmd(cmd: str) -> str:
    try:
        return " ".join(shlex.split(cmd))
    except ValueError:
        return cmd.strip()


def _base_identity(data: dict[str, Any]) -> tuple[str | None, str | None]:
    base_sha = data.get("base_sha256")
    if isinstance(base_sha, str) and base_sha:
        return base_sha, None
    base = data.get("base")
    return None, None if base is None else str(base)


def _merge_folder_rows(
    folder: Path,
    data: dict[str, Any],
    combined: Results,
    seen_label: dict[tuple[str, int], Path],
    seen_cmd: dict[tuple[str, int], tuple[Path, str]],
    harmless: list[str],
) -> set[str]:
    folder_scenes: set[str] = set()
    overlaps: dict[Path, list[str]] = {}
    raw_scenes = data.get("scenes")
    folder_scene_cmds: dict[str, Any] = raw_scenes if isinstance(raw_scenes, dict) else {}
    for row in data["results"]:
        if not isinstance(row, dict) or "scene" not in row or "seed" not in row:
            raise ValueError(f"{folder}/flips.json: malformed result row")
        label, seed = str(row["scene"]), int(row["seed"])
        key = (label, seed)
        cmd_key = (_norm_cmd(str(folder_scene_cmds.get(label, label))), seed)
        folder_scenes.add(label)
        if key in seen_label:
            overlaps.setdefault(seen_label[key], []).append(f"{label}:{seed}")
            continue
        if cmd_key in seen_cmd:
            prev_dir, prev_label = seen_cmd[cmd_key]
            overlaps.setdefault(prev_dir, []).append(f"{prev_label}/{label}:{seed} (same scene command)")
            continue
        seen_label[key] = folder
        seen_cmd[cmd_key] = (folder, label)
        combined[key] = {k: v for k, v in row.items() if k not in ("scene", "seed")}
        for s in combined[key]:
            if s.startswith("harmless") and s not in harmless:
                harmless.append(s)
    if overlaps:
        details = "; ".join(f"{prev} and {folder} ({', '.join(sorted(keys))})" for prev, keys in overlaps.items())
        raise ValueError(f"overlapping seeds cannot be pooled: {details}")
    return folder_scenes


class _PooledData(NamedTuple):
    combined: Results
    harmless: list[str]
    inert: list[tuple[str, str]]
    scenes: dict[str, str]
    inputs: dict[str, list[str]]
    diffs: dict[str, Any]
    errors: list[str]
    aborted: dict[str, str]
    success: str
    repeats: Any
    base: Any
    base_sha256: Any
    runs: int
    reused: int


def _validate_pool_compat(
    first_dir: Path,
    first: dict[str, Any],
    first_shas: dict[str, str],
    folder: Path,
    data: dict[str, Any],
    scenes: dict[str, str],
    pooled_inputs: dict[str, list[str]],
) -> None:
    if _side_shas(folder, data) != first_shas:
        raise ValueError(f"cannot pool folders with different diffs: {first_dir} vs {folder}")
    if str(data.get("success", "")) != str(first.get("success", "")):
        raise ValueError(f"cannot pool folders with different --success expressions: {first_dir} vs {folder}")
    if _base_identity(data) != _base_identity(first):
        raise ValueError(f"cannot pool folders with different --base: {first_dir} vs {folder}")
    if data.get("repeats") != first.get("repeats"):
        raise ValueError(f"cannot pool folders with different --repeats: {first_dir} vs {folder}")
    for k, v in (data.get("scenes") or {}).items():
        label, cmd = str(k), str(v)
        if label in scenes and _norm_cmd(scenes[label]) != _norm_cmd(cmd):
            raise ValueError(
                f"cannot pool folders where scene '{label}' maps to different commands: {scenes[label]!r} vs {cmd!r}"
            )
        scenes.setdefault(label, cmd)
    raw_inputs = data.get("inputs")
    if isinstance(raw_inputs, dict):
        for k, v in raw_inputs.items():
            label = str(k)
            val = [str(x) for x in v] if isinstance(v, list) else [str(v)]
            if label in pooled_inputs and pooled_inputs[label] != val:
                raise ValueError(f"cannot pool folders with different scene inputs for '{label}': {first_dir} vs {folder}")
            pooled_inputs.setdefault(label, val)


def _merge_pooled_folders(dirs: list[Path]) -> _PooledData:
    loaded = [(d, _load_flip_dir(d)) for d in dirs]
    first_dir, first = loaded[0]
    first_shas = _side_shas(first_dir, first)
    combined: Results = {}
    seen_label: dict[tuple[str, int], Path] = {}
    seen_cmd: dict[tuple[str, int], tuple[Path, str]] = {}
    scenes: dict[str, str] = {}
    pooled_inputs: dict[str, list[str]] = {}
    diffs: dict[str, Any] = dict(first["diffs"])
    harmless: list[str] = []
    errors: list[str] = []
    aborted: dict[str, str] = {}
    inert_by_pair: dict[tuple[str, str], list[bool]] = {}
    total_runs = total_reused = 0
    for folder, data in loaded:
        _validate_pool_compat(first_dir, first, first_shas, folder, data, scenes, pooled_inputs)
        for h in data.get("harmless", {}):
            if str(h) not in harmless:
                harmless.append(str(h))
        _merge_folder_rows(folder, data, combined, seen_label, seen_cmd, harmless)
        folder_inert = _extract_folder_inert(folder, data)
        ran_pairs = {
            (side, str(row["scene"])) for row in data["results"] for side in row if side not in ("scene", "seed", "as_is")
        }
        for pair in ran_pairs:
            inert_by_pair.setdefault(pair, []).append(pair in folder_inert)
        errors.extend(f"{folder}: {e}" for e in data.get("errors", []))
        if isinstance(data.get("aborted"), dict):
            for k, v in data["aborted"].items():
                aborted[f"{folder}:{k}"] = str(v)
        total_runs += int(data.get("runs", 0))
        total_reused += int(data.get("reused", 0))
    pooled_inert = sorted(pair for pair, flags in inert_by_pair.items() if all(flags))
    return _PooledData(
        combined=combined,
        harmless=harmless,
        inert=pooled_inert,
        scenes=scenes,
        inputs=pooled_inputs,
        diffs=diffs,
        errors=errors,
        aborted=aborted,
        success=str(first.get("success", "")),
        repeats=first.get("repeats"),
        base=first.get("base"),
        base_sha256=first.get("base_sha256"),
        runs=total_runs,
        reused=total_reused,
    )


def pool_runs(dirs: list[Path], out_dir: Path | None) -> int:
    """Pool two or more flip.py --fix output folders over non-overlapping seeds into one verdict."""
    if out_dir is not None and any(d.resolve() == out_dir.resolve() for d in dirs):
        print(f"flip.py: --out {out_dir} cannot be one of the --pool input folders", file=sys.stderr)
        return 2
    try:
        p = _merge_pooled_folders(dirs)
    except ValueError as e:
        print(f"flip.py: {e}", file=sys.stderr)
        return 2
    out = summarise(p.combined, p.harmless, p.inert)
    if p.aborted:
        out["verdict"] = "incomplete"
        parts = [f"{k}: {' '.join(v.split())}" for k, v in p.aborted.items()]
        out["line"] = f"{'; '.join(parts)}: incomplete"
    elif p.errors and out["verdict"] != "incomplete":
        old_verdict = out["verdict"]
        out["verdict"] = "incomplete"
        out["line"] = out["line"].replace(f": {old_verdict}", ": incomplete", 1)
    elif out["verdict"] == "no effect":
        out["line"] = (
            f"the correction left all {out['fix']['pairs']} runs bit-identical: "
            "it edits something these scenes do not use: no effect"
        )
    all_scenes = list(dict.fromkeys([*p.scenes.keys(), *(k[0] for k in p.combined)]))
    side_names = ["as_is", "fix", *p.harmless]
    out.update(
        pooled_from=[str(d) for d in dirs],
        stopped_early=False,
        seeds=sorted({k[1] for k in p.combined}),
        scene_seeds={s: sorted(k[1] for k in p.combined if k[0] == s) for s in all_scenes},
        scenes=p.scenes,
        inputs=p.inputs,
        runs=p.runs,
        reused=p.reused,
        success=p.success,
        repeats=p.repeats,
        base=p.base,
        base_sha256=p.base_sha256,
        errors=p.errors,
        diffs=p.diffs,
        inert=[[s, c] for s, c in p.inert],
        results=[{"scene": k[0], "seed": k[1], **r} for k, r in p.combined.items()],
    )
    if p.aborted:
        out["aborted"] = p.aborted
    footer = f"pooled {len(dirs)} folders: {', '.join(map(str, dirs))}"
    md = _format_flips_md(out["line"], side_names, p.combined, p.errors, footer)
    if out_dir is not None:
        lock = _acquire_out_lock(out_dir)
        if lock is None:
            return 2
        try:
            (out_dir / "flips.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
            (out_dir / "flips.md").write_text(md, encoding="utf-8")
        finally:
            _release_out_lock(lock)
        print(out["line"], footer, sep="\n")
    else:
        print(md, end="")
    return 1 if out["verdict"] == "incomplete" else 0


def _abort_note(kind: str, reason: str) -> str:
    clean = " ".join(reason.split())
    return f"could not start: {clean}" if kind == "start" else f"failed to apply: {clean}"


def report_pushes(
    a: argparse.Namespace,
    sides: dict[str, Path | None],
    results: Results,
    inert: list[tuple[str, str]],
    errors: list[str],
    scenes: dict[str, str],
    kept: str,
    pair_hashes: dict[tuple[str, int], dict[str, list[str | None]]],
    aborted: dict[tuple[str, str], tuple[str, str]],
    fresh_sides: set[str],
    reused_by_side: dict[str, int],
) -> int:
    """One row per change: how many results it flips, how many stayed bit-identical, and which way."""
    rows: list[dict[str, Any]] = []
    for name in [s for s in sides if s != "as_is"]:
        ran = {k: r for k, r in results.items() if r.get("as_is") is not None and r.get(name) is not None}
        got = [(r["as_is"], r[name]) for r in ran.values()]
        changed = {c: sorted(seed for (s, seed), r in ran.items() if s == c and r["as_is"] != r[name]) for c in scenes}
        identical = sum(_pair_is_identical(pair_hashes, k, name) for k in ran)
        dead = [c for c in scenes if (name, c) in inert]
        abort_reasons = [
            f"{f'{c}: ' if len(scenes) > 1 else ''}{_abort_note(kind, reason)}"
            for (s, c), (kind, reason) in aborted.items()
            if s in (name, "as_is")
        ]
        row: dict[str, Any] = {
            "push": name,
            "diff": str(sides[name]),
            "pairs": len(got),
            "success_to_failure": sum(bool(x and not y) for x, y in got),
            "failure_to_success": sum(bool(y and not x) for x, y in got),
            "bit_identical": identical,
            "changed_seeds": {c: v for c, v in changed.items() if v},
            "changes_nothing_in": dead,
        }
        if abort_reasons:
            row["aborted"] = "; ".join(abort_reasons)
        rows.append(row)
    good = sum(bool(r.get("as_is")) for r in results.values())
    lines = [
        f"as is: {good} of {len(results)} succeed",
        "",
        "| push | pairs | success to failure | failure to success | changed seeds | bit-identical | |",
        "|---|---|---|---|---|---|---|",
    ]

    def seeds_str(r: dict[str, Any]) -> str:
        changed = r["changed_seeds"].items()
        return "; ".join((f"{c}: " if len(scenes) > 1 else "") + ", ".join(map(str, v)) for c, v in changed) or "none"

    def note_str(r: dict[str, Any]) -> str:
        notes: list[str] = []
        if r.get("aborted"):
            notes.append(f"aborted: {r['aborted']}")
        if r["changes_nothing_in"]:
            notes.append(f"changes nothing at all in {', '.join(r['changes_nothing_in'])}: not tested there")
        return "; ".join(notes)

    lines += (
        [
            f"| {r['push']} | {r['pairs']} | {r['success_to_failure']} | {r['failure_to_success']} | {seeds_str(r)} | "
            f"{r['bit_identical']}/{r['pairs']} | {note_str(r)} |"
            for r in rows
        ]
        + [f"- error: {e}" for e in errors]
        + ["", kept]
    )
    payload: dict[str, Any] = {
        "as_is_successes": good,
        "pairs": len(results),
        "pushes": rows,
        "errors": errors,
        "scenes": scenes,
        "base": a.base,
        "reused_by_side": {s: reused_by_side.get(s, 0) for s in sides},
    }
    if fresh_sides:
        payload["fresh_sides"] = sorted(fresh_sides)
    (a.out / "pushes.json").write_text(json.dumps(payload, indent=1))
    (a.out / "pushes.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if errors or aborted else 0


def _abort_headline(aborted: dict[tuple[str, str], tuple[str, str]], scenes: dict[str, str]) -> str:
    parts = [
        f"{side}{f' ({scene})' if len(scenes) > 1 else ''} {_abort_note(kind, reason)}"
        for (side, scene), (kind, reason) in aborted.items()
    ]
    return f"{'; '.join(parts)}: incomplete"


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--out", type=Path)
    ap.add_argument("--fix", type=Path)
    ap.add_argument(
        "--harmless",
        type=Path,
        action="append",
        default=[],
        help="harmless control diff perturbing the as-is (uncorrected) value by ~5%%, not the corrected value",
    )
    ap.add_argument("--push", action="append", default=[], metavar="NAME=P.diff")
    ap.add_argument("--seeds")
    ap.add_argument("--base")
    ap.add_argument("--scene", action="append", default=[], metavar="LABEL=CMD")
    ap.add_argument("--success", default="success>=1")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--jobs", type=int, default=max(1, int(os.environ.get("PJL_SLOTS") or 1)))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument(
        "--fresh-side",
        action="append",
        default=[],
        metavar="SIDE",
        help="force fresh runs for one arm (base/as_is, fix, harmless, or a side/push name) while keeping cached runs for others",
    )
    ap.add_argument("--fresh-fix", action="store_true", help="shorthand for --fresh-side fix")
    ap.add_argument(
        "--pool",
        nargs="+",
        type=Path,
        metavar="DIR",
        help="pool two or more flip.py --fix output folders over non-overlapping seeds",
    )
    ap.add_argument("--stop", action="store_true", help="stop the flip.py process holding --out/.lock")
    return ap


def main() -> int:  # noqa: C901
    _INTERRUPTED.clear()
    a = _build_parser().parse_args()
    if a.stop:
        if a.out is None:
            print("flip.py: --stop requires --out DIR", file=sys.stderr)
            return 2
        if a.fix or a.harmless or a.push or a.pool:
            print("flip.py: --stop cannot be combined with --fix, --harmless, --push, or --pool", file=sys.stderr)
            return 2
        return stop_run(a.out)
    if a.pool is not None:
        if len(a.pool) < 2:
            print("flip.py: --pool requires at least two flip output folders", file=sys.stderr)
            return 2
        if a.fix or a.harmless or a.push or a.seeds or a.scene or a.fresh or a.fresh_side or a.fresh_fix:
            print("flip.py: --pool cannot be combined with run options", file=sys.stderr)
            return 2
        return pool_runs(a.pool, a.out)

    ws = Path.cwd()
    pushes = [p.partition("=")[::2] for p in a.push]
    try:
        if a.out is None:
            raise ValueError("--out is required")
        seeds, (metric, op, limit) = None if a.seeds is None else parse_seeds(a.seeds), parse_success(a.success)
        if not a.scene and not scene_md_run(ws):
            raise ValueError("no run command: give --scene LABEL=CMD")
        parsed = [parse_scene(s, seeds) for s in a.scene or [f"scene={scene_md_run(ws)}"]]
        if bool(pushes) == bool(a.fix and a.harmless) or (pushes and (a.fix or a.harmless)):
            raise ValueError("give either --fix with --harmless, or --push")
        if len({n for n, _ in pushes} - {"", "as_is", "base"}) < len(pushes):
            raise ValueError("each --push needs its own NAME=P.diff (cannot name a push 'as_is' or 'base')")
        missing = [str(p) for p in [a.fix, *a.harmless, *(Path(p) for _, p in pushes)] if p and not p.is_file()]
        if a.jobs < 1:
            raise ValueError(f"--jobs must be >= 1 (got {a.jobs})")
        if a.repeats is None:
            a.repeats = 1
            try:
                ver = json.loads((ws / (os.environ.get("PJL_VERSION") or "sim/version.json")).read_text())
            except (OSError, ValueError):
                ver = None
            if isinstance(ver, dict) and ver.get("deterministic") is False:
                try:
                    cfg = json.loads((ws / "pjl/config.json").read_text())
                except (OSError, ValueError):
                    cfg = {}
                raw = cfg.get("repeats", 5) if isinstance(cfg, dict) else 5
                try:
                    if isinstance(raw, bool):
                        raise TypeError
                    a.repeats = int(raw)
                except (TypeError, ValueError):
                    raise ValueError(f"pjl/config.json repeats must be >= 1 (got {raw!r})") from None
        if a.repeats < 1:
            raise ValueError(f"--repeats must be >= 1 (got {a.repeats})")
        if len({s[0] for s in parsed}) < len(parsed):
            raise ValueError("two scenes have the same label")
        if missing:
            raise ValueError(f"no such diff: {', '.join(missing)}")
        if not (ws / "pjl/flip.py").is_file() or not (ws / "pjl/flip.py").samefile(__file__):
            raise ValueError("run it from the workspace root, as python3 pjl/flip.py")
        sides: dict[str, Path | None] = {
            "as_is": None,
            **({n: Path(p) for n, p in pushes} or {"fix": a.fix, **{f"harmless{i}": h for i, h in enumerate(a.harmless, 1)}}),
        }
        fresh_sides = resolve_fresh_sides(a.fresh_side, a.fresh_fix, sides, bool(pushes))
    except ValueError as e:
        print(f"flip.py: {e}", file=sys.stderr)
        return 2

    seeds_of, scenes = {label: s for label, _, s in parsed}, [(label, cmd) for label, cmd, _ in parsed]
    if held_back():
        print(f"flip.py: warning: {HELD_BACK}", file=sys.stderr, flush=True)
    if not pushes and sum(map(len, seeds_of.values())) < MIN_PAIRS:
        print(
            f"flip.py: warning: fewer than {MIN_PAIRS} pairs: `does not flip` is not possible, only `flips` or `unclear`",
            file=sys.stderr,
        )

    control_warnings: list[str] = []
    if not pushes and a.fix is not None:
        control_warnings = check_harmless_controls(a.fix, {f"harmless{i}": h for i, h in enumerate(a.harmless, 1)})
        for w in control_warnings:
            print(f"flip.py: warning: {w}", file=sys.stderr)

    (a.out / "inputs").mkdir(parents=True, exist_ok=True)
    lock = _acquire_out_lock(a.out)
    if lock is None:
        return 2

    prev_signals = _install_signal_handlers()
    try:

        def frozen(p: str | Path, name: str) -> Path:
            copy: Path = a.out / "inputs" / f"{name.replace('/', '_')}.diff"
            if not (copy.exists() and copy.samefile(p)):
                shutil.copyfile(p, copy)
            return copy

        given, sides = sides, {s: p and frozen(p, s) for s, p in sides.items()}
        base_arg = str(frozen(a.base, "_base")) if a.base and Path(a.base).is_file() else a.base
        base = Path(base_arg or "pjl/current.diff")
        base_sha = sha(base) if base.is_file() else None

        def inputs_of(run: str) -> list[str]:
            return [
                digest(ws, [run]),
                hashlib.sha256(base.read_bytes() if base.is_file() else (a.base or "").encode()).hexdigest(),
            ]

        inputs = {label: inputs_of(run) for label, run in scenes}

        def jobs_of(pairs: Iterable[tuple[str, int]]) -> Iterator[dict[str, Any]]:
            for label, seed in pairs:
                for side, diff in sides.items():
                    for rep in range(a.repeats):
                        run, d = shlex.split(dict(scenes)[label]), a.out / label / side / f"seed{seed}_{rep}"
                        yield {
                            "key": (label, seed),
                            "side": side,
                            "dir": d,
                            "diff": diff,
                            "run": run,
                            "seed": seed,
                            "rep": rep,
                            "inputs": inputs[label],
                            "now": lambda r=dict(scenes)[label]: inputs_of(r),
                            "metric": metric,
                            "fresh": a.fresh or side in fresh_sides,
                            "cmd": [
                                *run,
                                "--seed",
                                str(seed),
                                "--out",
                                str(d),
                                "--no-log",
                                *(["--base", base_arg] if a.base else []),
                                *(["--diff", str(diff)] if diff else []),
                            ],
                        }

        votes: dict[tuple[str, int], dict[str, list[bool | None]]] = {}
        errors: list[str] = []
        hashes: dict[tuple[str, str], list[str | None]] = {}
        pair_hashes: dict[tuple[str, int], dict[str, list[str | None]]] = {}
        aborted: dict[tuple[str, str], tuple[str, str]] = {}
        aborted_lock = threading.Lock()
        probed: set[tuple[str, str]] = set()
        warned_identical: set[tuple[str, str]] = set()
        made_by_side: dict[str, int] = {}
        reused_by_side: dict[str, int] = {}
        made = reused = 0

        def abort_reason(side: str, scene: str) -> tuple[str, str] | None:
            with aborted_lock:
                if not pushes and any(c == scene for _, c in aborted):
                    return next(v for (_, c), v in aborted.items() if c == scene)
                if ("as_is", scene) in aborted:
                    return aborted["as_is", scene]
                return aborted.get((side, scene))

        def run_checked(job: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None, bool]:
            if _INTERRUPTED.is_set() or abort_reason(job["side"], job["key"][0]) is not None:
                return None, None, True
            rec, err = run_one(job)
            if job.get("patch_error"):
                with aborted_lock:
                    aborted.setdefault((job["side"], job["key"][0]), ("apply", str(job["patch_error"])))
            elif job.get("start_error"):
                with aborted_lock:
                    aborted.setdefault((job["side"], job["key"][0]), ("start", str(job["start_error"])))
            return rec, err, False

        def tally() -> tuple[Results, list[tuple[str, str]]]:
            res = {k: {s: None if None in v else sum(map(bool, v)) * 2 > len(v) for s, v in r.items()} for k, r in votes.items()}
            return res, inert_sides(hashes)

        rounds, done, early = rounds_of(seeds_of), 0, False
        for job in jobs_of(
            k for r in rounds for k in r
        ):  # a run of an earlier test in this folder must not look like one of this test
            (job["dir"] / "run.json").unlink(missing_ok=True)
        harmless = [s for s in sides if s.startswith("harmless")] if not pushes else []
        results, inert = tally()

        ex = ThreadPoolExecutor(a.jobs)
        try:

            def record_batch(batch: list[dict[str, Any]]) -> None:
                nonlocal made, reused
                todo = [j for j in batch if abort_reason(j["side"], j["key"][0]) is None]
                if not todo:
                    return
                for job, (rec, err, skipped) in zip(todo, ex.map(run_checked, todo), strict=False):
                    if skipped:
                        continue
                    x = None if rec is None else rec.get("scene_metrics", {}).get(metric)
                    if x is None:
                        errors.append(f"{job['dir']}: {err or f'no scene metric {metric}'}")
                    ok = None if x is None else (float(x) >= limit if op == ">=" else float(x) <= limit)
                    state_h = (rec or {}).get("state_hash")
                    side = job["side"]
                    hashes.setdefault((side, job["key"][0]), []).append(state_h)
                    pair_hashes.setdefault(job["key"], {}).setdefault(side, []).append(state_h)
                    votes.setdefault(job["key"], {}).setdefault(side, []).append(ok)
                    was_reused = int(bool(job.get("reused", False)))
                    made, reused = made + 1, reused + was_reused
                    made_by_side[side] = made_by_side.get(side, 0) + 1
                    reused_by_side[side] = reused_by_side.get(side, 0) + was_reused
                    if job.get("patch_error") or job.get("start_error"):
                        kind = "apply" if job.get("patch_error") else "start"
                        reason = str(job.get("patch_error") or job.get("start_error"))
                        print(
                            f"flip.py: aborted {side} ({job['key'][0]}): {_abort_note(kind, reason)}",
                            file=sys.stderr,
                            flush=True,
                        )

            def do(jobs: list[dict[str, Any]]) -> None:
                probes: list[dict[str, Any]] = []
                rest: list[dict[str, Any]] = []
                seen_probe: set[tuple[str, str]] = set()
                for j in jobs:
                    tag = (j["side"], j["key"][0])
                    if tag not in probed and tag not in seen_probe:
                        seen_probe.add(tag)
                        probes.append(j)
                    else:
                        rest.append(j)
                if probes:
                    record_batch(probes)
                    probed.update(seen_probe)
                    if pushes:
                        for j in probes:
                            side, (scene, seed) = j["side"], j["key"]
                            if (
                                side != "as_is"
                                and (side, scene) not in warned_identical
                                and _pair_is_identical(pair_hashes, (scene, seed), side)
                            ):
                                warned_identical.add((side, scene))
                                print(
                                    f"flip.py: warning: push '{side}' is bit-identical to as_is on initial seed {seed} "
                                    f"({scene}); diff may not be active",
                                    file=sys.stderr,
                                )
                if rest:
                    record_batch(rest)

            while done < len(rounds) and not early:
                step = rounds[done:] if a.all or pushes else rounds[done : done + MIN_PAIRS]
                jobs = list(jobs_of(k for r in step for k in r))
                if not (a.all or pushes or done):  # probe fix first; skip harmless only if fix stays bit-identical
                    first_keys = set(rounds[0])
                    probe_fix = [j for j in jobs if j["side"] not in harmless and j["key"] in first_keys and j["rep"] == 0]
                    do(probe_fix)
                    if aborted:
                        early = True
                        break
                    # Once fix differs on seed 0 of any scene, no-effect is ruled out: probe harmless right away to fail fast
                    if any(not _pair_is_identical(pair_hashes, k, "fix") for k in first_keys):
                        probe_h = [j for j in jobs if j["side"] in harmless and j["key"] in first_keys and j["rep"] == 0]
                        do(probe_h)
                        if aborted:
                            early = True
                            break
                        ran_ids = {id(j) for j in (*probe_fix, *probe_h)}
                        jobs = [j for j in jobs if id(j) not in ran_ids]
                    else:
                        ran_ids = {id(j) for j in probe_fix}
                        do([j for j in jobs if j["side"] not in harmless and id(j) not in ran_ids])
                        results, inert = tally()
                        if aborted or all(("fix", s) in inert for s in seeds_of):
                            early = True
                            break
                        jobs = [j for j in jobs if j["side"] in harmless]
                do(jobs)
                done += len(step)
                results, inert = tally()
                if not pushes and aborted:
                    early = True
                    break
                if done < len(rounds) and not pushes:
                    now = summarise(results, harmless, inert)
                    early = now["verdict"] == "flips" and now["p"] < ALPHA_EARLY
        finally:
            _terminate_active()
            ex.shutdown(wait=True, cancel_futures=True)

        a.out.mkdir(parents=True, exist_ok=True)
        kept = f"{reused} of {made} runs were taken from earlier tests" + (
            ": not an independent repeat (--fresh makes them again)" if reused else ""
        )
        if fresh_sides:
            per_side = ", ".join(
                f"{s}: {reused_by_side.get(s, 0)}/{made_by_side.get(s, 0)}" for s in sides if made_by_side.get(s)
            )
            kept += f" (fresh sides: {', '.join(sorted(fresh_sides))}; reused by side: {per_side})"
        if pushes:
            return report_pushes(
                a, given, results, inert, errors, dict(scenes), kept, pair_hashes, aborted, fresh_sides, reused_by_side
            )
        out = summarise(results, harmless, inert)
        if aborted:
            out["verdict"] = "incomplete"
            out["line"] = _abort_headline(aborted, dict(scenes))
        elif out["verdict"] == "no effect":
            out["line"] = (
                f"the correction left all {out['fix']['pairs']} runs bit-identical: "
                "it edits something these scenes do not use: no effect" + (" (no harmless run was made)" if early else "")
            )
        out.update(
            stopped_early=early,
            seeds=sorted({k[1] for k in results}),
            scene_seeds={s: sorted(k[1] for k in results if k[0] == s) for s in seeds_of},
            scenes=dict(scenes),
            inputs=inputs,
            runs=made,
            reused=reused,
            reused_by_side={s: reused_by_side.get(s, 0) for s in sides},
            success=a.success,
            repeats=a.repeats,
            base=a.base,
            base_sha256=base_sha,
            errors=errors,
            diffs={s: {"file": str(given[s]), "sha256": sha(d)} for s, d in sides.items() if d},
            inert=[[s, c] for s, c in inert],
            results=[{"scene": k[0], "seed": k[1], **r} for k, r in results.items()],
        )
        if fresh_sides:
            out["fresh_sides"] = sorted(fresh_sides)
        if aborted:
            out["aborted"] = {
                f"{s}:{c}" if len(scenes) > 1 else s: _abort_note(kind, reason) for (s, c), (kind, reason) in aborted.items()
            }
        if control_warnings:
            out["warnings"] = control_warnings
        (a.out / "flips.json").write_text(json.dumps(out, indent=1))
        (a.out / "flips.md").write_text(_format_flips_md(out["line"], list(sides), results, errors, kept))
        print(out["line"], kept, sep="\n")
        return 1 if out["verdict"] == "incomplete" else 0
    except KeyboardInterrupt:
        _INTERRUPTED.set()
        _terminate_active()
        return 128 + int(signal.SIGINT)
    except _Terminated as exc:
        _INTERRUPTED.set()
        _terminate_active()
        return 128 + exc.signum
    finally:
        _terminate_active()
        _restore_signal_handlers(prev_signals)
        _release_out_lock(lock)


if __name__ == "__main__":
    sys.exit(main())

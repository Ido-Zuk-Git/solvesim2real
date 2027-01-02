#!/usr/bin/env python3
"""suite.py --repo CLONE --rev REV --py PY [--tests PATH ...] [--args "..."]: the upstream test suite on one version, run once.

Checks REV (a commit or branch) out into its own folder, runs `PY -m pytest` there under the memory cap, and keeps the result
in pjl/cache/suites/ under the content of REV, the command and the environment.  The same call again, by any role, returns the
kept result at once, so the suite before a fix runs once per version.  While pytest runs it holds one of the machine-wide
slots ($PJL_SLOTS, README rule 6), so never start it from a command that holds one.
The folder holds the version's files but no .git: a test or version tool that calls git does not find the project's own
repository there.

  --against REV0        also run (or reuse) REV0 and list every test whose outcome differs: this is the before/after check
  --sample N [--new T]  rerun N kept tests drawn at random (and every test id T given) and compare them with the kept
                        result: how the Reviewer checks a result without repeating it all
  --tests PATH          what pytest is given (default: the suite's own default); --args="...": pytest arguments, with the
                        equals sign (default: -q --continue-on-collection-errors, so a test file that cannot be imported
                        counts as one error and the rest still run)
  --idle-min M          kill the suite when no test starts or ends for M minutes (default 15); the test it hung in is
                        reported as `hung`, like one that ends the interpreter.  A test in which something else killed
                        pytest (the kernel, when memory runs out) is reported as `killed`.  A suite that has finished but
                        does not exit is killed after 20 s.
  --jobs N              split the test files over N processes (default 1; only for suites whose files are independent)

  --split file|test     a process of its own for every test file, or for every test (slower: each one imports the simulator
                        again), one after the other or --jobs at once, with one combined result: for a suite that does not
                        fit in memory, or whose tests hang.  With `test`, one that is killed or hangs takes no other test
                        with it.  Give --sample the same --split; both sides of --against use it
  --link-assets SRC:DST create directories in the checkout and symlink asset files from SRC into relative path DST
                        without copying data (existing linked files still point to SRC; new files created in the
                        directory stay in the checkout; repeatable)
  --assets-from DIR     create directories and symlink untracked/downloaded files from DIR into the checkout without
                        copying data, overwriting committed files, or linking git-tracked files from DIR
  --fresh               run again even when there is a kept result (also rebuilds any asset overlay checkout)

Prints one JSON line: counts, `hung`, `killed`, `kept` (reused), the result file; with --against also `changed`, `only_after` and
`only_before` (what --tests names that exists on one version only: it runs there and reads `absent -> passed` or
`passed -> absent`), and `error_on_both`: test files that fail to import on both sides, which say nothing about the fix.
Exit 0 when nothing differs (no --against: when the suite ran), 1 when a test changed or a sample disagrees, 2 on bad
arguments, 3 when a suite or a sample did not reach its end (`complete` false: the comparison misses tests; such a result
is not reused), 4 when no test could run (pytest itself failed).  A suite that is not pytest: run it yourself under pjl/capped.sh.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import random
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NoReturn

PJL = Path(__file__).resolve().parent
sys.path.insert(0, str(PJL / "lib"))
from common import acquire_slot  # noqa: E402

CACHE = PJL / "cache"
MEMORY = "pytest was killed from outside, mostly because memory ran out (raise CAP, or --split file)"
Events = tuple[dict[str, str], str | None, int | None]  # what read_events returns
Ended = tuple[dict[str, str], str | None, int | None, str | None]  # what run_pytest returns
Part = tuple[Path, dict[str, str], str | None, int | None, str | None]  # what run_groups returns for each process


def stop(code: int, text: str) -> NoReturn:
    print(f"suite.py: {text}", file=sys.stderr)
    raise SystemExit(code)


def git(repo: str | Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True, check=False)
    if r.returncode:
        stop(2, f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def export_tree(repo: str, sha: str, dest: Path) -> None:
    """Write every file of commit sha into dest, without a .git folder (executables and symlinks kept).  Through a temporary
    index, not `git archive`, which leaves out files marked export-ignore (often the tests) and rewrites export-subst ones.
    dest is the work tree, so REPO's own files, index and folder play no part."""
    git_dir = git(repo, "rev-parse", "--absolute-git-dir")
    with tempfile.TemporaryDirectory(prefix="pjl-index-") as t:
        env = {**os.environ, "GIT_DIR": git_dir, "GIT_WORK_TREE": str(dest), "GIT_INDEX_FILE": str(Path(t) / "index")}
        for args in (["read-tree", sha], ["checkout-index", "--all"]):
            r = subprocess.run(["git", *args], cwd=dest, env=env, text=True, capture_output=True, check=False)
            if r.returncode:
                stop(2, f"git {' '.join(args)}: {r.stderr.strip()}")


def checkout(repo: str, rev: str) -> tuple[str, Path]:
    """-> (tree id, folder with REV's content; exported once per content, no .git)."""
    sha, tree = git(repo, "rev-parse", rev + "^{commit}"), git(repo, "rev-parse", rev + "^{tree}")
    d = CACHE / "trees" / tree[:16]
    if not d.is_dir():
        d.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix="new-", dir=d.parent))
        try:
            export_tree(repo, sha, tmp)
            try:
                tmp.rename(d)
            except OSError:  # another call made it meanwhile
                if not d.is_dir():
                    raise
                shutil.rmtree(tmp, ignore_errors=True)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    return tree, d


def read_events(f: Path) -> Events:
    """-> ({test: outcome}, the test running at the end or None, pytest's exit status or None when it did not finish)."""
    out: dict[str, str] = {}
    running: str | None = None
    done: int | None = None
    for line in f.read_text(encoding="utf-8").splitlines() if f.is_file() else []:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if "start" in e:
            running = e["start"]
            out.setdefault(running, "passed?")
        elif "test" in e:
            if out.get(e["test"]) not in ("failed", "error"):
                out[e["test"]] = e["outcome"]
        elif "finished" in e:
            running, done = None, e["finished"]
    return (
        {t: "passed" if o == "passed?" and t != running else o for t, o in out.items() if o != "passed?" or t != running},
        running,
        done,
    )


def tool_hash(root: str | Path | None = None) -> str:
    """Hash of suite.py and lib/suite_plugin.py, so a change to the tool code changes the suite cache key."""
    root = PJL if root is None else Path(root)
    h = hashlib.sha256()
    for rel in ("suite.py", "lib/suite_plugin.py"):
        h.update(rel.encode() + b"\0")
        h.update((root / rel).read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _progress(msg: str, lock: threading.Lock | None = None) -> None:
    line = f"suite.py: {msg}"
    if lock is not None:
        with lock:
            print(line, file=sys.stderr, flush=True)
    else:
        print(line, file=sys.stderr, flush=True)


def _fmt_counts(counts: dict[str, int] | Counter[str]) -> str:
    if not counts:
        return "0 tests"
    return ", ".join(f"{n} {k}" for k, n in sorted(counts.items()))


def parse_link_assets(specs: Sequence[str]) -> list[tuple[Path, Path]]:
    """Validate --link-assets SRC:DEST specs -> [(resolved_src, relative_dest)]."""
    out: list[tuple[Path, Path]] = []
    seen_dests: set[Path] = set()
    for spec in specs:
        src_s, sep, dest_s = spec.partition(":")
        if not sep or not src_s or not dest_s:
            stop(2, f"--link-assets {spec!r}: expected SRC:DEST with non-empty source and destination")
        src = Path(src_s).resolve()
        if not src.exists():
            stop(2, f"--link-assets {spec!r}: source '{src_s}' does not exist")
        dest = Path(dest_s)
        if dest.is_absolute() or not dest.parts or dest == Path() or ".." in dest.parts:
            stop(2, f"--link-assets {spec!r}: destination '{dest_s}' must be a relative path inside the checkout")
        if dest in seen_dests:
            stop(2, f"--link-assets {spec!r}: duplicate destination '{dest_s}'")
        seen_dests.add(dest)
        out.append((src, dest))
    return out


def validate_assets_from(src: Path | None) -> Path | None:
    if src is None:
        return None
    resolved = src.resolve()
    if not resolved.is_dir():
        stop(2, f"--assets-from {src}: not an existing directory")
    return resolved


def _check_no_overlap(tree_dir: Path, src: Path, label: str) -> None:
    tree_resolved = tree_dir.resolve()
    if src == tree_resolved or tree_resolved in src.parents or src in tree_resolved.parents:
        stop(2, f"{label}: source '{src}' overlaps checkout directory")


def _ensure_safe_dest(tree_dir: Path, dest_rel: Path, label: str) -> Path:
    cur = tree_dir
    for part in dest_rel.parts[:-1]:
        cur = cur / part
        if cur.is_symlink():
            stop(2, f"{label}: refuses to create link through existing symlink '{cur.relative_to(tree_dir)}'")
    return tree_dir / dest_rel


_SKIP_ASSET_NAMES = frozenset({".git", "__pycache__", ".pytest_cache"})


def _git_tracked_files(src_root: Path) -> set[Path]:
    """Relative paths of git-tracked files under src_root when src_root is inside a git checkout, else empty set."""
    probe = subprocess.run(
        ["git", "-C", str(src_root), "rev-parse", "--is-inside-work-tree"],
        text=True,
        capture_output=True,
        check=False,
    )
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        return set()
    r = subprocess.run(["git", "-C", str(src_root), "ls-files", "-z"], capture_output=True, check=False)
    if r.returncode != 0:
        return set()
    return {Path(p.decode("utf-8", errors="surrogateescape")) for p in r.stdout.split(b"\0") if p}


def _iter_asset_files(src_root: Path, *, tracked: set[Path] | frozenset[Path] = frozenset()) -> list[tuple[Path, Path]]:
    """Sorted [(relative_path, source_file)] under src_root, skipping VCS/cache dirs and any git-tracked paths."""
    if not src_root.is_dir():
        return [(Path(), src_root)]
    out: list[tuple[Path, Path]] = []

    def walk(cur: Path, rel_dir: Path, above: frozenset[tuple[int, int]] = frozenset()) -> None:
        try:
            st = cur.stat()
        except OSError:
            return
        key = (st.st_dev, st.st_ino)
        if key in above:
            return
        next_above = above | {key}
        for child in sorted(cur.iterdir()):
            if child.name in _SKIP_ASSET_NAMES:
                continue
            rel = rel_dir / child.name
            if rel in tracked:
                continue
            if child.is_dir():
                walk(child, rel, next_above)
            else:
                out.append((rel, child))

    walk(src_root, Path())
    return out


def asset_digest(links: Sequence[tuple[Path, Path]], assets_from: Path | None) -> str:
    """Deterministic digest of linked asset paths, sizes, and mtime_ns (for overlay and result cache keys)."""
    h = hashlib.sha256()
    for src, dest_rel in links:
        h.update(f"link\0{src}\0{dest_rel}\0".encode("utf-8", "surrogateescape"))
        for rel, f in _iter_asset_files(src):
            try:
                st = f.stat()
            except OSError:
                continue
            target_rel = dest_rel / rel if rel != Path() else dest_rel
            h.update(f"{target_rel}\0{st.st_size}\0{st.st_mtime_ns}\0".encode("utf-8", "surrogateescape"))
    if assets_from is not None:
        h.update(f"from\0{assets_from}\0".encode("utf-8", "surrogateescape"))
        tracked = _git_tracked_files(assets_from)
        for rel, f in _iter_asset_files(assets_from, tracked=tracked):
            try:
                st = f.stat()
            except OSError:
                continue
            h.update(f"{rel}\0{st.st_size}\0{st.st_mtime_ns}\0".encode("utf-8", "surrogateescape"))
    return h.hexdigest()[:16]


def _apply_one_link(tree_dir: Path, src: Path, dest_rel: Path, label: str) -> None:
    _check_no_overlap(tree_dir, src, label)
    dest = _ensure_safe_dest(tree_dir, dest_rel, label)
    if src.is_dir():
        if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            stop(2, f"{label}: destination '{dest_rel}' already exists in the checkout")
        dest.mkdir(parents=True, exist_ok=True)
        for rel, src_file in _iter_asset_files(src):
            target = _ensure_safe_dest(tree_dir, dest_rel / rel, label)
            if not target.exists() and not target.is_symlink():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(src_file)
        return
    if dest.is_symlink():
        if dest.resolve() == src:
            return
        stop(2, f"{label}: destination '{dest_rel}' is already a symlink in the checkout")
    if dest.exists():
        stop(2, f"{label}: destination '{dest_rel}' already exists in the checkout")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.symlink_to(src)


def _link_missing_from(tree_dir: Path, src_root: Path) -> None:
    _check_no_overlap(tree_dir, src_root, f"--assets-from {src_root}")
    tracked = _git_tracked_files(src_root)
    for rel, src_file in _iter_asset_files(src_root, tracked=tracked):
        cur = tree_dir
        blocked = False
        for part in rel.parts[:-1]:
            cur = cur / part
            if cur.is_symlink() or (cur.exists() and not cur.is_dir()):
                blocked = True
                break
        if blocked:
            continue
        target = tree_dir / rel
        if target.exists() or target.is_symlink():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(src_file)


def prepare_tree(
    repo: str,
    rev: str,
    links: Sequence[tuple[Path, Path]] = (),
    assets_from: Path | None = None,
    *,
    fresh: bool = False,
    digest: str | None = None,
) -> tuple[str, Path]:
    """-> (tree id, folder with REV's content and any file-level asset symlinks; plain checkouts stay untouched)."""
    if not links and assets_from is None:
        return checkout(repo, rev)
    sha, tree = git(repo, "rev-parse", rev + "^{commit}"), git(repo, "rev-parse", rev + "^{tree}")
    tag = (digest or asset_digest(links, assets_from))[:12]
    d = CACHE / "trees" / f"{tree[:16]}-assets-{tag}"
    if fresh and d.is_dir():
        shutil.rmtree(d, ignore_errors=True)
    if not d.is_dir():
        d.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix="new-", dir=d.parent))
        try:
            export_tree(repo, sha, tmp)
            if assets_from is not None:
                _link_missing_from(tmp, assets_from)
            for src, dest_rel in links:
                _apply_one_link(tmp, src, dest_rel, f"--link-assets {src}:{dest_rel}")
            try:
                tmp.rename(d)
            except OSError:
                if not d.is_dir():
                    raise
                shutil.rmtree(tmp, ignore_errors=True)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    return tree, d


def cache_key(
    tree: str,
    py: str,
    tests: list[str],
    args: str | list[str],
    envid: str,
    root: str | Path | None = None,
    assets: Sequence[str] | None = None,
) -> str:
    """Cache id for one suite run: tree, command, environment, asset links, and the tool code that runs it."""
    payload: list[Any] = [tree, py, tests, args, envid, tool_hash(root)]
    if assets:
        payload.append(list(assets))
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()[:16]


def run_pytest(
    tree_dir: Path,
    py: str,
    args: list[str],
    targets: list[str],
    log: Path,
    idle_s: float,
    *,
    progress_label: str | None = None,
    progress_lock: threading.Lock | None = None,
) -> Ended:
    """-> (*read_events of the run, "hung" | "killed" | None): how it stopped when it did not reach its end.  `killed`: by a
    signal that suite.py did not send, mostly the kernel's when memory runs out."""
    events = log.with_suffix(".events")
    events.unlink(missing_ok=True)
    env = {
        **os.environ,
        "PJL_SUITE_EVENTS": str(events),
        "PYTHONPATH": os.pathsep.join(
            [
                str(tree_dir),
                *([str(tree_dir / "src")] if (tree_dir / "src").is_dir() else []),
                str(PJL / "lib"),
                *filter(None, [os.environ.get("PYTHONPATH")]),
            ]
        ),
        # not on the command line: some test files read sys.argv when they are imported
        "PYTEST_ADDOPTS": " ".join([os.environ.get("PYTEST_ADDOPTS", ""), shlex.join(["-p", "suite_plugin", *args, *targets])]),
    }
    cmd = [str(PJL / "capped.sh"), py, "-m", "pytest"]
    ended: float | None
    last_file: str | None = None
    with log.open("w") as f:
        p = subprocess.Popen(cmd, cwd=tree_dir, env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        size, last, ended, ours = -1, time.monotonic(), None, False
        while p.poll() is None:
            time.sleep(0.5)
            if p.poll() is not None:
                break
            now, n = time.monotonic(), events.stat().st_size if events.is_file() else 0
            if n != size:
                size, last = n, now
                seen_tests, running, done_code = read_events(events)
                ended = now if done_code is not None else None
                cur_file = running.split("::")[0] if running else None
                if progress_label and cur_file and cur_file != last_file:
                    last_file = cur_file
                    _progress(f"[{progress_label}] {cur_file} ({len(seen_tests)} finished)", progress_lock)
            if (ended and now - ended > 20) or now - last > idle_s:
                ours = True
                for sig, wait in ((signal.SIGTERM, 3), (signal.SIGKILL, None)):
                    with contextlib.suppress(ProcessLookupError, PermissionError):  # EPERM possible on a zombie-only group
                        os.killpg(p.pid, sig)
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        p.wait(timeout=wait)
                break
    got = read_events(events)
    how = (
        None
        if got[2] is not None
        else "killed"
        if not ours and p.returncode in (-signal.SIGKILL, 128 + signal.SIGKILL)
        else "hung"
    )
    return *got, how


def collect(d: Path, py: str, args: list[str], targets: list[str], log: Path, idle_s: float) -> tuple[list[str], dict[str, str]]:
    """-> (the ids of the tests that targets hold, {file: "error"} for those that cannot be imported); runs none of them."""
    errors, _, _, how = run_pytest(d, py, [*args, "--collect-only"], targets, log, idle_s)
    if how == "killed":
        stop(4, f"while listing the tests, {MEMORY}; see {log}")
    events = log.with_suffix(".events")
    lines = [json.loads(x) for x in events.read_text(encoding="utf-8").splitlines()] if events.is_file() else []
    return next((e["collected"] for e in lines if "collected" in e), []), errors


def split_groups(ids: list[str], how: str, *, whole_files: bool = True) -> list[list[str]]:
    """What each process of its own is given: one test, or the tests of one file (named by the file when all of it runs)."""
    if how == "test":
        return [[t] for t in ids]
    by_file: dict[str, list[str]] = {}
    for t in ids:
        by_file.setdefault(t.split("::")[0], []).append(t)
    return [[f] if whole_files else tests for f, tests in by_file.items()]


def run_groups(
    d: Path, a: argparse.Namespace, args: list[str], groups: list[list[str]], stem: Path, workers: int, *, label: str = ""
) -> list[Part]:
    """One pytest process per group, `workers` at once -> [(log, *run_pytest)]."""
    from concurrent.futures import ThreadPoolExecutor

    lock = threading.Lock()
    total = len(groups)
    done = 0

    def one(ig: tuple[int, list[str]]) -> Part:
        nonlocal done
        log = stem.with_name(f"{stem.name}.{ig[0]}.log")
        res = run_pytest(
            d,
            a.py,
            args,
            ig[1],
            log,
            a.idle_min * 60,
            progress_label=label if (label and total == 1) else None,
            progress_lock=lock,
        )
        if label and total > 1:
            desc = (ig[1][0] + (f" (+{len(ig[1]) - 1})" if len(ig[1]) > 1 else "")) if ig[1] else "suite"
            with lock:
                done += 1
                print(
                    f"suite.py: [{label}] {done}/{total} {desc} ({_fmt_counts(Counter(res[0].values()))})",
                    file=sys.stderr,
                    flush=True,
                )
        return log, *res

    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(one, enumerate(groups)))


def environment(a: argparse.Namespace) -> str:
    """What the result depends on besides the code: the interpreter and its packages."""
    try:
        r = subprocess.run(
            [
                a.py,
                "-c",
                (
                    "import sys, importlib.metadata as m; print(sys.version, sorted((x.metadata['Name'] or '', "
                    "x.version) for x in m.distributions()))"
                ),
            ],
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as e:
        stop(2, f"--py {a.py}: cannot start ({e})")
    if r.returncode:
        stop(2, f"--py {a.py}: exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout


def present(a: argparse.Namespace, rev: str) -> tuple[list[str], list[str]]:
    """--tests as they exist on rev -> (those to run, those that are not there).  pytest refuses the whole call for one id it
    does not find, and a fix's own new test does not exist on the version before it."""
    lost: list[str] = []
    d = prepare_tree(
        a.repo,
        rev,
        getattr(a, "links", ()),
        getattr(a, "assets_from_resolved", None),
        fresh=bool(getattr(a, "fresh", False)),
        digest=getattr(a, "asset_digest", None),
    )[1]
    (CACHE / "suites").mkdir(parents=True, exist_ok=True)
    there = [t for t in a.tests if (d / t.split("::")[0]).exists()]
    if named := [t for t in there if "::" in t]:
        with acquire_slot("suite.py"):
            ids, errors = collect(
                d,
                a.py,
                shlex.split(a.args),
                sorted({t.split("::")[0] for t in named}),
                CACHE / "suites" / f"list-{os.getpid()}.log",
                a.idle_min * 60,
            )
        lost = [
            t
            for t in named
            if t.split("::")[0] not in errors and not any(x == t or x.startswith((t + "::", t + "[")) for x in ids)
        ]
        # a file that cannot be imported is run as a whole, so that it counts as an error
        there = list(
            dict.fromkeys(t.split("::")[0] if t in named and t.split("::")[0] in errors else t for t in there if t not in lost)
        )
    return there, [t for t in a.tests if t in lost or not (d / t.split("::")[0]).exists()]


def _asset_specs(a: argparse.Namespace) -> list[str]:
    links: Sequence[tuple[Path, Path]] = getattr(a, "links", ())
    assets_from: Path | None = getattr(a, "assets_from_resolved", None)
    if not links and assets_from is None:
        return []
    digest: str = getattr(a, "asset_digest", None) or asset_digest(links, assets_from)
    return [*(f"link:{s}:{d}" for s, d in links), *([f"from:{assets_from}"] if assets_from else []), f"digest:{digest}"]


def suite(a: argparse.Namespace, rev: str, targets: list[str]) -> tuple[dict[str, Any], Path]:
    """Run or reuse the suite on rev -> (record, folder of the checkout)."""
    links: Sequence[tuple[Path, Path]] = getattr(a, "links", ())
    assets_from: Path | None = getattr(a, "assets_from_resolved", None)
    tree, d = prepare_tree(
        a.repo,
        rev,
        links,
        assets_from,
        fresh=bool(getattr(a, "fresh", False)),
        digest=getattr(a, "asset_digest", None),
    )
    rev_label = rev[:12]
    if a.tests and not targets:  # nothing to run here: not the same as no --tests, which is the whole suite
        return {
            "rev": rev,
            "tree": tree,
            "counts": {},
            "hung": [],
            "killed": [],
            "complete": True,
            "kept": False,
            "seconds": 0,
            "file": None,
            "logs": [],
            "tests": {},
        }, d
    key = cache_key(tree, a.py, targets, [a.args, a.split] if a.split else a.args, environment(a), assets=_asset_specs(a))
    f = CACHE / "suites" / f"{key}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.is_file() and not a.fresh:
        old = json.loads(f.read_text())
        if old["complete"] and not old["killed"]:  # with more memory a killed test may pass
            _progress(f"[{rev_label}] cached ({_fmt_counts(old['counts'])})")
            return {**old, "kept": True}, d
    t0, args = time.monotonic(), shlex.split(a.args)
    groups = [targets]
    if a.jobs > 1:
        files = sorted(
            str(x.relative_to(d))
            for t in (targets or ["."])
            for x in ([d / t] if (d / t).is_file() else list((d / t).rglob("test_*.py")) + list((d / t).rglob("*_test.py")))
        )
        groups = [g for g in (files[i :: a.jobs] for i in range(a.jobs)) if g] or [targets]
    ids: list[str] | None = None
    errors: dict[str, str] = {}
    with acquire_slot("suite.py"):
        if a.split:
            ids, errors = collect(d, a.py, args, targets, f.with_name(f"{key}.list.log"), a.idle_min * 60)
            groups = split_groups(ids, a.split, whole_files=not any("::" in t for t in targets))
        _progress(f"[{rev_label}] running ({len(groups)} group(s))...")
        parts = run_groups(d, a, args, groups, f.with_suffix(""), a.jobs if a.split else len(groups), label=rev_label)
    tests = {**errors, **{t: o for p in parts for t, o in p[1].items()}}
    stopped = {p[2]: p[4] or "hung" for p in parts if p[2]}
    if a.split:  # a process that ended before its first test: its file or test is the one that did it
        stopped.update({g[0]: "killed" for g, p in zip(groups, parts, strict=False) if p[4] == "killed" and not p[2]})
    tests.update(stopped)
    hung, killed = ([t for t, how in stopped.items() if how == x] for x in ("hung", "killed"))
    ended = all(p[3] in (0, 1, 5) for p in parts)
    rec = {
        "rev": rev,
        "tree": tree,
        "py": a.py,
        "tests_arg": targets,
        "args": a.args,
        "counts": dict(Counter(tests.values())),
        "hung": hung,
        "killed": killed,
        "complete": ended or (ids is not None and set(ids) <= set(tests)),
        "seconds": round(time.monotonic() - t0),
        "file": str(f),
        "logs": [str(p[0]) for p in parts],
        "split": a.split,
        "tests": tests,
    }
    broken = [str(p[0]) for p in parts if p[3] not in (0, 1, 5) and not p[2] and not (a.split and p[4] == "killed")]
    if broken or not tests:  # never kept, never reported as a result: tests would be missing from it
        why = MEMORY if any(p[4] == "killed" for p in parts) else "pytest itself failed, not a test"
        stop(4, f"{rev}: {why}; see {', '.join(broken or rec['logs'])}")
    _progress(f"[{rev_label}] done in {rec['seconds']}s ({_fmt_counts(rec['counts'])})")
    f.write_text(json.dumps(rec, indent=1))
    return {**rec, "kept": False}, d


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--repo", required=True)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--py", required=True)
    ap.add_argument("--tests", nargs="*", default=[])
    ap.add_argument("--args", default="-q --continue-on-collection-errors")
    ap.add_argument("--against")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--new", nargs="*", default=[])
    ap.add_argument("--idle-min", type=float, default=15)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--split", choices=("file", "test"))
    ap.add_argument("--link-assets", action="append", default=[], metavar="SRC:DEST")
    ap.add_argument("--assets-from", type=Path, metavar="DIR")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    a.py = str(Path(a.py).absolute()) if "/" in a.py else a.py
    a.links = parse_link_assets(a.link_assets)
    a.assets_from_resolved = validate_assets_from(a.assets_from)
    a.asset_digest = asset_digest(a.links, a.assets_from_resolved) if (a.links or a.assets_from_resolved) else None
    old_targets, targets = a.tests, a.tests
    only_after: list[str] = []
    only_before: list[str] = []
    if a.against and a.tests:
        (old_targets, only_after), (targets, only_before) = present(a, a.against), present(a, a.rev)
        if nowhere := [t for t in only_after if t in only_before]:
            stop(2, f"--tests {' '.join(nowhere)}: on neither version")
    before = suite(a, a.against, old_targets)[0] if a.against else None
    rec, d = suite(a, a.rev, targets)
    new = []
    for t in a.new:  # a file or a parametrized test stands for the ids under it
        ids = [x for x in rec["tests"] if x == t or x.startswith((t + "::", t + "["))]
        if not ids:
            stop(2, f"--new {t}: no such test in the result on {a.rev} ({rec['file']})")
        new += [x for x in ids if x not in new and "::" in x]
    if all(set(x["tests"].values()) == {"error"} for x in (before, rec) if x):
        stop(4, f"no test could be imported; see {rec['logs'][0]}")
    out = {k: rec[k] for k in ("rev", "counts", "hung", "killed", "complete", "kept", "seconds", "file")}
    bad, cut_sample = False, None
    if before:
        ids = sorted(set(before["tests"]) | set(rec["tests"]))
        out["against"] = {k: before[k] for k in ("rev", "counts", "hung", "killed", "complete", "kept", "seconds")}
        out["only_after"], out["only_before"] = only_after, only_before
        out["error_on_both"] = [t for t in ids if before["tests"].get(t) == rec["tests"].get(t) == "error"]
        out["changed"] = [
            f"{t}: {before['tests'].get(t, 'absent')} -> {rec['tests'].get(t, 'absent')}"
            for t in ids
            if before["tests"].get(t) != rec["tests"].get(t)
        ]
        bad = any(not c.endswith("absent -> passed") for c in out["changed"])
    if a.sample or new:
        pool = sorted(t for t, o in rec["tests"].items() if o not in ("hung", "killed") and t not in new and "::" in t)
        pick = random.Random().sample(pool, min(a.sample, len(pool))) + new  # noqa: S311  # no secret
        stem = CACHE / "suites" / f"sample-{os.getpid()}"
        with acquire_slot("suite.py"):
            parts = run_groups(
                d,
                a,
                shlex.split(a.args),
                split_groups(pick, a.split, whole_files=False) if a.split else [pick],
                stem,
                a.jobs if a.split else 1,
            )
        got, how = {t: o for p in parts for t, o in p[1].items()}, next((p[4] for p in parts if p[4]), None)
        if how:  # it stopped early: the tests it did not reach say nothing
            where = next(p[2] for p in parts if p[4]) or "its start"
            cut_sample = f"the sample was {how} in {where}: {sum(t not in got for t in pick)} of {len(pick)} tests did not run"
            pick = [t for t in pick if t in got]
        out["sample"] = {
            "tests": len(pick),
            "logs": [str(p[0]) for p in parts],
            "stopped": how,
            "disagree": [
                f"{t}: kept {rec['tests'].get(t, 'absent')}, now {got.get(t, 'absent')}"
                for t in pick
                if rec["tests"].get(t) != got.get(t)
            ],
        }
        bad = bad or bool(out["sample"]["disagree"])
    print(json.dumps(out, ensure_ascii=False))
    cut = [x["rev"] for x in (before, rec) if x and not x["complete"]]
    if cut:
        print(
            f"suite.py: the suite did not reach its end on {', '.join(cut)}: tests after the one in `hung` or `killed` are "
            'missing. Leave that one out (--args="-q --continue-on-collection-errors --deselect ID"), or give every test its '
            "own process (--split test), and run again"
            + (f". `killed`: {MEMORY}" if any(x and x["killed"] for x in (before, rec)) else ""),
            file=sys.stderr,
        )
    if cut_sample:
        print(f"suite.py: {cut_sample}" + (f": {MEMORY}" if out["sample"]["stopped"] == "killed" else ""), file=sys.stderr)
    return 1 if bad else 3 if cut or cut_sample else 0


if __name__ == "__main__":
    sys.exit(main())

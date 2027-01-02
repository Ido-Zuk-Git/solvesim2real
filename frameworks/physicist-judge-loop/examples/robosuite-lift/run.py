#!/usr/bin/env python3
"""Run the workspace's scene for one seed, on the current version of the simulator (or any other).

EXAMPLE, not part of the framework's core: the run command the first role wrote for one simulation (robosuite Lift on
MuJoCo), the only one run so far.  It runs in place (pjl/examples/robosuite-lift/run.py) or copied to sim/tools/.

    run.py --seed N --out DIR [--base B] [--diff FILE] [--hold SECONDS] [--no-log] [--case-dir PATH]
    run.py --clone DIR [--base B]
    run.py --python | --upstream

The pinned version is sim/version.json in the workspace (the directory that contains pjl/), written by the Uplift
(pjl/uplift.md); $PJL_VERSION names another such file (the Uplift uses it for the old and the new version).  Fields:
repo, branch, commit (the pinned commit), commit_date, engine_version, python, clone, baseline (paths relative to the
workspace, or absolute), and optionally package (the simulator's import name, default "robosuite") and engine (the
engine's import name, default "mujoco").  Without that file every mode fails (exit 7): run the uplift first; there
is no fallback.  A relative `python` is taken relative to the workspace WITHOUT following symlinks (a venv's
bin/python is a symlink to the base interpreter; following it would lose the venv's packages).
Version run: B (--base, a diff against the pinned commit; default pjl/current.diff; the literal
"none", or a missing / empty / whitespace-only file, means the pinned commit) is applied first, then FILE (--diff,
made against B) on top.  Parent (any python3): exports the pinned commit of the clone (cached under $PJL_TMP, default
sim/.exports in the workspace, as <package>-<c>-<kb>-<kd>: c = first 12 hex of the commit, kb = first 16 hex of
sha256(B) or "pinned", kd = first 16 of sha256(FILE) or "nodiff"), applies B and FILE (each checked with
`git apply --check` first),
waits for a free slot (at most $PJL_SLOTS, default 1, heavy jobs of run.py/video.py run at once machine-wide: flock on
$PJL_SLOT_DIR/slot_<i>.lock, default <system temp directory>/pjl-slots, released when the tool exits), then
re-executes itself with the
version's python, passing --base on, under pjl/capped.sh (cap $PJL_CAP_SIM, default 4G) with PYTHONPATH,
SIM_ROOT_<PACKAGE> and PJL_SIM_ROOT pointing at the export.  Refuses to start if MemAvailable < $PJL_MIN_FREE_MB
(default 4096).  Child: checks the simulator package came from the export and the engine is the version's
engine_version, runs the episode (with the full state log by default), writes DIR/run.json (fields include commit,
base, base_sha256, export, state_hash, matches_baseline = same state hash as the version's baseline file for this seed
(null if it has none), scene_metrics = the scalar results the scene returned (e.g. cube_height_mm); wall_s = wall time
of the capped simulation process, peak_rss_mb = its peak resident set size in MB, both measured by the parent) and
prints it as one JSON line.
DIR: run.json, log/seed_XXXX.{npz,json,mjb.gz} (unless --no-log).  Edits in the clone's working tree are NOT used unless
you pass them as --diff.  --case-dir: dir holding the scene's run.py (default: the only directory under cases/ next to
pjl/; give it explicitly when there are several).
--clone DIR: no run; makes your own clone of the simulator at the base: `git clone --shared` of the reference,
detached at the pinned commit (tag pjl-pinned), B applied and committed (tag pjl-base; an empty commit if B is none).
DIR must not exist or be empty.  Takes no slot and no memory cap.  Prints {clone, pinned, base, base_sha256}.
--python: prints the version's interpreter (absolute path), e.g. PY=$(python3 sim/tools/run.py --python).
--upstream: `git ls-remote` of the version's repo and branch; prints {repo, branch, pinned, upstream, moved} (moved =
the upstream head is not the pinned commit: the Uplift must run before the next round).
Exit codes: 0 ok; 2 bad arguments (or --clone DIR not empty); 3 the simulator package not imported from the export; 4
the base or the diff does not apply; 5 git/tar failure; 6 less than $PJL_MIN_FREE_MB available; 7 no valid
sim/version.json (run the uplift); 137 or -9 killed by the memory cap; 1 other error (also: the interpreter's engine
is not engine_version).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import resource
import shutil
import sys
import time
from functools import partial
from pathlib import Path
from types import SimpleNamespace


def find_pjl(here: Path) -> Path:
    """The workspace's framework folder (capped.sh, lib/common.py): the nearest ancestor that is it or holds it as pjl/.
    Works both in place (pjl/examples/robosuite-lift/) and copied into the workspace (sim/tools/)."""
    for p in here.parents:
        for c in (p, p / "pjl"):
            if (c / "capped.sh").is_file() and (c / "lib" / "common.py").is_file():
                return c
    raise SystemExit(f"{here}: no framework folder (capped.sh, lib/common.py) above this directory")


HERE = Path(__file__).resolve().parent  # this example's folder: lib/ (rlr_log.py, rlr_sheets.py), video.py
PJL = find_pjl(HERE)  # the framework folder: capped.sh, lib/common.py, current.diff
WS = PJL.parent  # the workspace: the directory that contains pjl/ and sim/
LIB = PJL / "lib"  # the framework's helper module common.py
MARKER = ".pjl_export_complete"
MANIFEST = ".pjl_export_files"
FIELDS = ("repo", "branch", "commit", "commit_date", "engine_version", "python", "clone", "baseline")


class VersionError(Exception):
    code = 7


def ws_path(p, base: Path = WS) -> Path:
    """An absolute path for a version-file entry: absolute entries as given, relative ones joined to the workspace.
    Symlinks are NOT followed (os.path.abspath only normalises '..'): a venv's bin/python is a symlink to the base
    interpreter, and resolving it would run the base interpreter without the venv's packages."""
    p = Path(p)
    return p if p.is_absolute() else Path(os.path.abspath(base / p))


def version() -> dict:
    """The pinned version: sim/version.json (or $PJL_VERSION), paths taken relative to the workspace.
    Raises VersionError (exit 7) if the file is absent or incomplete: there is no fallback to another version."""
    f = Path(os.environ.get("PJL_VERSION") or WS / "sim" / "version.json")
    f = f if f.is_absolute() else Path.cwd() / f
    if not f.is_file():
        raise VersionError(
            f"{f} not found: this workspace has no pinned simulator version. Run the uplift first "
            f"(python3 pjl/launch.py uplift; see pjl/uplift.md). No older version is used instead."
        )
    try:
        v = json.loads(f.read_text())
    except ValueError as e:
        raise VersionError(f"{f}: not valid JSON ({e}); re-run the uplift") from e
    missing = [k for k in FIELDS if not v.get(k)]
    if missing:
        raise VersionError(f"{f}: missing fields {missing}; re-run the uplift")
    for k in ("python", "clone", "baseline"):
        v[k] = ws_path(v[k])
    v.setdefault("package", "robosuite")
    v.setdefault("engine", "mujoco")
    if not v["python"].exists():
        raise VersionError(f"{f}: interpreter {v['python']} not found; re-run the uplift")
    if not (v["clone"] / ".git").exists():
        raise VersionError(f"{f}: no git clone at {v['clone']}; re-run the uplift")
    v["file"] = f
    return v


def load(name: str, path: Path):
    """Import a file under a private module name (lib/common.py and the scene's common.py share a name)."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = spec.loader and importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def acquire_slot(tool: str):
    """One of the machine-wide slots for a heavy job: the framework's helper (lib/common.py, acquire_slot)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("pjl_loop_common_slot", PJL / "lib" / "common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.acquire_slot(tool)


def read_diff(spec) -> Path | None:
    """--base value -> path of a non-blank diff, or None (the pinned commit). None -> default pjl/current.diff."""
    if spec is None:
        p = PJL / "current.diff"
    elif str(spec) == "none":
        return None
    else:
        p = Path(spec).resolve()
    try:
        return p if p.is_file() and p.read_text(encoding="utf-8", errors="replace").strip() else None
    except OSError:
        return None


def default_case_dir() -> Path | None:
    """The only scene directory under cases/ (one with a run.py), or None if there are none or several."""
    found = sorted(p for p in (WS / "cases").glob("*/run.py")) if (WS / "cases").is_dir() else []
    return found[0].parent if len(found) == 1 else None


def apply_diff(lc, root: Path, diff: Path, what: str, commit: str, with_base: bool = False) -> None:
    """git apply --check, then apply, inside root; exit code 4 naming `what` ("base" or "diff") if it fails."""
    # Stop git from walking up to an enclosing workspace repository when root (an export with no .git) sits inside one.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE")}
    env["GIT_CEILING_DIRECTORIES"] = str(root.resolve().parent)
    for args in (["--check"], []):  # check first, then apply; fail loudly with git's message
        r = lc.run_plain(["git", "apply", "--whitespace=nowarn", *args, str(diff)], cwd=root, env=env, check=False)
        if r.returncode != 0:
            raise lc.LoopError(
                f"{what} {diff} does not apply to the simulator at {commit[:12]}"
                f"{' (with the base applied)' if with_base else ''}:\n{r.stderr.strip()}",
                4,
            )


def pinned(lc, v) -> str:
    """The version's commit, checked to exist in its clone."""
    c = lc.git("rev-parse", "--verify", "-q", v["commit"] + "^{commit}", cwd=v["clone"], check=False)
    if not c:
        raise lc.LoopError(f"commit {v['commit']} is not in {v['clone']} (fetch it; the Uplift does)", 5)
    return c


def export_root() -> Path:
    """Cache directory for exported simulator trees: $PJL_TMP if set, else sim/.exports inside the workspace."""
    return Path(os.environ.get("PJL_TMP") or WS / "sim" / ".exports")


def _safe_rmtree(path: Path) -> None:
    """Remove a directory tree without chmod-ing regular files (which would unseal hard-linked exports)."""
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink() or path.is_file():
        with contextlib.suppress(OSError):
            path.unlink()
        return
    for root, dirs, files in os.walk(path, topdown=False):
        rpath = Path(root)
        with contextlib.suppress(OSError):
            if not (rpath.stat().st_mode & 0o200):
                rpath.chmod(rpath.stat().st_mode | 0o700)
        for name in files:
            with contextlib.suppress(OSError):
                (rpath / name).unlink()
        for name in dirs:
            dpath = rpath / name
            with contextlib.suppress(OSError):
                if dpath.is_symlink():
                    dpath.unlink()
                else:
                    dpath.rmdir()
    with contextlib.suppress(OSError):
        path.rmdir()


def _write_manifest(root: Path) -> None:
    """Record every exported file and its mode flag (L=symlink, R=read-only, W=writable) in a read-only manifest."""
    entries: list[str] = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        rpath = Path(dirpath)
        for name in sorted(files):
            if rpath == root and name in (MARKER, MANIFEST):
                continue
            fpath = rpath / name
            rel = fpath.relative_to(root).as_posix()
            if fpath.is_symlink():
                flag = "L"
            elif fpath.stat().st_mode & 0o222:
                flag = "W"
            else:
                flag = "R"
            entries.append(f"{flag}\t{rel}")
    mf = root / MANIFEST
    mf.write_text("\n".join(entries) + ("\n" if entries else ""), encoding="utf-8")
    mf.chmod(0o444)


def _manifest_entries(root: Path) -> list[tuple[str, str]] | None:
    """Read the exported file manifest as (flag, relpath) pairs, or None if missing/malformed."""
    mf = root / MANIFEST
    if not mf.is_file():
        return None
    try:
        out: list[tuple[str, str]] = []
        for line in mf.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            flag, sep, rel = line.partition("\t")
            if not sep or flag not in ("L", "R", "W") or not rel:
                return None
            out.append((flag, rel))
        return out
    except OSError:
        return None


def _export_ok(dest: Path, commit: str, *, require_sealed: bool) -> bool:
    """True if dest is a complete, untampered cached export for commit."""
    marker = dest / MARKER
    if not marker.is_file():
        return False
    try:
        if marker.read_text(encoding="utf-8", errors="replace").strip() != commit:
            return False
        if marker.stat().st_mode & 0o222:
            return False
    except OSError:
        return False
    entries = _manifest_entries(dest)
    if not entries:
        return False
    for flag, rel in entries:
        fpath = dest / rel
        try:
            st = fpath.lstat()
        except OSError:
            return False
        if flag == "L":
            continue
        if require_sealed and flag != "R":
            return False
        if flag == "R" and (st.st_mode & 0o222):
            return False
    return True


def _quarantine_export(dest: Path) -> None:
    """Atomically move aside a corrupt cached export and delete it without unsealing hard links."""
    stale = dest.parent / f".stale-{dest.name}-{os.getpid()}-{time.monotonic_ns()}"
    try:
        dest.rename(stale)
    except OSError:
        _safe_rmtree(dest)
        return
    _safe_rmtree(stale)


def get_export(v, base: Path | None, diff: Path | None) -> Path:
    """Cached export of the pinned commit with base, then diff, applied. Returns the dir."""
    lc = load("pjl_loop_common", LIB / "common.py")
    kb = lc.sha256_file(base)[:16] if base else "pinned"
    kd = lc.sha256_file(diff)[:16] if diff else "nodiff"
    dest = export_root() / f"{v['package']}-{v['commit'][:12]}-{kb}-{kd}"
    is_plain = base is None and diff is None
    if dest.exists():
        if _export_ok(dest, v["commit"], require_sealed=is_plain):
            return dest
        _quarantine_export(dest)
    commit = pinned(lc, v)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".tmp-{dest.name}-{os.getpid()}"
    _safe_rmtree(tmp)
    try:
        if not is_plain:
            # Hard-link only the manifest's commit files from the verified sealed plain export: a full copy per diff
            # fills the disk, git apply replaces files rather than editing in place, and untracked build artifacts
            # written into plain are skipped without ever skipping commit files.
            plain = get_export(v, None, None)
            allowed = {rel for _, rel in (_manifest_entries(plain) or [])}

            def link(src, dst) -> None:
                rel = Path(src).relative_to(plain).as_posix()
                if rel in allowed:
                    dst_p = Path(dst)
                    with contextlib.suppress(FileNotFoundError):
                        dst_p.unlink()
                    os.link(src, dst_p)

            shutil.copytree(
                plain,
                tmp,
                symlinks=True,
                copy_function=link,
                ignore=shutil.ignore_patterns(MARKER, MANIFEST, "__pycache__"),
            )
        else:
            lc.export_repo(v["clone"], commit, tmp)
            for p in tmp.rglob("*"):  # read-only: a write into one export would change them all
                if p.is_file() and not p.is_symlink():
                    p.chmod(p.stat().st_mode & ~0o222)
        for what, d in (("base", base), ("diff", diff)):
            if d:
                apply_diff(lc, tmp, d, what, commit, with_base=what == "diff" and base is not None)
        if not is_plain:
            # Seal files newly written by git apply (st_nlink == 1) read-only so tampering with any file is caught.
            for p in tmp.rglob("*"):
                if p.is_file() and not p.is_symlink():
                    st = p.stat()
                    if st.st_mode & 0o222:
                        p.chmod(st.st_mode & ~0o222)
        _write_manifest(tmp)
        (tmp / MARKER).write_text(commit + "\n")
        (tmp / MARKER).chmod(0o444)
        try:
            Path(tmp).rename(dest)
        except OSError:  # a concurrent run completed the same export first: use theirs if healthy
            if not _export_ok(dest, commit, require_sealed=is_plain):
                raise
    finally:
        _safe_rmtree(tmp)
    return dest


def clone(a, v) -> int:
    """--clone DIR: own clone of the reference at the base (tags pjl-pinned, pjl-base)."""
    lc = load("pjl_loop_common", LIB / "common.py")
    pin = pinned(lc, v)
    d = a.clone
    if d.exists() and (not d.is_dir() or any(d.iterdir())):
        raise lc.LoopError(f"--clone {d}: exists and is not empty", 2)
    d.parent.mkdir(parents=True, exist_ok=True)
    try:
        lc.git("clone", "-q", "--shared", str(v["clone"]), str(d), cwd=d.parent)
        lc.git("-C", str(d), "checkout", "-q", "--detach", pin, cwd=d)
        lc.git("-C", str(d), "tag", "pjl-pinned", cwd=d)
        if a.base:
            r = lc.run_plain(["git", "-C", str(d), "apply", "--whitespace=nowarn", "--index", str(a.base)], check=False)
            if r.returncode != 0:
                raise lc.LoopError(f"base {a.base} does not apply to the simulator at {pin[:12]}:\n{r.stderr.strip()}", 4)
        lc.git(
            "-C",
            str(d),
            "-c",
            "user.name=pjl",
            "-c",
            "user.email=pjl@localhost",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "pjl base",
            cwd=d,
        )
        lc.git("-C", str(d), "tag", "pjl-base", cwd=d)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)  # never leave a half-made clone behind
        raise
    print(
        json.dumps(
            {
                "clone": str(d),
                "pinned": pin,
                "base": str(a.base) if a.base else None,
                "base_sha256": lc.sha256_file(a.base) if a.base else None,
            },
            sort_keys=True,
        )
    )
    return 0


def upstream(v) -> int:
    """--upstream: has the upstream branch moved past the pinned commit?"""
    lc = load("pjl_loop_common", LIB / "common.py")
    out = lc.git("ls-remote", v["repo"], f"refs/heads/{v['branch']}", cwd=WS)
    head = out.split()[0] if out else None
    if not head:
        raise lc.LoopError(f"git ls-remote {v['repo']} refs/heads/{v['branch']}: no such branch", 5)
    print(
        json.dumps(
            {"repo": v["repo"], "branch": v["branch"], "pinned": v["commit"], "upstream": head, "moved": head != v["commit"]},
            sort_keys=True,
        )
    )
    return 0


def parent(a, v) -> int:
    lc = load("pjl_loop_common", LIB / "common.py")
    export = get_export(v, a.base, a.diff)
    a.out.mkdir(parents=True, exist_ok=True)
    root_var = "SIM_ROOT_" + "".join(c if c.isalnum() else "_" for c in v["package"]).upper()
    env = dict(
        os.environ,
        PJL_CHILD="1",
        PJL_VERSION=str(v["file"]),
        PJL_SIM_ROOT=str(export),
        MUJOCO_GL="disabled",
        PYTHONHASHSEED="0",
        PYTHONPATH=os.pathsep.join([str(export)] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])),
    )
    env[root_var] = str(export)
    cmd = [
        str(v["python"]),
        "-W",
        "ignore",
        str(Path(__file__).resolve()),
        "--seed",
        str(a.seed),
        "--out",
        str(a.out),
        "--case-dir",
        str(a.case_dir),
        "--base",
        str(a.base) if a.base else "none",
    ]
    cmd += ["--diff", str(a.diff)] if a.diff else []
    cmd += ["--hold", str(a.hold)] if a.hold is not None else []
    cmd += ["--no-log"] if a.no_log else []
    lc.require_memory()  # refuse early; run_capped checks again after the wait
    slot = acquire_slot("run.py")  # held until this process exits  # noqa: F841
    cap = lc.cap_sim()
    t0 = time.monotonic()
    r = lc.run_capped(cmd, env=env, cap=cap)  # systemd-run scope
    wall_s = time.monotonic() - t0
    # capped.sh and systemd-run --scope exec into the interpreter (one pid), so the only waited children of this process are
    # that simulation process and the few small git/tar processes of get_export; ru_maxrss of RUSAGE_CHILDREN is the largest of
    # them (a maximum, not a sum), i.e. the simulation's peak resident set (kB on Linux, bytes on macOS).
    peak_mb = round(
        resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024), 1
    )
    sys.stderr.write(r.stderr)
    out = r.stdout
    if r.returncode == 0:  # add wall_s / peak_rss_mb to run.json and keep stdout strictly one JSON line
        try:
            rj = a.out / "run.json"
            d = json.loads(rj.read_text())
            d.update(wall_s=round(wall_s, 2), peak_rss_mb=peak_mb)
            rj.write_text(json.dumps(d, indent=1, sort_keys=True))
            lines = out.splitlines()
            json_idx = max((i for i, line in enumerate(lines) if line.startswith("{")), default=None)
            for i, line in enumerate(lines):
                if i != json_idx:
                    sys.stderr.write(line + "\n")
            sys.stdout.write(json.dumps(d, sort_keys=True) + "\n")
        except (OSError, ValueError):
            print("run.py: WARNING could not add wall_s / peak_rss_mb to run.json", file=sys.stderr)
            sys.stdout.write(out)
    else:
        if out:
            sys.stderr.write(out)
        print(f"run.py: child failed with exit code {r.returncode} (137/-9 = killed by the {cap} memory cap)", file=sys.stderr)
    return r.returncode


@contextlib.contextmanager
def _stdout_to_stderr():
    """Route library/framework messages on Python stdout and OS fd 1 to stderr so stdout stays strictly one JSON line."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved_fd = None
    try:
        out_fd = sys.stdout.fileno()
        err_fd = sys.stderr.fileno()
        if out_fd == 1 and err_fd != out_fd:
            saved_fd = os.dup(out_fd)
            os.dup2(err_fd, out_fd)
    except (AttributeError, OSError, ValueError):
        saved_fd = None
    try:
        with contextlib.redirect_stdout(sys.stderr):
            yield
    finally:
        sys.stderr.flush()
        if saved_fd is not None:
            try:
                os.dup2(saved_fd, 1)
            finally:
                os.close(saved_fd)


def _scalar(x) -> bool:
    return isinstance(x, (bool, int, float, str)) or x is None


def child(a, v) -> int:
    export = Path(os.environ["PJL_SIM_ROOT"]).resolve()
    with _stdout_to_stderr():
        try:
            sim = importlib.import_module(v["package"])
        except ImportError:
            sys.exit(f"run.py: {v['package']} cannot be imported (wrong interpreter / PYTHONPATH?)")
        sim_file = str(Path(sim.__file__).resolve())
        if not sim_file.startswith(str(export) + os.sep):  # a patched simulator must really be the one that runs
            print(f"run.py: {v['package']} imported from {sim_file}, not from the export {export}", file=sys.stderr)
            sys.exit(3)
        engine = importlib.import_module(v["engine"])
        if engine.__version__ != v["engine_version"]:
            print(
                f"run.py: {v['engine']} {engine.__version__} in {sys.executable}, but {v['file']} pins {v['engine_version']}",
                file=sys.stderr,
            )
            sys.exit(1)
        rl = load("pjl_rlr_log", HERE / "lib" / "rlr_log.py")
        case_mod = rl.load_case_module(a.case_dir / "run.py")  # puts case_dir first on sys.path (its `common`)
        shim = SimpleNamespace(
            __file__=case_mod.__file__,  # run_and_log calls run_episode(seed, on_step=, model_hook=)
            run_episode=partial(case_mod.run_episode, **({"hold_seconds": a.hold} if a.hold is not None else {})),
        )
        t0 = time.monotonic()
        logs = None
        if a.no_log:
            res = shim.run_episode(a.seed)
        else:
            _, meta = rl.run_and_log(shim, a.seed, a.out, case_path=a.case_dir / "run.py")
            res = meta["run_result"]
            npz, js, mjb = rl.log_paths(a.out, a.seed)
            logs = {"npz": str(npz), "json": str(js), "mjb_gz": str(mjb) + ".gz", "log_digest": meta["log_digest"]}
        wall = time.monotonic() - t0
    if sim_file != str(Path(res.get("sim_file") or sim_file).resolve()):
        print(f"run.py: WARNING scene reported sim_file {res.get('sim_file')} != {sim_file}", file=sys.stderr)
    ref = json.loads(v["baseline"].read_text()).get(str(a.seed)) if v["baseline"].is_file() else None
    out = {
        "seed": a.seed,
        "commit": v["commit"],
        "version_file": str(v["file"]),
        "base": str(a.base) if a.base else None,
        "base_sha256": hashlib.sha256(a.base.read_bytes()).hexdigest() if a.base else None,
        "diff": str(a.diff) if a.diff else None,
        "diff_sha256": hashlib.sha256(a.diff.read_bytes()).hexdigest() if a.diff else None,
        "export": str(export),
        "sim_package": v["package"],
        "sim_file": sim_file,
        "engine": v["engine"],
        "engine_version": engine.__version__,
        "state_hash": res["state_hash"],
        "baseline_state_hash": ref,
        "matches_baseline": None if ref is None else res["state_hash"] == ref,
        "model_hash_matches_recording": (res.get("fidelity") or {}).get("model_hash_matches_recording"),
        "hold_seconds": res.get("hold_seconds"),
        "cube_height_mm": res.get("cube_height_mm"),
        "scene_metrics": {k: x for k, x in res.items() if _scalar(x) and k not in ("state_hash", "sim_file")},
        "wall_seconds": wall,
        "logs": logs,
        "run_json": str(a.out / "run.json"),
    }
    (a.out / "run.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps(out, sort_keys=True))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("\n\n", 1)[1],
    )
    ap.add_argument("--seed", type=int, help="seed (required unless --clone); the scene's SCENE.md says which exist")
    ap.add_argument("--out", type=Path, help="output dir (run.json, log/) (required unless --clone)")
    ap.add_argument(
        "--base",
        help="the version to run: a diff against the pinned commit, or 'none' for the pinned commit "
        "(default pjl/current.diff; a missing, empty or blank file means none)",
    )
    ap.add_argument(
        "--clone",
        type=Path,
        metavar="DIR",
        help="make your own clone of the simulator at the base in DIR (tags pjl-pinned, pjl-base) and exit; no run",
    )
    ap.add_argument(
        "--diff",
        type=Path,
        help="git diff made against the base, applied on top of it (paths relative to the simulator repo root)",
    )
    ap.add_argument("--hold", type=float, help="hold seconds after the replay (default: the scene's own)")
    ap.add_argument("--no-log", action="store_true", help="skip the full state log; just run and time")
    ap.add_argument(
        "--case-dir",
        type=Path,
        help="dir with the scene's run.py (default: the only directory under cases/ next to pjl/ that holds a run.py)",
    )
    ap.add_argument("--python", action="store_true", help="print the version's interpreter and exit")
    ap.add_argument("--upstream", action="store_true", help="compare the pinned commit with the upstream head and exit")
    a = ap.parse_args(argv)
    try:
        v = version()
    except VersionError as e:
        print(f"run.py: {e}", file=sys.stderr)
        return e.code
    if a.python or a.upstream:
        if a.seed is not None or a.out or a.diff or a.clone or a.base or (a.python and a.upstream):
            ap.error("--python and --upstream take no other option")
        if a.python:
            print(v["python"])
            return 0
        try:
            return upstream(v)
        except Exception as e:
            print(f"run.py: {type(e).__name__}: {e}", file=sys.stderr)
            return getattr(e, "code", 1)
    a.base = read_diff(a.base)
    if a.clone:
        a.clone = a.clone.resolve()
        if a.seed is not None or a.out or a.diff:
            ap.error("--clone takes only --base")
    elif a.seed is None or a.out is None:
        ap.error("--seed and --out are required (unless --clone)")
    else:
        a.out = a.out.resolve()
    if a.diff:
        a.diff = a.diff.resolve()
        if not a.diff.is_file():
            ap.error(f"--diff {a.diff}: no such file")
    if not a.clone:
        a.case_dir = a.case_dir or default_case_dir()
        if a.case_dir is None:
            ap.error("--case-dir is required: cases/ holds no scene directory with a run.py, or several")
        a.case_dir = a.case_dir.resolve()
        if not (a.case_dir / "run.py").is_file():
            ap.error(f"--case-dir {a.case_dir}: no run.py there")
    try:
        if a.clone:
            return clone(a, v)
        return child(a, v) if os.environ.get("PJL_CHILD") == "1" else parent(a, v)
    except Exception as e:  # LoopError from lib/common.py or anything else: one clear line, no traceback
        if os.environ.get("PJL_DEBUG"):
            raise
        print(f"run.py: {type(e).__name__}: {e}", file=sys.stderr)
        return getattr(e, "code", 1)


if __name__ == "__main__":
    sys.exit(main())

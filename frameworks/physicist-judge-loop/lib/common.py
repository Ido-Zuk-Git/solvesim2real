"""Shared helpers for the PJL tools and for the scene commands a workspace writes: git, hashing, memory checks, capped
subprocesses.

Memory settings (environment variables, read at call time; see pjl/README.md, "Requirements", memory settings):
  PJL_MIN_FREE_MB   refuse to start a heavy job when available memory (memfree_mb) is below this (default 4096)
  PJL_CAP_SIM       memory cap of one simulation or video process started by the scene commands (default 4G)
  PJL_CAP_RENDER    memory cap of render.py's headless browser (default 2G)
  PJL_CAP_MAX, PJL_CAP_MODE: see capped.sh
"""

from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, TextIO

PJL_DIR = Path(__file__).resolve().parent.parent  # the framework folder (pjl/)
CAPPED = PJL_DIR / "capped.sh"


def min_free_mb() -> int:
    return int(os.environ.get("PJL_MIN_FREE_MB") or 4096)


def cap_sim() -> str:
    return os.environ.get("PJL_CAP_SIM") or "4G"


def cap_render() -> str:
    return os.environ.get("PJL_CAP_RENDER") or "2G"


class LoopError(Exception):
    """A refusal or failure with an exit code (see README)."""

    def __init__(self, msg: str, code: int = 1) -> None:
        super().__init__(msg)
        self.code = code


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def cgroup_free_mb(root: str | Path = "/sys/fs/cgroup", me: str | Path = "/proc/self/cgroup") -> int | None:
    """What the memory limits on this process still allow, in MB (a container's, a service's, a capped session's): the
    smallest over its control group and all groups above it, with the file cache the kernel can drop counted as free.
    None without a limit.  Versions 1 and 2 of the kernel's interface."""

    def number(f: Path) -> int | None:
        try:
            return int(f.read_text())
        except (OSError, ValueError):  # no such file, or `max`: no limit
            return None

    try:
        lines = [x.split(":", 2) for x in Path(me).read_text().splitlines()]
    except OSError:
        return None
    free = []
    for _, kinds, path in (x for x in lines if len(x) == 3):
        if kinds == "":
            top, names = Path(root), ("memory.max", "memory.current", "inactive_file")
        elif "memory" in kinds.split(","):
            top, names = Path(root) / "memory", ("memory.limit_in_bytes", "memory.usage_in_bytes", "total_inactive_file")
        else:
            continue
        d = top / path.strip("/")  # in a container this path can be the host's: then only the top exists
        for g in (d, *(p for p in d.parents if p == top or top in p.parents)):
            limit, used = number(g / names[0]), number(g / names[1])
            if limit is None or used is None:
                continue
            try:
                stat = dict(x.split() for x in (g / "memory.stat").read_text().splitlines())
            except (OSError, ValueError):
                stat = {}
            free.append(max(0, limit - used + int(stat.get(names[2], 0))) // (1024 * 1024))
    return min(free, default=None)


def memfree_mb() -> int:
    """Available memory in MB: on Linux MemAvailable of /proc/meminfo, or less when a control group limits this process
    (cgroup_free_mb); on macOS (no /proc) the free, inactive and speculative pages of `vm_stat`, the memory the system can
    hand out without swapping."""
    try:
        for line in open("/proc/meminfo"):  # noqa: PTH123, SIM115  # a test replaces open(); read once
            if line.startswith("MemAvailable:"):
                free, limit = int(line.split()[1]) // 1024, cgroup_free_mb()
                return free if limit is None else min(free, limit)
        return 0
    except FileNotFoundError:
        pass
    out = subprocess.run(["vm_stat"], text=True, capture_output=True, check=True).stdout
    page = int(out.split("page size of", 1)[1].split()[0])
    pages = {
        k.strip(): int(v.strip().rstrip(".")) for k, v in (line.split(":", 1) for line in out.splitlines()[1:] if ":" in line)
    }
    free = sum(pages.get(k, 0) for k in ("Pages free", "Pages inactive", "Pages speculative"))
    return free * page // (1024 * 1024)


def require_memory(min_mb: int | None = None) -> None:
    min_mb = min_free_mb() if min_mb is None else min_mb
    free = memfree_mb()
    if free < min_mb:
        raise LoopError(f"only {free} MB available (< {min_mb} MB, $PJL_MIN_FREE_MB): refusing to start a heavy job", 6)


def held_back() -> bool:
    """macOS only: is this process kept at background priority, where a run takes 10 to 40 times longer?  It can befall
    every job of an agent that a desktop app started."""
    if str(sys.platform) != "darwin":
        return False
    try:
        r = subprocess.run(["/bin/ps", "-o", "pri=", "-p", str(os.getpid())], text=True, capture_output=True, check=False)
        return int(r.stdout) <= 4  # 31 is normal
    except (OSError, ValueError):
        return False


HELD_BACK = (
    'macOS runs this job at background priority: 10 to 40 times slower than normal (README, "Requirements"); start the '
    "agents from a terminal window, or wait until it ends"
)


def _open_lock(lock: Path, repair: bool) -> int:
    """Open a slot's lock file for every user of the machine.  Its mode is set only when this call made the file, or with
    repair when it is the user's own.  Never through a link: in a folder others can write to, it may lead anywhere."""
    flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK  # O_NONBLOCK: do not wait on a planted FIFO
    while True:
        made = False
        try:
            fd = os.open(lock, flags)  # first without O_CREAT: in a sticky folder Linux refuses it on another user's file
        except FileNotFoundError:
            try:
                fd, made = os.open(lock, flags | os.O_CREAT | os.O_EXCL, 0o666), True
            except FileExistsError:
                continue  # another process made it meanwhile
        except OSError as e:
            if e.errno in (errno.ELOOP, errno.ENXIO):
                raise LoopError(f"{lock} is not a regular file: remove it", 2) from None
            raise
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            os.close(fd)
            raise LoopError(f"{lock} is not a regular file: remove it", 2)
        if made or (repair and st.st_uid == os.geteuid() and st.st_nlink == 1):
            with contextlib.suppress(OSError):  # a file system without modes
                os.fchmod(fd, 0o666)
        return fd


def _slot_dir() -> tuple[Path, bool]:
    """-> (the folder of the slot locks, whether it is the default one).  A folder made here, and the user's own default one,
    is shared like /tmp (01777, whatever the umask); an existing $PJL_SLOT_DIR keeps the mode its owner chose."""
    chosen = os.environ.get("PJL_SLOT_DIR")
    d = Path(chosen or Path(tempfile.gettempdir()) / "pjl-slots")
    try:
        d.mkdir()
        made = True
    except FileExistsError:
        made = False
    st = os.lstat(d)
    if made or (not chosen and stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid()):
        with contextlib.suppress(OSError):
            d.chmod(0o1777)  # every user of the machine takes its locks here
    return d, not chosen


def acquire_slot(tool: str) -> TextIO:
    """Take one of $PJL_SLOTS (default 1) machine-wide slots for a heavy job: exclusive non-blocking flock on
    $PJL_SLOT_DIR/slot_<i>.lock (default <system temp directory>/pjl-slots), polling every 2 s.  Returns the open file:
    keep it until the heavy part is done (the OS drops the lock when the process dies).  For the scene commands."""
    import fcntl

    d, default = _slot_dir()

    def opener(lock: str, _flags: int) -> int:
        return _open_lock(Path(lock), repair=default)

    n, t0, said = max(1, int(os.environ.get("PJL_SLOTS") or 1)), time.monotonic(), False
    if held_back():
        print(f"{tool}: warning: {HELD_BACK}", file=sys.stderr, flush=True)
    while True:
        for i in range(n):
            # returned open: closing it drops the lock
            f = open(d / f"slot_{i}.lock", "a", opener=opener)  # noqa: SIM115  # Path.open takes no opener
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.close()
                continue
            if said:
                print(f"{tool}: got slot {i} after waiting {time.monotonic() - t0:.0f} s", file=sys.stderr, flush=True)
            return f
        if not said:
            print(f"{tool}: all {n} slots busy, waiting for one (polling every 2 s)", file=sys.stderr, flush=True)
            said = True
        time.sleep(2)


def read_json(p: Path) -> dict[str, Any]:
    d: dict[str, Any] = json.loads(Path(p).read_text())
    return d


def run_capped(
    cmd: Sequence[str | Path],
    *,
    cwd: Path | str | None = None,
    env: Mapping[str, str] | None = None,
    timeout: float | None = None,
    cap: str | None = None,
    check_mem: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run cmd under capped.sh (memory cap `cap`, default $PJL_CAP_SIM).
    Returns subprocess.CompletedProcess with text stdout/stderr (never raises on non-zero)."""
    if check_mem:
        require_memory()
    full = [str(CAPPED)] + [str(c) for c in cmd]
    e = dict(os.environ if env is None else env)
    e["CAP"] = cap or cap_sim()
    for k in ("XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS"):  # the default cap mode of capped.sh needs the user session bus
        if k in os.environ:
            e.setdefault(k, os.environ[k])
    return subprocess.run(full, cwd=cwd, env=e, text=True, capture_output=True, timeout=timeout, check=False)


def run_plain(
    cmd: Sequence[str | Path],
    cwd: Path | str | None = None,
    env: Mapping[str, str] | None = None,
    check: bool = True,
    input: str | None = None,  # noqa: A002  # the name subprocess.run uses
) -> subprocess.CompletedProcess[str]:
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, text=True, capture_output=True, input=input, check=False)
    if check and r.returncode != 0:
        raise LoopError(f"command failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout}\n{r.stderr}", 5)
    return r


def git(*args: str, cwd: Path | str, check: bool = True) -> str:
    r = run_plain(["git", *args], cwd=cwd, check=False)
    if check and r.returncode != 0:
        raise LoopError(f"git {' '.join(args)} failed in {cwd}: {r.stderr.strip()}", 5)
    return r.stdout.strip() if r.returncode == 0 else ""


def export_repo(repo: Path, commit: str, dest: Path) -> None:
    """Export a clean copy of `commit` (no .git, the clone is never touched)."""
    dest.mkdir(parents=True, exist_ok=True)
    p1 = subprocess.Popen(["git", "archive", "--format=tar", commit], cwd=repo, stdout=subprocess.PIPE)
    p2 = subprocess.run(["tar", "-x", "-C", str(dest)], stdin=p1.stdout, check=False)
    if p1.stdout:
        p1.stdout.close()
    if p1.wait() != 0 or p2.returncode != 0:
        raise LoopError(f"git archive {commit} failed in {repo}", 5)

#!/usr/bin/env python
"""Render one logged run (or two, side by side, aligned on simulation time) to an mp4.

EXAMPLE, not part of the framework's core: the video command the first role wrote for one simulation (robosuite Lift
on MuJoCo), the only one run so far.  It runs in place or copied to sim/tools/ next to run.py.

    $PY sim/tools/video.py LOG [LOG2] (--out x.mp4 [--cam side|front|close|wide|top] | --angles OUTDIR)
                                       [--t0 S] [--t1 S] [--slow K] [--fps 50] [--labels A B] [--height 480]

LOG = run directory (DIR with DIR/log/seed_XXXX.*, or the log dir itself; first seed found) or a file prefix such as
DIR/log/seed_0003 (extension optional).  Each log is rendered with its OWN compiled model (seed_XXXX.mjb.gz), so the
second run may come from a patched simulator.  Frames are re-simulated from the logged state (mj_forward) and streamed
to ffmpeg, so memory stays flat.  Video frame i shows simulation time t0 + i / (fps * slow); `--slow 2` plays at half
speed, `--slow 4` at quarter speed, `--slow 0.5` at double speed.
--angles OUTDIR renders every camera (wide, side, front, close, top) to OUTDIR/<cam>.mp4, loading the logs and
models once.  The tool caps itself (re-executes with the interpreter of sim/version.json, or $PJL_VERSION, under
pjl/capped.sh, cap $PJL_CAP_SIM, default 4G; without that file it fails: run the uplift first), refuses to start if
MemAvailable < $PJL_MIN_FREE_MB (default 4096), and waits for a free slot (at most $PJL_SLOTS, default 1,
run.py/video.py jobs at once machine-wide: flock on $PJL_SLOT_DIR/slot_<i>.lock, default <system temp directory>/pjl-slots).
Callers just run it; wrapping it in capped.sh as well is harmless.  ffmpeg: $PJL_FFMPEG, else `ffmpeg` on PATH.  MUJOCO_GL
defaults to egl (headless GPU/EGL rendering; cgl on macOS); set MUJOCO_GL=osmesa where EGL is not available.
Cameras (these are the cube_lifting example scene's, robosuite Lift with a Panda; a scene without the body cube_main
gets generic side/front/top cameras on its first key body, and `wide`/`top` must be adapted, see README.md next to this file):
side, front (both centred on the cube, 0.36 m away), close (between the finger pads, 0.15 m), wide (whole arm, table
and cube), top (looking straight down, elevation -90, tracking the cube from 0.12 m, just under the palm; shows
rotation about the vertical axis).
"""

import argparse
import contextlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# must be set before mujoco is imported: egl (headless GPU) on Linux, osmesa where EGL is missing; cgl on macOS
os.environ.setdefault("MUJOCO_GL", "cgl" if sys.platform == "darwin" else "egl")
HERE = Path(__file__).resolve().parent  # this example's folder: lib/ (rlr_log, rlr_sheets), run.py (the version)


def find_pjl(here: Path) -> Path:
    """The workspace's framework folder (capped.sh, lib/common.py): the nearest ancestor that is it or holds it as pjl/.
    Works both in place (pjl/examples/robosuite-lift/) and copied into the workspace (sim/tools/)."""
    for p in here.parents:
        for c in (p, p / "pjl"):
            if (c / "capped.sh").is_file() and (c / "lib" / "common.py").is_file():
                return c
    raise SystemExit(f"{here}: no framework folder (capped.sh, lib/common.py) above this directory")


PJL = find_pjl(HERE)  # the framework folder: capped.sh
FFMPEG = os.environ.get("PJL_FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
# cube_lifting example scene: free camera framing the whole arm, the table and the cube (world frame, metres)
WIDE_CAMERA = {"azimuth": 135, "elevation": -20, "distance": 2.0, "lookat": [-0.25, 0.0, 1.05]}
# free camera looking straight down at the cube (tracks it), from 0.12 m: just below the palm, any farther and the hand
# hides the cube; at this distance the cube and the inner ends of both finger pads fill the frame
TOP_CAMERA = {"azimuth": 90, "elevation": -90, "distance": 0.12, "lookat": "body:cube_main"}


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+", metavar="LOG", help="run dir or log file prefix; give 2 for before | after")
    ap.add_argument("--out", help="output .mp4 (single camera)")
    ap.add_argument("--angles", metavar="OUTDIR", help="render all cameras to OUTDIR/<cam>.mp4 instead of --out/--cam")
    ap.add_argument("--cam", help="side | front | close | wide | top (default side); not with --angles")
    ap.add_argument("--t0", type=float, help="window start, simulated seconds (default: start of the log(s))")
    ap.add_argument("--t1", type=float, help="window end, simulated seconds (default: end of the log(s))")
    ap.add_argument("--slow", type=float, default=1.0, help="slow-motion factor K (K<1 speeds up); default 1")
    ap.add_argument("--fps", type=float, default=50.0, help="video frame rate; default 50")
    ap.add_argument("--labels", nargs="+", help="one label per log, stamped top-left of each half")
    ap.add_argument("--height", type=int, default=480, help="height of each half in pixels; default 480 (4:3 tiles)")
    a = ap.parse_args(argv)
    if bool(a.out) == bool(a.angles):
        ap.error("give exactly one of --out and --angles")
    if a.angles and a.cam:
        ap.error("--cam cannot be combined with --angles")
    if len(a.logs) > 2:
        ap.error("at most two logs")
    if a.labels and len(a.labels) != len(a.logs):
        ap.error("--labels needs one label per log")
    if a.slow <= 0 or a.fps <= 0:
        ap.error("--slow and --fps must be positive")
    return a


def load_log(RL, arg):
    """Log from a run dir or a 'seed_XXXX[.ext]' file prefix."""
    p = Path(arg)
    if p.is_dir():
        return RL.Log(p)
    m = None if str(arg).endswith(("/", os.sep)) else re.fullmatch(r"seed_(\d+)(?:\..+)?", p.name)
    if m:
        return RL.Log(p.parent, int(m.group(1)))
    raise SystemExit(f"{arg}: not a run directory or seed_XXXX prefix")


def start_ffmpeg(out, w, h, fps):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        FFMPEG,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        f"{fps:g}",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def _common():
    """The framework's lib/common.py."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("pjl_loop_common_mem", PJL / "lib" / "common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def acquire_slot(tool: str):
    """One of the machine-wide slots for a heavy job: the framework's helper (lib/common.py, acquire_slot)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("pjl_loop_common_slot", PJL / "lib" / "common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.acquire_slot(tool)


def parent(argv):
    """Version, memory check, slot, then re-run this script with the version's interpreter as a child under
    pjl/capped.sh ($PJL_CAP_SIM, default 4G); return its exit code."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("pjl_run", HERE / "run.py")
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    try:
        py = run.version()["python"]
    except run.VersionError as e:
        print(f"video.py: {e}", file=sys.stderr)
        return e.code
    need = int(os.environ.get("PJL_MIN_FREE_MB") or 4096)
    cap = os.environ.get("PJL_CAP_SIM") or "4G"
    avail = _common().memfree_mb()
    if avail < need:
        print(f"video.py: only {avail} MB available (< {need} MB): refusing to start a heavy job", file=sys.stderr)
        return 6
    slot = acquire_slot("video.py")  # held until this process exits  # noqa: F841
    env = dict(os.environ, PJL_VIDEO_CHILD="1", CAP=cap)
    r = subprocess.run([str(PJL / "capped.sh"), str(py), str(Path(__file__).resolve()), *argv], env=env, check=False)
    if r.returncode in (137, -9):
        print(f"video.py: killed by the {cap} memory cap", file=sys.stderr)
    return r.returncode


def render(a, np, RS, logs, rends, rows, n, cam, out, W, h) -> None:
    """One mp4: frame i of every log through camera `cam`, halves side by side."""
    labels, size = a.labels or [None] * len(logs), max(14, h // 24)
    ff = start_ffmpeg(out, W, h, a.fps)
    try:
        for i in range(n):
            parts = []
            for li, (r, lg) in enumerate(zip(rends, logs, strict=False)):
                j = rows[li][i]
                img = r.render(j, cam)
                tl = f"t = {lg.time[j]:.3f} s" + (f"   slow x{a.slow:g}" if a.slow != 1 else "")
                if labels[li]:
                    img = RS.stamp(img, [labels[li]], "tl", size=size + 4)
                img = RS.stamp(img, [tl], "bl", size=size)
                if li:
                    img = img.copy()
                    img[:, :2] = 255  # divider between the halves
                parts.append(img)
            frame = np.ascontiguousarray(np.concatenate(parts, axis=1), dtype=np.uint8)
            try:
                ff.stdin.write(frame.tobytes())
            except BrokenPipeError:
                raise SystemExit("ffmpeg exited early (see its message above)") from None
            if i % 100 == 99:
                print(f"  {i + 1}/{n}", file=sys.stderr)
    finally:
        with contextlib.suppress(BrokenPipeError):
            ff.stdin.close()
        rc = ff.wait()
    if rc:
        raise SystemExit(f"ffmpeg failed with exit code {rc}")
    print(f"wrote {out}", file=sys.stderr)


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    a = parse_args(argv)
    if os.environ.get("PJL_VIDEO_CHILD") != "1":  # callers just run video.py; it caps itself (also fine inside capped.sh)
        sys.exit(parent(argv))
    sys.path.insert(0, str(HERE / "lib"))
    import numpy as np
    import rlr_log as RL
    import rlr_sheets as RS

    logs = [load_log(RL, p) for p in a.logs]
    cams = RS.default_cameras(logs[0])
    cams["wide"] = dict(WIDE_CAMERA)
    cams["top"] = dict(TOP_CAMERA)
    if a.angles:  # fixed order, every camera
        todo = [(c, Path(a.angles) / f"{c}.mp4") for c in ("wide", "side", "front", "close", "top")]
    else:
        todo = [(a.cam or "side", Path(a.out))]
    for c, _ in todo:
        if c not in cams:
            raise SystemExit(f"unknown camera '{c}'; known: {sorted(cams)}")

    # simulation-time window common to all logs; frame i is at t0 + i / (fps * slow)
    t0 = max([lg.time[0] for lg in logs] + ([a.t0] if a.t0 is not None else []))
    t1 = min([lg.time[-1] for lg in logs] + ([a.t1] if a.t1 is not None else []))
    if t1 < t0:
        raise SystemExit(f"empty window t0={t0:.4f} > t1={t1:.4f}")
    n = int((t1 - t0) * a.fps * a.slow + 1e-9) + 1
    times = t0 + np.arange(n) / (a.fps * a.slow)
    rows_a = [int(np.argmin(np.abs(logs[0].time - t))) for t in times]
    rows = [rows_a] + ([RS.nearest_rows(logs[0], rows_a, logs[1])] if len(logs) == 2 else [])

    h = a.height - a.height % 2
    tw = round(h * 4 / 3 / 2) * 2
    W = tw * len(logs)
    rends = [RS.FrameRenderer(lg, tw, h, contact_points=False, contact_force=False) for lg in logs]  # reused per camera
    print(
        f"{n} frames, sim t {t0:.3f}..{t1:.3f} s, {W}x{h} @ {a.fps:g} fps, slow x{a.slow:g} -> {n / a.fps:.1f} s video, "
        f"{len(todo)} camera(s)",
        file=sys.stderr,
    )
    try:
        for c, out in todo:
            print(f"camera {c} -> {out}", file=sys.stderr)
            render(a, np, RS, logs, rends, rows, n, cams[c], out, W, h)
    finally:
        for r in rends:
            r.close()  # explicit close avoids the harmless EGLError at interpreter exit


if __name__ == "__main__":
    main()

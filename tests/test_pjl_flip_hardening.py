"""Tests for flip.py hardening: fail-fast patch errors, process-group cleanup, lock PID/--stop, macOS priority warning,
harmless-control & push guardrails, --fresh-side/--fresh-fix, and --pool.
"""

import contextlib
import fcntl
import importlib.util
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("flip_hardening_under_test", FW / "flip.py")
flip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flip)

SIM_SCRIPT = r"""import json, pathlib, sys
v = [x for x in sys.argv[1:] if x != "--no-log"]
a = dict(zip(v[::2], v[1::2]))
seed = int(a["--seed"])
out = pathlib.Path(a["--out"])
base = pathlib.Path(a["--base"]).read_text() if "--base" in a and pathlib.Path(a["--base"]).is_file() else ""
diff = pathlib.Path(a["--diff"]).read_text() if "--diff" in a else ""
log = pathlib.Path("invocations.log")
with log.open("a") as f:
    f.write(f"{out.parent.name}:{seed}\n")
if "BAD_BASE" in base:
    sys.stderr.write("base does not apply to the simulator: error: patch does not apply\n")
    sys.exit(1)
if "BAD_PATCH" in diff:
    sys.stderr.write("diff does not apply to the simulator:\nerror: patch failed: sim/model.py:42\n")
    sys.exit(4)
ok = seed % 2 == 0
state_tag = ""
if "FLIP_ALL" in diff:
    ok = not ok
    state_tag = "flip"
elif "FLIP_SOME" in diff:
    if seed in (0, 2, 4, 6, 8, 10, 12, 14):
        ok = not ok
    state_tag = "some"
elif "DIFF_TRAJ" in diff:
    state_tag = "traj"
elif "NUDGE" in diff:
    if seed == 0:
        ok = not ok
    state_tag = "nudge"
elif "INERT" in diff:
    state_tag = ""
out.mkdir(parents=True, exist_ok=True)
(out / "run.json").write_text(json.dumps({"scene_metrics": {"success": float(ok)}, "state_hash": f"{seed}:{state_tag}"}))
"""


def _setup_workspace(root: Path) -> None:
    shutil.copytree(FW / "lib", root / "pjl" / "lib", dirs_exist_ok=True)
    shutil.copy(FW / "flip.py", root / "pjl" / "flip.py")
    (root / "sim").mkdir(exist_ok=True)
    (root / "run.py").write_text(SIM_SCRIPT, encoding="utf-8")


def _cli(root: Path, *args: str, out: str | None = "o", scene: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, "pjl/flip.py"]
    if out is not None:
        cmd += ["--out", out]
    if scene:
        cmd += ["--scene", f"s={sys.executable} run.py"]
    cmd += list(args)
    env = {k: v for k, v in os.environ.items() if k not in ("PJL_SLOTS", "PJL_VERSION")}
    return subprocess.run(cmd, cwd=root, env=env, text=True, capture_output=True)


class TestFailFastPatchErrors(unittest.TestCase):
    def test_is_patch_error_detection(self):
        self.assertTrue(flip.is_patch_error(4, ""))
        self.assertTrue(flip.is_patch_error(1, "error: patch failed: foo.py:12"))
        self.assertTrue(flip.is_patch_error(1, "diff foo.diff does not apply to HEAD"))
        self.assertTrue(flip.is_patch_error(1, "error: corrupt patch at line 3"))
        self.assertFalse(flip.is_patch_error(9, ""))
        self.assertFalse(flip.is_patch_error(1, "RuntimeError: NaN in state"))

    def test_fix_patch_conflict_fails_fast_and_names_reason(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "bad.diff").write_text("BAD_PATCH")
            (d / "nudge.diff").write_text("NUDGE")
            r = _cli(d, "--fix", "bad.diff", "--harmless", "nudge.diff", "--seeds", "0-9", "--jobs", "4")
            self.assertEqual(r.returncode, 1, r.stderr)
            out = json.loads((d / "o/flips.json").read_text())
            self.assertEqual(out["verdict"], "incomplete")
            self.assertNotIn("0 of 0", out["line"])
            self.assertIn("fix failed to apply", out["line"])
            self.assertIn("patch failed: sim/model.py:42", out["line"])
            self.assertTrue(out["line"].endswith(": incomplete"))
            self.assertIn("fix", out["aborted"])
            self.assertIn("aborted fix", r.stderr)
            invocations = (d / "invocations.log").read_text().splitlines()
            fix_runs = [ln for ln in invocations if ln.startswith("fix:")]
            harmless_runs = [ln for ln in invocations if ln.startswith("harmless")]
            self.assertEqual(len(fix_runs), 1, invocations)
            self.assertEqual(harmless_runs, [], invocations)

    def test_push_patch_conflict_aborts_only_bad_push(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "bad.diff").write_text("BAD_PATCH")
            (d / "good.diff").write_text("FLIP_ALL")
            r = _cli(d, "--push", "bad=bad.diff", "--push", "good=good.diff", "--seeds", "0-4", "--jobs", "2")
            self.assertEqual(r.returncode, 1, r.stderr)
            data = json.loads((d / "o/pushes.json").read_text())
            by_name = {row["push"]: row for row in data["pushes"]}
            self.assertEqual(by_name["bad"]["pairs"], 0)
            self.assertIn("patch failed: sim/model.py:42", by_name["bad"]["aborted"])
            self.assertEqual(by_name["good"]["pairs"], 5)
            self.assertEqual(by_name["good"]["success_to_failure"] + by_name["good"]["failure_to_success"], 5)
            self.assertNotIn("aborted", by_name["good"])
            invocations = (d / "invocations.log").read_text().splitlines()
            self.assertEqual(len([ln for ln in invocations if ln.startswith("bad:")]), 1, invocations)
            self.assertEqual(len([ln for ln in invocations if ln.startswith("good:")]), 5, invocations)
            self.assertIn("aborted:", (d / "o/pushes.md").read_text())

    def test_base_patch_conflict_aborts_all_sides(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "base.diff").write_text("BAD_BASE")
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "nudge.diff").write_text("NUDGE")
            r = _cli(d, "--base", "base.diff", "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-4", "--jobs", "2")
            self.assertEqual(r.returncode, 1, r.stderr)
            out = json.loads((d / "o/flips.json").read_text())
            self.assertEqual(out["verdict"], "incomplete")
            self.assertIn("as_is failed to apply", out["line"])
            self.assertIn("patch does not apply", out["line"])
            invocations = (d / "invocations.log").read_text().splitlines()
            self.assertEqual(len([ln for ln in invocations if ln.startswith("as_is:")]), 1, invocations)
            self.assertEqual([ln for ln in invocations if ln.startswith("harmless")], [], invocations)

    def test_harmless_patch_conflict_aborts_harmless_immediately(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "bad_h.diff").write_text("BAD_PATCH")
            r = _cli(d, "--fix", "fix.diff", "--harmless", "bad_h.diff", "--seeds", "0-4", "--jobs", "2")
            self.assertEqual(r.returncode, 1, r.stderr)
            out = json.loads((d / "o/flips.json").read_text())
            self.assertEqual(out["verdict"], "incomplete")
            self.assertIn("harmless1 failed to apply", out["line"])
            invocations = (d / "invocations.log").read_text().splitlines()
            self.assertEqual(len([ln for ln in invocations if ln.startswith("harmless1:")]), 1, invocations)

    def test_cannot_start_command_fails_fast(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "nudge.diff").write_text("NUDGE")
            r = _cli(
                d,
                "--scene",
                "s=/nonexistent-pjl-sim-binary-xyz",
                "--fix",
                "fix.diff",
                "--harmless",
                "nudge.diff",
                "--seeds",
                "0-4",
                scene=False,
            )
            self.assertEqual(r.returncode, 1, r.stderr)
            out = json.loads((d / "o/flips.json").read_text())
            self.assertIn("cannot start", out["line"])
            self.assertLessEqual(len(out["errors"]), 2)


class TestProcessGroupAndLocking(unittest.TestCase):
    @staticmethod
    def _pid_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    def _write_spawning_runner(self, d: Path) -> None:
        runner = r"""import os, pathlib, subprocess, sys, time
grandchild_code = (
    "import os, pathlib, sys, time; "
    "pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); "
    "time.sleep(30)"
)
gc = subprocess.Popen([sys.executable, "-c", grandchild_code, str(pathlib.Path("gc.pid").resolve())])
pathlib.Path("child.pid").write_text(str(os.getpid()))
time.sleep(30)
"""
        (d / "slow.py").write_text(runner, encoding="utf-8")

    def _wait_for_file(self, path: Path, timeout: float = 5.0) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if path.is_file():
                txt = path.read_text(encoding="utf-8").strip()
                if txt:
                    return txt
            time.sleep(0.05)
        raise AssertionError(f"timed out waiting for {path}")

    def test_signals_terminate_child_and_grandchild_process_groups(self):
        for sig in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(sig=sig.name), tempfile.TemporaryDirectory() as t:
                d = Path(t)
                _setup_workspace(d)
                self._write_spawning_runner(d)
                (d / "f.diff").write_text("x")
                proc = subprocess.Popen(
                    [
                        sys.executable,
                        "pjl/flip.py",
                        "--out",
                        "o",
                        "--push",
                        "a=f.diff",
                        "--seeds",
                        "0",
                        "--jobs",
                        "1",
                        "--scene",
                        f"s={sys.executable} slow.py",
                    ],
                    cwd=d,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                try:
                    child_pid = int(self._wait_for_file(d / "child.pid"))
                    gc_pid = int(self._wait_for_file(d / "gc.pid"))
                    self.assertTrue(self._pid_alive(child_pid))
                    self.assertTrue(self._pid_alive(gc_pid))
                    proc.send_signal(sig)
                    rc = proc.wait(timeout=5)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=2)
                    if proc.stdout:
                        proc.stdout.close()
                    if proc.stderr:
                        proc.stderr.close()
                self.assertEqual(rc, 128 + int(sig))
                deadline = time.monotonic() + 3.0
                while time.monotonic() < deadline and (self._pid_alive(child_pid) or self._pid_alive(gc_pid)):
                    time.sleep(0.05)
                self.assertFalse(self._pid_alive(child_pid), f"child {child_pid} survived {sig.name}")
                self.assertFalse(self._pid_alive(gc_pid), f"grandchild {gc_pid} survived {sig.name}")
                self.assertEqual((d / "o/.lock").read_text(encoding="utf-8").strip(), "")

    def test_lock_reports_holder_pid_and_stop_stops_running_flip(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            self._write_spawning_runner(d)
            (d / "f.diff").write_text("x")
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "pjl/flip.py",
                    "--out",
                    "o",
                    "--push",
                    "a=f.diff",
                    "--seeds",
                    "0",
                    "--jobs",
                    "1",
                    "--scene",
                    f"s={sys.executable} slow.py",
                ],
                cwd=d,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                child_pid = int(self._wait_for_file(d / "child.pid"))
                gc_pid = int(self._wait_for_file(d / "gc.pid"))
                lock_pid = int(self._wait_for_file(d / "o/.lock"))
                self.assertEqual(lock_pid, proc.pid)

                blocked = _cli(d, "--push", "a=f.diff", "--seeds", "0")
                self.assertEqual(blocked.returncode, 2)
                self.assertIn("another flip.py is writing to o", blocked.stderr)
                self.assertIn(f"(pid {proc.pid})", blocked.stderr)
                self.assertIn("--stop", blocked.stderr)

                stopped = _cli(d, "--stop", scene=False)
                self.assertEqual(stopped.returncode, 0, stopped.stderr)
                self.assertIn(f"stopped run (pid {proc.pid})", stopped.stdout)
                rc = proc.wait(timeout=5)
                self.assertEqual(rc, 128 + int(signal.SIGTERM))
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=2)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and (self._pid_alive(child_pid) or self._pid_alive(gc_pid)):
                time.sleep(0.05)
            self.assertFalse(self._pid_alive(child_pid))
            self.assertFalse(self._pid_alive(gc_pid))

    def test_stop_edge_cases(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "f.diff").write_text("x")
            # No lock file yet
            r = _cli(d, "--stop", scene=False)
            self.assertEqual(r.returncode, 0)
            self.assertIn("no active run", r.stderr)
            # Stale unheld lock with leftover PID
            (d / "o").mkdir()
            (d / "o/.lock").write_text("999999\n")
            r = _cli(d, "--stop", scene=False)
            self.assertEqual(r.returncode, 0)
            self.assertIn("cleared stale lock", r.stderr)
            self.assertEqual((d / "o/.lock").read_text(), "")
            # Held lock without PID
            with (d / "o/.lock").open("a+") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                r = _cli(d, "--stop", scene=False)
                self.assertEqual(r.returncode, 1)
                self.assertIn("no holder PID", r.stderr)
            # Held lock with own PID (in-process)
            with (d / "o/.lock").open("w+") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                lk.write(f"{os.getpid()}\n")
                lk.flush()
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc = flip.stop_run(d / "o")
                self.assertEqual(rc, 2)
                self.assertIn("refusing to stop current process", err.getvalue())
            # Bad CLI combinations with --stop
            r = _cli(d, "--stop", out=None, scene=False)
            self.assertEqual(r.returncode, 2)
            r = _cli(d, "--stop", "--push", "a=f.diff", scene=False)
            self.assertEqual(r.returncode, 2)
            # Missing --out on a normal run
            r = _cli(d, "--push", "a=f.diff", "--seeds", "0", out=None)
            self.assertEqual(r.returncode, 2)
            self.assertIn("--out is required", r.stderr)
            # stop_run error/timeout branches via mocked os.kill
            with (d / "o/.lock").open("w+") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                lk.write("999999\n")
                lk.flush()
                for side_effect, expected_rc, msg in (
                    (ProcessLookupError, 0, "already exited"),
                    (PermissionError("denied"), 1, "cannot signal"),
                    (None, 1, "still running"),
                ):
                    err = io.StringIO()
                    with (
                        mock.patch.object(flip.os, "kill", side_effect=side_effect),
                        contextlib.redirect_stderr(err),
                    ):
                        rc = flip.stop_run(d / "o", timeout=0.05)
                    self.assertEqual(rc, expected_rc, err.getvalue())
                    self.assertIn(msg, err.getvalue())

    def test_sigkill_fallback_for_sigterm_ignoring_child(self):
        code = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"
        proc = subprocess.Popen(
            [sys.executable, "-c", code], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True
        )
        time.sleep(0.15)
        try:
            flip._kill_proc_group(proc, grace=0.1)
            self.assertIsNotNone(proc.poll())
            flip._kill_proc_group(proc, grace=0.1)  # no-op when already exited
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=2)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()
        flip._INTERRUPTED.set()
        try:
            r = flip._run_child([sys.executable, "-c", "pass"])
            self.assertEqual(r.returncode, -int(signal.SIGINT))
        finally:
            flip._INTERRUPTED.clear()

    def test_terminate_active_sigkill_fallback_and_non_main_thread_signal_install(self):
        code = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"
        proc = subprocess.Popen(
            [sys.executable, "-c", code], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True
        )
        time.sleep(0.15)
        with flip._PROCS_LOCK:
            flip._ACTIVE_PROCS.add(proc)
        try:
            flip._terminate_active(grace=0.1)
            self.assertIsNotNone(proc.poll())
        finally:
            with flip._PROCS_LOCK:
                flip._ACTIVE_PROCS.discard(proc)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()
        result: list[dict] = []
        th = threading.Thread(target=lambda: result.append(flip._install_signal_handlers()))
        th.start()
        th.join()
        self.assertEqual(result, [{}])


class TestMacOSPriorityWarning(unittest.TestCase):
    def test_held_back_warns_on_stderr(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t).resolve()
            _setup_workspace(d)
            (d / "pjl/flip.py").unlink()
            (d / "pjl/flip.py").symlink_to(FW / "flip.py")
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "nudge.diff").write_text("NUDGE")
            cwd = Path.cwd()
            os.chdir(d)
            try:
                out, err = io.StringIO(), io.StringIO()
                argv = [
                    "flip.py",
                    "--out",
                    "o",
                    "--fix",
                    "fix.diff",
                    "--harmless",
                    "nudge.diff",
                    "--seeds",
                    "0",
                    "--scene",
                    f"s={sys.executable} run.py",
                ]
                with (
                    mock.patch.object(sys, "argv", argv),
                    mock.patch.object(flip, "STORE", d / "store"),
                    mock.patch.object(flip, "held_back", return_value=True),
                    contextlib.redirect_stdout(out),
                    contextlib.redirect_stderr(err),
                ):
                    code = flip.main()
                self.assertEqual(code, 0, err.getvalue())
                self.assertIn(flip.HELD_BACK, err.getvalue())
            finally:
                os.chdir(cwd)


class TestHarmlessControlsAndPushGuardrails(unittest.TestCase):
    def test_help_clarifies_as_is_value_and_new_flags(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            r = _cli(d, "--help", out=None, scene=False)
            self.assertEqual(r.returncode, 0)
            self.assertIn("as-is (uncorrected)", r.stdout)
            for flag in ("--fresh-side", "--fresh-fix", "--pool", "--stop"):
                self.assertIn(flag, r.stdout)

    def test_harmless_control_heuristics(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            fix_diff = "--- a/sim/model.py\n+++ b/sim/model.py\n@@ -10,3 +10,3 @@\n-    mass = 1.0\n+    mass = 2.0\n"
            good_h = "--- a/sim/model.py\n+++ b/sim/model.py\n@@ -10,3 +10,3 @@\n-    mass = 1.0\n+    mass = 1.05\n"
            disjoint_file_h = "--- a/sim/camera.py\n+++ b/sim/camera.py\n@@ -5,1 +5,1 @@\n-    fov = 45\n+    fov = 47\n"
            disjoint_hunk_h = (
                "--- a/sim/model.py\n+++ b/sim/model.py\n@@ -200,1 +200,1 @@\n-    color = 0.5\n+    color = 0.525\n"
            )
            around_corrected_h = "--- a/sim/model.py\n+++ b/sim/model.py\n@@ -10,3 +10,3 @@\n-    mass = 1.0\n+    mass = 2.1\n"
            merged_fix = (
                "--- a/sim/model.py\n"
                "+++ b/sim/model.py\n"
                "@@ -10,2 +10,2 @@\n"
                "-    mass = 1.0\n"
                "-    damping = 0.2\n"
                "+    mass = 2.0\n"
                "+    damping = 0.4\n"
                "--- a/sim/contact.py\n"
                "+++ b/sim/contact.py\n"
                "@@ -3,1 +3,1 @@\n"
                "-    solref = 0.02\n"
                "+    solref = 0.01\n"
            )
            for name, text in (
                ("fix.diff", fix_diff),
                ("good.diff", good_h),
                ("disjoint_file.diff", disjoint_file_h),
                ("disjoint_hunk.diff", disjoint_hunk_h),
                ("around_corr.diff", around_corrected_h),
                ("merged_fix.diff", merged_fix),
            ):
                (d / name).write_text(text, encoding="utf-8")

            self.assertEqual(flip.check_harmless_controls(d / "fix.diff", {"harmless1": d / "good.diff"}), [])
            w_file = flip.check_harmless_controls(d / "fix.diff", {"harmless1": d / "disjoint_file.diff"})
            self.assertTrue(any("touches no files in common" in w for w in w_file), w_file)

            w_hunk = flip.check_harmless_controls(d / "fix.diff", {"harmless1": d / "disjoint_hunk.diff"})
            self.assertTrue(any("disjoint hunk/parameter" in w for w in w_hunk), w_hunk)

            w_corr = flip.check_harmless_controls(d / "fix.diff", {"harmless1": d / "around_corr.diff"})
            self.assertTrue(any("around the corrected value" in w for w in w_corr), w_corr)

            w_merged = flip.check_harmless_controls(d / "merged_fix.diff", {"harmless1": d / "good.diff"})
            self.assertTrue(any("sim/contact.py" in w for w in w_merged), w_merged)
            self.assertTrue(any("damping" in w for w in w_merged), w_merged)

    def test_harmless_warning_emitted_in_cli_without_blocking(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("--- a/sim/a.py\n+++ b/sim/a.py\n@@ -1,1 +1,1 @@\n-x = 1 # FLIP_ALL\n+x = 2\n")
            (d / "h.diff").write_text("--- a/sim/b.py\n+++ b/sim/b.py\n@@ -1,1 +1,1 @@\n-y = 1 # NUDGE\n+y = 1.05\n")
            r = _cli(d, "--fix", "fix.diff", "--harmless", "h.diff", "--seeds", "0-9")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("touches no files in common", r.stderr)
            out = json.loads((d / "o/flips.json").read_text())
            self.assertEqual(out["verdict"], "flips")
            self.assertTrue(any("touches no files in common" in w for w in out["warnings"]))

    def test_push_reports_bit_identical_counts_and_warns_on_initial_seed(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "dead.diff").write_text("INERT")
            (d / "traj.diff").write_text("DIFF_TRAJ")
            (d / "big.diff").write_text("FLIP_ALL")
            r = _cli(d, "--push", "dead=dead.diff", "--push", "traj=traj.diff", "--push", "big=big.diff", "--seeds", "0-4")
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((d / "o/pushes.json").read_text())
            by_name = {row["push"]: row for row in data["pushes"]}
            self.assertEqual(by_name["dead"]["bit_identical"], 5)
            self.assertEqual(by_name["traj"]["bit_identical"], 0)
            self.assertEqual(by_name["traj"]["success_to_failure"] + by_name["traj"]["failure_to_success"], 0)
            self.assertEqual(by_name["big"]["bit_identical"], 0)
            md = (d / "o/pushes.md").read_text()
            self.assertIn("| bit-identical |", md)
            self.assertIn("| dead | 5 | 0 | 0 | none | 5/5 |", md)
            self.assertIn("| traj | 5 | 0 | 0 | none | 0/5 |", md)
            self.assertIn("push 'dead' is bit-identical to as_is on initial seed 0", r.stderr)
            self.assertNotIn("push 'traj' is bit-identical", r.stderr)


class TestFreshSideAndPool(unittest.TestCase):
    def test_fresh_side_and_fresh_fix_reuse_other_arms(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "nudge.diff").write_text("NUDGE")
            # Seed the cache with all 30 runs
            r0 = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-9", out="o0")
            self.assertEqual(r0.returncode, 0, r0.stderr)
            self.assertEqual(json.loads((d / "o0/flips.json").read_text())["reused"], 0)

            for flag_args, expected_side in (
                (["--fresh-side", "fix"], "fix"),
                (["--fresh-fix"], "fix"),
                (["--fresh-side", "base"], "as_is"),
                (["--fresh-side", "harmless"], "harmless1"),
            ):
                with self.subTest(flags=flag_args):
                    (d / "invocations.log").unlink()
                    r = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-9", *flag_args, out="o1")
                    self.assertEqual(r.returncode, 0, r.stderr)
                    out = json.loads((d / "o1/flips.json").read_text())
                    self.assertEqual((out["runs"], out["reused"]), (30, 20))
                    ran = (d / "invocations.log").read_text().splitlines()
                    self.assertEqual(len(ran), 10)
                    self.assertTrue(all(ln.startswith(f"{expected_side}:") for ln in ran), ran)

            # Push mode with --fresh-side
            r_p0 = _cli(d, "--push", "a=fix.diff", "--push", "b=nudge.diff", "--seeds", "0-2", out="p0")
            self.assertEqual(r_p0.returncode, 0, r_p0.stderr)
            (d / "invocations.log").unlink()
            r_p1 = _cli(d, "--push", "a=fix.diff", "--push", "b=nudge.diff", "--seeds", "0-2", "--fresh-side", "a", out="p1")
            self.assertEqual(r_p1.returncode, 0, r_p1.stderr)
            ran = (d / "invocations.log").read_text().splitlines()
            self.assertEqual(len(ran), 3)
            self.assertTrue(all(ln.startswith("a:") for ln in ran), ran)

    def test_fresh_side_validation_errors(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "nudge.diff").write_text("NUDGE")
            r = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0", "--fresh-side", "bogus")
            self.assertEqual(r.returncode, 2)
            self.assertIn("unknown --fresh-side 'bogus'", r.stderr)
            r = _cli(d, "--push", "a=fix.diff", "--seeds", "0", "--fresh-fix")
            self.assertEqual(r.returncode, 2)
            self.assertIn("--fresh-fix requires --fix", r.stderr)

    def test_pool_non_overlapping_folders_matches_combined_run(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_SOME")
            (d / "nudge.diff").write_text("NUDGE")
            r1 = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-9", "--all", out="part1")
            r2 = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "10-19", "--all", out="part2")
            r_all = _cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-19", "--all", out="whole")
            self.assertEqual((r1.returncode, r2.returncode, r_all.returncode), (0, 0, 0), r1.stderr + r2.stderr)

            r_pool = _cli(d, "--pool", "part1", "part2", out="pooled", scene=False)
            self.assertEqual(r_pool.returncode, 0, r_pool.stderr)
            pooled = json.loads((d / "pooled/flips.json").read_text())
            whole = json.loads((d / "whole/flips.json").read_text())
            self.assertEqual(pooled["verdict"], whole["verdict"])
            self.assertAlmostEqual(pooled["p"], whole["p"])
            self.assertEqual(pooled["fix"], whole["fix"])
            self.assertEqual(pooled["harmless"], whole["harmless"])
            self.assertEqual(pooled["seeds"], list(range(20)))
            self.assertEqual(pooled["pooled_from"], ["part1", "part2"])
            self.assertIn("pooled 2 folders: part1, part2", (d / "pooled/flips.md").read_text())

            # Stdout-only --pool without --out prints full markdown table
            r_stdout = _cli(d, "--pool", "part1", "part2", out=None, scene=False)
            self.assertEqual(r_stdout.returncode, 0, r_stdout.stderr)
            self.assertIn("| scene | seed | as_is | fix | harmless1 |", r_stdout.stdout)
            self.assertIn("| s | 19 |", r_stdout.stdout)
            # Locked --out refuses --pool cleanly
            (d / "locked_out").mkdir()
            with (d / "locked_out/.lock").open("a+") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                r_lk = _cli(d, "--pool", "part1", "part2", out="locked_out", scene=False)
                self.assertEqual(r_lk.returncode, 2)

    def test_pool_rejects_overlapping_seeds_and_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "fix.diff").write_text("FLIP_ALL")
            (d / "other.diff").write_text("FLIP_SOME")
            (d / "nudge.diff").write_text("NUDGE")
            self.assertEqual(_cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0-4", out="a").returncode, 0)
            self.assertEqual(_cli(d, "--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "3-7", out="b").returncode, 0)
            self.assertEqual(_cli(d, "--fix", "other.diff", "--harmless", "nudge.diff", "--seeds", "5-9", out="c").returncode, 0)
            self.assertEqual(
                _cli(
                    d,
                    "--fix",
                    "fix.diff",
                    "--harmless",
                    "nudge.diff",
                    "--seeds",
                    "5-9",
                    "--success",
                    "success>=0.5",
                    out="e",
                ).returncode,
                0,
            )
            # Overlap
            r = _cli(d, "--pool", "a", "b", out=None, scene=False)
            self.assertEqual(r.returncode, 2)
            self.assertIn("overlapping seeds cannot be pooled", r.stderr)
            self.assertIn("s:3", r.stderr)
            # Different fix diff
            r = _cli(d, "--pool", "a", "c", out=None, scene=False)
            self.assertEqual(r.returncode, 2)
            self.assertIn("different fix diffs", r.stderr)
            # Different --success
            r = _cli(d, "--pool", "a", "e", out=None, scene=False)
            self.assertEqual(r.returncode, 2)
            self.assertIn("different --success", r.stderr)
            # Fewer than 2 dirs / combined with --fix / missing flips.json / invalid JSON / malformed row
            self.assertEqual(_cli(d, "--pool", "a", out=None, scene=False).returncode, 2)
            self.assertEqual(_cli(d, "--pool", "a", "b", "--fix", "fix.diff", out=None, scene=False).returncode, 2)
            self.assertEqual(_cli(d, "--pool", "a", "missing_dir", out=None, scene=False).returncode, 2)
            (d / "bad_json").mkdir()
            (d / "bad_json/flips.json").write_text("{")
            self.assertEqual(_cli(d, "--pool", "a", "bad_json", out=None, scene=False).returncode, 2)
            (d / "not_fix").mkdir()
            (d / "not_fix/flips.json").write_text('{"results": "bad"}')
            self.assertEqual(_cli(d, "--pool", "a", "not_fix", out=None, scene=False).returncode, 2)
            (d / "bad_row").mkdir()
            (d / "bad_row/flips.json").write_text('{"diffs": {}, "success": "success>=1", "results": [{"scene": "s"}]}')
            self.assertEqual(_cli(d, "--pool", "a", "bad_row", out=None, scene=False).returncode, 2)

    def test_pool_inert_legacy_and_incomplete(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            _setup_workspace(d)
            (d / "inert.diff").write_text("INERT")
            (d / "nudge.diff").write_text("NUDGE")
            self.assertEqual(_cli(d, "--fix", "inert.diff", "--harmless", "nudge.diff", "--seeds", "0-4", out="i1").returncode, 0)
            self.assertEqual(_cli(d, "--fix", "inert.diff", "--harmless", "nudge.diff", "--seeds", "5-9", out="i2").returncode, 0)
            # Remove "inert" key from i1 to exercise legacy fallback
            j1 = json.loads((d / "i1/flips.json").read_text())
            j1.pop("inert", None)
            (d / "i1/flips.json").write_text(json.dumps(j1))
            r = _cli(d, "--pool", "i1", "i2", out="ipool", scene=False)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads((d / "ipool/flips.json").read_text())["verdict"], "no effect")

            # Pooling with an error in one folder returns incomplete (exit 1)
            j2 = json.loads((d / "i2/flips.json").read_text())
            j2["errors"] = ["boom"]
            (d / "i2/flips.json").write_text(json.dumps(j2))
            r_err = _cli(d, "--pool", "i1", "i2", out="ipool_err", scene=False)
            self.assertEqual(r_err.returncode, 1)
            self.assertEqual(json.loads((d / "ipool_err/flips.json").read_text())["verdict"], "incomplete")


if __name__ == "__main__":
    unittest.main()

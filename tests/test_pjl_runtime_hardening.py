"""Tests for runtime hardening of lib/common.py, cost.py, launch.py, and suite.py (#174, #178, #180, #182, #188, #191)."""

import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


common = load("pjl_hardening_common", FW / "lib" / "common.py")
cost = load("pjl_hardening_cost", FW / "cost.py")
launch = load("pjl_hardening_launch", FW / "launch.py")
suite = load("pjl_hardening_suite", FW / "suite.py")
export_mod = load("pjl_hardening_export", FW / "export.py")


def pid_gone(pid, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.02)
    return False


def init_git_repo(repo, files=None):
    repo.mkdir(parents=True, exist_ok=True)
    who = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, capture_output=True)
    for rel, content in (files or {"a.txt": "1\n"}).items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), *who, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), *who, "commit", "-q", "-m", "init"], check=True, capture_output=True)
    res = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, text=True, capture_output=True)
    return res.stdout.strip()


def commit_git_file(repo, rel, content, msg="update"):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), *who, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), *who, "commit", "-q", "--allow-empty", "-m", msg], check=True, capture_output=True)
    res = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, text=True, capture_output=True)
    return res.stdout.strip()


class CommonHardening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-common-hard-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def test_pjl_slots_parsing(self):
        for raw, expected in ((None, 1), ("", 1), ("not-a-number", 1), ("0", 1), ("-3", 1), ("1", 1), ("4", 4)):
            env = {k: v for k, v in os.environ.items() if k != "PJL_SLOTS"}
            if raw is not None:
                env["PJL_SLOTS"] = raw
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(common.pjl_slots(), expected, raw)

    def test_run_json_completeness_atomic_write_and_interrupt_marker(self):
        self.assertTrue(common.is_complete_run_json({"wall_s": 1.25}))
        self.assertTrue(common.is_complete_run_json({"wall_s": 1.5, "status": "failed"}))
        for bad in (
            None,
            [],
            {},
            {"wall_s": 0},
            {"wall_s": -1.0},
            {"wall_s": True},
            {"wall_s": float("nan")},
            {"wall_s": 1.5, "status": "interrupted"},
            {"wall_s": 1.5, "status": "aborted"},
            {"wall_s": 1.5, "status": "running"},
            {"wall_s": 1.5, "status": "incomplete"},
        ):
            self.assertFalse(common.is_complete_run_json(bad), bad)

        rj = self.tmp / "runs" / "r1" / "run.json"
        with self.assertRaises(ValueError):
            common.write_run_json(rj, {"seed": 0}, complete=True)
        self.assertFalse(rj.exists())

        common.write_run_json(rj, {"seed": 0, "wall_s": 2.5}, complete=True)
        self.assertEqual(json.loads(rj.read_text()), {"seed": 0, "wall_s": 2.5})

        rj2 = self.tmp / "runs" / "r2" / "run.json"
        common.write_run_json(rj2, {"seed": 1}, complete=False)
        self.assertEqual(json.loads(rj2.read_text())["status"], "interrupted")

        rj3 = self.tmp / "runs" / "r3" / "run.json"
        common.write_run_json(rj3, {"seed": 2, "status": "aborted"}, complete=False)
        self.assertEqual(json.loads(rj3.read_text())["status"], "aborted")

        # Mark an existing partial file, a corrupt file, and a missing file
        partial = self.tmp / "runs" / "p" / "run.json"
        partial.parent.mkdir(parents=True)
        partial.write_text('{"seed": 7}')
        res = common.mark_run_interrupted(partial, wall_s=3.456, reason="killed mid-run")
        self.assertEqual(res["seed"], 7)
        self.assertEqual(res["status"], "interrupted")
        self.assertEqual(res["interrupted_reason"], "killed mid-run")
        self.assertEqual(res["wall_s"], 3.46)
        self.assertFalse(common.is_complete_run_json(res))

        corrupt = self.tmp / "runs" / "c" / "run.json"
        corrupt.parent.mkdir(parents=True)
        corrupt.write_text('{"seed": ')
        res_c = common.mark_run_interrupted(corrupt, reason="truncated")
        self.assertEqual(res_c, {"status": "interrupted", "interrupted_reason": "truncated"})

        # Temp file cleaned up on write error
        with mock.patch.object(Path, "replace", side_effect=OSError("disk full")), self.assertRaises(OSError):
            common.write_run_json(self.tmp / "runs" / "fail" / "run.json", {"wall_s": 1.0})
        self.assertEqual(list((self.tmp / "runs" / "fail").glob(".run.json.*.tmp")), [])

    def test_companion_commits_formats_and_live_heads(self):
        self.assertEqual(common.companion_commits(self.tmp), {})
        (self.tmp / "sim").mkdir()
        (self.tmp / "sim/version.json").write_text("{broken")
        self.assertEqual(common.companion_commits(self.tmp), {})
        (self.tmp / "sim/version.json").write_text("[]")
        self.assertEqual(common.companion_commits(self.tmp), {})

        clone_sha = init_git_repo(self.tmp / "sim/robocasa")
        fix_sha = init_git_repo(self.tmp / "pjl/fixes/runs/robocasa")
        (self.tmp / "sim/version.json").write_text(
            json.dumps(
                {
                    "commit": "0" * 40,
                    "companions": [
                        {"name": "robocasa", "commit": "pinned123", "clone": "sim/robocasa"},
                        {"name": "empty_entry"},
                        "ignored",
                    ],
                }
            )
        )
        got = common.companion_commits(self.tmp)
        self.assertEqual(got, {"robocasa": {"pinned": "pinned123", "clone_head": clone_sha, "fix_head": fix_sha}})

        new_fix_sha = commit_git_file(self.tmp / "pjl/fixes/runs/robocasa", "fix.py", "x = 2\n")
        self.assertEqual(common.companion_commits(self.tmp)["robocasa"]["fix_head"], new_fix_sha)
        self.assertNotIn("fix_dirty", common.companion_commits(self.tmp)["robocasa"])

        # Uncommitted tracked edit + untracked file in companion checkout change dirty digest
        (self.tmp / "pjl/fixes/runs/robocasa/fix.py").write_text("x = 3\n")
        dirty1 = common.companion_commits(self.tmp)["robocasa"]["fix_dirty"]
        (self.tmp / "pjl/fixes/runs/robocasa/fix.py").write_text("x = 4\n")
        dirty2 = common.companion_commits(self.tmp)["robocasa"]["fix_dirty"]
        self.assertNotEqual(dirty1, dirty2)

        untracked_dir = self.tmp / "sim/robocasa/extra_assets"
        untracked_dir.mkdir()
        (untracked_dir / "item.xml").write_text("<a/>")
        clone_dirty1 = common.companion_commits(self.tmp)["robocasa"]["clone_dirty"]
        (untracked_dir / "item.xml").write_text("<b/>")
        clone_dirty2 = common.companion_commits(self.tmp)["robocasa"]["clone_dirty"]
        self.assertNotEqual(clone_dirty1, clone_dirty2)

        # Dict format + explicit version_file
        alt = self.tmp / "alt_version.json"
        alt.write_text(json.dumps({"companions": {"a": "sha_a", "b": {"commit": "sha_b"}, "": "skip", "c": 123}}))
        self.assertEqual(common.companion_commits(self.tmp, alt), {"a": {"pinned": "sha_a"}, "b": {"pinned": "sha_b"}})

    def test_linux_pdeathsig_helper(self):
        fake_libc = mock.Mock()
        with mock.patch("ctypes.CDLL", return_value=fake_libc) as cdll:
            common._set_pdeathsig()
        cdll.assert_called_once_with(None)
        fake_libc.prctl.assert_called_once_with(1, int(signal.SIGKILL), 0, 0, 0)

    def test_run_capped_kills_process_group_on_timeout_and_sigterm(self):
        fake_cap = self.tmp / "capped.sh"
        fake_cap.write_text('#!/bin/sh\nexec "$@"\n')
        fake_cap.chmod(0o755)

        # 1. Timeout kills child and SIGTERM-ignoring grandchild
        pid_file = self.tmp / "timeout_pids"
        sleeper = self.tmp / "sleeper.py"
        sleeper.write_text(
            "import os, subprocess, sys, time\n"
            "gc = subprocess.Popen([sys.executable, '-c', "
            "'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'])\n"
            "open(sys.argv[1] + '.new', 'w').write(f'{os.getpid()} {gc.pid}')\n"
            "os.replace(sys.argv[1] + '.new', sys.argv[1])\n"
            "time.sleep(60)\n"
        )
        with (
            mock.patch.object(common, "CAPPED", fake_cap),
            mock.patch.object(common, "memfree_mb", return_value=8192),
            self.assertRaises(subprocess.TimeoutExpired),
        ):
            common.run_capped([sys.executable, str(sleeper), str(pid_file)], timeout=0.6)
        self.assertTrue(pid_file.is_file())
        for pid in map(int, pid_file.read_text().split()):
            self.assertTrue(pid_gone(pid), f"pid {pid} survived timeout")

        # 2. SIGTERM to parent calling run_capped kills child + grandchild
        sig_pids = self.tmp / "sig_pids"
        runner = (
            "import sys; from pathlib import Path\n"
            f"sys.path.insert(0, {str(FW / 'lib')!r})\n"
            "import common\n"
            f"common.CAPPED = Path({str(fake_cap)!r})\n"
            f"common.run_capped([sys.executable, {str(sleeper)!r}, {str(sig_pids)!r}], check_mem=False)\n"
        )
        parent = subprocess.Popen([sys.executable, "-c", runner], start_new_session=True, stderr=subprocess.DEVNULL)
        self.addCleanup(parent.wait)
        self.addCleanup(parent.kill)
        deadline = time.monotonic() + 10
        while not sig_pids.is_file() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(sig_pids.is_file(), "child did not write pids")
        os.kill(parent.pid, signal.SIGTERM)
        rc = parent.wait(timeout=10)
        self.assertEqual(rc, 128 + signal.SIGTERM)
        for pid in map(int, sig_pids.read_text().split()):
            self.assertTrue(pid_gone(pid), f"pid {pid} survived parent SIGTERM")


class CostHardening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-cost-hard-")
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.d = Path(tmp.name).resolve()
        os.chdir(self.d)
        (self.d / "f.diff").write_text("diff v1")

    def run_cost(self, *args, fix="f.diff", out_dir="o"):
        out, err = io.StringIO(), io.StringIO()
        argv = ["cost.py", "--out", out_dir, "--fix", fix, *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cost.main()
        return code, out.getvalue(), err.getvalue()

    def test_mid_run_held_back_stops_and_excludes_throttled_pair(self):
        def fake_one(cmd, out):
            return {"wall_s": 1.0, "peak_rss_mb": 50}

        # Case A: throttled AFTER pair 1 (pair 0 was clean)
        # Calls to held_back(): startup (F), pair0 before (F), pair0 after (F), pair1 before (F), pair1 after (T)
        states = iter([False, False, False, False, True])
        with (
            mock.patch.object(cost, "one", fake_one),
            mock.patch.object(cost, "held_back", side_effect=lambda: next(states, True)),
        ):
            code, out, err = self.run_cost("--env", "e=run {side}", out_dir="o_after")
        self.assertEqual(code, 3, err)
        self.assertTrue(out.startswith("undecided:"), out)
        self.assertIn("held back at background priority", out)
        self.assertIn("ran while held back", err)
        rec = json.loads((self.d / "o_after/cost.json").read_text())
        self.assertEqual(rec["verdict"], "undecided")
        self.assertEqual(rec["held_back_pairs"], [{"env": "e", "pair": 1, "when": "after"}])
        throttled_rows = [r for r in rec["runs"] if r.get("held_back")]
        self.assertEqual(len(throttled_rows), 2)
        cached_lines = [json.loads(ln) for ln in (self.d / "o_after/pairs.jsonl").read_text().splitlines() if ln.strip()]
        self.assertEqual([c["pair"] for c in cached_lines], [0])  # pair 1 was NOT cached

        # Case B: throttled BEFORE pair 0 (nothing clean yet)
        states_b = iter([False, True])
        with (
            mock.patch.object(cost, "one", fake_one),
            mock.patch.object(cost, "held_back", side_effect=lambda: next(states_b, True)),
        ):
            code, out, err = self.run_cost("--env", "e=run {side}", out_dir="o_before")
        self.assertEqual(code, 3, err)
        self.assertIn("no complete clean rounds timed", out)
        self.assertIn("skipped before timing", err)

        # Case C: throttled during warmup (before and after)
        for label, seq in (("before_warmup", [False, True]), ("after_warmup", [False, False, True])):
            with self.subTest(label):
                it = iter(seq)
                with (
                    mock.patch.object(cost, "one", fake_one),
                    mock.patch.object(cost, "held_back", side_effect=lambda it=it: next(it, True)),
                ):
                    code, out, err = self.run_cost("--env", "e=run {side}", "--warmup", "1", out_dir=f"o_{label}")
                self.assertEqual(code, 3, err)
                self.assertIn("warmup", err)

    def test_fresh_flag_and_companion_commit_cache_key(self):
        comp_repo = self.d / "pjl/fixes/runs/robocasa"
        sha1 = init_git_repo(comp_repo, {"asset.xml": "<v1/>"})
        (self.d / "sim").mkdir()
        (self.d / "sim/version.json").write_text(
            json.dumps({"commit": "0" * 40, "companions": [{"name": "robocasa", "commit": sha1}]})
        )
        calls = []

        def fake_one(cmd, out):
            calls.append(cmd)
            return {"wall_s": 1.0, "peak_rss_mb": 50}

        with mock.patch.object(cost, "one", fake_one), mock.patch.object(cost, "held_back", return_value=False):
            code, _, _ = self.run_cost("--env", "e=run {side}", "--max-runs", "4")
            self.assertEqual(code, 3)
            self.assertEqual(len(calls), 4)
            rec1 = json.loads((self.d / "o/cost.json").read_text())
            self.assertEqual(rec1["companions"]["robocasa"]["fix_head"], sha1)

            # Same state -> fully cached (0 new calls)
            calls.clear()
            code, _, _ = self.run_cost("--env", "e=run {side}", "--max-runs", "4")
            self.assertEqual(code, 3)
            self.assertEqual(len(calls), 0)

            # --fresh ignores cache and re-times all 4 runs
            calls.clear()
            code, _, _ = self.run_cost("--env", "e=run {side}", "--max-runs", "4", "--fresh")
            self.assertEqual(code, 3)
            self.assertEqual(len(calls), 4)

            # Advance companion commit without changing f.diff or sim/version.json -> cache invalidated!
            sha2 = commit_git_file(comp_repo, "asset.xml", "<v2/>")
            calls.clear()
            code, _, _ = self.run_cost("--env", "e=run {side}", "--max-runs", "4")
            self.assertEqual(code, 3)
            self.assertEqual(len(calls), 4)
            rec2 = json.loads((self.d / "o/cost.json").read_text())
            self.assertEqual(rec2["companions"]["robocasa"]["fix_head"], sha2)

            # Uncommitted edit in companion repo also invalidates cache_key and forces re-timing!
            (comp_repo / "asset.xml").write_text("<v3-uncommitted/>")
            calls.clear()
            code, _, _ = self.run_cost("--env", "e=run {side}", "--max-runs", "4")
            self.assertEqual(code, 3)
            self.assertEqual(len(calls), 4)
            rec3 = json.loads((self.d / "o/cost.json").read_text())
            self.assertIn("fix_dirty", rec3["companions"]["robocasa"])

    def test_fresh_unlinks_stale_verdict_files_before_running(self):
        with (
            mock.patch.object(cost, "one", return_value={"wall_s": 1.0, "peak_rss_mb": 50}),
            mock.patch.object(cost, "held_back", return_value=False),
        ):
            code, _, _ = self.run_cost("--env", "e=run {side}")
        self.assertEqual(code, 0)
        self.assertTrue((self.d / "o/cost.json").is_file())
        self.assertTrue((self.d / "o/cost.md").is_file())

        # Failing --fresh run must NOT leave stale passing cost.json / cost.md behind
        with (
            mock.patch.object(cost, "one", side_effect=RuntimeError("boom")),
            mock.patch.object(cost, "held_back", return_value=False),
        ):
            code, _, err = self.run_cost("--env", "e=run {side}", "--fresh")
        self.assertEqual(code, 2, err)
        self.assertFalse((self.d / "o/cost.json").exists())
        self.assertFalse((self.d / "o/cost.md").exists())
        self.assertFalse((self.d / "o/pairs.jsonl").exists())

        # Re-create passing verdict, then run --fresh while held_back() is True at startup -> stale files unlinked!
        with (
            mock.patch.object(cost, "one", return_value={"wall_s": 1.0, "peak_rss_mb": 50}),
            mock.patch.object(cost, "held_back", return_value=False),
        ):
            self.assertEqual(self.run_cost("--env", "e=run {side}")[0], 0)
        with mock.patch.object(cost, "held_back", return_value=True):
            code, _, err = self.run_cost("--env", "e=run {side}", "--fresh")
        self.assertEqual(code, 3, err)
        self.assertFalse((self.d / "o/cost.json").exists())
        self.assertFalse((self.d / "o/cost.md").exists())
        self.assertFalse((self.d / "o/pairs.jsonl").exists())

    def test_stdout_progress_running_line_does_not_fail_complete_run_json(self):
        (self.d / "progress_run.py").write_text(
            "import json, pathlib, sys\n"
            "out = pathlib.Path(sys.argv[1])\n"
            "out.mkdir(parents=True, exist_ok=True)\n"
            "print(json.dumps({'status': 'running', 'step': 5}))\n"
            "(out / 'run.json').write_text(json.dumps({'wall_s': 1.25, 'peak_rss_mb': 64}))\n"
        )
        res = cost.one([sys.executable, str(self.d / "progress_run.py"), str(self.d / "run_out")], self.d / "run_out")
        self.assertEqual(res["wall_s"], 1.25)
        self.assertEqual(res["peak_rss_mb"], 64)

    def test_open_over_limit_warning_and_active_vs_inactive_breakdown(self):
        def fake_one(cmd, out):
            env, side = cmd[1], cmd[2]
            i = int(out.name.removeprefix("without").removeprefix("with"))
            if env == "active_fast":
                return {
                    "wall_s": 0.85 if side == "with" else 1.0,
                    "peak_rss_mb": 100,
                    "state_hash": "h_with" if side == "with" else "h_without",
                }
            if env == "inactive_ok":
                return {"wall_s": 1.02 if side == "with" else 1.0, "peak_rss_mb": 100, "state_hash": "same_hash"}
            # noisy_over: active, alternates +25% and -10% -> median ~ +6.1% (> 5% limit), stays open
            return {
                "wall_s": (1.25 if i % 2 == 0 else 0.9) if side == "with" else 1.0,
                "peak_rss_mb": 100,
                "state_hash": f"act_{side}_{i}",
            }

        args = [
            "--env",
            "active_fast=run active_fast {side}",
            "--env",
            "inactive_ok=run inactive_ok {side}",
            "--env",
            "noisy_over=run noisy_over {side}",
        ]
        with mock.patch.object(cost, "one", fake_one), mock.patch.object(cost, "held_back", return_value=False):
            code, out, err = self.run_cost(*args)
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("pass: run time "), out)
        self.assertEqual(len(out.splitlines()), 1)

        rec = json.loads((self.d / "o/cost.json").read_text())
        self.assertIn("noisy_over", rec["open_over_limit"])
        self.assertGreater(rec["open_over_limit"]["noisy_over"], 5.0)
        self.assertEqual(rec["breakdown"]["active"]["envs"], ["active_fast", "noisy_over"])
        self.assertEqual(rec["breakdown"]["inactive"]["envs"], ["inactive_ok"])
        self.assertAlmostEqual(rec["breakdown"]["inactive"]["median_pct"], 2.0, delta=0.2)

        md = (self.d / "o/cost.md").read_text()
        self.assertIn("warning: open environment(s) with median above 5 % limit: noisy_over", md)
        self.assertIn("active vs. inactive: active (2: active_fast, noisy_over)", md)
        self.assertIn("inactive/bit-identical (1: inactive_ok)", md)
        self.assertIn("warning: open environment(s) with median above 5 % limit", err)
        self.assertIn("active vs. inactive:", err)

        # Ensure export.py COST_LINE still parses a single unique run-time cost from cost.md
        matches = {float(x) + 0.0 for x in export_mod.COST_LINE.findall(md)}
        self.assertEqual(len(matches), 1, md)

    def test_interrupted_run_json_is_rejected(self):
        (self.d / "run.py").write_text(
            "import json, pathlib, sys\n"
            "out = pathlib.Path(sys.argv[1])\n"
            "out.mkdir(parents=True, exist_ok=True)\n"
            "(out / 'run.json').write_text(json.dumps({'wall_s': 1.0, 'status': 'interrupted'}))\n"
        )
        with mock.patch.object(cost, "held_back", return_value=False):
            code, _, err = self.run_cost("--env", f"e={sys.executable} run.py {{out}}", "--max-runs", "2")
        self.assertEqual(code, 2)
        self.assertIn("incomplete run (interrupted)", err)
        self.assertFalse(cost._valid_pair({"without": {"wall_s": 1.0, "status": "interrupted"}, "with": {"wall_s": 1.0}}))


class LaunchHardening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-launch-hard-")
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve() / "ws"
        shutil.copytree(FW, self.ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples", "cache"))
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))

    def configure_agent(self, script_path, role="scout"):
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(script_path))} {{prompt}}"
        (self.ws / "pjl/agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {role: {"cli": "fake", "model": None}},
                    "custom": {"fake": {"template": template, "output": "text"}},
                }
            )
        )

    def test_prompt_surfaces_pjl_slots_and_utc_timestamp(self):
        with mock.patch.dict(os.environ, {"PJL_SLOTS": "4"}):
            p = launch.prompt_for("judge", self.ws, case="lift-R01")
        self.assertIn("Active heavy-job slots (PJL_SLOTS): 4.", p)
        self.assertRegex(p, r"Launch start \(UTC\): \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\.")

        script = self.ws / "ok.py"
        script.write_text("print('ok')\n")
        self.configure_agent(script, role="scout")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        env["PJL_SLOTS"] = "3"
        r = subprocess.run(
            [sys.executable, "pjl/launch.py", "scout", "--dry-run"], cwd=self.ws, env=env, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Active heavy-job slots (PJL_SLOTS): 3.", r.stdout)
        self.assertRegex(r.stdout, r"Launch start \(UTC\): \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\.")

    def test_held_back_warns_and_records_metadata(self):
        lib = mock.Mock()
        lib.installed.return_value = True
        lib.run.return_value = 0
        lib.build_argv.return_value = (["fake"], ["fake"])
        fake_agent = {"id": "fake", "name": "Fake", "program": "fake", "tested": False}
        choose = mock.Mock()
        choose.shared.return_value = lib
        choose.role_agent.return_value = (fake_agent, None)
        choose.NotConfigured = KeyError
        choose.hard_limit.return_value = None

        for extra, expect_run in ((["--dry-run"], False), ([], True)):
            with self.subTest(extra=extra):
                out, err = io.StringIO(), io.StringIO()
                with (
                    mock.patch.object(launch, "choose_agents", return_value=choose),
                    mock.patch.object(launch, "held_back", return_value=True),
                    mock.patch.object(launch.Path, "cwd", return_value=self.ws),
                    mock.patch.object(sys, "argv", ["launch.py", "scout", *extra]),
                    contextlib.redirect_stdout(out),
                    contextlib.redirect_stderr(err),
                ):
                    code = launch.main()
                self.assertEqual(code, 0)
                self.assertIn("launch.py: warning:", err.getvalue())
                self.assertIn("background priority", err.getvalue())
                if expect_run:
                    self.assertTrue(lib.run.call_args.kwargs["record"]["held_back"])

    def test_sigterm_and_sigint_stop_child_group_and_mark_interrupted(self):
        for sig, expected_rc in ((signal.SIGTERM, 128 + signal.SIGTERM), (signal.SIGINT, 130)):
            with self.subTest(sig=sig.name):
                # Clean logs & runs between subtests
                shutil.rmtree(self.ws / "pjl/logs", ignore_errors=True)
                shutil.rmtree(self.ws / "pjl/cases", ignore_errors=True)
                partial_rj = self.ws / "pjl/cases/s-R01/runs/seed_0/run.json"
                complete_rj = self.ws / "pjl/cases/s-R01/runs/seed_1/run.json"
                cache_rj = self.ws / "pjl/cache/ignored/run.json"
                cache_rj.parent.mkdir(parents=True, exist_ok=True)
                cache_rj.write_text('{"seed": 99}')
                pids_file = self.ws / f"pids_{sig.name}"

                agent_script = self.ws / "agent_hang.py"
                agent_script.write_text(
                    "import json, os, pathlib, subprocess, sys, time\n"
                    f"partial = pathlib.Path({str(partial_rj)!r})\n"
                    "partial.parent.mkdir(parents=True, exist_ok=True)\n"
                    "partial.write_text(json.dumps({'seed': 0, 'state_hash': 'abc'}))\n"
                    f"complete = pathlib.Path({str(complete_rj)!r})\n"
                    "complete.parent.mkdir(parents=True, exist_ok=True)\n"
                    "complete.write_text(json.dumps({'seed': 1, 'wall_s': 2.0}))\n"
                    "gc = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                    f"pf = pathlib.Path({str(pids_file)!r})\n"
                    "pf.with_suffix('.tmp').write_text(f'{os.getpid()} {gc.pid}')\n"
                    "pf.with_suffix('.tmp').replace(pf)\n"
                    "time.sleep(60)\n"
                )
                self.configure_agent(agent_script, role="scout")
                env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
                # Ensure SIGINT raises KeyboardInterrupt even when run without a controlling terminal
                launcher_code = (
                    "import runpy, signal, sys\n"
                    "signal.signal(signal.SIGINT, signal.default_int_handler)\n"
                    "sys.argv = ['pjl/launch.py', 'scout', '--note', 'Round 02.']\n"
                    "sys.exit(runpy.run_path('pjl/launch.py')['main']())\n"
                )
                proc = subprocess.Popen(
                    [sys.executable, "-c", launcher_code],
                    cwd=self.ws,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    start_new_session=True,
                )
                self.addCleanup(proc.wait)
                self.addCleanup(proc.kill)
                deadline = time.monotonic() + 15
                while not pids_file.is_file() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(pids_file.is_file(), "agent did not start")
                pids = [int(x) for x in pids_file.read_text().split()]
                os.killpg(proc.pid, sig)
                _, stderr = proc.communicate(timeout=15)
                self.assertEqual(proc.returncode, expected_rc, stderr)
                self.assertIn(f"launch.py: scout interrupted (exit {expected_rc})", stderr)
                for pid in pids:
                    self.assertTrue(pid_gone(pid), f"pid {pid} survived {sig.name}")

                lines = (self.ws / "pjl/logs/launches.jsonl").read_text().splitlines()
                self.assertEqual(len(lines), 1)
                rec = json.loads(lines[0])
                self.assertEqual(
                    (rec["phase"], rec["exit"], rec["status"], rec["interrupted"]),
                    ("scout", expected_rc, "interrupted", True),
                )
                self.assertEqual(rec["round"], 2)
                self.assertIsInstance(rec["seconds"], (int, float))

                partial_data = json.loads(partial_rj.read_text())
                self.assertEqual(partial_data["status"], "interrupted")
                self.assertFalse(common.is_complete_run_json(partial_data))
                self.assertEqual(json.loads(complete_rj.read_text()), {"seed": 1, "wall_s": 2.0})
                self.assertEqual(json.loads(cache_rj.read_text()), {"seed": 99})

    def test_nonzero_exit_marks_partial_run_json(self):
        partial_rj = self.ws / "pjl/cases/s-R01/runs/seed_0/run.json"
        agent_script = self.ws / "agent_fail.py"
        agent_script.write_text(
            "import json, pathlib, sys\n"
            f"p = pathlib.Path({str(partial_rj)!r})\n"
            "p.parent.mkdir(parents=True, exist_ok=True)\n"
            "p.write_text(json.dumps({'seed': 0}))\n"
            "sys.exit(1)\n"
        )
        self.configure_agent(agent_script, role="scout")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        r = subprocess.run([sys.executable, "pjl/launch.py", "scout"], cwd=self.ws, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        data = json.loads(partial_rj.read_text())
        self.assertEqual(data["status"], "interrupted")
        self.assertIn("role exited 1", data["interrupted_reason"])

    def test_lock_contention_does_not_mark_active_run_json(self):
        import fcntl

        logs = self.ws / "pjl/logs"
        logs.mkdir(parents=True, exist_ok=True)
        in_progress = self.ws / "pjl/cases/s-R01/runs/active/run.json"
        in_progress.parent.mkdir(parents=True, exist_ok=True)
        in_progress.write_text(json.dumps({"seed": 0}))
        script = self.ws / "ok.py"
        script.write_text("print('ok')\n")
        self.configure_agent(script, role="scout")
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        with (logs / ".lock").open("a") as lock_fh:
            fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            r = subprocess.run([sys.executable, "pjl/launch.py", "scout"], cwd=self.ws, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 3, r.stderr)
        # Active role's in-progress run.json must remain untouched
        self.assertEqual(json.loads(in_progress.read_text()), {"seed": 0})

    def test_interrupted_before_log_file_allocates_next_nn(self):
        logs = self.ws / "pjl/logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "scout-01.jsonl").write_text("old\n")
        (logs / "launches.jsonl").write_text(json.dumps({"phase": "scout", "nn": 1}) + "\n")
        # No new transcript created before interrupt -> must allocate nn=2, not reuse nn=1
        self.assertEqual(launch._next_nn_from_logs(logs, "scout", {"scout-01.jsonl"}), 2)
        (logs / "launches.jsonl").write_text(
            json.dumps({"phase": "scout", "nn": 1}) + "\n" + json.dumps({"phase": "scout", "nn": 2}) + "\n"
        )
        self.assertEqual(launch._next_nn_from_logs(logs, "scout", {"scout-01.jsonl"}), 3)
        # When a new transcript WAS created during this launch, use its nn
        (logs / "scout-04.jsonl").write_text("cur\n")
        self.assertEqual(launch._next_nn_from_logs(logs, "scout", {"scout-01.jsonl"}), 4)

    def test_fallback_without_lib_common(self):
        with tempfile.TemporaryDirectory() as t:
            pjl_dir = Path(t) / "pjl"
            pjl_dir.mkdir()
            bare = pjl_dir / "launch.py"
            shutil.copy2(FW / "launch.py", bare)
            mod = load("pjl_launch_bare", bare)
            self.assertIsNone(mod._COMMON)
            self.assertFalse(mod.held_back())
            with mock.patch.dict(os.environ, {"PJL_SLOTS": ""}):
                self.assertEqual(mod.active_slots(), 1)
            with mock.patch.dict(os.environ, {"PJL_SLOTS": "bad"}):
                self.assertEqual(mod.active_slots(), 1)
            with mock.patch.dict(os.environ, {"PJL_SLOTS": "5"}):
                self.assertEqual(mod.active_slots(), 5)
            self.assertEqual(mod.mark_incomplete_runs(pjl_dir, 0.0), [])
            with mod._signals_as_exit():
                handler = signal.getsignal(signal.SIGTERM)
                self.assertTrue(callable(handler))
                with self.assertRaises(SystemExit) as cm:
                    handler(signal.SIGTERM, None)
                self.assertEqual(cm.exception.code, 128 + signal.SIGTERM)

        # Edge cases on mark_incomplete_runs and _record_interrupted_launch
        old_rj = self.ws / "pjl/cases/s-R01/runs/old/run.json"
        old_rj.parent.mkdir(parents=True, exist_ok=True)
        old_rj.write_text('{"seed": 0}')
        os.utime(old_rj, (1000, 1000))
        already_rj = self.ws / "pjl/cases/s-R01/runs/already/run.json"
        already_rj.parent.mkdir(parents=True, exist_ok=True)
        already_rj.write_text('{"status": "interrupted"}')
        self.assertEqual(launch.mark_incomplete_runs(self.ws / "pjl", time.time()), [])

        logs = self.ws / "pjl/logs"
        logs.mkdir(parents=True, exist_ok=True)
        self.assertEqual(launch._next_nn_from_logs(logs, "scout", set()), 1)
        (logs / "launches.jsonl").write_text('{"phase": "scout"}\n')
        launch._record_interrupted_launch(logs, "scout", 0, set(), {}, {"id": "a"}, "a", None, "2026-01-01T00:00:00Z", 1.0, 143)
        self.assertEqual(len((logs / "launches.jsonl").read_text().splitlines()), 1)


class SuiteHardening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-suite-hard-")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve()
        self.repo = self.d / "repo"
        self.cache = self.d / "cache"
        self.py = self.d / "fake_pytest"
        self.py.write_text(
            f"#!{sys.executable}\n"
            "import json, os, pathlib, shlex, sys\n"
            "if sys.argv[1] == '-c':\n"
            "    sys.exit(print('fake py 3.99'))\n"
            "args = shlex.split(os.environ['PYTEST_ADDOPTS'])\n"
            "collect_only = '--collect-only' in args\n"
            "wanted = [a for a in args if a.startswith('test_')]\n"
            "files = sorted({w.split('::')[0] for w in wanted} or map(str, pathlib.Path().rglob('test_*.py')))\n"
            "def say(**e):\n"
            "    with open(os.environ['PJL_SUITE_EVENTS'], 'a') as f:\n"
            "        f.write(json.dumps(e) + '\\n')\n"
            "collected, code = [], 0\n"
            "for file in files:\n"
            "    for line in pathlib.Path(file).read_text().splitlines():\n"
            "        name, check = line.split(None, 1)\n"
            "        tid = f'{file}::{name}'\n"
            "        if wanted and file not in wanted and tid not in wanted:\n"
            "            continue\n"
            "        if collect_only:\n"
            "            collected.append(tid)\n"
            "            continue\n"
            "        say(start=tid)\n"
            "        try:\n"
            "            ok = bool(eval(check, {'Path': pathlib.Path, 'time': __import__('time')}))\n"
            "        except Exception:\n"
            "            ok = False\n"
            "        outcome = 'passed' if ok else 'failed'\n"
            "        code = code or int(not ok)\n"
            "        say(test=tid, outcome=outcome)\n"
            "if collect_only:\n"
            "    say(collected=collected)\n"
            "say(finished=code)\n"
            "sys.exit(code)\n"
        )
        self.py.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_ADDOPTS", "CAP", "PJL_CAP_MAX", "PJL_CAP_SWAP")}
        real_sleep = time.sleep
        for p in (
            mock.patch.dict(os.environ, {**env, "PJL_CAP_MODE": "none", "PJL_SLOT_DIR": str(self.d / "slots")}, clear=True),
            mock.patch.object(suite, "CACHE", self.cache),
            mock.patch.object(suite.time, "sleep", lambda _: real_sleep(0.01)),
        ):
            p.start()
            self.addCleanup(p.stop)

    def run_suite(self, rev, *args):
        out, err = io.StringIO(), io.StringIO()
        argv = ["suite.py", "--repo", str(self.repo), "--py", str(self.py), "--rev", rev, *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = suite.main()
            except SystemExit as e:
                code = e.code
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def test_link_assets_symlinks_readonly_and_isolates_cache(self):
        rev = init_git_repo(
            self.repo,
            {
                "pkg/models/__init__.py": "# tracked\n",
                "test_a.py": (
                    "t_asset Path('assets/data.txt').read_text() == 'hello'\n"
                    "t_merged Path('pkg/models/__init__.py').is_file() and Path('pkg/models/extra/mesh.obj').read_text() == 'm'\n"
                ),
            },
        )
        src_assets = self.d / "readonly_assets"
        src_assets.mkdir()
        (src_assets / "data.txt").write_text("hello")
        src_models = self.d / "readonly_models"
        (src_models / "extra").mkdir(parents=True)
        (src_models / "extra/mesh.obj").write_text("m")
        (src_models / "__init__.py").write_text("# should not overwrite tracked\n")
        # Make source dirs read-only to guarantee suite.py never mutates them
        src_assets.chmod(0o555)
        src_models.chmod(0o555)
        self.addCleanup(lambda: (src_assets.chmod(0o755), src_models.chmod(0o755)))

        # Without assets: tests fail
        code_no, out_no, err_no = self.run_suite(rev)
        self.assertEqual((code_no, out_no["counts"]), (0, {"failed": 2}))
        self.assertIn(f"[{rev[:12]}] running", err_no)
        self.assertIn(f"[{rev[:12]}] done in", err_no)

        # With --link-assets: tests pass, cache key differs from no-assets run
        code, out, err = self.run_suite(rev, "--link-assets", f"{src_assets}:assets", "--link-assets", f"{src_models}:pkg/models")
        self.assertEqual((code, out["kept"], out["counts"]), (0, False, {"passed": 2}), err)

        # Second run hits cache and prints cached progress line
        code2, out2, err2 = self.run_suite(
            rev, "--link-assets", f"{src_assets}:assets", "--link-assets", f"{src_models}:pkg/models"
        )
        self.assertEqual((code2, out2["kept"]), (0, True))
        self.assertIn(f"[{rev[:12]}] cached", err2)

        # Verify file-level symlinks inside real directories in overlay tree (new files stay out of source!)
        linked_trees = [p for p in (self.cache / "trees").iterdir() if "-assets-" in p.name]
        self.assertEqual(len(linked_trees), 1)
        lt = linked_trees[0]
        self.assertTrue((lt / "assets").is_dir() and not (lt / "assets").is_symlink())
        self.assertTrue((lt / "assets/data.txt").is_symlink())
        self.assertEqual((lt / "assets/data.txt").resolve(), src_assets / "data.txt")
        self.assertTrue((lt / "pkg/models/extra").is_dir() and not (lt / "pkg/models/extra").is_symlink())
        self.assertTrue((lt / "pkg/models/extra/mesh.obj").is_symlink())
        self.assertEqual((lt / "pkg/models/__init__.py").read_text(), "# tracked\n")

        # Creating a new file in the overlay asset directory works even though src_assets is 0o555 (never touches src!)
        (lt / "assets/generated.tmp").write_text("temp")
        self.assertFalse((src_assets / "generated.tmp").exists())

        # --fresh rebuilds the overlay checkout, removing leftover files in the overlay
        code_f, out_f, err_f = self.run_suite(
            rev, "--fresh", "--link-assets", f"{src_assets}:assets", "--link-assets", f"{src_models}:pkg/models"
        )
        self.assertEqual((code_f, out_f["kept"], out_f["counts"]), (0, False, {"passed": 2}), err_f)
        self.assertFalse((lt / "assets/generated.tmp").exists())

        # Modifying an asset file invalidates both overlay key and suite result cache!
        src_assets.chmod(0o755)
        (src_assets / "data.txt").write_text("hello_updated")
        src_assets.chmod(0o555)
        code_m, out_m, _ = self.run_suite(
            rev, "--link-assets", f"{src_assets}:assets", "--link-assets", f"{src_models}:pkg/models"
        )
        self.assertEqual((code_m, out_m["kept"], out_m["counts"]), (0, False, {"failed": 1, "passed": 1}))

        # Single-file --link-assets and idempotent re-link
        single_tree = self.d / "single_tree"
        single_tree.mkdir()
        single_file = self.d / "single.bin"
        single_file.write_text("bin")
        suite._apply_one_link(single_tree, single_file, Path("sub/single.bin"), "test")
        self.assertTrue((single_tree / "sub/single.bin").is_symlink())
        suite._apply_one_link(single_tree, single_file, Path("sub/single.bin"), "test")  # idempotent

    def test_assets_from_skips_git_tracked_files_and_keeps_only_after(self):
        before = init_git_repo(
            self.repo,
            {
                "pkg/mod.py": "v1\n",
                "test_a.py": (
                    "t_code Path('pkg/mod.py').read_text() == 'v1\\n'\n"
                    "t_dl Path('pkg/downloads/big.bin').read_text() == 'blob'\n"
                    "t_no_new not Path('pkg/new_mod.py').exists()\n"
                    "t_nogit not Path('.git').exists()\n"
                ),
            },
        )
        # Fix commit adds tracked pkg/new_mod.py and test_new.py, and modifies pkg/mod.py
        (self.repo / "pkg/new_mod.py").write_text("new_feature\n")
        (self.repo / "test_new.py").write_text(
            "t_new Path('pkg/new_mod.py').read_text() == 'new_feature\\n' "
            "and Path('pkg/downloads/big.bin').read_text() == 'blob'\n"
        )
        after = commit_git_file(self.repo, "pkg/mod.py", "v1\n", "add new feature and test")

        # Add untracked downloaded assets directly inside self.repo (checked out at `after`)
        (self.repo / "pkg/downloads").mkdir(parents=True)
        (self.repo / "pkg/downloads/big.bin").write_text("blob")
        (self.repo / "__pycache__").mkdir()

        # Run --against before using --assets-from self.repo:
        # `before` must NOT receive tracked pkg/new_mod.py or test_new.py, only untracked pkg/downloads/big.bin!
        code, out, err = self.run_suite(
            after, "--against", before, "--tests", "test_a.py", "test_new.py", "--assets-from", str(self.repo)
        )
        self.assertEqual(code, 1, err)  # test_a::t_no_new passed on before (no new_mod) and failed on after (has new_mod)
        self.assertEqual(out["only_after"], ["test_new.py"])
        self.assertEqual(
            out["changed"],
            ["test_a.py::t_no_new: passed -> failed", "test_new.py::t_new: absent -> passed"],
        )
        self.assertEqual(out["against"]["counts"], {"passed": 4})
        self.assertEqual(out["counts"], {"passed": 4, "failed": 1})

        # Verify file-level symlinks (real directory, symlinked file) and no .git/__pycache__
        linked_trees = [p for p in (self.cache / "trees").iterdir() if "-assets-" in p.name]
        self.assertEqual(len(linked_trees), 2)
        for lt in linked_trees:
            self.assertTrue((lt / "pkg/downloads").is_dir() and not (lt / "pkg/downloads").is_symlink())
            self.assertTrue((lt / "pkg/downloads/big.bin").is_symlink())
            self.assertFalse((lt / ".git").exists())
            self.assertFalse((lt / "__pycache__").exists())

        # Also test non-git --assets-from directory
        plain_assets = self.d / "plain_assets"
        (plain_assets / "pkg/downloads").mkdir(parents=True)
        (plain_assets / "pkg/mod.py").write_text("stale\n")
        (plain_assets / "pkg/downloads/big.bin").write_text("blob")
        code_p, out_p, err_p = self.run_suite(before, "--assets-from", str(plain_assets))
        self.assertEqual((code_p, out_p["counts"]), (0, {"passed": 4}), err_p)

    def test_assets_from_tracked_symlink_keeps_real_assets_and_isolates_against(self):
        # Case 1: repo tracks symlink `assets -> pkg/assets` (sorts before `pkg`) with untracked `pkg/assets/big.bin`
        init_git_repo(
            self.repo,
            {
                "pkg/assets/.keep": "",
                "test_a.py": (
                    "t_real Path('pkg/assets/big.bin').read_text() == 'blob'\n"
                    "t_link Path('assets/big.bin').read_text() == 'blob'\n"
                ),
            },
        )
        (self.repo / "assets").symlink_to("pkg/assets")
        who = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.repo), *who, "add", "assets"], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(self.repo), *who, "commit", "-q", "-m", "track symlink"], check=True, capture_output=True
        )
        rev1 = subprocess.run(
            ["git", "-C", str(self.repo), "rev-parse", "HEAD"], check=True, text=True, capture_output=True
        ).stdout.strip()
        (self.repo / "pkg/assets/big.bin").write_text("blob")

        code1, out1, err1 = self.run_suite(rev1, "--assets-from", str(self.repo))
        self.assertEqual((code1, out1["counts"]), (0, {"passed": 2}), err1)

        # Case 2: fix commit adds tracked directory symlink `alias -> real` with untracked `real/data.bin`
        repo2 = self.d / "repo_sym"
        before = init_git_repo(
            repo2,
            {
                "real/info.txt": "ok\n",
                "test_a.py": "t_alias Path('alias/info.txt').exists() and Path('real/data.bin').read_text() == 'd'\n",
            },
        )
        (repo2 / "alias").symlink_to("real")
        subprocess.run(["git", "-C", str(repo2), *who, "add", "alias"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo2), *who, "commit", "-q", "-m", "add alias"], check=True, capture_output=True)
        after = subprocess.run(
            ["git", "-C", str(repo2), "rev-parse", "HEAD"], check=True, text=True, capture_output=True
        ).stdout.strip()
        (repo2 / "real/data.bin").write_text("d")

        old_repo = self.repo
        self.repo = repo2
        try:
            code2, out2, err2 = self.run_suite(after, "--against", before, "--assets-from", str(repo2))
        finally:
            self.repo = old_repo
        self.assertEqual(code2, 1, err2)
        self.assertEqual(out2["changed"], ["test_a.py::t_alias: failed -> passed"])

    def test_link_assets_validation_errors(self):
        rev = init_git_repo(self.repo, {"committed.txt": "x\n", "test_a.py": "t1 True\n"})
        src = self.d / "src_dir"
        src.mkdir()
        other = self.d / "other_dir"
        other.mkdir()

        bad_cases = [
            (["--link-assets", "no_colon"], "expected SRC:DEST"),
            (["--link-assets", f"{self.d / 'missing'}:dest"], "does not exist"),
            (["--link-assets", f"{src}:/abs/dest"], "must be a relative path"),
            (["--link-assets", f"{src}:../escape"], "must be a relative path"),
            (["--link-assets", f"{src}:."], "must be a relative path"),
            (["--link-assets", f"{src}:dup", "--link-assets", f"{other}:dup"], "duplicate destination"),
            (["--link-assets", f"{src}:committed.txt"], "already exists in the checkout"),
            (["--assets-from", str(self.d / "no_such_dir")], "not an existing directory"),
        ]
        for extra, expected in bad_cases:
            with self.subTest(extra=extra):
                code, out, err = self.run_suite(rev, *extra)
                self.assertEqual((code, out), (2, None))
                self.assertIn(expected, err)

        # Direct helper checks: symlink parent, conflicting symlink dest, overlap
        tree = self.d / "tree_check"
        tree.mkdir()
        (tree / "sym_parent").symlink_to(other)
        (tree / "sym_dest").symlink_to(other)
        for fn in (
            lambda: suite._apply_one_link(tree, src, Path("sym_parent/child"), "lbl"),
            lambda: suite._apply_one_link(tree, src, Path("sym_dest"), "lbl"),
            lambda: suite._apply_one_link(tree, tree, Path("x"), "lbl"),
        ):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                fn()
            self.assertEqual(cm.exception.code, 2)

    def test_progress_lines_on_split_and_single_process(self):
        rev = init_git_repo(
            self.repo,
            {"test_a.py": "t1 (time.sleep(0.05) or True)\n", "test_b.py": "t2 (time.sleep(0.05) or True)\n"},
        )
        # Single-process run emits per-file progress from run_pytest poll loop
        code_s, out_s, err_s = self.run_suite(rev)
        self.assertEqual((code_s, out_s["counts"]), (0, {"passed": 2}))
        self.assertIn(f"[{rev[:12]}] running (1 group(s))...", err_s)
        self.assertIn(f"[{rev[:12]}] test_a.py", err_s)
        self.assertIn(f"[{rev[:12]}] test_b.py", err_s)
        self.assertIn(f"[{rev[:12]}] done in", err_s)

        # Split-file run emits per-group [k/N] progress
        code, out, err = self.run_suite(rev, "--split", "file", "--jobs", "2")
        self.assertEqual((code, out["counts"]), (0, {"passed": 2}))
        self.assertIn(f"[{rev[:12]}] running (2 group(s))...", err)
        self.assertRegex(err, re.escape(f"[{rev[:12]}]") + r" 1/2 test_[ab]\.py \(1 passed\)")
        self.assertRegex(err, re.escape(f"[{rev[:12]}]") + r" 2/2 test_[ab]\.py \(1 passed\)")
        self.assertIn(f"[{rev[:12]}] done in", err)

    def test_prepare_tree_race_and_error_cleanup(self):
        rev = init_git_repo(self.repo, {"a.txt": "1\n"})
        src = self.d / "src_race"
        src.mkdir()
        (src / "f.bin").write_text("x")

        # Race: another caller creates the target dir right before rename
        real_rename = Path.rename

        def racing_rename(self_path, target):
            if self_path.name.startswith("new-"):
                shutil.copytree(self_path, target, symlinks=True)
                raise OSError("exists")
            return real_rename(self_path, target)

        with mock.patch.object(Path, "rename", racing_rename):
            _, folder = suite.prepare_tree(str(self.repo), rev, links=[(src, Path("assets"))])
        self.assertTrue((folder / "assets").is_dir() and not (folder / "assets").is_symlink())
        self.assertTrue((folder / "assets/f.bin").is_symlink())
        self.assertEqual(list((self.cache / "trees").glob("new-*")), [])

        # Error during rename without target existing re-raises and cleans up tmp
        shutil.rmtree(self.cache / "trees", ignore_errors=True)
        with (
            mock.patch.object(Path, "rename", side_effect=OSError("disk full")),
            self.assertRaisesRegex(OSError, "disk full"),
        ):
            suite.prepare_tree(str(self.repo), rev, links=[(src, Path("assets"))])
        self.assertEqual(list((self.cache / "trees").glob("new-*")), [])


if __name__ == "__main__":
    unittest.main()

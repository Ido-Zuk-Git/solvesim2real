"""Regression tests for agentlib timeout and role budget timeouts (issue #99, stdlib unittest only)."""
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


agentlib = load("agentlib_timeout_test", ROOT / "agents" / "agentlib.py")
launch = load("launch_timeout_test", FW / "launch.py")
reader = load("reader_timeout_test", FW / "reader.py")


def pid_gone(pid, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.02)
    return False


class AgentlibTimeout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.ws = self.d / "ws"
        self.logs = self.d / "logs"
        self.ws.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_timeout_kills_process_group_and_records_124(self):
        pidfile = self.ws / "child.pid"
        script = self.d / "sleeper.py"
        script.write_text(
            "import subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', "
            "\"import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)\"])\n"
            "open(sys.argv[1], 'w').write(str(child.pid))\n"
            "print('partial output', flush=True)\n"
            "time.sleep(60)\n"
        )
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {shlex.quote(str(pidfile))} {{prompt}}"
        a = agentlib.custom("sleeper", template, "text")
        t0 = time.monotonic()
        rc = agentlib.run(a, None, "hi", self.ws, self.logs, "scout", timeout=1.0)
        elapsed = time.monotonic() - t0
        self.assertEqual(rc, 124)
        self.assertLess(elapsed, 5.0)
        self.assertTrue(pidfile.is_file())
        child_pid = int(pidfile.read_text())
        self.assertTrue(pid_gone(child_pid), f"child process {child_pid} survived timeout")
        rec = json.loads((self.logs / "launches.jsonl").read_text().splitlines()[-1])
        self.assertEqual(rec["exit"], 124)
        self.assertTrue(rec.get("timed_out"))
        self.assertTrue((self.logs / "scout-01.txt").is_file())
        self.assertIn("partial output", (self.logs / "scout-01.txt").read_text())

    def test_no_timeout_returns_normal_exit(self):
        script = self.d / "quick.py"
        script.write_text("print('ok')\n")
        a = agentlib.custom("quick", f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}", "text")
        self.assertEqual(agentlib.run(a, None, "hi", self.ws, self.logs, "scout"), 0)


class Budgets(unittest.TestCase):
    def test_launch_budget_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            pjl = Path(t)
            cfg = pjl / "config.json"
            cfg.write_text(json.dumps({"budget_minutes": {
                "uplift": 90, "scout": 75, "investigator": 60, "judge": None}}))
            self.assertEqual(launch.budget_timeout("uplift", pjl), 5400)
            self.assertEqual(launch.budget_timeout("scout", pjl), 4500)
            self.assertEqual(launch.budget_timeout("investigator", pjl), 3600)
            self.assertIsNone(launch.budget_timeout("judge", pjl))
            self.assertIsNone(launch.budget_timeout("reviewer", pjl))
            cfg.write_text(json.dumps({"budget_minutes": {"uplift": 12.5, "scout": None, "corrector": 0}}))
            self.assertEqual(launch.budget_timeout("uplift", pjl), 750)
            self.assertIsNone(launch.budget_timeout("scout", pjl))
            self.assertIsNone(launch.budget_timeout("corrector", pjl))
            cfg.write_text(json.dumps({"budget_minutes": None}))
            self.assertIsNone(launch.budget_timeout("uplift", pjl))
            cfg.unlink()
            self.assertEqual(launch.budget_timeout("uplift", pjl), 5400)
            self.assertEqual(launch.budget_timeout("scout", pjl), 4500)
            self.assertEqual(launch.budget_timeout("investigator", pjl), 3600)
            self.assertIsNone(launch.budget_timeout("judge", pjl))

    def test_reader_budget_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            pjl = Path(t)
            cfg = pjl / "config.json"
            cfg.write_text(json.dumps({"budget_minutes": {"reader": 5, "judge": None}}))
            self.assertEqual(reader.budget_timeout("reader", pjl), 300)
            self.assertIsNone(reader.budget_timeout("judge", pjl))
            cfg.write_text(json.dumps({"budget_minutes": {"reader": None}}))
            self.assertIsNone(reader.budget_timeout("reader", pjl))
            cfg.write_text(json.dumps({"budget_minutes": {}}))
            self.assertIsNone(reader.budget_timeout("reader", pjl))

    def test_launch_passes_configured_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t) / "ws"
            shutil.copytree(FW, ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples"))
            shutil.copytree(ROOT / "agents", ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
            script = ws / "sleeper.py"
            script.write_text("import time\ntime.sleep(60)\n")
            template = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}"
            (ws / "pjl/agent_choice.json").write_text(json.dumps({
                "framework": "physicist-judge-loop",
                "slots": {"uplift": {"cli": "sleeper", "model": None}},
                "custom": {"sleeper": {"template": template, "output": "text"}}}))
            cfg = json.loads((ws / "pjl/config.json").read_text())
            cfg["budget_minutes"]["uplift"] = 0.01
            (ws / "pjl/config.json").write_text(json.dumps(cfg))
            env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
            t0 = time.monotonic()
            r = subprocess.run([sys.executable, "pjl/launch.py", "uplift"], cwd=ws, env=env,
                               capture_output=True, text=True, timeout=15)
            elapsed = time.monotonic() - t0
            self.assertEqual(r.returncode, 124, r.stderr)
            self.assertLess(elapsed, 5.0)
            rec = json.loads((ws / "pjl/logs/launches.jsonl").read_text().splitlines()[-1])
            self.assertEqual(rec["exit"], 124)


if __name__ == "__main__":
    unittest.main()

"""Regression tests for agentlib timeout and role budget timeouts (issue #99, stdlib unittest only)."""

import importlib.util
import json
import os
import shlex
import shutil
import signal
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
choose = load("choose_timeout_test", FW / "choose_agents.py")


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
            '"import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"])\n'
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

    def interrupted(self, sig):
        """Send sig to a launcher while its agent, which started a child, runs -> (its exit code, both pids)."""
        pids = self.ws / "pids"
        pids.unlink(missing_ok=True)
        script = self.d / "agent.py"
        script.write_text(
            "import os, subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            "open(sys.argv[1] + '.new', 'w').write(f'{os.getpid()} {child.pid}')\n"
            "os.rename(sys.argv[1] + '.new', sys.argv[1])\n"
            "time.sleep(60)\n"
        )
        template = " ".join(map(shlex.quote, (sys.executable, str(script), str(pids)))) + " {prompt}"
        code = (
            "import signal, sys; signal.signal(signal.SIGINT, signal.default_int_handler)\n"  # ignored in a background job
            "from pathlib import Path; sys.path.insert(0, sys.argv[1]); import agentlib\n"
            "agentlib.run(agentlib.custom('a', sys.argv[2], 'text'), None, 'hi', Path(sys.argv[3]), Path(sys.argv[4]), 'scout')\n"
        )
        launcher = subprocess.Popen(
            [sys.executable, "-c", code, str(ROOT / "agents"), template, str(self.ws), str(self.logs)],
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.addCleanup(launcher.wait)
        self.addCleanup(launcher.kill)
        deadline = time.monotonic() + 20
        while not pids.is_file() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(pids.is_file(), "the agent did not start")
        os.killpg(launcher.pid, sig)  # as a terminal does: to the launcher's group, which the agent is not in
        return launcher.wait(timeout=20), [int(x) for x in pids.read_text().split()]

    def test_interrupted_launcher_stops_its_agent(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(sig=sig.name):
                rc, pids = self.interrupted(sig)
                self.assertNotEqual(rc, 0)
                for pid in pids:
                    self.assertTrue(pid_gone(pid), f"process {pid} survived {sig.name}")

    def test_signal_handlers_are_restored(self):
        before = [signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGHUP)]
        a = agentlib.custom("quick", f"{shlex.quote(sys.executable)} -c pass {{prompt}}", "text")
        self.assertEqual(agentlib.run(a, None, "hi", self.ws, self.logs, "scout"), 0)
        self.assertEqual([signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGHUP)], before)


class HardLimit(unittest.TestCase):
    def limit(self, role, cfg):
        with tempfile.TemporaryDirectory() as t:
            if cfg is not None:
                (Path(t) / "config.json").write_text(cfg if isinstance(cfg, str) else json.dumps(cfg))
            return choose.hard_limit(role, Path(t))

    def test_default_is_three_times_the_budget(self):
        shipped = (FW / "config.json").read_text()
        for role, seconds in (
            ("uplift", 270 * 60),
            ("scout", 225 * 60),
            ("investigator", 180 * 60),
            ("judge", None),
            ("corrector", None),
            ("reviewer", None),
            ("reader", None),
        ):
            self.assertEqual(self.limit(role, shipped), seconds, role)

    def test_config_overrides_it(self):
        cfg = {
            "budget_minutes": {"uplift": 90, "scout": 75, "judge": None},
            "hard_limit_minutes": {"uplift": 100, "scout": None, "judge": 45, "reader": 12.5},
        }
        for role, seconds in (("uplift", 6000), ("scout", None), ("judge", 2700), ("reader", 750)):
            self.assertEqual(self.limit(role, cfg), seconds, role)

    def test_unusable_values_set_no_limit(self):
        for cfg in (
            None,
            "{",
            [],
            {},
            {"budget_minutes": None},
            {"budget_minutes": {"uplift": 0}},
            {"budget_minutes": {"uplift": True}},
            {"budget_minutes": {"uplift": "90"}},
        ):
            self.assertIsNone(self.limit("uplift", cfg), cfg)

    def test_launch_stops_a_role_at_its_hard_limit(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t) / "ws"
            shutil.copytree(FW, ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples"))
            shutil.copytree(ROOT / "agents", ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
            script = ws / "sleeper.py"
            script.write_text("import time\ntime.sleep(60)\n")
            template = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}"
            (ws / "pjl/agent_choice.json").write_text(
                json.dumps(
                    {
                        "framework": "physicist-judge-loop",
                        "slots": {"uplift": {"cli": "sleeper", "model": None}},
                        "custom": {"sleeper": {"template": template, "output": "text"}},
                    }
                )
            )
            cfg = json.loads((ws / "pjl/config.json").read_text())
            cfg["hard_limit_minutes"]["uplift"] = 0.01
            (ws / "pjl/config.json").write_text(json.dumps(cfg))
            env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
            t0 = time.monotonic()
            r = subprocess.run(
                [sys.executable, "pjl/launch.py", "uplift"], cwd=ws, env=env, capture_output=True, text=True, timeout=15
            )
            elapsed = time.monotonic() - t0
            self.assertEqual(r.returncode, 124, r.stderr)
            self.assertIn("uplift stopped", r.stderr)
            self.assertLess(elapsed, 5.0)
            rec = json.loads((ws / "pjl/logs/launches.jsonl").read_text().splitlines()[-1])
            self.assertEqual(rec["exit"], 124)


if __name__ == "__main__":
    unittest.main()

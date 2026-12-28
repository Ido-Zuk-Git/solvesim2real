"""Regression tests for launch.py installed-program checks (issue #100, stdlib unittest only)."""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


class LaunchInstalled(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "ws"
        shutil.copytree(FW, self.ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples"))
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        self.script = self.ws / "ok.py"
        self.script.write_text("print('ok')\n")
        self.write_choice("no_such_program_xyz {prompt}")

    def tearDown(self):
        self.tmp.cleanup()

    def write_choice(self, template):
        (self.ws / "pjl/agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {"scout": {"cli": "myagent", "model": None}},
                    "custom": {"myagent": {"template": template, "output": "text"}},
                }
            )
        )

    def run_launch(self, *args, env=None):
        e = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        e.update(env or {})
        return subprocess.run(
            [sys.executable, "pjl/launch.py", *args], cwd=self.ws, env=e, capture_output=True, text=True, timeout=20
        )

    def test_custom_missing_program_dry_run_fails_with_warning(self):
        r = self.run_launch("scout", "--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("installed: no", r.stdout + r.stderr)
        self.assertIn("no_such_program_xyz", r.stderr)

    def test_custom_missing_program_real_launch_fails_before_starting(self):
        r = self.run_launch("scout")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no_such_program_xyz", r.stderr)
        self.assertIn("installed: no", r.stderr)
        self.assertFalse((self.ws / "pjl/logs/launches.jsonl").exists())
        self.assertFalse(list((self.ws / "pjl/logs").glob("scout-*.jsonl")) if (self.ws / "pjl/logs").exists() else [])

    def test_custom_existing_python_program_succeeds(self):
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(self.script))} {{prompt}}"
        self.write_choice(template)
        r = self.run_launch("scout", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("installed: yes", r.stdout)
        self.assertIn("agent: myagent", r.stdout)

    def test_known_missing_program_warns_in_dry_run_and_refuses_launch(self):
        (self.ws / "pjl/agent_choice.json").write_text(
            json.dumps(
                {"framework": "physicist-judge-loop", "slots": {"scout": {"cli": "claude-code", "model": "opus"}}, "custom": {}}
            )
        )
        empty = {"PATH": "/nonexistent-dir-for-installed-test"}
        r = self.run_launch("scout", "--dry-run", env=empty)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("installed: no", r.stdout)
        r = self.run_launch("scout", env=empty)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("installed: no", r.stderr)


if __name__ == "__main__":
    unittest.main()

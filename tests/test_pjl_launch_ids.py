"""Regression tests for launch.py --case/--fix validation (issue #103, stdlib unittest only)."""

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
ROLES = ("uplift", "scout", "investigator", "judge", "corrector", "reviewer")


class LaunchIds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "ws"
        shutil.copytree(FW, self.ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples"))
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        script = self.ws / "agent.py"
        script.write_text("print('ok')\n")
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}"
        (self.ws / "pjl/agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {r: {"cli": "myagent", "model": None} for r in ROLES},
                    "custom": {"myagent": {"template": template, "output": "text"}},
                }
            )
        )
        for d in ("cases/x-R01", "fixes/x-F01", "fixes/y-F01", "fixes/x-F02"):
            (self.ws / "pjl" / d).mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_launch(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        return subprocess.run(
            [sys.executable, "pjl/launch.py", *args], cwd=self.ws, env=env, capture_output=True, text=True, timeout=20
        )

    def test_judge_nonexistent_fix_dry_run_exits_2(self):
        r = self.run_launch("judge", "--case", "x-R01", "--fix", "does-not-exist-F99", "--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no fix 'does-not-exist-F99'", r.stderr)

    def test_judge_mismatched_fix_dry_run_exits_2(self):
        r = self.run_launch("judge", "--case", "x-R01", "--fix", "y-F01", "--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("same round", r.stderr)
        self.assertIn("y-F01", r.stderr)

    def test_matching_case_and_fix_existing_dry_run_exits_0(self):
        for role in ("judge", "reviewer"):
            r = self.run_launch(role, "--case", "x-R01", "--fix", "x-F01", "--dry-run")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Case: x-R01", r.stdout)
            self.assertIn("Fix: x-F01", r.stdout)

    def test_investigator_case_may_not_exist_but_fix_must(self):
        r = self.run_launch("investigator", "--case", "x-R02", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_launch("investigator", "--case", "x-R02", "--fix", "z-F01", "--dry-run")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no fix 'z-F01'", r.stderr)

    def test_malformed_and_other_round_ids_rejected(self):
        for case, fix in (("x-R01", "x-F1"), ("x-R01", "x-F02"), ("x-R01", "badfix")):
            r = self.run_launch("judge", "--case", case, "--fix", fix, "--dry-run")
            self.assertEqual(r.returncode, 2, (case, fix, r.stderr))

    def test_malformed_standalone_ids_rejected(self):
        (self.ws / "pjl" / "cases" / "badfix").mkdir()
        (self.ws / "pjl" / "fixes" / "badfix").mkdir()
        for args in (("judge", "--case", "badfix", "--dry-run"), ("reviewer", "--fix", "badfix", "--dry-run")):
            r = self.run_launch(*args)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("must be", r.stderr)


if __name__ == "__main__":
    unittest.main()

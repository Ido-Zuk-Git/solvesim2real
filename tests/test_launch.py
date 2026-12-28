"""launch.py: what it refuses before any agent starts (stdlib unittest)."""

import contextlib
import importlib.util
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


class LaunchRefuses(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()
        self.pjl = self.ws / "pjl"
        self.pjl.mkdir()
        for name in ("launch.py", "choose_agents.py", "framework.json", "scout.md", "judge.md", "corrector.md", "reviewer.md"):
            shutil.copy2(FW / name, self.pjl / name)
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        spec = importlib.util.spec_from_file_location("launch_refuses", self.pjl / "launch.py")
        self.launch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.launch)

    def main(self, *args, cwd=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch("sys.argv", ["launch.py", *args]),
            mock.patch("sys.stdin", io.StringIO()),
            mock.patch.object(self.launch.Path, "cwd", lambda: cwd or self.ws),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = self.launch.main()
        self.assertFalse((self.pjl / "logs").exists())
        return code, out.getvalue(), err.getvalue()

    def test_outside_a_workspace(self):
        code, _, err = self.main("scout", cwd=self.pjl)
        self.assertEqual(code, 2)
        self.assertIn("scout.md not found (run from the workspace root", err)

    def test_no_agent_chosen(self):
        code, _, err = self.main("scout")
        self.assertEqual(code, 2)
        self.assertIn("no agent chosen for the scout slot", err)

    def test_role_without_its_id(self):
        self.assertEqual(self.main("judge"), (2, "", "launch.py: judge needs --case <id>\n"))
        self.assertEqual(self.main("reviewer"), (2, "", "launch.py: reviewer needs --fix <id>\n"))

    def test_unfinished_review_does_not_stop_the_reviewer(self):
        fix = self.pjl / "fixes/lift-F01"
        fix.mkdir(parents=True)
        args = ("reviewer", "--fix", "lift-F01", "--agent", "claude-code", "--model", "m", "--dry-run")
        (fix / "fix_review.md").write_text("## answers\nF1 yes\n")  # no outcome yet
        code, out, _ = self.main(*args)
        self.assertEqual(code, 0)
        self.assertIn("Fix: lift-F01.", out)
        (fix / "fix_review.md").write_text("## answers\nF1 yes\n\n## outcome\n\napprove\n")
        code, _, err = self.main(*args)
        self.assertEqual(code, 2)
        self.assertIn("the review of lift-F01 is final (## outcome: approve", err)
        self.assertEqual(self.main(*args, "--force")[0], 0)


if __name__ == "__main__":
    unittest.main()

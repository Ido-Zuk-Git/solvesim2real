"""Regression tests for improve.py: enforce MAX_CHARS on first write and optional contributor run id."""

import datetime
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
FW = REPO / "frameworks" / "physicist-judge-loop"
IMPROVE = FW / "improve.py"


class ImproveLimits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def run_improve(self, *args):
        return subprocess.run([sys.executable, str(IMPROVE), *args], cwd=self.dir, text=True, capture_output=True)

    def test_oversized_proposal_is_kept_but_not_offered_for_sending(self):
        out = self.dir / "too-big.md"
        r = self.run_improve("--no-ask", "--suggestion", "x" * 70000, "--out", str(out))
        self.assertEqual(r.returncode, 1)
        self.assertIn("65536", r.stderr)
        self.assertIn(str(out), r.stderr)
        self.assertIn("x" * 70000, out.read_text())  # the user's own text is not lost
        self.assertNotIn("gh issue create", r.stdout + r.stderr)

        r = self.run_improve("--recheck", "--out", str(out))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("65536", r.stderr)
        out.write_text(out.read_text().replace("x" * 70000, "shorter"))
        r = self.run_improve("--recheck", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_run_id_with_contributor(self):
        out = self.dir / "with-contributor.md"
        r = self.run_improve("--no-ask", "--contributor", "octocat", "--suggestion", "hi", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        today = datetime.date.today().isoformat()  # noqa: DTZ011  # the user's day, as improve.py takes it
        expect = f"{today}-octocat-r1"
        self.assertIn(f"run {expect}", out.read_text().splitlines()[0])
        version = re.search(r'"version":\s*"([^"]+)"', (FW / "framework.json").read_text()).group(1)
        self.assertIn(f"--title 'Improvement: physicist-judge-loop {version}, run {expect}'", r.stdout)

    def test_run_id_default_and_explicit(self):
        today = datetime.date.today().isoformat()  # noqa: DTZ011  # the user's day, as improve.py takes it
        out = self.dir / "default.md"
        r = self.run_improve("--no-ask", "--suggestion", "hi", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"run {today}-anonymous-r1", out.read_text().splitlines()[0])

        out2 = self.dir / "explicit.md"
        r = self.run_improve(
            "--no-ask", "--contributor", "octocat", "--run-id", "custom-1", "--suggestion", "hi", "--out", str(out2)
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("run custom-1", out2.read_text().splitlines()[0])

    def test_run_id_uses_first_launch_day(self):
        spec = importlib.util.spec_from_file_location("improve_limits_under_test", IMPROVE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        pjl = self.dir / "pjl"
        (pjl / "logs").mkdir(parents=True)
        (pjl / "logs" / "launches.jsonl").write_text(
            "cut off {\n[]\n"  # lines that are no launch are passed over
            + json.dumps({"phase": "scout", "nn": 1, "start": "2026-12-01T10:00:00+00:00"})
            + "\n"
            + json.dumps({"phase": "scout", "nn": 2, "start": "2026-12-02T09:00:00+00:00"})
            + "\n"
        )
        with mock.patch.object(mod, "HERE", pjl):
            self.assertEqual(mod.default_run_id("octocat"), "2026-12-01-octocat-r1")
            self.assertEqual(mod.default_run_id(), "2026-12-01-anonymous-r1")

    def test_invalid_contributor(self):
        out = self.dir / "bad.md"
        r = self.run_improve("--no-ask", "--contributor", "bad user", "--out", str(out))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--contributor", r.stderr)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

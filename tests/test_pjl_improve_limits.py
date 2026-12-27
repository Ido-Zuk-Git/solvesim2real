"""Regression tests for improve.py: enforce MAX_CHARS on first write and optional contributor run id."""
import datetime
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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

    def test_oversized_proposal_fails_without_writing(self):
        out = self.dir / "too-big.md"
        r = self.run_improve("--no-ask", "--suggestion", "x" * 70000, "--out", str(out))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("65536", r.stderr)
        self.assertIn("characters", r.stderr)
        self.assertFalse(out.exists())
        self.assertEqual(re.findall(r"too-big\.md", r.stdout), [])

    def test_run_id_with_contributor(self):
        out = self.dir / "with-contributor.md"
        r = self.run_improve("--no-ask", "--contributor", "octocat", "--suggestion", "hi", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        today = datetime.date.today().isoformat()
        expect = f"{today}-octocat-r1"
        self.assertIn(f"run {expect}", out.read_text().splitlines()[0])
        version = re.search(r'"version":\s*"([^"]+)"', (FW / "framework.json").read_text()).group(1)
        self.assertIn(f"--title 'Improvement: physicist-judge-loop {version}, run {expect}'", r.stdout)

    def test_run_id_default_and_explicit(self):
        today = datetime.date.today().isoformat()
        out = self.dir / "default.md"
        r = self.run_improve("--no-ask", "--suggestion", "hi", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"run {today}-r1", out.read_text().splitlines()[0])

        out2 = self.dir / "explicit.md"
        r = self.run_improve("--no-ask", "--contributor", "octocat", "--run-id", "custom-1", "--suggestion", "hi",
                             "--out", str(out2))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("run custom-1", out2.read_text().splitlines()[0])

    def test_invalid_contributor(self):
        out = self.dir / "bad.md"
        r = self.run_improve("--no-ask", "--contributor", "bad user", "--out", str(out))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--contributor", r.stderr)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

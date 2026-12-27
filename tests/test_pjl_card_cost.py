"""Regression tests for the fix card's runtime limit and measured cost (issue #93)."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


class CardCost(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pjl = Path(self.tmp.name) / "pjl"
        self.pjl.mkdir()
        shutil.copy(FW / "card.py", self.pjl / "card.py")
        (self.pjl / "config.json").write_text('{"runtime_limit_pct": 9}\n', encoding="utf-8")
        case = self.pjl / "cases" / "s-R01"
        case.mkdir(parents=True)
        (case / "case.md").write_text("## id\ns-R01\n## simulator\nmock\n## claim\nA claim\n", encoding="utf-8")
        (case / "explanation.html").write_text(
            "<!doctype html><html><body>" + "".join(
                f'<p id="{sid}">{sid}</p>' for sid in
                ("map", "roadmap", "see", "physics", "algorithm", "gap", "alternatives", "fix", "open", "sources")
            ) + "</body></html>", encoding="utf-8")
        fd = self.pjl / "fixes" / "s-F01"
        (fd / "evidence").mkdir(parents=True)
        (fd / "fix.md").write_text("## level\nmodel defaults\n## generality\nnone\n## pr_text\nFix it.\n", encoding="utf-8")
        (fd / "fix.diff").write_text("diff --git a/x b/x\n", encoding="utf-8")
        (fd / "fix_review.md").write_text(
            "## answers\n" + "".join(f"| F{i} | yes | ok |\n" for i in range(1, 6)) +
            "## outcome\napprove\nreturned before: no\n", encoding="utf-8")
        self.fd = fd

    def test_limit_and_evidence_cost(self):
        (self.fd / "evidence" / "cost.md").write_text(
            "pass: run time +1.2 % (98 % interval +0.5 to +2.0 %, limit 5 %) over 20 pairs\n\n"
            "| environment | pairs |\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(self.pjl / "card.py"), "--fix", "fixes/s-F01"],
                           cwd=self.pjl, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.fd / "send_card.html").read_text(encoding="utf-8")
        self.assertIn("at most 9 %", html)
        self.assertIn("1.2", html)
        cost_box = re.search(r"Cost \(limit:[^<]*</h2>(.*?)<h2", html, re.S)
        self.assertIsNotNone(cost_box)
        self.assertNotIn("missing", cost_box.group(1))
        self.assertIn("pass: run time +1.2 %", cost_box.group(1))

    def test_falls_back_to_fix_md_cost(self):
        (self.fd / "fix.md").write_text(
            "## level\nmodel defaults\n## generality\nnone\n## pr_text\nFix it.\n\n"
            "## cost\n`python3 pjl/cost.py`:\npass: run time +0.3 % (98 % interval +0.1 to +0.5 %, limit 5 %)\n",
            encoding="utf-8")
        r = subprocess.run([sys.executable, str(self.pjl / "card.py"), "--fix", "fixes/s-F01"],
                           cwd=self.pjl, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.fd / "send_card.html").read_text(encoding="utf-8")
        self.assertIn("at most 9 %", html)
        self.assertIn("pass: run time +0.3 %", html)


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the fix card's runtime limit and measured cost (issue #93)."""

import html
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
            "<!doctype html><html><body>"
            + "".join(
                f'<p id="{sid}">{sid}</p>'
                for sid in ("map", "roadmap", "see", "physics", "algorithm", "gap", "alternatives", "fix", "open", "sources")
            )
            + "</body></html>",
            encoding="utf-8",
        )
        fd = self.pjl / "fixes" / "s-F01"
        (fd / "evidence").mkdir(parents=True)
        (fd / "fix.md").write_text("## level\nmodel defaults\n## generality\nnone\n## pr_text\nFix it.\n", encoding="utf-8")
        (fd / "fix.diff").write_text("diff --git a/x b/x\n", encoding="utf-8")
        (fd / "fix_review.md").write_text(
            "## answers\n"
            + "".join(f"| F{i} | yes | ok |\n" for i in range(1, 6))
            + "## outcome\napprove\nreturned before: no\n",
            encoding="utf-8",
        )
        self.fd = fd

    LINE = "pass: run time +1.2 % (98 % interval +0.5 to +2.0 %, limit 5 %) over 20 pairs"
    TABLE = "| environment | pairs |\n|---|---|\n| Lift | 3 |"

    def cost_box(self, cost_md=None, written=None):
        """-> (card html, its cost section, unescaped) with this evidence/cost.md and this ## cost of fix.md."""
        if cost_md is not None:
            (self.fd / "evidence" / "cost.md").write_text(cost_md, encoding="utf-8")
        if written is not None:
            with (self.fd / "fix.md").open("a", encoding="utf-8") as f:
                f.write(f"\n## cost\n{written}\n")
        r = subprocess.run(
            [sys.executable, str(self.pjl / "card.py"), "--fix", "fixes/s-F01"], cwd=self.pjl, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (self.fd / "send_card.html").read_text(encoding="utf-8")
        box = re.search(r"Cost \(limit:[^<]*</h2>(.*?)<h2", page, re.S)
        self.assertIsNotNone(box)
        return page, html.unescape(box.group(1))

    def test_limit_comes_from_the_config(self):
        self.assertIn("at most 9 %", self.cost_box(self.LINE)[0])

    def limit(self):
        spec = importlib.util.spec_from_file_location("pjl_card_cost_under_test", FW / "card.py")
        card = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(card)
        with mock.patch.object(card, "__file__", str(self.pjl / "card.py")):  # it reads the config next to itself
            return card.runtime_limit_pct()

    def test_limit_without_a_usable_config_is_the_default(self):
        for text in (None, "{", "[]", "{}", '{"runtime_limit_pct": "9"}', '{"runtime_limit_pct": true}'):
            with self.subTest(text=text):
                (self.pjl / "config.json").unlink(missing_ok=True)
                if text is not None:
                    (self.pjl / "config.json").write_text(text, encoding="utf-8")
                self.assertEqual(self.limit(), 5)

    def test_measured_line_first_then_all_of_fix_md_cost(self):
        written = "Command: cost.py ...\n" + self.TABLE + "\nopen: Wipe\nWhy it is needed: one extra contact."
        box = self.cost_box(self.LINE + "\n\n| from cost.md |\n", written)[1]
        self.assertIn(written, box)
        self.assertLess(box.index(self.LINE), box.index(written))
        self.assertNotIn("| from cost.md |", box)

    def test_without_fix_md_cost_shows_all_of_cost_md(self):
        box = self.cost_box(self.LINE + "\n\n" + self.TABLE + "\n")[1]
        self.assertIn(self.LINE + "\n\n" + self.TABLE, box)
        self.assertNotIn("missing", box)

    def test_several_results_in_cost_md_are_all_shown(self):
        other = self.LINE.replace("+1.2", "+3.4")
        box = self.cost_box(self.LINE + "\n" + other + "\n", "Two measurements.")[1]
        for text in (self.LINE, other, "Two measurements."):
            self.assertIn(text, box)

    def test_only_fix_md_cost(self):
        self.assertIn("Measured by hand: none.", self.cost_box(written="Measured by hand: none.")[1])

    def test_no_cost_anywhere_is_said(self):
        self.assertIn("missing", self.cost_box()[1])


if __name__ == "__main__":
    unittest.main()

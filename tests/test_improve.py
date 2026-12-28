"""improve.py: what goes into the improvement proposal at the end of a run (stdlib unittest)."""

import contextlib
import importlib.util
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


class Terminal(io.StringIO):
    """Standard input that says it is a terminal."""

    def isatty(self):
        return True


class Improve(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pjl = Path(tmp.name).resolve() / "ws/pjl"
        (self.pjl / "logs").mkdir(parents=True)
        for name in ("improve.py", "framework.json"):
            shutil.copy2(FW / name, self.pjl / name)
        shutil.copytree(FW / "lib", self.pjl / "lib", ignore=shutil.ignore_patterns("__pycache__"))
        path = mock.patch.object(sys, "path", list(sys.path))  # improve.py adds its lib/ folder
        path.start()
        self.addCleanup(path.stop)
        spec = importlib.util.spec_from_file_location("improve_collects", self.pjl / "improve.py")
        self.improve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.improve)

    def write(self, path, text):
        (self.pjl / path).parent.mkdir(parents=True, exist_ok=True)
        (self.pjl / path).write_text(text)

    def main(self, *args, stdin=None):
        """-> (what it printed, the proposal)."""
        out = io.StringIO()
        with mock.patch("sys.stdin", stdin or io.StringIO()), contextlib.redirect_stdout(out):
            self.assertEqual(self.improve.main(["--run-id", "r1", *args]), 0)
        return out.getvalue(), (self.pjl / "improvement.md").read_text()

    def test_what_is_collected(self):
        self.write(
            "lessons.md",
            "# Lessons\n- Measure first. | judge | reject | lift-R01\n- ~~old~~ | judge | accept | lift-R02\n- A rule alone\n",
        )
        self.write("logs/judge-01.txt", "Done.\n**framework_feedback**: `Q7 is unclear`\n")
        self.write("logs/scout-01.txt", "framework_feedback: None.\n")
        self.write("scout/BLOCKED.md", "# Blocked\n\nNo display on this machine\nmore\n")
        self.write("fixes/lift-F01/BLOCKED.md", "# only a heading\n")
        out, text = self.main()
        for part in (
            "- Measure first. (judge, after reject)\n- A rule alone\n",
            "- Q7 is unclear (judge)\n",
            "- No display on this machine (scout)\n",
            "## Suggestions from the user\nnone\n",
        ):
            self.assertIn(part, text)
        for part in ("lift-R01", "old", "(scout)\n- ", "only a heading"):
            self.assertNotIn(part, text)
        self.assertIn("(4 items: 2 lessons, 1 feedback, 1 blocked, 0 yours)", out)

    def test_suggestions_asked_on_a_terminal(self):
        out, text = self.main("--suggestion", "from the flag", stdin=Terminal("ask earlier\n  shorter prompts \n\nnot read\n"))
        self.assertIn("What should change in the framework", out)
        self.assertIn("## Suggestions from the user\n- from the flag\n- ask earlier\n- shorter prompts\n\n", text)
        _, text = self.main(stdin=Terminal("the input ends here"))
        self.assertIn("## Suggestions from the user\n- the input ends here\n", text)
        out, text = self.main("--no-ask", stdin=Terminal("not asked\n"))
        self.assertNotIn("What should change", out)
        self.assertNotIn("not asked", text)

    def test_run_id_that_is_no_name(self):
        with self.assertRaisesRegex(SystemExit, "--run-id may hold only letters"):
            self.improve.main(["--run-id", "a b", "--no-ask"])
        self.assertFalse((self.pjl / "improvement.md").exists())


if __name__ == "__main__":
    unittest.main()

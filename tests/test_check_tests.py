"""tools/check_tests.py: a fix needs a test that fails on the code before it."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_tests as C  # noqa: E402

BUGGY, FIXED = "def half(x):\n    return x // 2\n", "def half(x):\n    return x / 2\n"
TEST = """import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import m


class T(unittest.TestCase):
    def test_half(self):
        self.assertEqual(m.half({x}), {x} / 2)
"""


class CheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.commit({"tools/m.py": BUGGY, "tests/test_m.py": TEST.format(x=2), "README.md": "x\n"})
        self.git("switch", "-q", "-c", "pr")

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=a", "-c", "user.email=a@b", *args], cwd=self.root, check=True, capture_output=True
        )

    def commit(self, files):
        for name, text in files.items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def check(self, *args, body=""):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"PR_BODY": body}), contextlib.redirect_stdout(out):
            code = C.main(["--base", "main", *args], root=self.root)
        trees = subprocess.run(["git", "worktree", "list"], cwd=self.root, text=True, capture_output=True, check=True).stdout
        self.assertEqual(len(trees.splitlines()), 1)  # the temporary checkout is gone
        return code, out.getvalue()

    def test_a_test_that_shows_the_fix(self):
        self.commit({"tools/m.py": FIXED, "tests/test_m.py": TEST.format(x=3)})
        code, out = self.check(body="Fixes #7")
        self.assertEqual(code, 0)
        self.assertIn("ok:", out)

    def test_a_test_that_passes_without_the_fix(self):
        self.commit({"tools/m.py": FIXED, "tests/test_m.py": TEST.format(x=4)})
        code, out = self.check(body="Fixes #7")
        self.assertEqual(code, 1)
        self.assertIn("::error", out)
        self.assertEqual(self.check("--override", body="Fixes #7")[0], 0)
        code, out = self.check(body="A refactoring, see #7")  # names an issue, but closes none
        self.assertEqual(code, 0)
        self.assertIn("::warning", out)

    def test_a_test_file_may_import_another(self):
        """An import that works in the unit tests works here too: its failure must not pass for a test that shows the fix."""
        self.commit({"tools/m.py": FIXED, "tests/helper.py": "X = 4\n"})
        self.commit({"tests/test_n.py": "import helper\n" + TEST.format(x="helper.X")})
        code, out = self.check("--fixes")
        self.assertEqual(code, 1, out)
        self.assertIn("::error", out)

    def test_code_without_a_test(self):
        self.commit({"tools/m.py": FIXED})
        self.assertEqual(self.check("--fixes")[0], 1)
        self.assertEqual(self.check()[0], 0)

    def test_what_main_got_since_does_not_count(self):
        self.commit({"tools/m.py": FIXED, "tests/test_m.py": TEST.format(x=3)})
        self.git("switch", "-q", "main")
        self.commit({"tools/m.py": FIXED})  # someone else fixed it too: the comparison is with the PR's own start
        self.git("switch", "-q", "pr")
        self.assertEqual(self.check("--fixes")[0], 0)

    def test_no_code(self):
        self.commit({"README.md": "y\n", "frameworks/f/examples/e.py": "x = 1\n", "registry/a.json": "{}\n"})
        code, out = self.check("--fixes")
        self.assertEqual(code, 0)
        self.assertIn("nothing to check", out)

    def test_closing_words(self):
        for text in ("Fixes #1", "closes: #12", "Resolved https://github.com/a/b/issues/3"):
            self.assertTrue(C.CLOSES.search(text), text)
        for text in ("see #1", "prefixes #1", "fixes the bug in #1", ""):
            self.assertFalse(C.CLOSES.search(text), text)


if __name__ == "__main__":
    unittest.main()

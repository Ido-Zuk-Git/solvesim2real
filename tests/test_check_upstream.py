"""tools/check_upstream.py: reading an upstream pull request, and the command CI runs."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_upstream as U

URL = "https://github.com/a/b/pull/7"
FIX = "--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a = 1\n+a = 2\n"
PR = {"state": "open", "created_at": "2026-12-15T00:00:00Z", "user": {"login": "bob"}}


def response(data):
    r = mock.MagicMock()
    r.__enter__.return_value.read.side_effect = lambda n=-1: data if n < 0 else data[:n]
    return r


class Read(unittest.TestCase):
    def github(self, *failures, diff=FIX):
        """An opener that fails first with `failures`, then answers; it notes the requests."""
        left = list(failures)
        self.requests = []

        def opener(req, timeout):
            self.requests.append(req)
            if left:
                raise left.pop(0)
            return response(diff.encode() if req.get_header("Accept").endswith(".diff") else json.dumps(PR).encode())

        return opener

    def test_state_and_diff(self):
        pr, diff = U.read_upstream(URL, "t0ken", self.github())
        self.assertEqual((pr["state"], pr["author"], diff), ("open", "bob", FIX))
        self.assertEqual({r.full_url.rsplit("/repos/", 1)[1] for r in self.requests}, {"a/b/pulls/7"})
        self.assertEqual([r.get_header("Authorization") for r in self.requests], ["Bearer t0ken"] * 2)
        U.read_upstream(URL, None, self.github())
        self.assertEqual([r.get_header("Authorization") for r in self.requests], [None, None])

    def test_a_passing_failure_is_tried_again(self):
        down = urllib.error.URLError("down")
        with mock.patch.object(U.time, "sleep") as sleep:
            self.assertEqual(U.read_upstream(URL, None, self.github(down, TimeoutError()))[1], FIX)
            self.assertEqual(sleep.call_count, 2)
            with self.assertRaises(urllib.error.URLError):  # three times, then it is reported
                U.read_upstream(URL, None, self.github(down, down, down))

    def test_what_cannot_be_read(self):
        with mock.patch.object(U, "MAX_DIFF", 10), self.assertRaisesRegex(ValueError, "too large"):
            U.read_upstream(URL, None, self.github())
        with self.assertRaisesRegex(ValueError, "not a GitHub pull request URL"):
            U.read_upstream("https://github.com/a/b/issues/7", None, self.github())
        self.assertEqual(self.requests, [])


class Main(unittest.TestCase):
    """A repository whose branch adds a run with one upstream PR."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        link = "contributions/b/c/r1/fix.diff"
        finding = {
            "id": "f1",
            "upstream_pr": {"url": URL},
            "correction": {"diff": link},
            "human_verification": {"correction_date": "2026-12-14"},
        }
        self.git("init", "-q", "-b", "main")
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        self.git("switch", "-q", "-c", "pr")
        for name, text in (
            (link, FIX),
            (
                "registry/progress/b/c.json",
                json.dumps({"benchmark": "b", "case": "c", "runs": [{"id": "r1", "contributor": "bob", "findings": [finding]}]}),
            ),
        ):
            (self.root / name).parent.mkdir(parents=True)
            (self.root / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", "run")

    def git(self, *args):
        who = ["-c", "user.name=a", "-c", "user.email=a@b"]
        subprocess.run(["git", *who, *args], cwd=self.root, check=True, capture_output=True)

    def main(self, *args, upstream=FIX, author="bob", base="main"):
        pr = {"author": author, "created_at": "2026-12-15T00:00:00Z"}
        read = mock.Mock(side_effect=upstream) if isinstance(upstream, Exception) else mock.Mock(return_value=(pr, upstream))
        out = io.StringIO()
        with mock.patch.object(U, "read_upstream", read), contextlib.redirect_stdout(out):
            code = U.main(["--base", base, "--root", str(self.root), *args])
        return code, out.getvalue()

    def test_the_same_correction(self):
        code, out = self.main()
        self.assertEqual((code, out), (0, "upstream: 1 correction(s) compared, 0 problem(s)\n"))

    def test_nothing_new_to_compare(self):
        self.assertEqual(self.main(base="pr"), (0, "upstream: 0 correction(s) compared, 0 problem(s)\n"))

    def test_another_correction(self):
        code, out = self.main(upstream=FIX.replace("a = 2", "a = 3"), author="eve")
        self.assertEqual(code, 1)
        self.assertIn(f"error: run r1 of b/c, finding f1: {URL} was opened by @eve", out)
        self.assertIn("x.py differs: 1 changed line(s) only in the submitted correction, 1 only in the upstream PR", out)
        code, out = self.main("--override", upstream=FIX.replace("a = 2", "a = 3"))
        self.assertEqual(code, 0)
        self.assertIn("warning: run r1", out)
        self.assertIn("1 problem(s) (overridden)", out)

    def test_a_difference_in_a_test_is_a_warning(self):
        code, out = self.main(upstream=FIX + FIX.replace("x.py", "tests/test_x.py"))
        self.assertEqual(code, 0)
        self.assertIn("warning: run r1 of b/c, finding f1", out)
        self.assertIn("tests/test_x.py is changed only in the upstream PR", out)

    def test_not_read_is_not_passed(self):
        for e in (urllib.error.URLError("down"), ValueError("its diff is too large to compare"), TimeoutError()):
            code, out = self.main(upstream=e)
            self.assertEqual(code, 1, e)
            self.assertIn("could not be read", out)

    def test_an_address_that_is_no_pull_request(self):
        f = {"upstream_pr": {"url": "https://example.org/pull/1"}}
        read = mock.Mock()
        errors, warnings = U.check("w", {}, f, self.root, read)
        self.assertEqual((errors, warnings), (["w: 'https://example.org/pull/1' is not a GitHub pull request URL"], []))
        read.assert_not_called()


class Lines(unittest.TestCase):
    def test_lines_beyond_the_stated_length_count(self):
        """A hunk that states fewer lines than it holds cannot hide one."""
        self.assertIn("+hidden = 1", U.changed_lines(FIX + "+hidden = 1\n")["x.py"])
        self.assertTrue(U.compare(FIX + "+hidden = 1\n", FIX)[0])


if __name__ == "__main__":
    unittest.main()

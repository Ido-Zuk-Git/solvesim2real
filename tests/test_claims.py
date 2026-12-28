"""tools/claims.py: which claims expire and which are over the limit, with GitHub replaced."""

import contextlib
import datetime
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import auto_merge as M  # noqa: E402
import claims as C  # noqa: E402

NOW = datetime.datetime(2026, 12, 28, 12, tzinfo=datetime.timezone.utc)
ANN, BEN = {"login": "ann", "id": 1, "type": "User"}, {"login": "ben", "id": 2, "type": "User"}
BOT = {"login": "github-actions[bot]", "id": 3, "type": "Bot"}


def ago(days):
    return (NOW - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Claims(unittest.TestCase):
    def setUp(self):
        self.issues, self.comments, self.events, self.prs, self.files, self.calls = [], {}, {}, [], {}, []
        test = self

        class Fake(M.GitHub):
            def __call__(self, method, path, body=None):
                test.calls.append((method, path, body))

            def pages(self, path, key=None):
                head = path.split("?")[0].split("/")
                if head == ["issues"]:
                    return test.issues
                if head == ["pulls"]:
                    return test.prs
                return {"comments": test.comments, "events": test.events, "files": test.files}[head[2]].get(int(head[1]), [])

        self.gh = Fake("o/r", None)

    def claim(self, n, days, user=ANN, title="Claim: robosuite / tool-hang"):
        self.issues.append({"number": n, "title": title, "user": user, "created_at": ago(days)})

    def closed(self, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return C.run(self.gh, NOW, **kw)

    def test_expires_after_a_week(self):
        self.claim(1, 7.1)
        self.claim(2, 6.9)
        self.claim(3, 30, title="Improvement: x, run y")
        self.issues.append({"number": 4, "title": "Claim: a / b", "user": ANN, "created_at": ago(30), "pull_request": {}})
        self.assertEqual(self.closed(), [1])
        self.assertIn(("PATCH", "issues/1", {"state": "closed", "state_reason": "not_planned"}), self.calls)
        self.assertEqual(
            [p for m, p, _ in self.calls if m == "POST"], ["issues/1/comments", "actions/workflows/pages.yml/dispatches"]
        )

    def test_a_comment_or_a_reopening_starts_the_week_again(self):
        for n in (1, 2, 3, 4):
            self.claim(n, 20)
        self.comments = {
            1: [{"user": BEN, "created_at": ago(3)}],
            2: [{"user": BOT, "created_at": ago(3)}],
            3: [{"user": ANN, "created_at": ago(9)}],
        }
        self.events = {4: [{"event": "reopened", "created_at": ago(1)}], 3: [{"event": "labeled", "created_at": ago(1)}]}
        self.assertEqual(self.closed(), [2, 3])

    def test_an_open_pull_request_keeps_its_claim(self):
        for n, user in ((1, ANN), (2, ANN), (3, ANN), (4, BEN), (12, ANN)):
            self.claim(n, 20, user, "Claim: robosuite / tool-hang" if n in (1, 4) else f"Claim: robosuite / case-{n}")
        self.prs = [
            {"number": 50, "user": ANN, "title": "run", "body": None},
            {"number": 51, "user": ANN, "title": "x", "body": "Closes #12"},
        ]
        self.files = {
            50: [
                {"filename": "registry/progress/robosuite/tool-hang.json"},
                {"filename": "contributions/robosuite/case-3/2026-12-20-ann-r1/README.md"},
            ]
        }
        self.assertEqual(self.closed(), [2, 4])  # 4: the pull request is Ann's, not Ben's

    def test_five_open_claims_at_most(self):
        for n in range(1, 8):
            self.claim(n, 1, title=f"Claim: robosuite / case-{n}")
        self.claim(8, 1, BEN)
        self.assertEqual(self.closed(dry_run=True), [6, 7])
        self.assertEqual(self.calls, [])
        self.issues[0]["created_at"] = ago(9)  # it expires, so the sixth has room
        self.assertEqual(self.closed(), [1, 7])
        self.assertIn("5 open claims", self.calls[2][2]["body"])

    def test_nothing_to_do_changes_nothing(self):
        self.claim(1, 1)
        self.assertEqual(self.closed(), [])
        self.assertEqual(self.calls, [])

    def test_command(self):
        self.claim(1, 400)
        for args, said, calls in ((["--dry-run"], "1 claim(s) to close", 0), ([], "1 claim(s) closed", 3)):
            out = io.StringIO()
            with mock.patch.object(M, "GitHub", return_value=self.gh) as github, contextlib.redirect_stdout(out):
                self.assertEqual(C.main(["--repo", "o/r", *args]), 0)
            self.assertEqual(github.call_args[0][0], "o/r")
            self.assertEqual((said in out.getvalue(), len(self.calls)), (True, calls), out.getvalue())

    def test_workflow(self):
        wf = (ROOT / ".github/workflows/claims.yml").read_text(encoding="utf-8")
        self.assertIn("\npermissions: {}\n", wf)
        self.assertNotIn("github.event.issue", wf.split("steps:")[1])  # issue text never reaches a command
        self.assertIn(f"**{C.EXPIRE_DAYS} days**", (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

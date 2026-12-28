"""tools/auto_merge.py as a command: its requests to GitHub, the plan `check` writes and what `act` does with it."""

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
import auto_merge as M

ME = {"id": 7, "login": "octocat"}
SHA, MAIN = "a" * 40, "c" * 40


def pull(n=1, sha=SHA):
    head = {"sha": sha, "repo": {"owner": {"id": 7}}}
    return {"number": n, "state": "open", "user": ME, "labels": [], "base": {"ref": "main"}, "head": head}


class Server:
    """GitHub, below the level of the tool's own client: answers by path, and notes the requests."""

    def __init__(self, answers, fail=()):
        self.answers, self.fail, self.requests = answers, list(fail), []

    def __call__(self, req, timeout):
        path = req.full_url.removeprefix("https://api.github.com/repos/o/r/")
        self.requests.append((req.get_method(), path, json.loads(req.data) if req.data else None, req))
        if self.fail:
            raise self.fail.pop(0)
        got = next((v for k, v in self.answers.items() if path.startswith(k)), None) if req.get_method() == "GET" else None
        r = mock.MagicMock()
        r.__enter__.return_value.read.return_value = b"" if got is None else json.dumps(got).encode()
        return r

    def writes(self):
        return [(m, p, b) for m, p, b, _ in self.requests if m != "GET"]


class Client(unittest.TestCase):
    def test_request(self):
        s = Server({"pulls/1": {"number": 1}})
        self.assertEqual(M.GitHub("o/r", "t0ken", s)("GET", "pulls/1"), {"number": 1})
        self.assertEqual(s.requests[0][3].get_header("Authorization"), "Bearer t0ken")
        self.assertIsNone(M.GitHub("o/r", None, s)("POST", "issues/1/comments", {"body": "x"}))  # an empty answer
        self.assertEqual(s.writes(), [("POST", "issues/1/comments", {"body": "x"})])
        self.assertIsNone(s.requests[1][3].get_header("Authorization"))

    def test_pages(self):
        full, last = [{"n": 1}] * 100, [{"n": 2}]
        s = Server({"x?a=b&per_page=100&page=1": full, "x?a=b&per_page=100&page=2": last, "y?per_page=100&page=1": {"k": last}})
        self.assertEqual(M.GitHub("o/r", None, s).pages("x?a=b"), full + last)
        self.assertEqual(M.GitHub("o/r", None, s).pages("y", "k"), last)
        with self.assertRaisesRegex(ValueError, "more than 3000"):  # never a decision on a part of the list
            M.GitHub("o/r", None, Server({"x": full})).pages("x")

    def test_a_workflow_start_is_tried_three_times(self):
        down = urllib.error.URLError("down")
        s = Server({}, fail=[down, down])
        with mock.patch.object(M.time, "sleep") as sleep:
            M.start(M.GitHub("o/r", None, s), "pages.yml")
            self.assertEqual((len(s.requests), sleep.call_count), (3, 2))
            with self.assertRaises(urllib.error.URLError):
                M.start(M.GitHub("o/r", None, Server({}, fail=[down] * 3)), "pages.yml")


class Command(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.config = self.tmp / "list.json"
        self.config.write_text(json.dumps({"contributors": [ME], "per_day": 5}))

    def main(self, server, *args):
        out, client = io.StringIO(), M.GitHub
        with (
            mock.patch.object(M, "GitHub", lambda repo, token: client(repo, token, server)),
            mock.patch.object(M, "git", return_value=MAIN) as git,
            contextlib.redirect_stdout(out),
        ):
            code = M.main([args[0], "--repo", "o/r", "--config", str(self.config), *args[1:]])
        self.git = git
        return code, out.getvalue()

    def server(self, *prs):
        ran = [
            {"id": 1, "name": n, "app": {"id": i}, "status": "completed", "conclusion": "success"}
            for n, i in M.required_checks(M.ROOT)
        ]
        return Server({"pulls?state=open": list(prs), "commits/": {"check_runs": ran}, "pulls/": [], "pulls?state=closed": []})

    def test_check_writes_a_plan(self):
        s, out = self.server(pull(1), pull(2, "b" * 40), pull(3)), self.tmp / "plan.json"
        read = mock.Mock(side_effect=[("human", ["why not"], None), ("ok", [], ("b", "c", "r1"))])
        with mock.patch.object(M, "content_problems", read):
            code, said = self.main(s, "check", "--main", "origin/x", "--out", str(out))
        self.assertEqual(code, 0)
        self.assertEqual(self.git.call_args.args[-1], "origin/x^{commit}")
        self.assertIn("#1: human\n    why not", said)
        self.assertEqual(s.writes(), [])  # deciding changes nothing
        plan = json.loads(out.read_text())
        self.assertEqual(plan["merge"], {"number": 2, "sha": "b" * 40, "title": "b / c: run r1 (#2)", "case": ["b", "c"]})
        self.assertEqual([c["number"] for c in plan["comments"]], [1])
        self.assertIn("why not", plan["comments"][0]["body"])
        self.assertEqual((plan["main"], read.call_count), (MAIN, 2))  # the third waits for the new main

    def test_check_of_one_pull_request(self):
        with mock.patch.object(M, "content_problems", return_value=("ok", [], ("b", "c", "r1"))) as read:
            code, said = self.main(self.server(pull(1), pull(2)), "check", "--pr", "2")
        self.assertEqual((code, read.call_count), (0, 1))
        self.assertEqual(json.loads(said.splitlines()[-1])["merge"]["number"], 2)  # without --out the plan is printed

    def test_act(self):
        plan = self.tmp / "plan.json"
        merge = {"number": 1, "sha": SHA, "title": "b / c: run r1 (#1)", "case": ["b", "c"]}
        plan.write_text(json.dumps({"main": MAIN, "merge": merge, "comments": []}))
        s = Server({"git/ref/heads/main": {"object": {"sha": MAIN}}, "pulls/1/reviews": [], "pulls/1": pull(), "issues": []})
        code, said = self.main(s, "act", "--plan", str(plan))
        self.assertEqual((code, said), (0, f"#1: merged at {SHA}\n"))
        method, path, body = s.writes()[0]
        self.assertEqual((method, path, body["sha"], body["merge_method"]), ("PUT", "pulls/1/merge", SHA, "squash"))
        s = Server({"git/ref/heads/main": {"object": {"sha": "d" * 40}}})
        code, said = self.main(s, "act", "--plan", str(plan))
        self.assertIn("main moved since the check", said)
        self.assertEqual([p for _, p, _ in s.writes()], ["actions/workflows/auto-merge.yml/dispatches"])  # checked again

    def test_act_needs_a_plan(self):
        err, s = io.StringIO(), Server({})
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as e:
            self.main(s, "act")
        self.assertEqual((e.exception.code, s.requests), (2, []))
        self.assertIn("act needs --plan", err.getvalue())

    def test_a_malformed_list_stops_everything(self):
        for per_day in ("5", -1, True, None):
            self.config.write_text(json.dumps({"contributors": [ME], "per_day": per_day}))
            with self.assertRaisesRegex(ValueError, "per_day must be a whole number"):
                self.main(self.server(pull()), "check")

    def test_a_git_failure_is_not_a_conflict(self):
        """Only git's own answer "conflict" (exit 1) is the contributor's; anything else is an error of this tool."""

        def git(*args):
            if args[0] == "merge-tree":
                raise subprocess.CalledProcessError(self.exit, "git")
            return SHA

        with mock.patch.object(M, "git", git):
            self.exit = 1
            self.assertEqual(M.content_problems(pull(), MAIN)[:2], ("human", ["it conflicts with main: update the branch"]))
            self.exit = 128
            with self.assertRaises(subprocess.CalledProcessError):
                M.content_problems(pull(), MAIN)


if __name__ == "__main__":
    unittest.main()

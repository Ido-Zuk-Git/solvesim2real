"""tools/track_prs.py: what it reads from GitHub, what it writes into the records, and what a failed read does."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import track_prs as P

URL = "https://github.com/a/b/pull/{}"
OPEN = {"state": "open", "created_at": "2026-12-15T00:00:00Z", "merged_at": None, "closed_at": None, "author": "bob"}
MERGED = {**OPEN, "state": "merged", "merged_at": "2026-12-16T00:00:00Z", "closed_at": "2026-12-16T00:00:00Z"}


def response(body):
    r = mock.MagicMock()
    r.__enter__.return_value.read.return_value = json.dumps(body).encode()
    return r


class Fetch(unittest.TestCase):
    def test_request(self):
        body = {"state": "closed", "created_at": "c", "merged_at": None, "closed_at": "d", "user": {"login": "bob"}}
        opener = mock.Mock(return_value=response(body))
        self.assertEqual(
            P.fetch_pr(URL.format(12), "t0ken", opener),
            {"state": "closed", "created_at": "c", "merged_at": None, "closed_at": "d", "author": "bob"},
        )
        req = opener.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/repos/a/b/pulls/12"), req.full_url)
        self.assertEqual((req.get_method(), req.get_header("Authorization")), ("GET", "Bearer t0ken"))
        P.fetch_pr(URL.format(12), None, opener)
        self.assertIsNone(opener.call_args.args[0].get_header("Authorization"))

    def test_only_pull_requests_of_github(self):
        opener = mock.Mock()
        for bad in ("https://github.com/a/b/issues/1", "https://example.org/a/b/pull/1", URL.format("1/files"), "x"):
            with self.assertRaisesRegex(ValueError, "not a GitHub pull request URL"):
                P.fetch_pr(bad, "t0ken", opener)
        opener.assert_not_called()


class Main(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def record(self, name, *prs):
        p = self.root / f"registry/progress/b/{name}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        findings = [{"id": f"f{i}", "upstream_pr": x} for i, x in enumerate(prs)]
        p.write_text(json.dumps({"benchmark": "b", "case": name, "runs": [{"id": "r1", "findings": findings}]}))
        return p

    def main(self, *args, github):
        """-> (exit code, output, the URLs read); github: {url: the answer or an exception}"""
        read = []

        def fetch(url, token):
            read.append((url, token))
            if isinstance(github[url], Exception):
                raise github[url]
            return github[url]

        out = io.StringIO()
        with (
            mock.patch.object(P, "fetch_pr", fetch),
            mock.patch.dict("os.environ", {"GITHUB_TOKEN": "t0ken"}),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            code = P.main(["--root", str(self.root), *args])
        self.assertNotIn("t0ken", out.getvalue())
        self.assertEqual({t for _, t in read}, {"t0ken"} if read else set())
        return code, out.getvalue(), [u for u, _ in read]

    def test_updates_the_records(self):
        one, two, three = URL.format(1), URL.format(2), URL.format(3)
        changed = self.record("c", {"url": one, "state": "open"}, None, {"url": None}, {"url": two, **MERGED})
        same = self.record("d", {"url": three, **OPEN})
        before = same.read_text()
        code, out, read = self.main(github={one: MERGED, three: OPEN})
        self.assertEqual((code, read), (0, [one, three]))  # a merged one is final
        self.assertIn("state 'open' -> 'merged'", out)
        self.assertIn("registry/progress/b/c.json f0", out)
        self.assertIn("1 record(s) changed; 0 PR(s) could not be read", out)
        pr = json.loads(changed.read_text())["runs"][0]["findings"][0]["upstream_pr"]
        self.assertRegex(pr.pop("last_checked"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(pr, {"url": one, **MERGED})
        self.assertEqual(same.read_text(), before)  # nothing new: the file is not written
        self.assertEqual(self.main("--all", github={one: MERGED, two: MERGED, three: OPEN})[2], [one, two, three])

    def test_dry_run(self):
        f = self.record("c", {"url": URL.format(1), "state": "open"})
        before = f.read_text()
        code, out, _ = self.main("--dry-run", github={URL.format(1): MERGED})
        self.assertEqual((code, f.read_text()), (0, before))
        self.assertIn("1 record(s) would change", out)

    def test_one_failed_read_does_not_stop_the_others(self):
        f = self.record("c", {"url": URL.format(1), "state": "open"}, {"url": URL.format(2), "state": "open"})
        code, out, _ = self.main(github={URL.format(1): urllib.error.URLError("down"), URL.format(2): MERGED})
        self.assertEqual(code, 1)
        self.assertIn(f"{URL.format(1)}: could not read", out)
        self.assertIn("1 PR(s) could not be read", out)
        states = [x["upstream_pr"]["state"] for x in json.loads(f.read_text())["runs"][0]["findings"]]
        self.assertEqual(states, ["open", "merged"])

    def test_check_url(self):
        code, out, _ = self.main("--check-url", URL.format(1), github={URL.format(1): OPEN})
        self.assertEqual((code, json.loads(out)), (0, OPEN))
        code, out, _ = self.main("--check-url", "x", github={"x": ValueError("not a GitHub pull request URL: x")})
        self.assertEqual(code, 1)
        self.assertIn("x: could not read (not a GitHub", out)


if __name__ == "__main__":
    unittest.main()

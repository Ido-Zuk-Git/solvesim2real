"""frameworks/physicist-judge-loop/suite.py from its command line, on small git repositories and with a stand-in for pytest."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("suite_under_test", FW / "suite.py")
suite = importlib.util.module_from_spec(spec)
spec.loader.exec_module(suite)

# Started as `PY -m pytest`, it reports what lib/suite_plugin.py would.  A test file lists its tests, one per line:
#   NAME passed|failed|error     its outcome
#   NAME once                    passes the first time only ($SEEN remembers it)
#   NAME hang|die                the test never ends | it kills the interpreter
#   ! broken | ! usage | ! stay  the file cannot be imported | pytest itself fails | pytest ends but its process does not
FAKE_PYTEST = f"""#!{sys.executable}
import json, os, pathlib, shlex, sys, time
if sys.argv[1] == "-c":
    sys.exit(print("fake python 3.99"))
args = shlex.split(os.environ["PYTEST_ADDOPTS"])
print("ADDOPTS", args, "PATHS", os.environ["PYTHONPATH"].split(os.pathsep))
def say(**e):
    with open(os.environ["PJL_SUITE_EVENTS"], "a") as f:
        f.write(json.dumps(e) + "\\n")
wanted = [a for a in args if a.startswith("test_")]
files = sorted({{w.split("::")[0] for w in wanted}} or map(str, pathlib.Path().rglob("test_*.py")))
code, stay, seen = 0, False, pathlib.Path(os.environ["SEEN"])
for file in files:
    for name, what in map(str.split, pathlib.Path(file).read_text().splitlines()):
        test = file + "::" + name
        if what == "usage":
            sys.exit(4)
        if what == "stay":
            stay = True
            continue
        if what == "broken":
            code = 1
            say(test=file, outcome="error")
            continue
        if wanted and file not in wanted and test not in wanted:
            continue
        say(start=test)
        if what == "hang":
            time.sleep(60)
        if what == "die":
            os._exit(9)
        if what == "once":
            what = "failed" if seen.exists() else "passed"
            seen.touch()
        code = code or int(what != "passed")
        say(test=test, outcome=what)
say(finished=code)
if stay:
    time.sleep(60)
sys.exit(code)
"""


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve()
        self.repo, self.cache, self.py = self.d / "repo", self.d / "cache", self.d / "python"
        self.repo.mkdir()
        self.py.write_text(FAKE_PYTEST)
        self.py.chmod(0o755)
        self.git("init", "-q")
        env = {k: v for k, v in os.environ.items() if k not in ("PYTEST_ADDOPTS", "CAP", "PJL_CAP_MAX", "PJL_CAP_SWAP")}
        real_sleep = time.sleep
        for p in (
            mock.patch.dict(os.environ, {**env, "PJL_CAP_MODE": "none", "SEEN": str(self.d / "seen")}, clear=True),
            mock.patch.object(suite, "CACHE", self.cache),
            mock.patch.object(suite.time, "sleep", lambda _: real_sleep(0.01)),  # looks at the run more often
        ):
            p.start()
            self.addCleanup(p.stop)

    def git(self, *args):
        cmd = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.org", *args]
        return subprocess.run(cmd, text=True, capture_output=True, check=True).stdout.strip()

    def commit(self, **files):
        """A commit that holds just these test files (test_<name>.py) -> its id."""
        for old in self.repo.glob("test_*.py"):
            old.unlink()
        for name, text in files.items():
            (self.repo / f"test_{name}.py").write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def run_suite(self, rev, *args):
        """-> (exit code, the JSON line or None, stderr)"""
        out, err = io.StringIO(), io.StringIO()
        argv = ["suite.py", "--repo", str(self.repo), "--py", str(self.py), "--rev", rev, *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = suite.main()
            except SystemExit as e:
                code = e.code
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()


class SuiteCommand(Sandbox):
    def test_before_and_after_a_fix(self):
        before = self.commit(a="one passed\ntwo failed\nthree passed\n", lost="! broken\n")
        after = self.commit(a="one failed\ntwo passed\nfour passed\n", lost="! broken\n")
        code, out, _ = self.run_suite(after, "--against", before)
        self.assertEqual(code, 1)
        self.assertEqual(
            out["changed"],
            [
                "test_a.py::four: absent -> passed",
                "test_a.py::one: passed -> failed",
                "test_a.py::three: passed -> absent",
                "test_a.py::two: failed -> passed",
            ],
        )
        self.assertEqual(out["error_on_both"], ["test_lost.py"])
        self.assertEqual((out["counts"], out["complete"], out["kept"]), ({"failed": 1, "passed": 2, "error": 1}, True, False))
        self.assertEqual((out["against"]["rev"], out["against"]["counts"]["passed"]), (before, 2))

    def test_a_new_passing_test_is_no_difference(self):
        before, after = self.commit(a="one passed\n"), self.commit(a="one passed\nnew passed\n")
        code, out, _ = self.run_suite(after, "--against", before)
        self.assertEqual((code, out["changed"]), (0, ["test_a.py::new: absent -> passed"]))

    def test_a_result_is_kept_per_content_and_command(self):
        rev = self.commit(a="one passed\n")
        self.assertFalse(self.run_suite(rev)[1]["kept"])
        code, out, _ = self.run_suite(rev)
        self.assertEqual((code, out["kept"], out["counts"]), (0, True, {"passed": 1}))
        self.git("commit", "-q", "--allow-empty", "-m", "the same files")
        self.assertTrue(self.run_suite("HEAD")[1]["kept"])
        for other in (["--fresh"], ["--args=-q -x"], ["--tests", "test_a.py"]):
            with self.subTest(args=other):
                self.assertFalse(self.run_suite(rev, *other)[1]["kept"])

    def test_a_hanging_test_is_named_and_the_result_not_reused(self):
        rev = self.commit(a="one passed\nstuck hang\nafter passed\n")
        for _ in range(2):
            code, out, err = self.run_suite(rev, "--idle-min", "0.02")
            self.assertEqual((code, out["hung"], out["complete"]), (3, ["test_a.py::stuck"], False))
            self.assertEqual((out["counts"], out["kept"]), ({"passed": 1, "hung": 1}, False))
            self.assertIn(f"did not reach its end on {rev}", err)

    def test_a_test_that_kills_the_interpreter_counts_as_hung(self):
        code, out, _ = self.run_suite(self.commit(a="one passed\nboom die\n"))
        self.assertEqual((code, out["hung"], out["counts"]), (3, ["test_a.py::boom"], {"passed": 1, "hung": 1}))

    def test_a_finished_suite_that_does_not_exit_is_complete(self):
        rev, real, t0 = self.commit(a="! stay\none passed\n"), time.monotonic, time.monotonic()
        with mock.patch.object(suite.time, "monotonic", lambda: 40 * real()):  # its 20 s pass in half a second
            code, out, _ = self.run_suite(rev)
        self.assertEqual((code, out["complete"], out["hung"], out["counts"]), (0, True, [], {"passed": 1}))
        self.assertLess(real() - t0, 30)

    def test_jobs_split_the_files(self):
        files = {"a": "one passed\n", "b": "one failed\n", "c": "one passed\n"}
        rev = self.commit(**files)
        code, out, _ = self.run_suite(rev, "--jobs", "2")
        rec = json.loads(Path(out["file"]).read_text())
        self.assertEqual((code, len(rec["logs"])), (0, 2))
        self.assertEqual(rec["tests"], {"test_a.py::one": "passed", "test_b.py::one": "failed", "test_c.py::one": "passed"})
        logs = [Path(x).read_text() for x in rec["logs"]]
        self.assertEqual([[f"test_{n}.py" in x for n in files] for x in logs], [[True, False, True], [False, True, False]])
        code, out, _ = self.run_suite(rev, "--jobs", "4", "--tests", "test_b.py")
        rec = json.loads(Path(out["file"]).read_text())
        self.assertEqual((rec["tests"], len(rec["logs"])), ({"test_b.py::one": "failed"}, 1))

    def test_pytest_itself_fails(self):
        for name, text in (("pytest stops with an error", "! usage\n"), ("there is no test", "")):
            with self.subTest(name):
                code, out, err = self.run_suite(self.commit(a=text))
                self.assertEqual((code, out), (4, None))
                self.assertIn("pytest itself failed", err)
                log = Path(err.split("see ")[1].strip())
                self.assertIn("ADDOPTS", log.read_text())
                self.assertEqual(list((self.cache / "suites").glob("*.json")), [])

    def test_no_file_can_be_imported(self):
        code, out, err = self.run_suite(self.commit(a="! broken\n"))
        self.assertEqual((code, out), (4, None))
        self.assertIn("no test could be imported", err)

    def test_a_sample_checks_the_kept_result(self):
        rev = self.commit(a="flaky once\nsolid passed\n")
        self.run_suite(rev)
        code, out, _ = self.run_suite(rev, "--sample", "9")  # more than there are: all of them
        self.assertEqual((code, out["kept"], out["sample"]["tests"]), (1, True, 2))
        self.assertEqual(out["sample"]["disagree"], ["test_a.py::flaky: kept passed, now failed"])
        code, out, _ = self.run_suite(rev, "--new", "test_a.py::solid")
        self.assertEqual((code, out["sample"]["tests"], out["sample"]["disagree"]), (0, 1, []))
        self.assertNotIn("test_a.py::flaky", Path(out["sample"]["logs"][0]).read_text())

    def test_new_stands_for_the_ids_under_it(self):
        rev = self.commit(a="p[1] passed\np[2] passed\npq passed\n")
        for given, n in (("test_a.py::p", 2), ("test_a.py", 3)):
            with self.subTest(new=given):
                self.assertEqual(self.run_suite(rev, "--new", given)[1]["sample"]["tests"], n)
        code, _, err = self.run_suite(rev, "--new", "test_a.py::typo")
        self.assertEqual(code, 2)
        self.assertIn("--new test_a.py::typo: no such test", err)

    def test_what_pytest_is_given(self):
        (self.repo / "src").mkdir()
        (self.repo / "src/mod.py").write_text("")
        rev = self.commit(a="one passed\n")
        with mock.patch.dict(os.environ, PYTEST_ADDOPTS="--mine", PYTHONPATH="/elsewhere"):
            _, out, _ = self.run_suite(rev, "--args=-q -k 'a b'", "--tests", "test_a.py")
        log = Path(json.loads(Path(out["file"]).read_text())["logs"][0]).read_text()
        self.assertIn(str(["--mine", "-p", "suite_plugin", "-q", "-k", "a b", "test_a.py"]), log)
        tree = next(x for x in (self.cache / "trees").iterdir())
        self.assertIn(str([str(tree), str(tree / "src"), str(FW / "lib"), "/elsewhere"]), log)

    def test_bad_revision_and_interpreter(self):
        rev = self.commit(a="one passed\n")
        code, _, err = self.run_suite("no-such-rev")
        self.assertEqual((code, "git rev-parse no-such-rev" in err), (2, True), err)
        for text, said in (("#!/bin/sh\necho no module >&2\nexit 7\n", "exit 7: no module"), (None, "cannot start")):
            with self.subTest(said):
                self.py.unlink()
                if text:
                    self.py.write_text(text)
                    self.py.chmod(0o755)
                code, _, err = self.run_suite(rev)
                self.assertEqual((code, said in err), (2, True), err)


class Checkout(Sandbox):
    """The folder a version is checked out into."""

    def test_made_once(self):
        rev = self.commit(a="one passed\n")
        tree, d = suite.checkout(str(self.repo), rev)
        self.assertEqual((d.name, (d / "test_a.py").read_text()), (tree[:16], "one passed\n"))
        (d / "mark").touch()
        self.commit(a="one failed\n")
        self.assertEqual(suite.checkout(str(self.repo), rev), (tree, d))
        self.assertTrue((d / "mark").exists())

    def test_another_call_makes_it_first(self):
        rev, real = self.commit(a="one passed\n"), Path.rename

        def late(tmp, d):
            real(tmp, d)  # the other call's folder, in place just before ours
            (d / "mark").touch()
            tmp.mkdir()
            raise OSError("Directory not empty")

        with mock.patch.object(Path, "rename", late):
            _, d = suite.checkout(str(self.repo), rev)
        self.assertTrue((d / "mark").exists())
        self.assertEqual([x.name for x in d.parent.iterdir()], [d.name])  # ours is removed


class Events(unittest.TestCase):
    def test_a_half_written_line_is_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "events"
            f.write_text('{"start": "a"}\n{"test": "a", "outcome": "failed"}\n{"start": "b"}\n{"test": "b", "outc')
            self.assertEqual(suite.read_events(f), ({"a": "failed"}, "b", None))
            self.assertEqual(suite.read_events(Path(t) / "none"), ({}, None, None))


if __name__ == "__main__":
    unittest.main()

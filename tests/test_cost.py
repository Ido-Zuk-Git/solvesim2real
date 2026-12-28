"""frameworks/physicist-judge-loop/cost.py from its command line: what is timed, what is printed and written, exit codes."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("cost_under_test", FW / "cost.py")
cost = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cost)


class CostCommand(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.d = Path(tmp.name).resolve()
        os.chdir(self.d)
        (self.d / "f.diff").write_text("x")

    def script(self, body):
        """An environment's command: a shell script called with the side, the seed and the run's folder; it logs its calls."""
        (self.d / "run.sh").write_text(f'echo "$1 $2" >> calls\n{body}\n')
        return "--env", "e=/bin/sh run.sh {side} {seed} {out} {fix}"

    def calls(self):
        return [tuple(x.split()) for x in (self.d / "calls").read_text().splitlines()]

    def run_cost(self, *args, fix="f.diff"):
        """-> (exit code, stdout, stderr)"""
        out, err = io.StringIO(), io.StringIO()
        argv = ["cost.py", "--out", "o", "--fix", fix, *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cost.main()
        return code, out.getvalue(), err.getvalue()

    def record(self):
        return json.loads((self.d / "o/cost.json").read_text())

    def test_last_json_line_or_run_json_gives_the_time(self):
        said = 'echo \'{"wall_s": 9}\'; echo \'{"wall_s": 2.5, "peak_rss_mb": 70, "state_hash": "h"}\'; echo \'{ not json\''
        for name, body in (("stdout", said), ("run.json", f"({said}) | sed -n 2p > $3/run.json; echo '{{\"other\": 1}}'")):
            with self.subTest(name):
                code, _, err = self.run_cost(*self.script(body), "--max-runs", "2", "--out", f"o_{name}")
                self.assertEqual(code, 3, err)  # one pair decides nothing
                runs = json.loads((self.d / f"o_{name}/cost.json").read_text())["runs"]
                self.assertEqual([r["side"] for r in runs], ["without", "with"])
                self.assertEqual([(r["wall_s"], r["peak_rss_mb"], r["state_hash"]) for r in runs], [(2.5, 70, "h")] * 2)

    def test_the_whole_command_is_timed_when_it_says_nothing(self):
        code, out, err = self.run_cost(*self.script("sleep 0.05"), "--max-runs", "2")
        self.assertEqual((code, out.split(":")[0]), (3, "undecided"), err)
        for r in self.record()["runs"]:
            self.assertGreaterEqual(r["wall_s"], 0.05)
            self.assertGreater(r["peak_rss_mb"], 0)
            self.assertIn("whole command", r["measured_by"])

    def test_a_run_that_fails(self):
        code, out, err = self.run_cost(*self.script("echo out of memory >&2; exit 3"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("cost.py: exit 3: /bin/sh run.sh without 0", err)
        self.assertIn("out of memory", err)
        self.assertFalse((self.d / "o/cost.json").exists())

    def test_untimed_runs_first_when_kernels_are_compiled(self):
        env = self.script("echo '{\"wall_s\": 1}'")
        (self.d / "sim").mkdir()
        for version, untimed in (({"device": "cuda:0"}, 2), ({"engine_in_export": True}, 2), ({"device": "cpu"}, 0)):
            with self.subTest(version):
                (self.d / "calls").unlink(missing_ok=True)
                (self.d / "sim/version.json").write_text(json.dumps(version))
                self.run_cost(*env, "--max-runs", "2")
                self.assertEqual((len(self.calls()), len(self.record()["runs"])), (2 + untimed, 2))
        self.run_cost(*env, "--max-runs", "2", "--warmup", "3")  # the first pair is kept from the last call: nothing to warm up
        self.assertEqual(len(self.calls()), 2)

    def test_pairs_alternate_and_seeds_come_in_turn(self):
        self.run_cost(*self.script("echo '{\"wall_s\": 1}'"), "--max-runs", "6", "--seeds", "2")
        sides = [("without", "0"), ("with", "0"), ("with", "1"), ("without", "1"), ("without", "0"), ("with", "0")]
        self.assertEqual(self.calls(), sides)

    def test_verdicts(self):
        """The time of a run is made up here: `slow` is 30 % slower with the fix, `noisy` 25 % slower or 10 % faster."""

        def one(cmd, out):
            env, side, i = cmd[1], cmd[2], int(out.name.removeprefix("without").removeprefix("with"))
            factor = {"slow": 1.3, "noisy": 1.25 if i % 2 == 0 else 0.9}.get(env, 1.0)
            return {"wall_s": factor if side == "with" else 1.0, "peak_rss_mb": 100}

        def envs(*names):
            return [x for n in names for x in ("--env", f"{n}=run {n} {{side}}")]

        with mock.patch.object(cost, "one", one):
            code, out, _ = self.run_cost(*envs("a", "b", "c", "slow"))
            self.assertEqual((code, out.startswith("fail: "), "; slow: slow\n" in out), (1, True, True), out)
            code, out, _ = self.run_cost(*envs("a", "b", "c", "noisy"))
        self.assertEqual((code, out.startswith("pass: run time +0.0 % "), "; open: noisy\n" in out), (0, True, True), out)
        rec = self.record()
        self.assertEqual((rec["verdict"], rec["open"], rec["line"]), ("pass", ["noisy"], out.strip()))
        self.assertEqual(sum(r["env"] == "noisy" for r in rec["runs"]), 2 * cost.ENV_MAX)  # it got pairs of its own
        table = (self.d / "o/cost.md").read_text().splitlines()
        self.assertEqual(table[0], out.strip())
        self.assertRegex(table[4], r"^\| a \| \d+ \| 1\.00 \| 1\.00 \| \+0\.0 % \| 100 \| 100 \|$")

    def test_bad_arguments(self):
        for args, fix in (
            (("--env", "no command"), "f.diff"),
            (("--env", "a=x", "--env", "a=y"), "f.diff"),
            (("--env", "a=x"), "no"),
        ):
            with self.subTest(args=args, fix=fix):
                code, _, err = self.run_cost(*args, fix=fix)
                self.assertEqual((code, "each --env needs its own LABEL=CMD, and --fix must be a file" in err), (2, True), err)


if __name__ == "__main__":
    unittest.main()

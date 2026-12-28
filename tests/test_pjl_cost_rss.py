"""Regression checks for cost.py peak RSS measurement: each run reports its own peak, not the largest child so far."""

import importlib.util
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cost = load("pjl_cost_rss_under_test", FW / "cost.py")


class CostPeakRss(unittest.TestCase):
    def test_peak_rss_is_per_run_not_cumulative(self):
        big = [sys.executable, "-c", "n = 120 * 1024 * 1024\nb = bytearray(n)\nfor i in range(0, n, 4096):\n    b[i] = 1\n"]
        small = [sys.executable, "-c", "pass"]
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            first = cost.one(big, d / "big")
            second = cost.one(small, d / "small")
        self.assertGreater(first["peak_rss_mb"], 50)
        self.assertLess(second["peak_rss_mb"], first["peak_rss_mb"] / 2)
        self.assertNotIn("largest run so far", first["measured_by"])

    def test_measure_child_returns_wall_and_output(self):
        rc, peak, wall, out, err = cost.measure_child(
            [sys.executable, "-c", "import sys; print('hello'); print('warn', file=sys.stderr)"]
        )
        self.assertEqual(rc, 0)
        self.assertGreater(peak, 0)
        self.assertGreater(wall, 0)
        self.assertEqual(out.strip(), "hello")
        self.assertEqual(err.strip(), "warn")

    def test_wall_time_leaves_out_the_wrapper_start(self):
        with tempfile.TemporaryDirectory() as t:
            slow = Path(t) / "slow-python"  # a Python that takes 2 s to start
            slow.write_text(f'#!/bin/sh\nsleep 2\nexec {shlex.quote(sys.executable)} "$@"\n')
            slow.chmod(0o755)
            with mock.patch.object(cost.sys, "executable", str(slow)):
                rc, _, wall, _, _ = cost.measure_child(["sh", "-c", "sleep 0.2"])
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(wall, 0.2)
        self.assertLess(wall, 2)

    def test_failing_command_keeps_exit_code_and_message(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(RuntimeError) as cm:
            cost.one([sys.executable, "-c", "import sys; print('bad', file=sys.stderr); sys.exit(7)"], Path(t) / "out")
        msg = str(cm.exception)
        self.assertIn("exit 7", msg)
        self.assertIn("bad", msg)

    def test_missing_command_says_cannot_start(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(RuntimeError) as cm:
            cost.one(["/no/such/command-for-cost-rss"], Path(t) / "out")
        self.assertIn("cannot start", str(cm.exception))
        self.assertIn("runs without a shell", str(cm.exception))

    def test_a_wrapper_that_does_not_work_is_an_error(self):
        with tempfile.TemporaryDirectory() as t:
            python = Path(t) / "python"
            for script, message in (
                (None, "cannot start 'true'"),  # there is no such Python
                ("echo broken >&2", "cannot start 'true': broken"),  # it writes no result
                ("""echo '{"returncode": 0}' > "$3"; echo late >&2; exit 3""", r"wrapper failed \(exit 3\): late"),
            ):
                if script is not None:
                    python.write_text(f"#!/bin/sh\n{script}\n")
                    python.chmod(0o755)
                with (
                    self.subTest(script=script),
                    mock.patch.object(cost.sys, "executable", str(python)),
                    self.assertRaisesRegex(RuntimeError, message),
                ):
                    cost.measure_child(["true"])

    def test_signal_exit_is_negative(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(RuntimeError) as cm:
            cost.one([sys.executable, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"], Path(t) / "out")
        self.assertIn("exit -15", str(cm.exception))

    def test_stdout_json_line_is_used(self):
        cmd = [
            sys.executable,
            "-c",
            "import json; print('note'); print(json.dumps({'wall_s': 1.25, 'peak_rss_mb': 42.5, 'state_hash': 'abc'}))",
        ]
        with tempfile.TemporaryDirectory() as t:
            got = cost.one(cmd, Path(t) / "out")
        self.assertEqual(got, {"wall_s": 1.25, "peak_rss_mb": 42.5, "state_hash": "abc", "steps": None})

    def test_run_json_is_used_when_stdout_has_no_json(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            cmd = [
                sys.executable,
                "-c",
                "import json, sys; open(sys.argv[1] + '/run.json', 'w').write(json.dumps({'wall_s': 2.5, 'peak_rss_mb': 33.0}))",
                str(out),
            ]
            got = cost.one(cmd, out)
        self.assertEqual(got, {"wall_s": 2.5, "peak_rss_mb": 33.0, "state_hash": None, "steps": None})

    def test_non_json_output_falls_back_to_measured_values(self):
        with tempfile.TemporaryDirectory() as t:
            got = cost.one([sys.executable, "-c", "print('plain text')"], Path(t) / "out")
        self.assertGreater(got["wall_s"], 0)
        self.assertGreater(got["peak_rss_mb"], 0)
        self.assertIn("cost.py", got["measured_by"])


if __name__ == "__main__":
    unittest.main()

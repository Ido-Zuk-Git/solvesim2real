"""lib/suite_plugin.py: the events a test run writes as it goes (stdlib unittest; no pytest is started)."""

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent / "frameworks/physicist-judge-loop/lib/suite_plugin.py"


class SuitePlugin(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.events = Path(tmp.name) / "events.jsonl"

    def plugin(self, **env):
        clean = {k: v for k, v in os.environ.items() if k not in ("PJL_SUITE_EVENTS", "PYTEST_XDIST_WORKER")}
        patch = mock.patch.dict(os.environ, {**clean, **env}, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        spec = importlib.util.spec_from_file_location("suite_plugin_events", PLUGIN)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def written(self):
        return [json.loads(x) for x in self.events.read_text().splitlines()]

    def test_events_of_a_run(self):
        p = self.plugin(PJL_SUITE_EVENTS=str(self.events))

        def report(when, outcome, name="t.py::a", seconds=0.1234):
            p.pytest_runtest_logreport(
                SimpleNamespace(when=when, outcome=outcome, skipped=outcome == "skipped", nodeid=name, duration=seconds)
            )

        p.pytest_collectreport(SimpleNamespace(failed=False, nodeid="t.py"))
        p.pytest_collectreport(SimpleNamespace(failed=True, nodeid=""))
        p.pytest_runtest_logstart("t.py::a")
        self.assertEqual(self.written()[-1], {"start": "t.py::a"})  # written at once: a killed run keeps it
        report("setup", "passed")  # says nothing: only the call counts
        report("call", "passed")
        report("call", "failed", "t.py::b")
        report("setup", "skipped", "t.py::c")
        report("teardown", "failed", "t.py::d")
        p.pytest_sessionfinish(1)
        self.assertEqual(
            self.written(),
            [
                {"test": "(collection)", "outcome": "error", "seconds": 0},
                {"start": "t.py::a"},
                {"test": "t.py::a", "outcome": "passed", "seconds": 0.12},
                {"test": "t.py::b", "outcome": "failed", "seconds": 0.12},
                {"test": "t.py::c", "outcome": "skipped", "seconds": 0.12},
                {"test": "t.py::d", "outcome": "error", "seconds": 0.12},
                {"finished": 1},
            ],
        )

    def test_silent_in_a_worker_and_without_a_file(self):
        self.plugin(PJL_SUITE_EVENTS=str(self.events), PYTEST_XDIST_WORKER="gw0").pytest_runtest_logstart("t.py::a")
        self.plugin().pytest_runtest_logstart("t.py::a")
        self.assertFalse(self.events.exists())


if __name__ == "__main__":
    unittest.main()

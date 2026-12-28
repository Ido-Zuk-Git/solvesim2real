"""pytest plugin of suite.py: one JSON line per test event in $PJL_SUITE_EVENTS, written as it happens, so that a suite that
hangs or is killed keeps the results it had."""

import json
import os
from pathlib import Path
from typing import Any

_path = os.environ.get("PJL_SUITE_EVENTS")


def _say(**d: object) -> None:
    if _path and "PYTEST_XDIST_WORKER" not in os.environ:
        with Path(_path).open("a", encoding="utf-8") as f:
            f.write(json.dumps(d) + "\n")


def pytest_collectreport(report: Any) -> None:  # noqa: ANN401  # a report of pytest, which is not a dependency
    if report.failed:
        _say(test=report.nodeid or "(collection)", outcome="error", seconds=0)


def pytest_collection_finish(session: Any) -> None:  # noqa: ANN401
    if session.config.option.collectonly:
        _say(collected=[x.nodeid for x in session.items])


def pytest_runtest_logstart(nodeid: str) -> None:
    _say(start=nodeid)


def pytest_runtest_logreport(report: Any) -> None:  # noqa: ANN401  # a report of pytest, which is not a dependency
    if report.when == "call" or report.outcome != "passed":  # a skip or an error comes from setup or teardown
        _say(
            test=report.nodeid,
            outcome=report.outcome if report.when == "call" or report.skipped else "error",
            seconds=round(report.duration, 2),
        )


def pytest_sessionfinish(exitstatus: int) -> None:
    _say(finished=int(exitstatus))

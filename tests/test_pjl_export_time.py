"""Regression test for issue #94: export.py orders launch times and run.updated by parsed instants across mixed UTC
offsets."""

import contextlib
import datetime
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export = load("pjl_export_time_under_test", FW / "export.py")


class ExportMixedTimeOffsets(unittest.TestCase):
    def test_updated_and_order_use_instants(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp).resolve() / "ws"
            pjl = ws / "pjl"
            (pjl / "logs").mkdir(parents=True)
            launches = [
                {
                    "phase": "scout",
                    "nn": 1,
                    "case": None,
                    "fix": None,
                    "round": 1,
                    "agent": "claude-code",
                    "model": "opus",
                    "tested": True,
                    "start": "2026-01-01T10:00:00+02:00",
                    "end": "2026-01-01T10:00:00+02:00",
                    "seconds": 0.0,
                    "exit": 0,
                },
                {
                    "phase": "scout",
                    "nn": 2,
                    "case": None,
                    "fix": None,
                    "round": 1,
                    "agent": "claude-code",
                    "model": "opus",
                    "tested": True,
                    "start": "2026-01-01T09:30:00+00:00",
                    "end": "2026-01-01T09:30:00+00:00",
                    "seconds": 0.0,
                    "exit": 0,
                },
            ]
            (pjl / "logs/launches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in launches))
            out = ws / "record.json"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = export.main(
                    [
                        "--workspace",
                        str(ws),
                        "--repo",
                        str(ws / "repo"),
                        "--benchmark",
                        "b",
                        "--case",
                        "c",
                        "--orchestrator",
                        "human",
                        "--record-only",
                        "--record-out",
                        str(out),
                    ]
                )
            self.assertEqual(rc, 0)
            run = json.loads(out.read_text())["runs"][0]
            self.assertEqual(run["updated"], "2026-01-01T09:30:00Z")
            self.assertEqual(
                [(p["started"], p["ended"]) for p in run["phases"]],
                [("2026-01-01T08:00:00Z", "2026-01-01T08:00:00Z"), ("2026-01-01T09:30:00Z", "2026-01-01T09:30:00Z")],
            )

    def test_bare_date_is_utc_midnight(self):
        self.assertEqual(export.when("2026-01-01"), datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc))

    def test_sort_handles_missing_and_bare_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            (logs / "launches.jsonl").write_text(
                "\n".join(
                    json.dumps(x)
                    for x in [
                        {"phase": "scout", "nn": 1, "start": None},
                        {"phase": "scout", "nn": 2, "start": "2026-01-01"},
                        {"phase": "scout", "nn": 3, "start": "2026-01-01T10:00:00+02:00"},
                        {"phase": "scout", "nn": 4, "start": "2026-01-01T09:30:00+00:00"},
                    ]
                )
                + "\n"
            )
            runs = export.read_launches(logs, set())
            self.assertEqual([r["nn"] for r in runs][-2:], [3, 4])


if __name__ == "__main__":
    unittest.main()

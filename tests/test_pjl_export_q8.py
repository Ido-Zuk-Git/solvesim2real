"""Regression test for issue #87: a bug ruling without Q8 is minor, so its finding stops instead of waiting for a human
verdict."""

import contextlib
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


export = load("pjl_export_q8_under_test", FW / "export.py")


class ExportMissingQ8(unittest.TestCase):
    def test_missing_q8_is_minor(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp).resolve() / "ws"
            pjl = ws / "pjl"
            (pjl / "logs").mkdir(parents=True)
            launches = []
            for i, role in enumerate(("investigator", "judge")):
                launches.append(
                    {
                        "phase": role,
                        "nn": 1,
                        "case": "s-R01",
                        "fix": None,
                        "agent": "claude-code",
                        "model": "opus",
                        "tested": True,
                        "start": f"2026-12-14T{10 + i}:00:00+00:00",
                        "end": f"2026-12-14T{10 + i}:30:00+00:00",
                        "seconds": 1800.0,
                        "exit": 0,
                    }
                )
            (pjl / "logs/launches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in launches))
            cd = pjl / "cases" / "s-R01"
            cd.mkdir(parents=True)
            (cd / "case.md").write_text("## claim\nIt is wrong.\n")
            (cd / "ruling.md").write_text("## answers\n| Q1 | yes | r |\n## overall\nbug\n")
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
            self.assertEqual(run["findings"][0]["status"], "stopped")
            self.assertEqual(run["status"], "finished")


if __name__ == "__main__":
    unittest.main()

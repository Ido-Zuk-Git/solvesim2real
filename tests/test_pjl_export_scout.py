"""Regression test for issue #92: a Scout's outcome comes from that round's own candidates, not from all rounds."""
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


export = load("pjl_export_scout_under_test", FW / "export.py")


class ExportScoutOutcome(unittest.TestCase):
    def test_scout_outcome_uses_its_own_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp).resolve() / "ws"
            pjl = ws / "pjl"
            (pjl / "logs").mkdir(parents=True)
            launches = []
            for i, rnd in enumerate((1, 2)):
                launches.append({"phase": "scout", "nn": i + 1, "case": None, "fix": None, "round": rnd,
                                 "agent": "claude-code", "model": "opus", "tested": True,
                                 "start": f"2026-12-14T{10 + i}:00:00+00:00",
                                 "end": f"2026-12-14T{10 + i}:30:00+00:00", "seconds": 1800.0, "exit": 0})
            (pjl / "logs/launches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in launches))
            (pjl / "candidates.round-01.md").write_text(
                "# Candidates, round 01\n\nTop: C1\n\n## C1 bad value\n- rank: 1\n- kind: wrong parameter\n")
            (pjl / "candidates.md").write_text(
                "# Candidates, round 02\n\nTop: none — nothing flips.\n")
            out = ws / "record.json"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = export.main(["--workspace", str(ws), "--repo", str(ws / "repo"), "--benchmark", "b",
                                  "--case", "c", "--orchestrator", "human", "--record-only", "--record-out", str(out)])
            self.assertEqual(rc, 0)
            run = json.loads(out.read_text())["runs"][0]
            outcomes = [(p["round"], p["outcome"]) for p in run["phases"] if p["phase"] == "scout"]
            self.assertEqual(outcomes, [(1, "candidates"), (2, "none")])


if __name__ == "__main__":
    unittest.main()

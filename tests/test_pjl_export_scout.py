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
    def outcomes(self, files, rounds):
        """The (round, outcome) of every Scout in the record exported from a workspace with these candidates files."""
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp).resolve() / "ws"
            pjl = ws / "pjl"
            (pjl / "logs").mkdir(parents=True)
            launches = []
            for i, rnd in enumerate(rounds):
                launches.append(
                    {
                        "phase": "scout",
                        "nn": i + 1,
                        "case": None,
                        "fix": None,
                        "round": rnd,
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
            for name, text in files.items():
                (pjl / name).write_text(text, encoding="utf-8")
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
            return [(p["round"], p["outcome"]) for p in run["phases"] if p["phase"] == "scout"]

    FOUND = "\n\nTop: C1\n\n## C1 bad value\n- rank: 1\n- kind: wrong parameter\n"
    NOTHING = "\n\nTop: none — nothing flips.\n"

    def test_scout_outcome_uses_its_own_round(self):
        self.assertEqual(
            self.outcomes(
                {
                    "candidates.round-01.md": "# Candidates, round 01" + self.FOUND,
                    "candidates.md": "# Candidates, round 02" + self.NOTHING,
                },
                (1, 2),
            ),
            [(1, "candidates"), (2, "none")],
        )

    def test_heading_without_a_round_number(self):
        self.assertEqual(self.outcomes({"candidates.md": "# Candidates" + self.FOUND}, (1,)), [(1, "candidates")])
        self.assertEqual(self.outcomes({"candidates.md": "# Candidates" + self.NOTHING}, (1,)), [(1, "none")])

    def test_round_without_a_file_has_no_outcome(self):
        self.assertEqual(
            self.outcomes({"candidates.md": "# Candidates, round 01" + self.FOUND}, (1, 2)), [(1, "candidates"), (2, None)]
        )


if __name__ == "__main__":
    unittest.main()

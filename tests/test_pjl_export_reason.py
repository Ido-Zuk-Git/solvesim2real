"""Regression test for issue #84: export.py must redact a human verdict reason only on quoted verdict lines, never in
ordinary prose."""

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


export = load("pjl_export_reason_under_test", FW / "export.py")


class ExportReasonRedaction(unittest.TestCase):
    def test_short_reason_does_not_corrupt_prose(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp).resolve() / "ws"
            pjl = ws / "pjl"
            (pjl / "logs").mkdir(parents=True)
            launch = {
                "phase": "judge",
                "nn": 1,
                "case": "s-R01",
                "fix": None,
                "agent": "claude-code",
                "model": "opus",
                "tested": True,
                "start": "2026-12-14T10:00:00+00:00",
                "end": "2026-12-14T10:30:00+00:00",
                "seconds": 1800.0,
                "exit": 0,
            }
            (pjl / "logs/launches.jsonl").write_text(json.dumps(launch) + "\n")
            cd = pjl / "cases" / "s-R01"
            cd.mkdir(parents=True)
            (cd / "case.md").write_text(
                "# s-R01\n\nOrdinary prose: No change is needed; no issue here.\n"
                "Please SEND it: no later.\nWe ACCEPT this: no problem.\n\n"
                "The human replied `ACCEPT s-R01 | BASE no: no` on the card.\n"
            )
            (cd / "ruling.md").write_text("## answers\n| Q8 | yes | r |\n## overall\nbug\n")
            (cd / "verdict.md").write_text("ACCEPT s-R01 | BASE no: no\ndate: 2026-12-14\n")
            out = ws / "record.json"
            repo = ws / "repo"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = export.main(
                    [
                        "--workspace",
                        str(ws),
                        "--repo",
                        str(repo),
                        "--benchmark",
                        "b",
                        "--case",
                        "c",
                        "--orchestrator",
                        "human",
                        "--record-out",
                        str(out),
                    ]
                )
            self.assertEqual(rc, 0)
            run = json.loads(out.read_text())["runs"][0]
            copied = (repo / run["results_dir"] / "cases" / "s-R01" / "case.md").read_text()
            self.assertIn("No change is needed; no issue here.", copied)
            self.assertIn("Please SEND it: no later.", copied)
            self.assertIn("We ACCEPT this: no problem.", copied)
            self.assertIn("ACCEPT s-R01 | BASE no`", copied)
            self.assertNotIn("BASE no: no", copied)
            self.assertNotIn("(the human's reason, not published) issue here", copied)

    LONG = "the vendor told me privately that it changes"

    def test_long_reason_is_removed_everywhere(self):
        for before, after in (
            ("The human said: {}.", "The human said."),
            ("> ACCEPT s-R01 | BASE no: {}", "> ACCEPT s-R01 | BASE no"),
            ("- ACCEPT s-R01 | BASE no: {}", "- ACCEPT s-R01 | BASE no"),
            ('Verdict "ACCEPT s-R01 | BASE no: {}"', 'Verdict "ACCEPT s-R01 | BASE no"'),
            ("**REJECT s-R01**: {}", "**REJECT s-R01**"),
            ("Because {}, we stopped.", "Because (the human's reason, not published), we stopped."),
        ):
            with self.subTest(before=before):
                self.assertEqual(export.redact_reasons(before.format(self.LONG), [self.LONG]), after)
                self.assertEqual(export.redact_reasons(before.format(self.LONG), [self.LONG + "."]), after)

    def test_reason_of_two_words_is_removed_everywhere(self):
        for before, after in (
            ("The human said: under NDA.", "The human said."),
            (
                "Rejected because it is under NDA, he wrote.",
                "Rejected because it is (the human's reason, not published), he wrote.",
            ),
            ("**REJECT s-R01**: under NDA", "**REJECT s-R01**"),
        ):
            with self.subTest(before=before):
                self.assertEqual(export.redact_reasons(before, ["under NDA"]), after)

    def test_empty_reason_changes_nothing(self):
        self.assertEqual(export.redact_reasons("Result: no.", ["", " . "]), "Result: no.")

    def test_long_reason_wrapped_over_lines_is_removed(self):
        got = export.redact_reasons("> He said the vendor told me\n> privately that it changes, so no.\n", [self.LONG])
        self.assertEqual(got, "> He said (the human's reason, not published), so no.\n")

    def test_short_reason_is_removed_after_any_quoted_verdict(self):
        for before, after in (
            ("ACCEPT s-R01 | BASE no: no", "ACCEPT s-R01 | BASE no"),
            ("> ACCEPT s-R01 | BASE no: no", "> ACCEPT s-R01 | BASE no"),
            ("- REJECT s-R01: no", "- REJECT s-R01"),
            ('Verdict "ACCEPT s-R01 | BASE no: no", no more.', 'Verdict "ACCEPT s-R01 | BASE no", no more.'),
            ("**REJECT s-R01**: no", "**REJECT s-R01**"),
            ("**REJECT s-R01:** no", "**REJECT s-R01**"),
            ("**REJECT s-R01: no**", "**REJECT s-R01**"),
            ('HOLD `s-F01`: "no"', "HOLD `s-F01`"),
            ("The base decision: BASE no: no.", "The base decision: BASE no."),
        ):
            with self.subTest(before=before):
                self.assertEqual(export.redact_reasons(before, ["no"]), after)

    def test_short_reason_leaves_prose_alone(self):
        for text in (
            "No change is needed; no issue here.",
            "Result: no.",
            "Please SEND it: no later.",
            "We ACCEPT this: no problem.",
            "ACCEPT s-R01: nothing else",
            "| Q6 | no | documented: no |",
        ):
            with self.subTest(text=text):
                self.assertEqual(export.redact_reasons(text, ["no"]), text)


if __name__ == "__main__":
    unittest.main()

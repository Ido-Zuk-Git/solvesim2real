"""Issue #89: reader.py numbers reports from both existing reader-NN.md reports and reader-NN.jsonl transcripts."""

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"
AGENTS = ROOT / "agents"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ReaderNumbering(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        shutil.copytree(FW, self.ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples", "tests"))
        shutil.copytree(AGENTS, self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        self.case = self.ws / "case"
        self.logs = (self.case / "runs" / "reader").resolve()
        self.logs.mkdir(parents=True)
        (self.case / "explanation.html").write_text("<html><body>hi</body></html>")
        (self.ws / "pjl" / "agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {
                        "orchestrator": {"cli": "human", "model": None},
                        "uplift": {"cli": "claude-code", "model": "opus"},
                        "scout": {"cli": "claude-code", "model": "opus"},
                        "investigator": {"cli": "claude-code", "model": "opus"},
                        "judge": {"cli": "claude-code", "model": "opus"},
                        "corrector": {"cli": "claude-code", "model": "opus"},
                        "reviewer": {"cli": "claude-code", "model": "opus"},
                    },
                    "custom": {},
                }
            )
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_transcript_without_report_advances_number_in_dry_run(self):
        (self.logs / "reader-01.jsonl").write_text("{}\n")
        r = subprocess.run(
            [sys.executable, str(self.ws / "pjl" / "reader.py"), str(self.case), "--dry-run"],
            cwd=self.ws,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"report: {self.logs / 'reader-02.md'}", r.stdout)

    def test_a_report_that_is_there_is_whole(self):
        """The agent writes a draft; the report's own name appears only once the agent has ended."""
        reader = load("reader_draft_under_test", self.ws / "pjl" / "reader.py")
        lib, seen = mock.Mock(), []

        def agent(a, model, prompt, ws, logs, name, record=None, timeout=None):
            draft = Path(re.search(r"Write your report to (\S+)\.\s", prompt).group(1))
            draft.write_text("the whole report")
            seen.append(Path(record["report"]).is_file())
            return 0

        lib.run.side_effect, lib.next_run_number.return_value = agent, 1
        with (
            mock.patch.object(reader, "choose_agents") as ch,
            mock.patch.object(reader, "render", return_value=["page_01.png"]),
            mock.patch.object(reader, "reader_agent", return_value=({"id": "x"}, "m")),
            mock.patch.object(sys, "argv", ["reader.py", str(self.case)]),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            ch.return_value.shared.return_value = lib
            self.assertEqual(reader.main(), 0)
        self.assertEqual((seen, (self.logs / "reader-01.md").read_text()), ([False], "the whole report"))
        self.assertEqual(out.getvalue().strip(), str(self.logs / "reader-01.md"))
        self.assertEqual(list(self.logs.glob("*.draft")), [])

    def test_helper_max_over_both_globs(self):
        reader = load("reader_number_under_test", self.ws / "pjl" / "reader.py")
        self.assertEqual(reader.next_reader_number(self.logs), 1)
        (self.logs / "reader-03.md").write_text("x")
        (self.logs / "reader-07.jsonl").write_text("{}")
        (self.logs / "reader-02.jsonl").write_text("{}")
        self.assertEqual(reader.next_reader_number(self.logs), 8)

    def test_report_without_transcript_uses_same_number_as_agentlib(self):
        (self.logs / "reader-01.md").write_text("x")
        reader = load("reader_number_report_only", self.ws / "pjl" / "reader.py")
        lib = reader.choose_agents().shared()
        self.assertEqual(reader.next_reader_number(self.logs), 2)
        self.assertEqual(lib.next_run_number(self.logs, "reader"), 2)

    def test_report_and_transcript_same_number_still_increments(self):
        (self.logs / "reader-01.md").write_text("x")
        (self.logs / "reader-01.jsonl").write_text("{}")
        r = subprocess.run(
            [sys.executable, str(self.ws / "pjl" / "reader.py"), str(self.case), "--dry-run"],
            cwd=self.ws,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"report: {self.logs / 'reader-02.md'}", r.stdout)


if __name__ == "__main__":
    unittest.main()

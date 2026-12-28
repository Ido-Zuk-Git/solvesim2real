"""reader.py: which agent and model reads an explanation, the two renderings it gets, and its exit codes (stdlib unittest;
the browser and the agent are replaced)."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


class Reader(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()
        (self.ws / "pjl").mkdir()
        for name in ("reader.py", "choose_agents.py", "framework.json", "config.json"):
            shutil.copy2(FW / name, self.ws / "pjl" / name)
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        self.case = self.ws / "pjl/cases/lift-R01"
        self.case.mkdir(parents=True)
        (self.case / "explanation.html").write_text("<p>why</p>")
        self.logs = self.case / "runs/reader"
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        spec = importlib.util.spec_from_file_location("reader_run", self.ws / "pjl/reader.py")
        self.reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.reader)
        self.ch = self.reader.choose_agents()
        self.lib = self.ch.shared()
        self.choose({"cli": "claude-code", "model": "opus"})

    def choose(self, investigator, custom=None):
        choice = {"framework": "x", "slots": {"investigator": investigator} if investigator else {}, "custom": custom or {}}
        (self.ws / "pjl/agent_choice.json").write_text(json.dumps(choice))

    def main(self, *args, render=0, agent=0, report=True):
        """Run main() with a renderer and an agent that end with these exit codes -> (exit code, stdout, stderr, the page
        and options of each rendering, the agent's launch)."""
        rendered, launched = [], []

        def run(cmd, **_):
            rendered.append(cmd[2:])
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True)
            if not render:
                (out / "page_01.png").write_bytes(b"png")
            return subprocess.CompletedProcess(cmd, render, "", "no browser\n" if render else "")

        def start(a, model, prompt, ws, logs, phase, record, timeout):
            launched.append(
                {
                    "agent": a["id"],
                    "model": model,
                    "prompt": prompt,
                    "ws": ws,
                    "logs": logs,
                    "phase": phase,
                    "timeout": timeout,
                    **record,
                }
            )
            Path(record["report"]).with_suffix(".jsonl").write_text("")  # the transcript, as agentlib writes it
            if report:
                Path(record["report"]).write_text("I followed it.")
            return agent

        lib = mock.Mock(wraps=self.lib, run=start)
        ch = mock.Mock(wraps=self.ch, shared=lambda: lib, NotConfigured=self.ch.NotConfigured)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("sys.argv", ["reader.py", *map(str, args)]),
            mock.patch.object(self.reader, "choose_agents", lambda: ch),
            mock.patch.object(self.reader.subprocess, "run", run),
            mock.patch.object(self.reader.Path, "cwd", lambda: self.ws),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = self.reader.main()
        return code, out.getvalue(), err.getvalue(), rendered, launched

    def test_a_run_renders_twice_and_starts_one_agent(self):
        code, out, _, rendered, launched = self.main(self.case)
        report = self.logs / "reader-01.md"
        self.assertEqual((code, out.strip()), (0, str(report)))
        page = str(self.case / "explanation.html")
        self.assertEqual(
            rendered,
            [
                [page, "--out", str(self.logs / "01/closed")],
                [page, "--out", str(self.logs / "01/open"), "--open-details"],
            ],
        )
        (job,) = launched
        self.assertEqual((job["agent"], job["model"], job["phase"]), ("claude-code", "haiku", "reader"))
        self.assertEqual((job["ws"], job["logs"], job["page"]), (self.ws, self.logs, page))
        self.assertIsNone(job["timeout"])  # no hard limit unless the config sets one
        for part in (
            f"{self.logs}/01/closed/page_NN.png",
            f"{self.logs}/01/open/page_NN.png",
            f"your report to {report.with_suffix('.draft')}.",
        ):
            self.assertIn(part, job["prompt"])

    def test_the_next_run_has_the_next_number(self):
        self.main(self.case)
        code, out, *_ = self.main(self.case)
        self.assertEqual((code, out.strip()), (0, str(self.logs / "reader-02.md")))
        self.assertEqual(self.reader.next_reader_number(self.logs), 3)

    def test_exit_codes_of_the_agent(self):
        code, out, *_ = self.main(self.case, agent=3)  # it wrote its report, then failed
        self.assertEqual((code, out.strip()), (3, str(self.logs / "reader-01.md")))
        for agent, expected in ((0, 1), (5, 5)):
            code, out, *_ = self.main(self.case, agent=agent, report=False)
            self.assertEqual(code, expected)
            self.assertIn(f"the reader wrote no report (exit {agent})", out)

    def test_failed_rendering_starts_no_agent(self):
        code, _, err, _, launched = self.main(self.case, render=1)
        self.assertEqual((code, launched), (4, []))
        self.assertIn("no browser", err)
        self.assertIn("rendering the page failed", err)

    def test_missing_page(self):
        code, _, err, rendered, _ = self.main(self.case, "--page", self.case / "none.html")
        self.assertEqual((code, rendered), (2, []))
        self.assertIn("none.html: no such file", err)

    def test_dry_run_starts_nothing(self):
        code, out, _, rendered, launched = self.main(self.case, "--dry-run", "--model", "m")
        self.assertEqual((code, rendered, launched), (0, [], []))
        self.assertIn("agent: claude-code\nmodel: m\n", out)
        self.assertFalse(self.logs.exists())

    def test_no_agent_chosen(self):
        self.choose(None)
        code, _, err, rendered, _ = self.main(self.case)
        self.assertEqual((code, rendered), (2, []))
        self.assertIn("no agent chosen for the investigator slot", err)

    def test_unknown_agent(self):
        code, _, err, *_ = self.main(self.case, "--agent", "nobody")
        self.assertEqual(code, 2)
        self.assertIn("unknown agent 'nobody' (known: ['claude-code'", err)

    def test_agent_that_needs_a_model(self):
        code, _, err, *_ = self.main(self.case, "--agent", "codex")
        self.assertEqual(code, 2)
        self.assertIn("agent 'codex' needs a model for the reader", err)

    def test_model_without_a_small_one(self):
        """The investigator's agent has no small model: its own model is used.  A broken config.json counts as none."""
        self.choose({"cli": "codex", "model": "big"})
        (self.ws / "pjl/config.json").write_text("{")
        a, model = self.reader.reader_agent(self.ch, self.lib)
        self.assertEqual((a["id"], model), ("codex", "big"))


if __name__ == "__main__":
    unittest.main()

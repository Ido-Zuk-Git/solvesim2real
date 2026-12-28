"""agents/agentlib.py: agent templates, starting an agent, what is kept when it fails, and the list command."""

import contextlib
import fcntl
import io
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agents"))
import agentlib  # noqa: E402

LIB = str(ROOT / "agents/agentlib.py")


class Templates(unittest.TestCase):
    def test_custom_template(self):
        a = agentlib.custom("mine", "'my agent' --model {model} {prompt}")
        self.assertEqual((a["program"], a["tested"], a["output"]), ("my agent", False, "text"))
        self.assertTrue(agentlib.needs_model(a))
        self.assertFalse(agentlib.needs_model(agentlib.custom("mine", "x {prompt}")))
        with self.assertRaisesRegex(ValueError, r"must contain \{prompt\}"):
            agentlib.custom("mine", "x --model {model}")

    def test_the_prompt_is_one_argument_and_stays_out_of_the_log(self):
        a = agentlib.custom("mine", "x --cd {workspace} -o {final} {prompt}")
        argv, shown = agentlib.build_argv(a, None, "two words; $(rm x)", Path("/w s"), Path("/f"))
        self.assertEqual(argv, ["x", "--cd", "/w s", "-o", "/f", "two words; $(rm x)"])
        self.assertEqual(shown, ["x", "--cd", "/w s", "-o", "/f", "<prompt>"])

    def test_installed(self):
        self.assertTrue(agentlib.installed({"program": sys.executable}))
        self.assertTrue(agentlib.installed({"template": f"'{sys.executable}' {{prompt}}"}))  # the template's first word
        self.assertFalse(agentlib.installed({"program": "no-such-agent-program"}))
        self.assertFalse(agentlib.installed({}))

    def test_known_agents(self):
        self.assertIsNone(agentlib.get("no-such-agent"))
        first = agentlib.known_agents()[0]
        got = agentlib.get(first["id"])
        self.assertEqual(got, first)

    def test_run_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            logs = Path(d)
            self.assertEqual(agentlib.next_run_number(logs, "judge"), 1)
            for name in ("judge-02.jsonl", "judge-11.md", "judge-12x.md", "judge-30.txt", "scout-40.jsonl"):
                (logs / name).write_text("")
            self.assertEqual(agentlib.next_run_number(logs, "judge"), 12)

    def test_tail(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x"
            f.write_bytes(b"first line, then \xff the end")
            self.assertEqual(agentlib.tail_text(f, 9), "\ufffd the end")
            self.assertEqual(agentlib.tail_text(Path(d) / "none"), "")

    def test_transcript_with_lines_that_are_not_events(self):
        raw = '[1]\n"x"\nnot json\n{"type": "message", "role": "assistant", "content": "hi"}\n'
        self.assertEqual(agentlib.final_message(raw, "gemini-stream-json", None), ("hi", {}))


class Launch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws, self.logs = Path(tmp.name) / "ws", Path(tmp.name) / "logs"
        self.ws.mkdir()

    def launch(self, a, **kw):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = agentlib.run(a, "m", "the secret plan", self.ws, self.logs, "judge", **kw)
        return rc, out.getvalue(), err.getvalue()

    def launches(self):
        return [json.loads(line) for line in (self.logs / "launches.jsonl").read_text().splitlines()]

    def test_a_program_that_does_not_exist(self):
        rc, out, err = self.launch(agentlib.custom("gone", "/no/such/agent {model} {prompt}"), record={"case": "c1"})
        self.assertEqual(rc, 127)
        self.assertIn("cannot start /no/such/agent", err)
        self.assertEqual(out, f"{self.logs}/judge-01.txt\n")
        (rec,) = self.launches()  # a failed launch is on record too
        self.assertEqual((rec["exit"], rec["case"], rec["program"], rec["nn"]), (127, "c1", "agent", 1))
        self.assertEqual(rec["cmd"], ["/no/such/agent", "m", "<prompt>"])

    def test_the_exit_code_and_the_error_output_are_kept(self):
        a = agentlib.custom("bad", f"'{sys.executable}' -c 'import sys; sys.stderr.write(\"why\"); sys.exit(5)' {{prompt}}")
        self.assertEqual([self.launch(a)[0], self.launch(a)[0]], [5, 5])
        self.assertEqual([(r["nn"], r["exit"]) for r in self.launches()], [(1, 5), (2, 5)])
        self.assertEqual((self.logs / "judge-02.err").read_text(), "why")

    def test_one_at_a_time(self):
        self.logs.mkdir()
        with (self.logs / ".lock").open("a") as other:
            fcntl.flock(other, fcntl.LOCK_EX)
            rc, out, err = self.launch(agentlib.custom("x", f"'{sys.executable}' -c 1 {{prompt}}"))
        self.assertEqual((rc, out), (3, ""))
        self.assertIn("another launch is running", err)
        self.assertEqual([p.name for p in self.logs.iterdir()], [".lock"])  # nothing was started
        self.assertEqual(self.launch(agentlib.custom("x", f"'{sys.executable}' -c 1 {{prompt}}"))[0], 0)


class List(unittest.TestCase):
    def test_list(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", [LIB, "list"]), contextlib.redirect_stdout(out):
            runpy.run_path(LIB, run_name="__main__")
        lines = out.getvalue().splitlines()
        self.assertEqual([x.split()[0] for x in lines], [a["id"] for a in agentlib.known_agents()])
        for x, a in zip(lines, agentlib.known_agents(), strict=True):
            self.assertEqual("UNTESTED" in x, not a.get("tested"), x)
            self.assertTrue(x.endswith(a["template"]), x)

    def test_anything_else_prints_the_help(self):
        with mock.patch.object(sys, "argv", [LIB]), self.assertRaises(SystemExit) as e:
            runpy.run_path(LIB, run_name="__main__")
        self.assertIn("agentlib.py list", str(e.exception.code))


if __name__ == "__main__":
    unittest.main()

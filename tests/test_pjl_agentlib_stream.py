"""Regression tests for agentlib streaming transcript parsing (issue #98, stdlib unittest only)."""

import importlib.util
import io
import json
import shlex
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agentlib_stream_test", ROOT / "agents" / "agentlib.py")
agentlib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agentlib)


class FinalMessage(unittest.TestCase):
    def test_claude_parser_equivalence(self):
        raw = (
            "\n".join(
                [
                    json.dumps({"type": "system", "subtype": "init"}),
                    "not json",
                    json.dumps({"type": "result", "result": "first", "total_cost_usd": 1.0, "usage": {"input_tokens": 1}}),
                    json.dumps(
                        {
                            "type": "result",
                            "result": "done",
                            "total_cost_usd": 1.5,
                            "num_turns": 4,
                            "is_error": False,
                            "usage": {"input_tokens": 10, "output_tokens": 3, "cache_read_input_tokens": 2},
                        }
                    ),
                ]
            )
            + "\n"
        )
        expected = (
            "done",
            {
                "cost_usd": 1.5,
                "turns": 4,
                "is_error": False,
                "tokens": {"input_tokens": 10, "output_tokens": 3, "cache_read_input_tokens": 2},
            },
        )
        self.assertEqual(agentlib.final_message(raw, "claude-stream-json", None), expected)
        self.assertEqual(agentlib.final_message_lines(raw.splitlines(), "claude-stream-json", None), expected)
        self.assertEqual(agentlib.final_message_lines(raw.splitlines(keepends=True), "claude-stream-json", None), expected)
        self.assertEqual(agentlib.final_message_lines(io.StringIO(raw), "claude-stream-json", None), expected)

    def test_gemini_parser_equivalence(self):
        events = [
            {"type": "init", "session_id": "s1"},
            {"type": "message", "role": "user", "content": "hello"},
            {"type": "message", "role": "assistant", "content": "Checking ", "delta": True},
            {"type": "tool_use", "tool_name": "x", "tool_id": "1", "parameters": {}},
            {"type": "tool_result", "tool_id": "1", "status": "success", "output": "ok"},
            {"type": "error", "severity": "warning", "message": "ignored"},
            {"type": "message", "role": "assistant", "content": "Done. ", "delta": True},
            {"type": "message", "role": "assistant", "content": "framework_feedback: none", "delta": True},
            {
                "type": "result",
                "status": "success",
                "stats": {
                    "input_tokens": 12,
                    "output_tokens": 5,
                    "cached": 4,
                    "total_tokens": 17,
                    "tool_calls": 1,
                    "models": {"gemini-x": {"total_tokens": 17}},
                },
            },
        ]
        raw = "\n".join(json.dumps(x) for x in events) + "\n"
        expected = (
            "Done. framework_feedback: none",
            {
                "is_error": False,
                "tokens": {"input_tokens": 12, "output_tokens": 5, "cached": 4, "total_tokens": 17},
                "tool_calls": 1,
                "models": ["gemini-x"],
            },
        )
        self.assertEqual(agentlib.final_message(raw, "gemini-stream-json", None), expected)
        self.assertEqual(agentlib.final_message_lines(raw.splitlines(), "gemini-stream-json", None), expected)
        self.assertEqual(agentlib.final_message_lines(io.StringIO(raw), "gemini-stream-json", None), expected)

    def test_large_stream_is_parsed_without_holding_raw(self):
        def lines():
            yield '{"type":"system","subtype":"init"}\n'
            for _ in range(200_000):
                yield '{"type":"assistant","message":{"content":"' + ("x" * 50) + '"}}\n'
            yield '{"type":"result","result":"streamed answer","total_cost_usd":0.25,"usage":{"output_tokens":2}}\n'

        tracemalloc.start()
        try:
            text, info = agentlib.final_message_lines(lines(), "claude-stream-json", None)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(text, "streamed answer")
        self.assertEqual(info["cost_usd"], 0.25)
        self.assertEqual(info["tokens"], {"output_tokens": 2})
        self.assertLess(peak, 2_000_000)


class Run(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.ws = self.d / "ws"
        self.logs = self.d / "logs"
        self.ws.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def agent(self, script: str, output: str, extra: str = ""):
        p = self.d / "fake_agent.py"
        p.write_text(script)
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(p))} {{prompt}} {extra}"
        return agentlib.custom("fake", template, output)

    def test_stream_json_run_streams_and_writes_logs(self):
        script = (
            "import json, sys\n"
            "for i in range(20000):\n"
            "    print(json.dumps({'type': 'assistant', 'message': {'content': 'x' * 40}}))\n"
            "print(json.dumps({'type': 'result', 'result': 'streamed answer', "
            "'total_cost_usd': 0.5, 'usage': {'output_tokens': 7}}))\n"
        )
        a = self.agent(script, "claude-stream-json")
        with mock.patch.object(Path, "read_text", side_effect=AssertionError("read the whole transcript")):
            rc = agentlib.run(a, None, "hi", self.ws, self.logs, "judge", {"slot": "judge"})
        self.assertEqual(rc, 0)
        self.assertEqual((self.logs / "judge-01.txt").read_text(), "streamed answer\n")
        rec = json.loads((self.logs / "launches.jsonl").read_text().splitlines()[-1])
        self.assertEqual((rec["exit"], rec["cost_usd"], rec["tokens"]), (0, 0.5, {"output_tokens": 7}))
        self.assertGreater((self.logs / "judge-01.jsonl").stat().st_size, 100_000)

    def test_text_fallback_reads_only_tail(self):
        script = "import sys\nsys.stdout.write('A' * 5000 + 'B' * 5000)\n"
        a = self.agent(script, "text")
        rc = agentlib.run(a, None, "hi", self.ws, self.logs, "scout")
        self.assertEqual(rc, 0)
        self.assertEqual((self.logs / "scout-01.txt").read_text(), "B" * 4000 + "\n")

    def test_final_file_is_used(self):
        script = (
            "import pathlib, sys\n"
            "pathlib.Path(sys.argv[2]).write_text('from final file\\n')\n"
            "sys.stdout.write('transcript noise')\n"
        )
        p = self.d / "fake_final.py"
        p.write_text(script)
        template = f"{shlex.quote(sys.executable)} {shlex.quote(str(p))} {{prompt}} {{final}}"
        a = agentlib.custom("fakefinal", template, "final-file")
        rc = agentlib.run(a, None, "hi", self.ws, self.logs, "judge")
        self.assertEqual(rc, 0)
        self.assertEqual((self.logs / "judge-01.txt").read_text(), "from final file\n")
        self.assertFalse((self.logs / "judge-01.final").exists())


if __name__ == "__main__":
    unittest.main()

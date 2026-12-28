"""choose_agents.py: the questions it asks on a terminal, what it saves, and the choices it refuses (stdlib unittest)."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"
ROLES = ["uplift", "scout", "investigator", "judge", "corrector", "reviewer"]


class Terminal(io.StringIO):
    """Standard input or output that says it is a terminal."""

    def isatty(self):
        return True


class ChooseAgents(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name)
        (self.ws / "pjl").mkdir()
        for name in ("choose_agents.py", "framework.json"):
            shutil.copy2(FW / name, self.ws / "pjl" / name)
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_")}
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        spec = importlib.util.spec_from_file_location("choose_agents_asked", self.ws / "pjl/choose_agents.py")
        self.ch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.ch)
        self.lib = self.ch.shared()
        self.choice = self.ws / "pjl/agent_choice.json"

    def ask(self, *answers):
        """ask_all with these answers -> (the choice, the questions, the lines shown); every answer must be used."""
        left, questions, shown = list(answers), [], []

        def ask(question):
            questions.append(question.strip())
            return left.pop(0)

        cfg = self.ch.ask_all(self.ch.load(), self.lib, ask=ask, out=shown.append)
        self.assertEqual(left, [])
        return cfg, questions, shown

    def main(self, *args, stdin=""):
        """-> (exit code, stdout, stderr); stdin: a string, or a Terminal to be asked on."""
        out = Terminal() if isinstance(stdin, Terminal) else io.StringIO()
        err = io.StringIO()
        stdin = io.StringIO(stdin) if isinstance(stdin, str) else stdin
        with mock.patch("sys.stdin", stdin), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.ch.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_enter_accepts_the_suggestions(self):
        cfg, questions, shown = self.ask("", "human")
        for role in ROLES:
            self.assertEqual(cfg["slots"][role], {"cli": "claude-code", "model": "opus"}, role)
        self.assertEqual(cfg["slots"]["orchestrator"], {"cli": "human", "model": None})
        self.assertEqual(self.ch.check(cfg, self.lib), [])
        self.assertEqual(len(questions), 2)
        self.assertTrue(any("claude-code" in x and "tested with this framework" in x for x in shown))
        self.assertTrue(any("codex" in x and "UNTESTED template" in x for x in shown))

    def test_each_role_can_be_answered_differently(self):
        cfg, questions, shown = self.ask(
            "n",
            *("2", "", "some-model"),  # by number; this agent needs a model and has no hint, so it is asked again
            *("codex", "other-model"),  # by id
            *("", ""),  # Enter twice: the suggested agent and model
            *("nonsense", "3", ""),  # an unknown id is asked again; Enter takes the agent's own model hint
            *("4", "mine", "mycli run", "4", "mine", "mycli {prompt}", ""),  # {prompt} is missing first; no model needed
            *("custom", "", "own {model} {prompt}", "m"),  # a custom agent without a name
            *("", "claude-code", "", "opus"),  # the orchestrator: which agent, and its model, are required
        )
        self.assertEqual(
            {k: (v["cli"], v["model"]) for k, v in cfg["slots"].items()},
            {
                "uplift": ("codex", "some-model"),
                "scout": ("codex", "other-model"),
                "investigator": ("claude-code", "opus"),
                "judge": ("gemini-cli", "pro"),
                "corrector": ("mine", None),
                "reviewer": ("custom", "m"),
                "orchestrator": ("claude-code", "opus"),
            },
        )
        self.assertEqual(cfg["custom"]["mine"]["template"], "mycli {prompt}")
        self.assertEqual(cfg["custom"]["custom"]["template"], "own {model} {prompt}")
        self.assertIn("    the template must contain {prompt}", shown)
        self.assertIn("    answer with a number or a known agent id", shown)
        self.assertEqual(questions.count("model [required]:"), 4)
        self.assertEqual(questions.count("model [optional]:"), 1)
        self.assertIn("model [Enter = pro]:", questions)
        self.assertEqual(self.ch.check(cfg, self.lib), [])

    def test_a_template_with_an_open_quote_is_asked_again(self):
        """It cannot be split into a command: before, the next question ended in a traceback."""
        cfg, _, shown = self.ask("n", "custom", "mine", "mycli 'x {prompt}", "1", "opus", *[""] * 10, "human")
        self.assertTrue(any("is a quote left open?" in x for x in shown))
        self.assertEqual(cfg["slots"]["uplift"], {"cli": "claude-code", "model": "opus"})
        self.assertEqual(cfg["custom"], {})

    def test_asked_on_a_terminal_and_saved(self):
        code, out, _ = self.main(stdin=Terminal("y\nhuman\n"))
        self.assertEqual(code, 0)
        self.assertIn("saved pjl/agent_choice.json:", out)
        saved = json.loads(self.choice.read_text())
        self.assertEqual((saved["framework"], saved["slots"]["judge"]["model"]), ("physicist-judge-loop", "opus"))
        code, out, _ = self.main("--show")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"orchestrator +human +-")

    def test_no_terminal_to_ask_on(self):
        code, _, err = self.main()
        self.assertEqual(code, 2)
        self.assertIn("no terminal to ask on", err)
        self.assertFalse(self.choice.exists())

    def test_show_before_any_choice(self):
        code, out, _ = self.main("--show")
        self.assertEqual(code, 2)
        self.assertIn("nothing chosen yet", out)
        self.assertIn("judge: not chosen", out)

    def test_choices_that_are_not_saved(self):
        for args, message in (
            (["--all", "claude-code:opus"], "orchestrator: not chosen"),
            (["--accept-suggestions", "--slot", "orchestrator=claude-code"], "orchestrator: model missing (or use 'human')"),
            (["--all", "nobody:m", "--slot", "orchestrator=human"], "judge: unknown agent 'nobody' (known: ['claude-code'"),
            (["--all", "claude-code", "--slot", "orchestrator=human"], "judge: agent 'claude-code' needs a model"),
        ):
            with self.subTest(args=args):
                code, _, err = self.main(*args)
                self.assertEqual(code, 2)
                self.assertIn(message, err)
                self.assertFalse(self.choice.exists())
        with self.assertRaisesRegex(SystemExit, "unknown slot 'boss'"):
            self.main("--slot", "boss=human")

    def test_environment_in_place_of_flags(self):
        with mock.patch.dict(os.environ, PJL_AGENTS="all=claude-code:opus,orchestrator=human,judge=codex:m"):
            code, _, err = self.main()
        self.assertEqual((code, err), (0, ""))
        slots = json.loads(self.choice.read_text())["slots"]
        self.assertEqual((slots["judge"]["cli"], slots["scout"]["cli"]), ("codex", "claude-code"))

    def test_agent_of_a_role(self):
        with self.assertRaisesRegex(self.ch.NotConfigured, "no agent chosen for the judge slot"):
            self.ch.role_agent("judge", self.lib, interactive=False)
        with self.assertRaisesRegex(self.ch.NotConfigured, "unknown agent 'nobody' for judge"):
            self.ch.role_agent("judge", self.lib, "nobody", "m")
        with self.assertRaisesRegex(self.ch.NotConfigured, "agent 'codex' needs a model for judge"):
            self.ch.role_agent("judge", self.lib, "codex")
        with mock.patch.dict(os.environ, PJL_AGENT="codex", PJL_MODEL="m"):
            a, model = self.ch.role_agent("judge", self.lib)
        self.assertEqual((a["id"], model), ("codex", "m"))
        self.assertFalse(self.choice.exists())  # an agent for one launch is not saved

    def test_a_role_without_a_choice_asks_and_saves(self):
        with mock.patch("sys.stdin", Terminal("\nhuman\n")), contextlib.redirect_stdout(Terminal()):
            a, model = self.ch.role_agent("judge", self.lib)
        self.assertEqual((a["id"], model), ("claude-code", "opus"))
        self.assertEqual(json.loads(self.choice.read_text())["slots"]["judge"]["cli"], "claude-code")

    def test_workspace_without_the_agent_library(self):
        (self.ws / "agents/agentlib.py").unlink()
        with self.assertRaisesRegex(SystemExit, "the workspace needs the shared agent library"):
            self.ch.shared()


if __name__ == "__main__":
    unittest.main()

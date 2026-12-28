"""Issue #91: choose_agents.py validates --template and reports malformed custom templates without a traceback."""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"
AGENTS = ROOT / "agents"


class ChooseTemplate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "pjl").mkdir()
        for name in ("choose_agents.py", "framework.json", "config.json"):
            shutil.copy2(FW / name, self.ws / "pjl" / name)
        shutil.copytree(AGENTS, self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(self.ws / "pjl" / "choose_agents.py"), *args], cwd=self.ws, capture_output=True, text=True
        )

    def test_template_without_prompt_clean_error_exit_2(self):
        r = self.run_cli("--template", "bad=echo hi", "--all", "bad:m")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stdout + r.stderr)
        self.assertIn("must contain {prompt}", r.stderr)
        self.assertFalse((self.ws / "pjl" / "agent_choice.json").exists())

    def test_template_missing_equals_and_empty_name_clean_errors(self):
        for bad in ("bad", "=echo {prompt}", "bad="):
            r = self.run_cli("--template", bad, "--all", "bad:m")
            self.assertEqual(r.returncode, 2, bad)
            self.assertNotIn("Traceback", r.stdout + r.stderr)
            self.assertIn("expected ID=TEMPLATE", r.stderr)

    def test_valid_template_saves(self):
        r = self.run_cli("--template", "mycli=echo {prompt} {model}", "--all", "mycli:m", "--slot", "orchestrator=human")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        saved = json.loads((self.ws / "pjl" / "agent_choice.json").read_text())
        self.assertEqual(saved["custom"]["mycli"]["template"], "echo {prompt} {model}")
        self.assertEqual(saved["slots"]["investigator"]["cli"], "mycli")

    def test_malformed_custom_in_config_reported_without_traceback(self):
        (self.ws / "pjl" / "agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {
                        "orchestrator": {"cli": "human", "model": None},
                        "uplift": {"cli": "bad", "model": "m"},
                        "scout": {"cli": "bad", "model": "m"},
                        "investigator": {"cli": "bad", "model": "m"},
                        "judge": {"cli": "bad", "model": "m"},
                        "corrector": {"cli": "bad", "model": "m"},
                        "reviewer": {"cli": "bad", "model": "m"},
                    },
                    "custom": {"bad": {"template": "echo hi", "output": "text"}},
                }
            )
        )
        r = self.run_cli("--show")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stdout + r.stderr)
        self.assertIn("invalid template", r.stdout + r.stderr)
        r2 = self.run_cli("--all", "bad:m")
        self.assertEqual(r2.returncode, 2)
        self.assertNotIn("Traceback", r2.stdout + r2.stderr)
        self.assertIn("invalid template", r2.stderr)

    def test_role_agent_malformed_custom_raises_not_configured(self):
        (self.ws / "pjl" / "agent_choice.json").write_text(
            json.dumps(
                {
                    "framework": "physicist-judge-loop",
                    "slots": {"investigator": {"cli": "bad", "model": "m"}},
                    "custom": {"bad": {"template": "echo hi", "output": "text"}},
                }
            )
        )
        spec = importlib.util.spec_from_file_location("choose_agents_under_test", self.ws / "pjl" / "choose_agents.py")
        ch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ch)
        lib = ch.shared()
        with self.assertRaises(ch.NotConfigured) as cm:
            ch.role_agent("investigator", lib, interactive=False)
        self.assertIn("invalid template", str(cm.exception))
        probs = ch.check(ch.load(), lib)
        self.assertTrue(any("invalid template" in p for p in probs))


if __name__ == "__main__":
    unittest.main()

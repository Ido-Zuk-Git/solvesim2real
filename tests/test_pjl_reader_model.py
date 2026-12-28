"""Issue #88: reader.py with an explicit reader agent and a null model uses that agent's small_model_hint."""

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


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ReaderNullModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        shutil.copytree(FW, self.ws / "pjl", ignore=shutil.ignore_patterns("__pycache__", "examples", "tests"))
        shutil.copytree(AGENTS, self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        self.case = self.ws / "case"
        self.case.mkdir()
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

    def test_reader_agent_explicit_agent_uses_small_hint(self):
        reader = load("reader_under_test", self.ws / "pjl" / "reader.py")
        ch = reader.choose_agents()
        lib = ch.shared()
        a, model = reader.reader_agent(ch, lib, "claude-code", None)
        self.assertEqual(a["id"], "claude-code")
        self.assertEqual(model, "haiku")

    def test_config_agent_null_model_dry_run_uses_hint(self):
        conf_path = self.ws / "pjl" / "config.json"
        conf = json.loads(conf_path.read_text())
        conf["reader"] = {"agent": "claude-code", "model": None}
        conf_path.write_text(json.dumps(conf))
        r = subprocess.run(
            [sys.executable, str(self.ws / "pjl" / "reader.py"), str(self.case), "--dry-run"],
            cwd=self.ws,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("agent: claude-code", r.stdout)
        self.assertIn("model: haiku", r.stdout)

    def test_explicit_model_still_wins(self):
        reader = load("reader_under_test2", self.ws / "pjl" / "reader.py")
        ch = reader.choose_agents()
        lib = ch.shared()
        _a, model = reader.reader_agent(ch, lib, "claude-code", "sonnet")
        self.assertEqual(model, "sonnet")


if __name__ == "__main__":
    unittest.main()

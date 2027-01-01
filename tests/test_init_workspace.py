"""tools/init_workspace.py: the case it points at, and what it does when something is missing or in the way."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import init_workspace as I  # noqa: E402

PJL = "physicist-judge-loop"
SETUP = json.loads((REPO / f"frameworks/{PJL}/framework.json").read_text())["setup"]


class Cases(unittest.TestCase):
    CASES = ({"id": "Lift", "name": "Lift a cube"}, {"id": "lift-2", "name": "Two"}, {"id": "stack", "name": "two"}, {"id": 7})

    def test_find_case(self):
        cases = list(self.CASES)
        for q, i in (("Lift", 0), ("LIFT", 0), ("lift a CUBE", 0), ("stack", 2), ("7", 3), (7, 3)):
            self.assertEqual(I.find_case(cases, q), (cases[i], None), q)
        self.assertEqual(I.find_case(cases, "TWO"), (None, "; it matches several cases, give the id: lift-2, stack"))
        self.assertEqual(I.find_case(cases, "stak"), (None, "; close matches: stack"))
        self.assertEqual(I.find_case(cases, "zzzz"), (None, "; it has 4 cases (registry file, cases[].id)"))

    def test_a_simulator_without_a_repository_has_no_known_findings(self):
        reg = I.R.Registry(REPO)
        reg.progress["b", "c"] = {"runs": [{"id": "r1", "findings": [{"id": "f"}]}]}  # its simulator is not known either
        self.assertEqual(I.known_findings(reg, {}), [])

    def test_known_findings_on_every_repository_of_the_benchmark(self):
        """A run is recorded on the repository it worked on: the simulator's, the benchmark's own, or an upstream_repos entry."""
        at = "https://github.com/x/"
        toy = {"repo": at + "toy", "simulator_repo": at + "sim", "upstream_repos": [at + "sim-fork"]}
        other = {"repo": at + "other", "simulator_repo": at + "sim"}
        reg = I.R.Registry(REPO)
        reg.benchmarks = {"toy": toy, "other": other}
        for bid, case, repo in (
            ("other", "own", at + "other"),
            ("other", "shared", at + "sim"),
            ("toy", "fork", at + "Sim-Fork.git"),
            ("toy", "own", at + "toy"),
            ("toy", "unnamed", None),  # no repository recorded: the benchmark's simulator
        ):
            reg.progress[bid, case] = {"runs": [{"id": "r", "simulator": {"repo": repo}, "findings": [{"id": f"{bid}-{case}"}]}]}
        for b, want in (
            (toy, ["other-shared", "toy-fork", "toy-own", "toy-unnamed"]),
            (other, ["other-own", "other-shared", "toy-unnamed"]),
        ):
            self.assertEqual([f["id"] for f in I.known_findings(reg, b)], want)


class Main(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve() / "ws"

    def main(self, *args, framework=PJL):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = I.main([str(self.ws), "--framework", framework, *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_arguments_that_do_not_fit(self):
        for args, framework, needle in (
            (["--benchmark", "robosuite"], PJL, "--benchmark and --case go together"),
            ([], PJL, "which simulation?"),
            (["--benchmark", "nope", "--case", "x"], PJL, "no benchmark 'nope' in registry/benchmarks/; known: "),
            (["--benchmark", "robosuite", "--case", "lifft"], PJL, "has no case 'lifft'; close matches: lift"),
            (["--no-simulation"], "nope", f"no framework 'nope' (known: ['{PJL}'"),
        ):
            with self.subTest(needle=needle):
                code, out = self.main(*args, framework=framework)
                self.assertEqual(code, 2)
                self.assertIn(needle, out)
                self.assertFalse(self.ws.exists())

    def test_a_workspace_in_use_is_left_as_it_is(self):
        (self.ws / "agents").mkdir(parents=True)
        code, out = self.main("--no-simulation")
        self.assertEqual(code, 2)
        self.assertIn("already exists: use a new workspace", out)
        self.assertEqual([p.name for p in self.ws.iterdir()], ["agents"])

    def test_on_a_terminal_the_framework_asks_for_the_agents(self):
        started, run = [], subprocess.run

        def fake(cmd, **kw):
            if cmd[0] == "git":
                return run(cmd, **kw)
            started.append((" ".join(cmd), kw["cwd"]))
            return subprocess.CompletedProcess(cmd, self.exit)

        tty = mock.Mock(isatty=lambda: True)
        for self.exit in (0, 1):
            self.ws = self.ws.with_name(f"ws{self.exit}")
            out = io.StringIO()
            out.isatty = lambda: True
            with (
                mock.patch.object(I.subprocess, "run", fake),
                mock.patch.object(I.sys, "stdin", tty),
                contextlib.redirect_stdout(out),
            ):
                code = I.main([str(self.ws), "--framework", PJL, "--no-simulation"])
            self.assertEqual((code, started.pop()), (0, (SETUP, self.ws)))
            self.assertEqual(
                f"agent setup did not finish; run it later in the workspace: {SETUP}" in out.getvalue(), bool(self.exit)
            )
            self.assertTrue((self.ws / "pjl/framework.json").is_file())
            self.assertFalse((self.ws / "SIMULATION.json").exists())

    def test_the_commit_it_was_copied_from(self):
        def git(code, commit="", status=""):
            answers = [subprocess.CompletedProcess([], code, x) for x in (commit, status)]
            with mock.patch.object(I.subprocess, "run", side_effect=answers):
                return I.repo_commit()

        self.assertEqual(git(0, "abc\n", " M x\n"), {"commit": "abc", "dirty": True})
        self.assertEqual(git(0, "abc\n"), {"commit": "abc", "dirty": False})
        self.assertEqual(git(128), {"commit": None, "dirty": None})  # no repository: a downloaded archive
        with mock.patch.object(I.subprocess, "run", side_effect=FileNotFoundError("git")):
            self.assertEqual(I.repo_commit(), {"commit": None, "dirty": None})


if __name__ == "__main__":
    unittest.main()

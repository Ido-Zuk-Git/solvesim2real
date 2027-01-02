"""frameworks/physicist-judge-loop/flip.py from its command line, with a made-up simulator behind the run command."""

import contextlib
import importlib.util
import io
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("flip_under_test", FW / "flip.py")
flip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flip)


class FlipCommand(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.d, self.cmds = Path(tmp.name).resolve(), []
        os.chdir(self.d)
        for sub in ("pjl", "sim"):
            (self.d / sub).mkdir()
        (self.d / "pjl/flip.py").symlink_to(FW / "flip.py")
        for name in ("fix", "nudge", "base"):
            (self.d / f"{name}.diff").write_text(name)
        env = {k: v for k, v in os.environ.items() if k not in ("PJL_SLOTS", "PJL_VERSION")}
        for p in (
            mock.patch.object(flip, "STORE", self.d / "store"),
            mock.patch.object(flip, "_run_child", self.simulate),
            mock.patch.object(flip, "held_back", return_value=False),
            mock.patch.dict(os.environ, env, clear=True),
        ):
            p.start()
            self.addCleanup(p.stop)

    def metrics(self, diff, seed, rep):
        """What a run measures: the correction halves the distance, a harmless change does next to nothing."""
        return {"dist": {"fix": 4.0, "nudge": 7.9}.get(diff, 8.0) + 0.1 * seed}

    def simulate(self, cmd, **_):
        self.cmds.append(cmd)
        opt = dict(itertools.pairwise(cmd))
        out, diff = Path(opt["--out"]), Path(opt["--diff"]).read_text() if "--diff" in opt else None
        seed, rep = map(int, out.name.removeprefix("seed").split("_"))
        rec = {"scene_metrics": self.metrics(diff, seed, rep), "state_hash": f"{diff} {seed}"}
        (out / "run.json").write_text(json.dumps(rec))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def run_flip(self, *args):
        """-> (exit code, stdout, stderr)"""
        out, err = io.StringIO(), io.StringIO()
        argv = ["flip.py", "--out", "o", *args]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = flip.main()
        return code, out.getvalue(), err.getvalue()

    def fix(self, *args, seeds="0-9"):
        return self.run_flip("--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", seeds, "--success", "dist<=5.95", *args)

    def test_the_scene_of_scene_md_and_a_base(self):
        (self.d / "SCENE.md").write_text("## commands\nRUN='python3 run.py --fast'  # the scene\n")
        code, out, err = self.fix("--base", "base.diff")
        self.assertEqual((code, out.splitlines()[0].endswith(": flips")), (0, True), out + err)
        self.assertEqual(self.cmds[0][:3], ["python3", "run.py", "--fast"])
        self.assertEqual({c[c.index("--base") + 1] for c in self.cmds}, {"o/inputs/_base.diff"})  # its copy is what runs
        self.assertEqual((self.d / "o/inputs/_base.diff").read_text(), "base")
        rec = json.loads((self.d / "o/flips.json").read_text())
        self.assertEqual((rec["base"], rec["fix"]["failure_to_success"], rec["errors"]), ("base.diff", 10, []))
        lines = (self.d / "o/flips.md").read_text().splitlines()
        self.assertEqual([lines[0], lines[-1]], out.splitlines())  # the verdict, and how many runs are not new
        self.assertIn("| scene | 0 | failure | success (flip) | failure |", lines)

    def test_one_seed_is_enough_for_a_result(self):
        scene = ("--scene", "s=run")
        code, out, _ = self.fix(*scene, seeds="3")
        self.assertEqual((code, "1 of 1 results change" in out, out.splitlines()[0].endswith(": unclear")), (0, True, True), out)
        code, out, _ = self.run_flip("--push", "p=fix.diff", "--seeds", "3", "--success", "dist<=5.95", *scene)
        self.assertEqual((code, "| p | 1 | 0 | 1 | 3 |" in out), (0, True), out)

    def test_the_majority_of_the_repeats_decides(self):
        def metrics(diff, seed, rep):
            return {"success": int(rep < {"fix": 1, "nudge": 2}.get(diff, 3))}  # of 3 repeats 1, 2 and 3 succeed

        with mock.patch.object(self, "metrics", metrics):
            self.fix("--scene", "s=run", "--success", "success>=1", "--repeats", "3")
        rec = json.loads((self.d / "o/flips.json").read_text())
        self.assertEqual((rec["fix"]["success_to_failure"], rec["harmless"]["harmless1"]["flips"]), (10, 0))
        self.assertEqual(len(self.cmds), 3 * 3 * 10)

    def test_a_simulator_that_is_not_deterministic_is_run_five_times(self):
        (self.d / "sim/version.json").write_text('{"deterministic": false}')
        for name, config in (("no config", None), ("a config that cannot be read", "{"), ("no `repeats`", "{}")):
            with self.subTest(name):
                self.cmds.clear()
                if config:
                    (self.d / "pjl/config.json").write_text(config)
                self.fix("--scene", "s=run", "--fresh", seeds="0")
                self.assertEqual(len(self.cmds), 3 * 5)

    def test_a_metric_the_scene_does_not_report(self):
        args = ("--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0", "--scene", "s=run", "--success", "typo>=1")
        code, out, _ = self.run_flip(*args)
        self.assertEqual((code, out.splitlines()[0].endswith(": incomplete")), (1, True), out)
        errors = json.loads((self.d / "o/flips.json").read_text())["errors"]
        self.assertEqual((len(errors), errors[0]), (3, "o/s/as_is/seed0_0: no scene metric typo"))
        self.assertFalse((self.d / "store").exists())  # such a run is not kept
        code, out, _ = self.run_flip("--push", "p=fix.diff", *args[4:])
        self.assertEqual((code, "- error: o/s/p/seed0_0: no scene metric typo" in out), (1, True), out)

    def test_bad_arguments(self):
        both = ("--fix", "fix.diff", "--harmless", "nudge.diff", "--seeds", "0")
        push = ("--seeds", "0", "--scene", "s=run", "--push")
        for args, said in (
            (both, "no run command: give --scene LABEL=CMD"),
            ((*both, "--scene", "s"), "no run command"),
            (("--fix", "gone.diff", *both[2:], "--scene", "s=run"), "no such diff: gone.diff"),
            ((*push, "a=fix.diff", "--push", "a=nudge.diff"), "each --push needs its own NAME=P.diff"),
            ((*push, "as_is=fix.diff"), "each --push needs its own NAME=P.diff"),
            ((*both[:2], *both[4:], "--scene", "s=run"), "give either --fix with --harmless, or --push"),
        ):
            with self.subTest(args=args):
                code, _, err = self.run_flip(*args)
                self.assertEqual((code, said in err), (2, True), err)
        (self.d / "pjl/flip.py").unlink()
        code, _, err = self.run_flip(*both, "--scene", "s=run")
        self.assertEqual((code, "run it from the workspace root" in err), (2, True), err)
        self.assertEqual((self.cmds, (self.d / "o").exists()), ([], False))


if __name__ == "__main__":
    unittest.main()

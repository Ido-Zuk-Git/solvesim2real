"""Checks of the Physicist–Judge Loop's own tools that need no agent, simulation or network: the launcher's refusal to
start a role on a fix whose review is final, the phases export.py records, and the memory check on hosts without
/proc/meminfo (macOS).

    python3 -m unittest discover -s tests -v
"""

import contextlib
import fcntl
import hashlib
import importlib.util
import io
import json
import math
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


launch = load("pjl_launch_under_test", FW / "launch.py")
hold = load("pjl_hold_under_test", FW / "hold.py")
export = load("pjl_export_under_test", FW / "export.py")
common = load("pjl_common_under_test", FW / "lib" / "common.py")
render = load("pjl_render_under_test", FW / "render.py")
flip = load("pjl_flip_under_test", FW / "flip.py")
cost = load("pjl_cost_under_test", FW / "cost.py")
improve = load("pjl_improve_under_test", FW / "improve.py")
suite = load("pjl_suite_under_test", FW / "suite.py")
example_run = load("pjl_example_run_under_test", FW / "examples" / "robosuite-lift" / "run.py")
example_video = load("pjl_example_video_under_test", FW / "examples" / "robosuite-lift" / "video.py")

VM_STAT = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                               10000.
Pages active:                            200000.
Pages inactive:                           50000.
Pages speculative:                         4000.
Pages throttled:                              0.
Pages wired down:                         90000.
"""


class LaunchFinalReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pjl = Path(self.tmp.name) / "pjl"
        (self.pjl / "fixes" / "lift-F01").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def review(self, outcome):
        (self.pjl / "fixes" / "lift-F01" / "fix_review.md").write_text(
            f"# Fix review lift-F01\n\n## answers\n| F | answer |\n\n## outcome\n{outcome}\nreturned before: no\n"
        )

    def test_no_review_yet(self):
        self.assertIsNone(launch.check_final("reviewer", None, "lift-F01", self.pjl))
        self.assertIsNone(launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_return_allows_both(self):
        self.review("return")
        self.assertIsNone(launch.check_final("reviewer", None, "lift-F01", self.pjl))
        self.assertIsNone(launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_final_outcomes_refuse(self):
        for outcome in ("approve", "reject"):
            self.review(outcome)
            self.assertIn("is final", launch.check_final("reviewer", None, "lift-F01", self.pjl))
            self.assertIn("is final", launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_other_roles_untouched(self):
        self.review("approve")
        self.assertIsNone(launch.check_final("judge", "lift-R01", None, self.pjl))


class LaunchStage(unittest.TestCase):
    """The prompt says whether a launch is a return: the rule for it sits in the middle of the role files."""

    def test_stages(self):
        with tempfile.TemporaryDirectory() as t:
            pjl = Path(t)
            cd, fd = pjl / "cases/s-R01", pjl / "fixes/s-F01"
            cd.mkdir(parents=True), fd.mkdir(parents=True)

            def say(role):
                return launch.stage(role, "s-R01" if role != "reviewer" else None, "s-F01" if role == "reviewer" else None, pjl)

            roles = ("scout", "investigator", "judge", "corrector", "reviewer")
            self.assertEqual([say(r) for r in roles], [None] * 5)
            (cd / "review.md").write_text("- map | x | y\n")
            self.assertEqual(
                [say(r) for r in roles[:3]], [None, "This launch is the return.", "This launch continues after the return."]
            )
            (cd / "ruling.md").write_text("## overall\nbug\n")
            self.assertEqual([say(r) for r in roles], [None] * 5)
            (cd / "verdict.md").write_text("ACCEPT s-R01 | BASE yes\n")
            self.assertIn("lesson", say("judge"))
            (fd / "fix_review.md").write_text("## outcome\nreturn\n")
            self.assertEqual(
                [say(r) for r in roles[3:]], ["This launch is the return.", "This launch is the final ruling after the return."]
            )
            self.assertIn(
                "Case: s-R01. This launch is the return. Hello.",
                launch.prompt_for("corrector", t, "s-R01", None, "Hello.", say("corrector")),
            )


class Hold(unittest.TestCase):
    """hold.py: an approved fix that the human wants changed goes back to the Corrector with its return unspent."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pjl = Path(tmp.name) / "pjl"
        self.fd = self.pjl / "fixes/s-F01"
        self.fd.mkdir(parents=True), (self.pjl / "cases/s-R01").mkdir(parents=True)
        (self.pjl / "cases/s-R01/base.diff").write_text("base")
        self.approved("HOLD s-F01: use a smaller step\n")

    def approved(self, reply):
        for f in (self.fd / "current.diff", self.pjl / "current.diff"):
            f.write_text("base+fix")
        (self.fd / "fix.diff").write_text("fix")
        (self.fd / "fix_review.md").write_text("## outcome\napprove\nreturned before: yes\n")
        (self.fd / "send_verdict.md").write_text(reply)

    def test_opens_the_fix_again(self):
        self.assertIn("is final", launch.check_final("corrector", "s-R01", None, self.pjl))
        for n in (1, 2):
            self.assertEqual(hold.hold(self.pjl, "s-F01"), n)
            self.assertIn("## change\nuse a smaller step\n", (self.fd / "hold.md").read_text())
            self.assertEqual((self.pjl / "current.diff").read_text(), "base")
            self.assertEqual(
                {p.name for p in (self.fd / f"held/0{n}").iterdir()},
                {"fix.diff", "current.diff", "fix_review.md", "send_verdict.md"},
            )
            self.assertFalse((self.fd / "fix_review.md").exists() or (self.fd / "send_verdict.md").exists())
            self.assertIsNone(launch.check_final("corrector", "s-R01", None, self.pjl))
            for role, ids in (("corrector", ("s-R01", None)), ("reviewer", (None, "s-F01"))):
                self.assertIn("hold.md", launch.stage(role, *ids, self.pjl))
            self.approved("HOLD s-F01: use a smaller step\n")  # the changed fix is approved, and held once more

    def test_another_current_version_is_left_alone(self):
        (self.pjl / "current.diff").write_text("a later round")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            hold.hold(self.pjl, "s-F01")
        self.assertIn("left as it is", err.getvalue())
        self.assertEqual((self.pjl / "current.diff").read_text(), "a later round")

    def test_refuses(self):
        for reply, why in (
            ("SEND s-F01\n", "not a HOLD"),
            ("HOLD s-F01: x\nSEND s-F01\n", "not a HOLD"),
            ("HOLD s-F01\n", "does not say what to change"),
            (None, "only an approved fix"),
        ):
            self.approved(reply or "")
            if reply is None:
                (self.fd / "send_verdict.md").unlink()
            with self.subTest(reply=reply), self.assertRaisesRegex(ValueError, why):
                hold.hold(self.pjl, "s-F01")
            self.assertTrue((self.fd / "fix_review.md").is_file())
        with self.assertRaisesRegex(ValueError, "no fix"):
            hold.hold(self.pjl, "s-F09")
        self.approved("HOLD s-F01: x\n")
        (self.pjl / "cases/s-R01/base.diff").unlink()
        with self.assertRaisesRegex(ValueError, "cannot be put back"):
            hold.hold(self.pjl, "s-F01")

    def test_command(self):
        def run(*args):
            command = [sys.executable, str(FW / "hold.py"), *args]
            return subprocess.run(command, cwd=self.pjl.parent, text=True, capture_output=True)

        r = run("--fix", "s-F01")
        self.assertEqual((r.returncode, "launch.py corrector --case s-R01" in r.stdout), (0, True), r.stderr)
        r = run("--fix", "s-F01")  # it is open again: nothing to hold
        self.assertEqual((r.returncode, "only an approved fix can be held" in r.stderr), (1, True), r.stderr)
        self.pjl.rename(self.pjl.with_name("elsewhere"))
        self.assertIn("run from the workspace root", run("--fix", "s-F01").stderr)


class ExportPhases(unittest.TestCase):
    """The phases of a progress record, exported from a workspace that holds only the small files export.py reads."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve() / "ws"
        self.pjl = self.ws / "pjl"
        (self.pjl / "logs").mkdir(parents=True)

    def launches(self, *roles):
        """One launch line per (role, case, extra fields), an hour apart, from 10:00 on 2026-12-14."""
        lines, nn = [], {}
        for i, (role, case, extra) in enumerate(roles):
            nn[role] = nn.get(role, 0) + 1
            lines.append(
                {
                    "phase": role,
                    "nn": nn[role],
                    "case": case,
                    "fix": None,
                    "agent": "claude-code",
                    "model": "opus",
                    "tested": True,
                    "start": f"2026-12-14T{10 + i}:00:00+00:00",
                    "end": f"2026-12-14T{10 + i}:30:00+00:00",
                    "seconds": 1800.0,
                    "exit": 0,
                    **extra,
                }
            )
        (self.pjl / "logs/launches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))

    def case(self, cid, q8="yes", verdict=None):
        cd = self.pjl / "cases" / cid
        cd.mkdir(parents=True)
        (cd / "case.md").write_text("## claim\nIt is wrong.\n")
        (cd / "ruling.md").write_text(f"## answers\n| Q1 | yes | r |\n| Q8 | {q8} | r |\n## overall\nbug\n")
        if verdict:
            (cd / "verdict.md").write_text(verdict)

    def improvement(self):
        (self.pjl / "improvement.md").write_text("# Improvement proposal\n")  # written now: after every launch

    def export(self):
        """-> the exported run."""
        out = self.ws / "record.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = export.main(
                [
                    "--workspace",
                    str(self.ws),
                    "--repo",
                    str(self.ws / "repo"),
                    "--benchmark",
                    "b",
                    "--case",
                    "c",
                    "--orchestrator",
                    "human",
                    "--record-only",
                    "--record-out",
                    str(out),
                ]
            )
        self.assertEqual(rc, 0)
        return json.loads(out.read_text())["runs"][0]

    @staticmethod
    def phases(run, key):
        return [(p["phase"], p[key]) for p in run["phases"]]

    def test_minor_finding_waits_for_no_verdict(self):
        self.launches(("investigator", "s-R01", {}), ("judge", "s-R01", {}))
        self.case("s-R01", q8="no")
        run = self.export()
        self.assertEqual(self.phases(run, "status"), [("investigator", "done"), ("judge", "done")])
        self.assertEqual((run["findings"][0]["status"], run["status"]), ("stopped", "finished"))

    def test_the_case_can_correct_the_candidates_title(self):
        self.launches(("scout", None, {"round": 1}), ("investigator", "s-R01", {}))
        (self.pjl / "candidates.round-01.md").write_text("Round 01\n\nTop: C1\n\n## C1 three times too stiff\n- rank: 1\n")
        self.case("s-R01")
        self.assertEqual(self.export()["findings"][0]["title"], "three times too stiff")
        with (self.pjl / "cases/s-R01/case.md").open("a") as f:
            f.write("## title\ntwice too stiff\n")
        self.assertEqual(self.export()["findings"][0]["title"], "twice too stiff")

    def test_improvement_after_a_waiting_verdict(self):
        self.launches(("investigator", "s-R01", {}), ("judge", "s-R01", {}))
        self.case("s-R01")
        self.improvement()
        run = self.export()
        self.assertEqual(
            self.phases(run, "status"),
            [("investigator", "done"), ("judge", "done"), ("human_verdict", "waiting"), ("improve", "done")],
        )
        self.assertEqual(run["findings"][0]["status"], "awaiting_verification")

    def test_verdict_of_a_later_case_while_one_waits(self):
        self.launches(("judge", "s-R01", {}), ("judge", "s-R02", {}))
        self.case("s-R01")
        self.case("s-R02", verdict="ACCEPT s-R02 | BASE yes\n")
        at = 1797249600  # 2026-12-14 12:00 UTC, after the second Judge
        os.utime(self.pjl / "cases/s-R02/verdict.md", (at, at))
        self.assertEqual(
            [(p["phase"], p["finding"], p["status"]) for p in self.export()["phases"]],
            [
                ("judge", "s-R01", "done"),
                ("judge", "s-R02", "done"),
                ("human_verdict", "s-R01", "waiting"),
                ("human_verdict", "s-R02", "done"),
            ],
        )

    def test_second_scout_launch_in_a_round(self):
        self.launches(
            ("scout", None, {"round": 1}),
            ("scout", None, {"round": 2}),
            ("scout", None, {"round": 2}),
            ("scout", None, {"round": 3}),
        )
        self.assertEqual(self.phases(self.export(), "round"), [("scout", 1), ("scout", 2), ("scout", 2), ("scout", 3)])

    def test_scout_rounds_without_a_recorded_round(self):
        self.launches(("scout", None, {}), ("scout", None, {}))  # logs from before launch.py recorded it: counted
        self.assertEqual(self.phases(self.export(), "round"), [("scout", 1), ("scout", 2)])
        self.launches(("scout", None, {"round": 1}), ("scout", None, {"round": 1}), ("scout", None, {"round": None}))
        self.assertEqual(self.phases(self.export(), "round"), [("scout", 1), ("scout", 1), ("scout", 2)])


class LaunchRound(unittest.TestCase):
    """launch.py records the round of the Scout's note in its launch line."""

    def record(self, *argv):
        """-> the framework's fields of the launch line, with the agent's start replaced."""
        lib = mock.Mock()
        lib.run.return_value = 0
        choose = types.SimpleNamespace(
            shared=lambda: lib, role_agent=lambda *a: ({"id": "x"}, "m"), NotConfigured=KeyError, hard_limit=lambda *a: None
        )
        with tempfile.TemporaryDirectory() as d:
            pjl = Path(d) / "pjl"
            (pjl / "cases/s-R02").mkdir(parents=True)
            for role in launch.ROLES:
                (pjl / f"{role}.md").write_text("x\n")
            with (
                mock.patch.object(launch, "choose_agents", lambda: choose),
                mock.patch.object(launch.Path, "cwd", return_value=Path(d)),
                mock.patch.object(sys, "argv", ["launch.py", *argv]),
            ):
                self.assertEqual(launch.main(), 0)
        return lib.run.call_args.kwargs["record"]

    def test_scout(self):
        self.assertEqual(self.record("scout", "--note", "Round 02.")["round"], 2)
        self.assertEqual(self.record("scout", "--note", "Round 12. The first launch of this round was cut off.")["round"], 12)
        self.assertIsNone(self.record("scout", "--note", "Look at the gripper.")["round"])
        self.assertIsNone(self.record("scout")["round"])

    def test_other_roles_have_their_case(self):
        self.assertEqual(
            self.record("judge", "--case", "s-R02", "--note", "Round 01 is over."),
            {"slot": "judge", "case": "s-R02", "fix": None},
        )


class HeldBack(unittest.TestCase):
    """macOS can keep an agent's jobs at background priority; times taken then mean nothing."""

    def at(self, platform, stdout):
        with (
            mock.patch.object(common.sys, "platform", platform),
            mock.patch.object(
                common.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=stdout, stderr="")
            ),
        ):
            return common.held_back()

    def test_priority(self):
        self.assertEqual([self.at("darwin", x) for x in (" 4\n", "31\n", "")], [True, False, False])
        self.assertFalse(self.at("linux", "4\n"))

    def test_cost_stops_and_the_slot_warns(self):
        with (
            tempfile.TemporaryDirectory() as t,
            mock.patch.dict(os.environ, PJL_SLOT_DIR=t),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            fix = Path(t) / "f.diff"
            fix.write_text("")
            with (
                mock.patch.object(cost, "held_back", return_value=True),
                mock.patch.object(sys, "argv", ["cost.py", "--out", f"{t}/o", "--fix", str(fix), "--env", "e=false"]),
            ):
                self.assertEqual(cost.main(), 3)
            with mock.patch.object(common, "held_back", return_value=True):
                common.acquire_slot("x.py").close()
        self.assertEqual(err.getvalue().count("background priority"), 2)
        self.assertFalse((Path(t) / "o").exists())


class Feedback(unittest.TestCase):
    def test_a_code_span_at_the_start_keeps_its_backtick(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(improve, "HERE", Path(t)):
            (Path(t) / "logs").mkdir()
            for i, said in enumerate(
                ("`flip.py` is slow", "use `a` or `b`", '"all of it is quoted"', "`none`", "None.", "**none**"), 1
            ):
                (Path(t) / f"logs/judge-{i:02d}.txt").write_text(f"done\nframework_feedback: {said}\n")
            self.assertEqual(
                improve.feedback(), ["`flip.py` is slow (judge)", "use `a` or `b` (judge)", "all of it is quoted (judge)"]
            )


class MemfreeWithoutProc(unittest.TestCase):
    def test_vm_stat_fallback(self):
        done = subprocess.CompletedProcess(["vm_stat"], 0, stdout=VM_STAT, stderr="")
        with (
            mock.patch("builtins.open", side_effect=FileNotFoundError),
            mock.patch.object(common.subprocess, "run", return_value=done),
        ):
            self.assertEqual(common.memfree_mb(), (10000 + 50000 + 4000) * 16384 // (1024 * 1024))

    def test_a_containers_limit_counts(self):
        """/proc/meminfo shows the whole machine inside a container; the limit is in the control group's files."""
        gb = 1 << 30
        with tempfile.TemporaryDirectory() as t:
            root, me = Path(t) / "cg", Path(t) / "me"

            def group(path, limit, used, cache, names=("memory.max", "memory.current", "inactive_file")):
                d = root / path
                d.mkdir(parents=True, exist_ok=True)
                (d / names[0]).write_text(f"{limit}\n"), (d / names[1]).write_text(f"{used}\n")
                (d / "memory.stat").write_text(f"anon 1\n{names[2]} {cache}\n")

            self.assertIsNone(common.cgroup_free_mb(root, me))  # not Linux
            me.write_text("0::/a/b\n")
            self.assertIsNone(common.cgroup_free_mb(root, me))  # no files there
            group("a/b", "max", gb, 0)
            self.assertIsNone(common.cgroup_free_mb(root, me))  # no limit
            group("a", 4 * gb, 3 * gb, gb // 2)
            self.assertEqual(common.cgroup_free_mb(root, me), 1536)  # the limit of a group above, its cache counted as free
            group("", 2 * gb, 3 * gb, 0)
            self.assertEqual(common.cgroup_free_mb(root, me), 0)
            v1 = ("memory.limit_in_bytes", "memory.usage_in_bytes", "total_inactive_file")
            me.write_text("5:cpu,cpuacct:/x\n4:memory:/docker/123\n")  # the host's path: only the top is there
            group("memory", 3 * gb, gb, 0, v1)
            self.assertEqual(common.cgroup_free_mb(root, me), 2048)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux /proc/meminfo")
    def test_linux(self):
        self.assertGreater(common.memfree_mb(), 0)


FAKE_RUN = """import json, pathlib, sys
a = dict(zip(sys.argv[1::2], sys.argv[2::2])) if "--no-log" not in sys.argv else {}
v = [x for x in sys.argv[1:] if x != "--no-log"]
a = dict(zip(v[::2], v[1::2]))
seed, diff = int(a["--seed"]), pathlib.Path(a["--diff"]).read_text() if "--diff" in a else ""
ok = seed % 2 == 0
if diff == "flip" or (diff == "nudge" and seed == 0):
    ok = not ok
if diff == "crash":
    sys.exit(9)
pathlib.Path(a["--out"], "run.json").write_text(json.dumps({"scene_metrics": {"success": float(ok)},
    "state_hash": f"{seed}{'' if diff == 'none' else diff}"}))
"""


class Render(unittest.TestCase):
    def _touch(self, path: Path, executable: bool = True) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
        path.chmod(0o755 if executable else 0o644)
        return path

    def test_pjl_chrome_override(self):
        for plat in ("linux", "darwin"):
            with (
                mock.patch.dict(os.environ, {"PJL_CHROME": "/custom/chrome"}, clear=False),
                mock.patch.object(render.sys, "platform", plat),
            ):
                self.assertEqual(render.find_chrome(), "/custom/chrome")

    def test_find_chrome_linux_playwright(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t)
            cache = home / ".cache/ms-playwright"
            env = {k: v for k, v in os.environ.items() if k != "PJL_CHROME"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(render.sys, "platform", "linux"),
                mock.patch.object(render.Path, "home", return_value=home),
            ):
                shell = self._touch(cache / "chromium_headless_shell-1300/chrome-headless-shell-linux64/chrome-headless-shell")
                self.assertEqual(render.find_chrome(), str(shell))
                old = self._touch(cache / "chromium-999/chrome-linux/chrome")
                self.assertEqual(render.find_chrome(), str(old))
                new = self._touch(cache / "chromium-1200/chrome-linux64/chrome")
                self.assertEqual(render.find_chrome(), str(new))

    def test_find_chrome_macos_playwright(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t)
            cache = home / "Library/Caches/ms-playwright"
            env = {k: v for k, v in os.environ.items() if k != "PJL_CHROME"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(render.sys, "platform", "darwin"),
                mock.patch.object(render.Path, "home", return_value=home),
                mock.patch.object(render, "MAC_APP_DIRS", ()),
            ):
                shell_old = self._touch(cache / "chromium_headless_shell-1140/chrome-mac/headless_shell")
                self.assertEqual(render.find_chrome(), str(shell_old))
                shell_new = self._touch(
                    cache / "chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell"
                )
                self.assertEqual(render.find_chrome(), str(shell_new))
                c_old = self._touch(cache / "chromium-1140/chrome-mac/Chromium.app/Contents/MacOS/Chromium")
                self.assertEqual(render.find_chrome(), str(c_old))
                c_new = self._touch(
                    cache
                    / "chromium-1208/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
                )
                self.assertEqual(render.find_chrome(), str(c_new))

    def test_find_chrome_macos_app_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            home, apps = root / "home", root / "Applications"
            env = {k: v for k, v in os.environ.items() if k != "PJL_CHROME"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(render.sys, "platform", "darwin"),
                mock.patch.object(render.Path, "home", return_value=home),
                mock.patch.object(render, "MAC_APP_DIRS", (apps,)),
            ):
                user_chrome = self._touch(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
                self.assertEqual(render.find_chrome(), str(user_chrome))
                sys_chromium = self._touch(apps / "Chromium.app/Contents/MacOS/Chromium")
                self.assertEqual(render.find_chrome(), str(sys_chromium))
                sys_chrome = self._touch(apps / "Google Chrome.app/Contents/MacOS/Google Chrome")
                self.assertEqual(render.find_chrome(), str(sys_chrome))
                pw = self._touch(
                    home / "Library/Caches/ms-playwright/chromium-1150/chrome-mac/Chromium.app/Contents/MacOS/Chromium"
                )
                self.assertEqual(render.find_chrome(), str(pw))

    def test_find_chrome_skips_non_executable(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            home, apps = root / "home", root / "Applications"
            env = {k: v for k, v in os.environ.items() if k != "PJL_CHROME"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(render.Path, "home", return_value=home),
                mock.patch.object(render, "MAC_APP_DIRS", (apps,)),
            ):
                with mock.patch.object(render.sys, "platform", "darwin"):
                    self._touch(
                        home / "Library/Caches/ms-playwright/chromium-1208/chrome-mac/Chromium.app/Contents/MacOS/Chromium",
                        executable=False,
                    )
                    self._touch(apps / "Google Chrome.app/Contents/MacOS/Google Chrome", executable=False)
                    good = self._touch(apps / "Chromium.app/Contents/MacOS/Chromium", executable=True)
                    self.assertEqual(render.find_chrome(), str(good))
                with mock.patch.object(render.sys, "platform", "linux"):
                    self._touch(home / ".cache/ms-playwright/chromium-1208/chrome-linux/chrome", executable=False)
                    good = self._touch(home / ".cache/ms-playwright/chromium-1140/chrome-linux/chrome", executable=True)
                    self.assertEqual(render.find_chrome(), str(good))

    def test_find_chrome_missing_error(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t)
            env = {k: v for k, v in os.environ.items() if k != "PJL_CHROME"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(render.Path, "home", return_value=home),
                mock.patch.object(render, "MAC_APP_DIRS", ()),
            ):
                with mock.patch.object(render.sys, "platform", "darwin"):
                    with self.assertRaises(SystemExit) as ctx:
                        render.find_chrome()
                    msg = str(ctx.exception)
                    self.assertIn("Library/Caches/ms-playwright", msg)
                    self.assertIn("/Applications", msg)
                    self.assertIn("PJL_CHROME", msg)
                with mock.patch.object(render.sys, "platform", "linux"):
                    with self.assertRaises(SystemExit) as ctx:
                        render.find_chrome()
                    msg = str(ctx.exception)
                    self.assertIn(".cache/ms-playwright", msg)
                    self.assertIn("PJL_CHROME", msg)

    def test_chrome_env_conditional(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            here, profile = root / "pjl", root / "profile"
            profile.mkdir()
            usr = here / ".render-libs/root/usr"
            libs = usr / "lib" / f"{os.uname().machine}-linux-gnu"
            fonts = usr / "share/fonts"
            with mock.patch.object(render, "HERE", here):
                with mock.patch.object(render.sys, "platform", "linux"):
                    env = render._chrome_env(profile, base_env={})
                    self.assertNotIn("FONTCONFIG_FILE", env)
                    self.assertNotIn("LD_LIBRARY_PATH", env)
                    self.assertFalse((profile / "fonts.conf").exists())

                    fonts.mkdir(parents=True)
                    env = render._chrome_env(profile, base_env={})
                    self.assertEqual(env["FONTCONFIG_FILE"], str(profile / "fonts.conf"))
                    self.assertTrue((profile / "fonts.conf").is_file())
                    self.assertNotIn("LD_LIBRARY_PATH", env)

                    libs.mkdir(parents=True)
                    env = render._chrome_env(profile, base_env={})
                    self.assertEqual(env["LD_LIBRARY_PATH"], str(libs))
                    env = render._chrome_env(profile, base_env={"LD_LIBRARY_PATH": "/existing/lib"})
                    self.assertEqual(env["LD_LIBRARY_PATH"], f"{libs}:/existing/lib")

                (profile / "fonts.conf").unlink()
                with mock.patch.object(render.sys, "platform", "darwin"):
                    env = render._chrome_env(profile, base_env={})
                    self.assertNotIn("FONTCONFIG_FILE", env)
                    self.assertNotIn("LD_LIBRARY_PATH", env)
                    self.assertFalse((profile / "fonts.conf").exists())

    def test_exit_hint_matches_platform(self):
        for plat, needle in (("darwin", "otool -L"), ("linux", "ldd")):
            r, w = os.pipe()
            os.close(w)
            ch = object.__new__(render.Chrome)
            ch.r, ch.buf = r, b""
            try:
                with mock.patch.object(render.sys, "platform", plat):
                    with self.assertRaises(RuntimeError) as ctx:
                        ch._read(1)
                    self.assertIn(needle, str(ctx.exception))
            finally:
                os.close(r)


class Flip(unittest.TestCase):
    def test_decide(self):
        self.assertEqual(flip.decide(14, 20, 0, 40)[0], "flips")
        self.assertEqual(flip.decide(0, 10, 0, 20)[0], "does not flip")
        self.assertEqual(flip.decide(8, 10, 16, 20)[0], "does not flip")  # the scene flips at any touch
        self.assertEqual(flip.decide(2, 10, 0, 20)[0], "unclear")
        self.assertEqual(flip.decide(0, 5, 0, 10)[0], "unclear")  # too few pairs to say no

    def test_arguments(self):
        self.assertEqual(flip.parse_seeds("0-3,7"), [0, 1, 2, 3, 7])
        self.assertEqual(flip.parse_success("dist_mm <= 5"), ("dist_mm", "<=", 5.0))
        with self.assertRaises(ValueError):
            flip.parse_success("success")

    def run_it(self, d, fix):
        r = self.cli(d, "--fix", f"{fix}.diff", "--harmless", "nudge.diff", "--harmless", "none.diff", "--seeds", "0-9")
        return r, json.loads((d / "o/flips.json").read_text())

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as t:
            r, out = self.run_it(Path(t), "flip")
            self.assertEqual((r.returncode, out["verdict"]), (0, "flips"), r.stderr)
            self.assertEqual((out["fix"]["success_to_failure"], out["fix"]["failure_to_success"]), (5, 5))
            self.assertEqual(sum(h["flips"] for h in out["harmless"].values()), 1)
            self.assertEqual((out["runs"], out["reused"]), (40, 0))
            r, out = self.run_it(Path(t), "flip")
            self.assertEqual((out["runs"], out["reused"], out["verdict"]), (40, 40, "flips"))
            self.assertIn("40 of 40 runs were taken from earlier tests: not an independent repeat", r.stdout)
            r, out = self.run_it(Path(t), "none")  # the same folder: the changed diff is run again, not reused
            self.assertEqual(out["verdict"], "no effect")  # every run bit-identical: the diff was never tested
            self.assertEqual((out["runs"], out["stopped_early"]), (20, True))  # and no harmless run was needed to see it
            self.assertIn("all 10 runs bit-identical", out["line"])
            self.assertIn("| not run | not run |", (Path(t) / "o/flips.md").read_text())
            self.assertEqual(
                flip.summarise(
                    {("s", i): {"as_is": True, "fix": False, "harmless1": True} for i in range(10)},
                    ["harmless1"],
                    [("harmless1", "s")],
                )["verdict"],
                "no control",
            )
            r, out = self.run_it(Path(t), "nudge")  # 1 flip in 10, as many as the only live control (the same change)
            self.assertEqual(out["verdict"], "does not flip")
            self.assertIn("harmless2 changes nothing at all", out["line"])
            r, out = self.run_it(Path(t), "crash")
            self.assertEqual((r.returncode, out["verdict"], len(out["errors"])), (1, "incomplete", 10))

    def test_scenes_without_a_control_do_not_count(self):
        def res(flips_a):
            a = {("A", i): {"as_is": True, "fix": i >= flips_a, "harmless1": True} for i in range(10)}
            return {**a, **{("B", i): {"as_is": True, "fix": True, "harmless1": True} for i in range(10)}}

        out = flip.summarise(res(5), ["harmless1"], [("harmless1", "A")])  # A flips, but nothing says how easily A flips
        self.assertEqual((out["verdict"], out["fix"]["pairs"]), ("no control", 10))
        self.assertIn("A, no control, 5 flips", out["line"])
        self.assertEqual(flip.summarise(res(0), ["harmless1"], [("fix", "A")])["fix"]["pairs"], 10)
        self.assertEqual(flip.summarise(res(8), ["harmless1"])["verdict"], "flips")

    def test_nothing_stale_is_reused(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(flip, "STORE", Path(t) / "store"):
            d = Path(t)
            code = (
                "import sys; open(sys.argv[2] + '/run.json', 'w').write('{\"n\": 1}'); open('n', 'a').write('.'); "
                "sys.exit(int(sys.argv[1]))"
            )

            def job(status="0", inputs="x", **kw):
                out = d / f"j{len(list(d.iterdir()))}"
                return {
                    "run": ["run"],
                    "seed": 0,
                    "rep": 0,
                    "dir": out,
                    "diff": None,
                    "inputs": inputs,
                    "fresh": False,
                    "cmd": [sys.executable, "-c", code.replace("'n'", repr(str(d / "n"))), status, str(out)],
                    **kw,
                }

            self.assertIn("exit 9", flip.run_one(job("9"))[1])  # it wrote a result and then failed: never kept
            self.assertEqual(flip.run_one(job())[0], {"n": 1})
            again = job()  # another role, another folder: the same run
            self.assertEqual(flip.run_one(again)[0], {"n": 1})
            self.assertTrue((again["dir"] / "run.json").is_file())
            self.assertEqual((d / "n").stat().st_size, 2)
            flip.run_one(job(inputs="y")), flip.run_one(job(fresh=True)), flip.run_one(job(seed=1))
            self.assertEqual((d / "n").stat().st_size, 5)
            self.assertIn("cannot start", flip.run_one(job(seed=2, cmd=["$RUN"]))[1])
            (d / "cases/s").mkdir(parents=True)
            keys = []
            for text in ("a", "b"):  # the scene's own code is part of what a kept run depends on
                (d / "cases/s/run.py").write_text(text)
                keys.append(flip.digest(d, ["python3 run.py"]))
            (d / "run.py").write_text("changed")
            keys.append(flip.digest(d, ["python3 run.py"]))
            self.assertEqual(len(set(keys)), 3)

    def cli(self, d, *args, prefix=""):
        shutil.copytree(FW / "lib", d / "pjl/lib", dirs_exist_ok=True)  # its own pjl/, so that the kept runs stay in here
        shutil.copy(FW / "flip.py", d / "pjl/flip.py")
        (d / "run.py").write_text(prefix + FAKE_RUN)
        for name in ("flip", "nudge", "crash", "none"):
            (d / f"{name}.diff").write_text(name)
        return subprocess.run(
            [sys.executable, "pjl/flip.py", "--out", "o", "--jobs", "4", "--scene", f"s={sys.executable} run.py", *args],
            cwd=d,
            text=True,
            capture_output=True,
        )

    def test_stops_when_clear(self):
        with tempfile.TemporaryDirectory() as t:
            args = ("--fix", "flip.diff", "--harmless", "nudge.diff", "--seeds", "0-49")
            r = self.cli(Path(t), *args)
            out = json.loads((Path(t) / "o/flips.json").read_text())
            self.assertEqual((out["verdict"], out["stopped_early"], out["seeds"]), ("flips", True, list(range(10))), r.stderr)
            self.cli(Path(t), *args, "--all")
            self.assertEqual(json.loads((Path(t) / "o/flips.json").read_text())["fix"]["pairs"], 50)

    def test_every_look_covers_whole_seeds(self):
        with tempfile.TemporaryDirectory() as t:
            r = self.cli(
                Path(t),
                "--fix",
                "flip.diff",
                "--harmless",
                "nudge.diff",
                "--seeds",
                "0-29",
                "--scene",
                f"b={sys.executable} ./run.py",
            )
            out = json.loads((Path(t) / "o/flips.json").read_text())
            self.assertEqual((out["stopped_early"], out["seeds"], len(out["results"])), (True, list(range(10)), 20), r.stderr)

    def test_seeds_per_scene(self):
        self.assertEqual(
            flip.parse_scene("a=python3 x.py --mail me@host@0-2,5", None), ("a", "python3 x.py --mail me@host", [0, 1, 2, 5])
        )
        self.assertEqual(flip.parse_scene("a=run @home", [7]), ("a", "run @home", [7]))
        for bad, seeds in (("a=run", None), ("a=", [1]), ("run", [1]), ("a=run@5-2", None)):
            with self.subTest(scene=bad), self.assertRaises(ValueError):
                flip.parse_scene(bad, seeds)
        self.assertEqual(flip.rounds_of({"a": [0, 1], "b": [7]}), [[("a", 0), ("b", 7)], [("a", 1)]])
        with tempfile.TemporaryDirectory() as t:
            r = self.cli(
                Path(t),
                "--fix",
                "flip.diff",
                "--harmless",
                "nudge.diff",
                "--seeds",
                "20-23",
                "--scene",
                f"b={sys.executable} ./run.py@0-6",
            )
            out = json.loads((Path(t) / "o/flips.json").read_text())
            self.assertEqual((out["verdict"], out["fix"]["pairs"]), ("flips", 11), r.stderr)  # one verdict over both
            self.assertEqual(out["scene_seeds"], {"s": [20, 21, 22, 23], "b": list(range(7))})
            self.assertNotIn("warning", r.stderr)
            self.assertIn(
                "fewer than 10 pairs",
                self.cli(Path(t), "--fix", "flip.diff", "--harmless", "nudge.diff", "--seeds", "0-6").stderr,
            )

    def test_two_tests_in_one_folder(self):
        with tempfile.TemporaryDirectory() as t:
            args = ("--push", "a=flip.diff", "--seeds", "0-1")
            self.assertEqual(self.cli(Path(t), *args).returncode, 0)
            before = (Path(t) / "o/pushes.json").read_bytes()
            with (Path(t) / "o/.lock").open("a") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                r = self.cli(Path(t), "--push", "b=nudge.diff", "--seeds", "0-1")
            self.assertEqual((r.returncode, (Path(t) / "o/pushes.json").read_bytes()), (2, before))
            self.assertIn("another flip.py is writing to o", r.stderr)
            self.assertEqual(self.cli(Path(t), *args).returncode, 0)

    def test_edits_during_the_test(self):
        """The diff that ran is the one on record; a run whose scene code changed under it is an error and is not kept."""
        with tempfile.TemporaryDirectory() as t:
            d, args = Path(t), ("--fix", "flip.diff", "--harmless", "nudge.diff", "--seeds", "0-9")
            for target, code in (("flip.diff", 0), ("cases/s/x.py", 1)):
                (d / "cases/s").mkdir(parents=True, exist_ok=True)
                edit = f"import pathlib; pathlib.Path({str(d / target)!r}).write_text('none')\n"
                r = self.cli(d, *args, "--fresh", prefix=edit)
                out = json.loads((d / "o/flips.json").read_text())
                self.assertEqual(r.returncode, code, r.stderr)
                if code == 0:
                    self.assertEqual(
                        (out["verdict"], out["diffs"]["fix"]["sha256"]), ("flips", flip.hashlib.sha256(b"flip").hexdigest())
                    )
                else:
                    self.assertIn("changed during the test", out["errors"][0])
                (d / "o").rename(d / f"o_{code}")

    def test_bad_calls(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self.assertEqual(self.cli(d, "--push", "a=flip.diff", "--seeds", "3-1").returncode, 2)
            r = subprocess.run(
                [
                    sys.executable,
                    str(d / "pjl/flip.py"),
                    "--out",
                    "o",
                    "--push",
                    f"a={d / 'flip.diff'}",
                    "--seeds",
                    "0",
                    "--scene",
                    "a=x",
                ],
                cwd=d / "pjl",
                text=True,
                capture_output=True,
            )
            self.assertEqual((r.returncode, "workspace root" in r.stderr), (2, True))

    def test_inputs_named_in_the_command(self):
        with tempfile.TemporaryDirectory() as t:
            d, keys = Path(t), []
            (d / "data").mkdir()
            for text in "ab":
                (d / "data/x.json").write_text(text)
                keys += [flip.digest(d, ["run --data=data/x.json"]), flip.digest(d, ["run --dir data"])]
            with mock.patch.dict(flip.os.environ, PYTHONPATH="elsewhere"):
                keys.append(flip.digest(d, ["run --dir data"]))
            self.assertEqual(len(set(keys)), 3)  # a file and its folder name the same data

    def test_pushes(self):
        with tempfile.TemporaryDirectory() as t:
            r = self.cli(Path(t), "--push", "big=flip.diff", "--push", "dead=none.diff", "--seeds", "0-9")
            rows = json.loads((Path(t) / "o/pushes.json").read_text())["pushes"]
            self.assertEqual(
                (r.returncode, [x["success_to_failure"] + x["failure_to_success"] for x in rows]), (0, [10, 0]), r.stderr
            )
            self.assertEqual([x["changes_nothing_in"] for x in rows], [[], ["s"]])
            r = self.cli(
                Path(t),
                "--push",
                "big=flip.diff",
                "--push",
                "small=nudge.diff",
                "--seeds",
                "0-2",
                "--scene",
                f"b={sys.executable} ./run.py@0,4",
            )
            rows = json.loads((Path(t) / "o/pushes.json").read_text())["pushes"]
            self.assertEqual([x["changed_seeds"] for x in rows], [{"s": [0, 1, 2], "b": [0, 4]}, {"s": [0], "b": [0]}])
            self.assertIn("| s: 0, 1, 2; b: 0, 4 |", r.stdout)
            self.assertEqual(
                self.cli(
                    Path(t), "--push", "big=flip.diff", "--fix", "flip.diff", "--harmless", "nudge.diff", "--seeds", "0"
                ).returncode,
                2,
            )

    def test_same_label_twice(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "f").write_text("")
            r = subprocess.run(
                [
                    sys.executable,
                    str(FW / "flip.py"),
                    "--out",
                    "o",
                    "--fix",
                    "f",
                    "--harmless",
                    "f",
                    "--seeds",
                    "0",
                    "--scene",
                    "a=x",
                    "--scene",
                    "a=y",
                ],
                cwd=t,
                text=True,
                capture_output=True,
            )
            self.assertEqual(r.returncode, 2)

    def test_inert_sides_missing_as_is(self):
        self.assertEqual(flip.inert_sides({("fix", "s"): ["h1", "h2"]}), [])
        self.assertEqual(flip.inert_sides({("as_is", "s"): [None, "h2"], ("fix", "s"): ["h1", "h2"]}), [])
        self.assertEqual(flip.inert_sides({("as_is", "s"): [], ("fix", "s"): []}), [])
        self.assertEqual(
            flip.inert_sides({("as_is", "s"): ["h1", "h2"], ("fix", "s"): ["h1", "h2"], ("harmless1", "s"): ["h1", "h3"]}),
            [("fix", "s")],
        )

    def test_invalid_arguments(self):
        for bad in ("", "  ", ",", "5-2", "0-"):
            with self.subTest(seeds=bad), self.assertRaises(ValueError):
                flip.parse_seeds(bad)
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "f").write_text("")
            base = [sys.executable, str(FW / "flip.py"), "--out", "o", "--fix", "f", "--harmless", "f", "--scene", "a=x"]
            for extra in (
                ["--seeds", ""],
                ["--seeds", "5-2"],
                ["--seeds", "0", "--jobs", "0"],
                ["--seeds", "0", "--jobs", "-2"],
                ["--seeds", "0", "--repeats", "0"],
                ["--seeds", "0", "--repeats", "-1"],
            ):
                with self.subTest(extra=extra):
                    r = subprocess.run([*base, *extra], cwd=t, text=True, capture_output=True)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("flip.py:", r.stderr)

    def test_config_repeats_and_pjl_slots_zero(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            for name in ("flip", "nudge"):
                (d / f"{name}.diff").write_text(name)
            (d / "run.py").write_text(FAKE_RUN)
            (d / "sim").mkdir()
            shutil.copytree(FW / "lib", d / "pjl/lib")
            shutil.copy(FW / "flip.py", d / "pjl/flip.py")
            (d / "sim/version.json").write_text(json.dumps({"deterministic": False}))
            cmd = [
                sys.executable,
                "pjl/flip.py",
                "--out",
                "o",
                "--fix",
                "flip.diff",
                "--harmless",
                "nudge.diff",
                "--seeds",
                "0",
                "--scene",
                f"s={sys.executable} run.py",
            ]
            for bad in (0, None, "bad", True):
                with self.subTest(repeats=bad):
                    (d / "pjl/config.json").write_text(json.dumps({"repeats": bad}))
                    r = subprocess.run(cmd, cwd=d, text=True, capture_output=True)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("flip.py:", r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
            (d / "pjl/config.json").write_text(json.dumps({"repeats": 1}))
            r = subprocess.run(cmd, cwd=d, text=True, capture_output=True, env={**os.environ, "PJL_SLOTS": "0"})
            self.assertEqual(r.returncode, 0, r.stderr)


class Exports(unittest.TestCase):
    """examples/robosuite-lift/run.py: exports share files, so nothing may write through one into the others."""

    def test_shared_files_are_read_only(self):
        run = load("lift_run", FW / "examples/robosuite-lift/run.py")
        with (
            tempfile.TemporaryDirectory() as t,
            mock.patch.dict(run.os.environ, PJL_TMP=str(Path(t) / "ex")),
            mock.patch.object(run, "LIB", FW / "lib"),
        ):
            repo = Path(t) / "repo"
            repo.mkdir()
            git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
            for name in ("a.txt", "b.txt"):
                (repo / name).write_text(name + "\n")
            for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
                subprocess.run([*git, *cmd], check=True)
            (repo / "a.txt").write_text("changed\n")
            diff = Path(t) / "d.diff"
            diff.write_text(subprocess.run([*git, "diff"], text=True, capture_output=True, check=True).stdout)
            v = {
                "package": "p",
                "clone": repo,
                "commit": subprocess.run([*git, "rev-parse", "HEAD"], text=True, capture_output=True).stdout.strip(),
            }
            plain = run.get_export(v, None, None)
            (plain / "built.so").write_text("a build product")
            patched = run.get_export(v, None, diff)
            self.assertEqual([(p / "a.txt").read_text() for p in (plain, patched)], ["a.txt\n", "changed\n"])
            self.assertTrue((patched / "b.txt").samefile(plain / "b.txt"))
            self.assertFalse((patched / "b.txt").stat().st_mode & 0o222)
            self.assertFalse((patched / "built.so").exists())


class Cost(unittest.TestCase):
    def verdict(self, slow, n=6, one=0.0, seed=0):
        rng, envs = random.Random(seed), [f"e{i}" for i in range(n)]
        return cost.decide(envs, lambda e, i: rng.gauss(math.log(1 + slow + (one if e == "e0" else 0)), 0.05), 5)

    def test_verdicts(self):
        self.assertEqual([self.verdict(0.0, seed=s)[0] for s in range(5)], ["pass"] * 5)
        self.assertEqual([self.verdict(0.10, seed=s)[0] for s in range(5)], ["fail"] * 5)

    def test_one_slow_environment_fails(self):
        for s in range(5):
            v, _, named = self.verdict(0.0, one=0.2, seed=s)
            self.assertEqual((v, named), ("fail", ["e0"]))

    def test_no_extra_pairs_where_the_results_are_the_same(self):
        """An environment that only looks slow gets up to 40 pairs, but 10 when the fix provably does nothing there; one that
        is clearly slow fails either way."""

        def pairs(slow, same):
            noise = random.Random(1)
            v, x, named = cost.decide(
                ["quiet", "quiet2", "noisy"],
                lambda e, i: noise.gauss(slow, 0.3) if e == "noisy" else 0.0,
                5,
                same=lambda e: same and e == "noisy",
            )
            return v, len(x["noisy"]), named

        self.assertEqual(pairs(0.06, False)[:1] + pairs(0.06, False)[2:], ("pass", ["noisy"]))
        self.assertGreater(pairs(0.06, False)[1], 10)
        self.assertEqual(pairs(0.06, True), ("pass", 10, ["noisy"]))
        self.assertEqual(pairs(1.5, True)[0::2], ("fail", ["noisy"]))

    def test_different_work_is_not_compared(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "f.diff").write_text("x")
            (d / "run.py").write_text(
                "import json, sys\nw = sys.argv[1] == 'with'\nprint(json.dumps({'wall_s': 1.0, 'state_hash': 'h', "
                "'steps': 100 - (sys.argv[2] == 'short' and w)}))\n"
            )

            def go(kind):
                return subprocess.run(
                    [
                        sys.executable,
                        str(FW / "cost.py"),
                        "--out",
                        kind,
                        "--fix",
                        "f.diff",
                        "--env",
                        f"e={sys.executable} run.py {{side}} {kind}",
                    ],
                    cwd=d,
                    text=True,
                    capture_output=True,
                )

            r = go("short")
            self.assertEqual((r.returncode, "100 steps without the fix, 99 with it" in r.stderr), (2, True), r.stderr)
            self.assertEqual(go("full").returncode, 0)
            self.assertEqual(json.loads((d / "full/cost.json").read_text())["identical"], ["e"])

    def test_run_limit(self):
        v, x, _ = cost.decide(["a", "b"], lambda e, i: math.log(1.05) + (0.2 if i % 2 else -0.2), 5, max_runs=60)
        self.assertEqual((v, 2 * sum(map(len, x.values()))), ("undecided", 60))

    def test_goes_on_after_a_stop(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "f.diff").write_text("x")
            (d / "run.py").write_text("import json, sys\nopen('n', 'a').write('.')\nprint(json.dumps({'wall_s': 1.0}))\n")
            cmd = [
                sys.executable,
                str(FW / "cost.py"),
                "--out",
                "o",
                "--fix",
                "f.diff",
                "--env",
                f"e={sys.executable} run.py {{side}}",
                "--max-runs",
            ]
            first = subprocess.run([*cmd, "8"], cwd=d, text=True, capture_output=True)
            self.assertEqual((first.returncode, (d / "n").stat().st_size), (3, 8), first.stderr)
            with (d / "o/pairs.jsonl").open("a") as f:
                f.write('\n{"key": "ha')
            again = subprocess.run([*cmd, "400"], cwd=d, text=True, capture_output=True)
            self.assertEqual((again.returncode, (d / "n").stat().st_size), (0, 20), again.stderr)  # 8 kept, 12 new
            (d / "f.diff").write_text("y")  # another fix: all new
            subprocess.run([*cmd, "400"], cwd=d, text=True, capture_output=True)
            self.assertEqual((d / "n").stat().st_size, 40)
            self.assertEqual(json.loads((d / "o/cost.json").read_text())["fix"]["sha256"], hashlib.sha256(b"y").hexdigest())

    def test_command_that_cannot_start(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "f").write_text("")
            r = subprocess.run(
                [sys.executable, str(FW / "cost.py"), "--out", "o", "--fix", "f", "--env", "e=$RUN {fix}"],
                cwd=t,
                text=True,
                capture_output=True,
            )
            self.assertEqual((r.returncode, "cannot start" in r.stderr), (2, True), r.stderr)

    def test_extra_pairs_of_one_environment_do_not_tilt_the_pool(self):
        self.assertEqual(cost.pooled({"a": [1, 2, 9, 9], "b": [3, 4]}), [1, 2, 3, 4])

    def test_non_positive_or_null_wall_s(self):
        for bad in (0, -1.5, None, True):
            with self.subTest(wall_s=bad), tempfile.TemporaryDirectory() as t:
                d = Path(t)
                (d / "f.diff").write_text("x")
                (d / "run.py").write_text(f"import json\nprint(json.dumps({{'wall_s': {bad!r}}}))\n")
                r = subprocess.run(
                    [
                        sys.executable,
                        str(FW / "cost.py"),
                        "--out",
                        "o",
                        "--fix",
                        "f.diff",
                        "--env",
                        f"e={sys.executable} run.py {{side}}",
                    ],
                    cwd=d,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("wall_s", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertFalse((d / "o/pairs.jsonl").exists())

    def test_invalid_arguments(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "f").write_text("")
            base = [sys.executable, str(FW / "cost.py"), "--out", "o", "--fix", "f"]
            cases = [
                ["--env", "e=true", "--seeds", "0"],
                ["--env", "e=true", "--seeds", "-1"],
                ["--env", "e=true", "--limit", "0"],
                ["--env", "e=true", "--limit", "-5"],
                ["--env", "e=true", "--limit", "nan"],
                ["--env", "e=true", "--max-runs", "1"],
                ["--env", "e=true", "--max-runs", "0"],
                ["--env", "a=true", "--env", "b=true", "--max-runs", "2"],
            ]
            for extra in cases:
                with self.subTest(extra=extra):
                    r = subprocess.run([*base, *extra], cwd=t, text=True, capture_output=True)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("cost.py:", r.stderr)

    def test_invalid_kept_pair_and_null_config(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "f.diff").write_text("x")
            (d / "run.py").write_text("import json\nprint(json.dumps({'wall_s': 1.0}))\n")
            cmd = [
                sys.executable,
                str(FW / "cost.py"),
                "--out",
                "o",
                "--fix",
                "f.diff",
                "--env",
                f"e={sys.executable} run.py {{side}}",
            ]
            # First run to get the exact cache key, then overwrite pair 0 with an invalid wall_s
            r = subprocess.run([*cmd, "--max-runs", "2"], cwd=d, text=True, capture_output=True)
            self.assertEqual(r.returncode, 3, r.stderr)
            lines = [json.loads(ln) for ln in (d / "o/pairs.jsonl").read_text().splitlines() if ln.strip()]
            key = lines[0]["key"]
            (d / "o/pairs.jsonl").write_text(
                json.dumps({"key": key, "env": "e", "pair": 0, "got": {"without": {"wall_s": 0}, "with": {"wall_s": 1.0}}})
                + "\n"
                + json.dumps({"key": key, "env": "e", "pair": 1, "got": {"without": {}, "with": {"wall_s": 1.0}}})
                + "\n"
            )
            r = subprocess.run(cmd, cwd=d, text=True, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)

            (d / "pjl").mkdir()
            for cfg in ({"runtime_limit_pct": None}, {"cost_seeds": None}):
                with self.subTest(config=cfg):
                    (d / "pjl/config.json").write_text(json.dumps(cfg))
                    r = subprocess.run(cmd, cwd=d, text=True, capture_output=True)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("cost.py:", r.stderr)
                    self.assertNotIn("Traceback", r.stderr)


class Capped(unittest.TestCase):
    def test_missing_systemd_run_gives_actionable_error(self):
        bash = shutil.which("bash") or "/bin/bash"
        with tempfile.TemporaryDirectory() as empty:
            env = {k: v for k, v in os.environ.items() if not k.startswith("PJL_CAP_")}
            env["PATH"] = empty
            r = subprocess.run([bash, str(FW / "capped.sh"), "true"], env=env, text=True, capture_output=True)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("systemd-run", r.stderr)
            self.assertIn("PJL_CAP_MODE=none", r.stderr)

    def test_default_cap_and_swap(self):
        """A plain call works on a machine whose PJL_CAP_MAX is below the default cap; no swap needs no unit."""
        with tempfile.TemporaryDirectory() as t:
            fake = Path(t) / "systemd-run"
            fake.write_text('#!/bin/sh\necho "$@"\n')
            fake.chmod(0o755)

            def capped(**env):
                keep = {k: v for k, v in os.environ.items() if not k.startswith("PJL_CAP_") and k != "CAP"}
                r = subprocess.run(
                    [str(FW / "capped.sh"), "true"],
                    env={**keep, "PATH": f"{t}:{keep['PATH']}", **env},
                    text=True,
                    capture_output=True,
                )
                return r.returncode, r.stdout

            for env, want in (
                ({}, "MemoryMax=8G -p MemorySwapMax=2G"),
                ({"PJL_CAP_MAX": "3G"}, "MemoryMax=3G "),
                ({"PJL_CAP_MAX": "3000M"}, "MemoryMax=3000M "),
                ({"PJL_CAP_MAX": "12G", "PJL_CAP_SWAP": "0"}, "MemorySwapMax=0"),
            ):
                with self.subTest(env=env):
                    code, out = capped(**env)
                    self.assertEqual(code, 0)
                    self.assertIn(want, out)
            self.assertEqual(capped(CAP="4G", PJL_CAP_MAX="3G")[0], 2)  # asked for by name: still refused
            self.assertEqual(capped(PJL_CAP_SWAP="lots")[0], 2)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux oom_score_adj")
    def test_the_kernel_ends_the_job_first(self):
        r = subprocess.run(
            [str(FW / "capped.sh"), "cat", "/proc/self/oom_score_adj"],
            text=True,
            capture_output=True,
            env={**os.environ, "PJL_CAP_MODE": "none"},
        )
        self.assertGreaterEqual(int(r.stdout), 500)


class Reproduce(unittest.TestCase):
    """reproduce.py runs a case's own commands in a clean copy of the case and compares what they write."""

    BLOCK = """CASE=pjl/cases/s-R01
$RUN --out $CASE/runs/as_is
$PY $CASE/evidence/reduce.py $CASE/runs/as_is/run.json $CASE/evidence/numbers.json
cp $CASE/runs/as_is/run.json $CASE/evidence/key.mp4
"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve() / "ws"
        self.case = self.ws / "pjl/cases/s-R01"
        (self.case / "evidence").mkdir(parents=True), (self.case / "runs").mkdir()
        shutil.copy(FW / "reproduce.py", self.ws / "pjl/reproduce.py")
        (self.ws / "sim.sh").write_text('mkdir -p "$2"; echo \'{"x": 0.30000000000000004}\' > "$2/run.json"\n')
        (self.ws / "SCENE.md").write_text(f'## log\nno\n## commands\n```bash\nRUN="bash sim.sh"\nPY={sys.executable}\n```\n')
        (self.case / "evidence/reduce.py").write_text(
            "import json, sys\n"
            "json.dump({'twice': 2 * json.load(open(sys.argv[1]))['x'], 'from': sys.argv[1]}, open(sys.argv[2], 'w'))\n"
        )
        (self.case / "evidence/numbers.json").write_text('{"twice": 0.6, "from": "pjl/cases/s-R01/runs/as_is/run.json"}')
        (self.case / "evidence/key.mp4").write_text("a video")
        self.write(self.BLOCK)

    def write(self, commands, evidence="numbers.json"):
        (self.case / "case.md").write_text(
            f"## evidence\n- {evidence} | json | shows it | Q1 | supports\n\n## reproduce\n```bash\n{commands}```\n"
        )

    def go(self, *args):
        out = self.case / "runs/reproduce"
        shutil.rmtree(out, ignore_errors=True)
        r = subprocess.run(
            [sys.executable, "pjl/reproduce.py", "pjl/cases/s-R01", *args], cwd=self.ws, text=True, capture_output=True
        )
        f = out / "reproduce.json"
        return r, json.loads(f.read_text()) if f.is_file() else None

    def test_same_but_for_rounding(self):
        r, got = self.go()
        self.assertEqual(
            (r.returncode, got["same"], got["look"], got["not_made"]),
            (0, ["evidence/numbers.json"], ["evidence/key.mp4"], []),
            r.stdout + r.stderr,
        )
        self.assertEqual((self.case / "evidence/key.mp4").read_text(), "a video")  # the case itself is not touched
        r, got = self.go("--tol", "0")
        self.assertEqual((r.returncode, got["differs"]), (1, ["evidence/numbers.json"]))

    def test_what_an_earlier_run_left_does_not_help(self):
        (self.case / "runs/as_is").mkdir()
        (self.case / "runs/as_is/run.json").write_text('{"x": 0.3}')
        self.write(self.BLOCK.replace("$RUN --out $CASE/runs/as_is\n", ""))
        r, got = self.go()
        self.assertEqual((r.returncode, got["exit"] != 0), (1, True))
        self.assertIn("run.json", r.stdout)

    def test_evidence_that_no_command_makes(self):
        self.write(self.BLOCK.split("$PY")[0])
        r, got = self.go()
        self.assertEqual((r.returncode, got["exit"], got["not_made"]), (1, 0, ["numbers.json"]))

    def test_script_named_like_a_standard_module(self):
        (self.case / "evidence/reduce.py").rename(self.case / "evidence/statistics.py")
        self.write(self.BLOCK.replace("reduce.py", "statistics.py"))
        r, got = self.go()
        self.assertEqual((r.returncode, got["shadows"]), (1, ["evidence/statistics.py"]))

    def test_refuses(self):
        for args, why in (
            (["--out", "pjl/cases/s-R01/evidence/x"], "under its runs/"),
            (["--out", "../x"], "inside the workspace"),
        ):
            r, _ = self.go(*args)
            self.assertEqual((r.returncode, why in r.stderr), (2, True), r.stderr)
        self.write("echo nothing\n")
        self.assertIn("never names pjl/cases/s-R01", self.go()[0].stderr)
        (self.case / "case.md").write_text("## claim\nx\n")
        self.assertIn("has no ```bash block", self.go()[0].stderr)
        self.assertFalse((self.case / "runs/reproduce").exists())
        self.write(self.BLOCK)
        (self.ws / "kept/case").mkdir(parents=True)
        self.assertIn("give another --out", self.go("--out", "kept")[0].stderr)

    def test_dry_run_prints_the_script(self):
        r, got = self.go("--dry-run")
        self.assertEqual((r.returncode, got), (0, None))
        self.assertIn('RUN="bash sim.sh"', r.stdout)
        self.assertIn("CASE=pjl/cases/s-R01/runs/reproduce/case\n", r.stdout)

    def test_files_that_are_not_numbers(self):
        """Other words, or bytes that are no text, differ; a file the case does not have is named."""
        for name, old, new in (("a.txt", b"left 1", b"right 1"), ("b.bin", b"\xff\x00", b"\xff\x01")):
            (self.case / "evidence" / name).write_bytes(old)
            (self.ws / name).write_bytes(new)
        copies = "".join(
            f"cp {x} $CASE/evidence/{y}\n" for x, y in (("a.txt", "a.txt"), ("b.bin", "b.bin"), ("a.txt", "new.txt"))
        )
        self.write(self.BLOCK + copies)
        r, got = self.go()
        self.assertEqual((r.returncode, got["differs"]), (1, ["evidence/a.txt", "evidence/b.bin"]), r.stdout + r.stderr)
        self.assertEqual(got["not_in_the_case"], ["evidence/new.txt"])


def suite_repo(t):
    """A workspace folder with an empty git repository to test
    -> (it, the repository, commit(mod.py, test_a.py), run(suite.py arguments))."""
    d, repo = Path(t), Path(t) / "repo"
    shutil.copytree(FW, d / "pjl", ignore=shutil.ignore_patterns("examples", "cache"))
    (repo / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

    def commit(mod, test):
        (repo / "src/mod.py").write_text(mod)
        (repo / "test_a.py").write_text(test)
        subprocess.run("git add -A && git -c user.name=a -c user.email=a@b commit -qm x", shell=True, cwd=repo, check=True)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, text=True, capture_output=True).stdout.strip()

    def run(*args):
        r = subprocess.run(
            [sys.executable, str(d / "pjl/suite.py"), "--repo", str(repo), "--py", sys.executable, *args],
            cwd=d,
            text=True,
            capture_output=True,
            env={**os.environ, "PJL_CAP_MODE": "none", "PJL_SLOT_DIR": f"{t}/slots"},
        )
        return r.returncode, json.loads(r.stdout) if r.stdout.startswith("{") else r.stderr

    return d, repo, commit, run


@unittest.skipUnless(importlib.util.find_spec("pytest"), "needs pytest")
class SuiteMemory(unittest.TestCase):
    """What suite.py says when the kernel kills pytest."""

    def test_killed_is_not_hung(self):
        with tempfile.TemporaryDirectory() as t:
            d, _, commit, run = suite_repo(t)
            oom = "import os, signal\ndef test_0(): pass\ndef test_1(): %s\ndef test_2(): pass\n"  # as the kernel does it
            kill = "os.kill(os.getpid(), signal.SIGKILL)"
            code, out = run("--rev", commit("", oom % kill))
            self.assertEqual((code, out["complete"], out["hung"], out["killed"]), (3, False, [], ["test_a.py::test_1"]))
            code, err = run("--rev", commit(kill.replace("os.", "import os, signal; os.", 1), "import mod\n"))
            self.assertEqual((code, "memory ran out" in err), (4, True), err)
            for split, complete, seen in (("file", False, 2), ("test", True, 3)):  # its own process: only what shares it is lost
                code, out = run("--rev", "HEAD~1", "--split", split)
                self.assertEqual(
                    (code, out["complete"], out["killed"], sum(out["counts"].values())),
                    (0 if complete else 3, complete, ["test_a.py::test_1"], seen),
                )
                self.assertFalse(run("--rev", "HEAD~1", "--split", split)[1]["kept"])  # more memory may change it
            flag = d / "tight"  # memory is short only when the sample runs
            c = commit("", oom % f"os.path.exists({str(flag)!r}) and {kill}")
            self.assertEqual(run("--rev", c)[0], 0)
            flag.write_text("")
            code, out = run("--rev", c, "--new", "test_a.py")
            self.assertEqual(
                (code, out["sample"]["stopped"], out["sample"]["tests"], out["sample"]["disagree"]), (3, "killed", 1, [])
            )


@unittest.skipUnless(importlib.util.find_spec("pytest"), "needs pytest")
class SuiteSplit(unittest.TestCase):
    def test_same_result_in_parts(self):
        with tempfile.TemporaryDirectory() as t:
            _, repo, commit, run = suite_repo(t)
            (repo / "test_b.py").write_text("import missing_module\n")
            c = commit("", "import mod\ndef test_1(): assert mod.x == 1\ndef test_2(): pass\n")
            whole, parts = (run("--rev", c, *x)[1] for x in ((), ("--split", "file", "--jobs", "2")))
            self.assertEqual((parts["counts"], parts["complete"]), (whole["counts"], True))
            self.assertEqual(parts["counts"], {"failed": 1, "passed": 1, "error": 1})  # test_b.py cannot be imported
            code, out = run("--rev", c, "--split", "test", "--sample", "5")
            self.assertEqual((code, out["sample"]["disagree"], len(out["sample"]["logs"])), (0, [], 2))


@unittest.skipUnless(importlib.util.find_spec("pytest"), "needs pytest")
class SuiteOneSided(unittest.TestCase):
    def test_a_test_that_one_version_does_not_have(self):
        with tempfile.TemporaryDirectory() as t:
            _, _, commit, run = suite_repo(t)
            tests = "import mod\ndef test_1(): assert mod.x == 1\ndef test_2(): pass\n"
            a = commit("x = 1\n", tests)
            c = commit("x = 1\n", tests + "def test_new(): pass\n")  # a test that only the new version has
            for named in (["test_a.py::test_2", "test_a.py::test_new"], ["test_a.py::test_new"]):
                code, out = run("--rev", c, "--against", a, "--tests", *named)
                self.assertEqual(
                    (code, out["changed"], out["only_after"], out["only_before"]),
                    (0, ["test_a.py::test_new: absent -> passed"], ["test_a.py::test_new"], []),
                )
            code, out = run("--rev", a, "--against", c, "--tests", "test_a.py::test_new", "test_a.py::test_2")
            self.assertEqual((code, out["only_before"]), (1, ["test_a.py::test_new"]))  # the fix took a test away
            self.assertEqual(run("--rev", c, "--against", a, "--tests", "test_a.py::test_typo", "test_a.py")[0], 2)


class Suite(unittest.TestCase):
    def test_events(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "e"
            f.write_text(
                "\n".join(
                    map(
                        json.dumps,
                        [
                            {"start": "a"},
                            {"test": "a", "outcome": "passed"},
                            {"start": "b"},
                            {"test": "b", "outcome": "passed"},
                            {"test": "b", "outcome": "error"},
                            {"start": "c"},
                        ],
                    )
                )
            )
            self.assertEqual(suite.read_events(f), ({"a": "passed", "b": "error"}, "c", None))
            with f.open("a") as h:
                h.write("\n" + json.dumps({"test": "c", "outcome": "failed"}) + "\n" + json.dumps({"finished": 1}))
            self.assertEqual(suite.read_events(f), ({"a": "passed", "b": "error", "c": "failed"}, None, 1))

    @unittest.skipUnless(importlib.util.find_spec("pytest"), "needs pytest")
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as t:
            d, repo, commit, run = suite_repo(t)
            tests = "import mod\ndef test_1(): assert mod.x == 1\ndef test_2(): pass\n"
            a, b = commit("x = 1\n", tests), commit("x = 2\n", tests)
            code, out = run("--rev", b, "--against", a)  # src/ is found without an install
            self.assertEqual((code, out["changed"]), (1, ["test_a.py::test_1: passed -> failed"]))
            code, out = run("--rev", b, "--new", "test_a.py")  # a file stands for its tests
            self.assertEqual((code, out["kept"], out["sample"]["tests"], out["sample"]["disagree"]), (0, True, 2, []))
            self.assertEqual(run("--rev", b, "--new", "test_a.py::test_typo")[0], 2)
            self.assertEqual(run("--rev", "nope")[0], 2)
            self.assertFalse(run("--rev", b, "--fresh")[1]["kept"])
            with (d / "slots/slot_0.lock").open("a") as f:  # another heavy job runs: the suite waits, a kept result does not
                fcntl.flock(f, fcntl.LOCK_EX)
                self.assertTrue(run("--rev", b)[1]["kept"])
                threading.Timer(1, lambda: fcntl.flock(f, fcntl.LOCK_UN)).start()
                r = subprocess.run(
                    [sys.executable, str(d / "pjl/suite.py"), "--repo", str(repo), "--py", sys.executable, "--rev", b, "--fresh"],
                    cwd=d,
                    text=True,
                    capture_output=True,
                    env={**os.environ, "PJL_CAP_MODE": "none", "PJL_SLOT_DIR": f"{t}/slots"},
                )
                self.assertIn("suite.py: got slot 0 after waiting", r.stderr)
            die = "import os\ndef test_1(): os._exit(9)\ndef test_2(): assert %s\n"  # nothing after test_1 is seen
            a, b = commit("", die % 1), commit("", die % 0)
            code, out = run("--rev", b, "--against", a)
            self.assertEqual((code, out["complete"], out["against"]["complete"]), (3, False, False))
            code, out = run("--rev", b, "--against", a, "--args=-q --deselect test_a.py::test_1")
            self.assertEqual((code, out["changed"]), (1, ["test_a.py::test_2: passed -> failed"]))
            self.assertEqual(run("--rev", commit("", "import missing_module\n"))[0], 4)

    def test_idle_kill_fast_on_sigterm(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            fake_py = d / "fake_py.sh"
            fake_py.write_text(f"#!/bin/sh\nexec {sys.executable} -c 'import time; time.sleep(60)'\n")
            fake_py.chmod(0o755)
            signals_sent = []
            real_killpg = os.killpg

            def record_killpg(pid, sig):
                signals_sent.append(sig)
                return real_killpg(pid, sig)

            with (
                mock.patch.dict(os.environ, {"PJL_CAP_MODE": "none"}),
                mock.patch.object(suite.os, "killpg", side_effect=record_killpg),
            ):
                t0 = time.monotonic()
                suite.run_pytest(d, str(fake_py), [], [], d / "run.log", idle_s=0.1)
                elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 2.5)
            self.assertEqual(signals_sent, [signal.SIGTERM, signal.SIGKILL])

    def test_idle_kill_kills_sigterm_ignoring_child(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            pid_file = d / "child.pid"
            fake_py = d / "fake_py.sh"
            fake_py.write_text(
                "#!/bin/sh\n"
                f'sh -c \'trap "" TERM; echo $$ > "{pid_file}"; exec sleep 60\' &\n'
                f'while [ ! -s "{pid_file}" ]; do sleep 0.02; done\n'
                "exec sleep 60\n"
            )
            fake_py.chmod(0o755)
            with mock.patch.dict(os.environ, {"PJL_CAP_MODE": "none"}):
                t0 = time.monotonic()
                suite.run_pytest(d, str(fake_py), [], [], d / "run.log", idle_s=0.1)
                elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 2.5)
            child_pid = int(pid_file.read_text().strip())
            try:
                deadline = time.monotonic() + 1.0
                alive = True
                while time.monotonic() < deadline:
                    try:
                        os.kill(child_pid, 0)
                    except ProcessLookupError:
                        alive = False
                        break
                    time.sleep(0.02)
                self.assertFalse(alive, f"child process {child_pid} survived idle kill")
            finally:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(child_pid, signal.SIGKILL)

    def test_idle_kill_escalates_to_sigkill_on_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            fake_proc = mock.MagicMock()
            fake_proc.pid = 99999
            fake_proc.poll.return_value = None
            fake_proc.wait.side_effect = [subprocess.TimeoutExpired(cmd="x", timeout=3), 0]
            signals_sent = []
            ticks = iter([0.0, 0.5, 10.0])
            with (
                mock.patch.object(suite.subprocess, "Popen", return_value=fake_proc),
                mock.patch.object(suite.time, "sleep"),
                mock.patch.object(suite.time, "monotonic", side_effect=lambda: next(ticks)),
                mock.patch.object(suite.os, "killpg", side_effect=lambda pid, sig: signals_sent.append(sig)),
            ):
                suite.run_pytest(d, sys.executable, [], [], d / "run.log", idle_s=1.0)
            self.assertEqual(signals_sent, [signal.SIGTERM, signal.SIGKILL])

    def test_checkout_cleans_up_tmp_on_failure(self):
        with tempfile.TemporaryDirectory() as t:
            repo, cache = Path(t) / "repo", Path(t) / "cache"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / "a.txt").write_text("hi\n")
            subprocess.run("git add -A && git -c user.name=a -c user.email=a@b commit -qm x", shell=True, cwd=repo, check=True)
            real_run = subprocess.run

            def fail_clone(cmd, *a, **kw):
                if isinstance(cmd, list) and len(cmd) > 1 and cmd[1] == "clone":
                    raise subprocess.CalledProcessError(128, cmd)
                return real_run(cmd, *a, **kw)

            with mock.patch.object(suite, "CACHE", cache):
                with (
                    mock.patch.object(suite.subprocess, "run", side_effect=fail_clone),
                    self.assertRaises(subprocess.CalledProcessError),
                ):
                    suite.checkout(repo, "HEAD")
                self.assertEqual(list((cache / "trees").glob("new-*")), [])

                real_git = suite.git

                def fail_checkout(r, *args):
                    if args and args[0] == "checkout":
                        suite.stop(2, "simulated checkout failure")
                    return real_git(r, *args)

                with mock.patch.object(suite, "git", side_effect=fail_checkout), mock.patch.object(suite.sys, "stderr"):
                    with self.assertRaises(SystemExit) as cm:
                        suite.checkout(repo, "HEAD")
                    self.assertEqual(cm.exception.code, 2)
                self.assertEqual(list((cache / "trees").glob("new-*")), [])

    def test_broken_interpreter_fails_clearly(self):
        with tempfile.TemporaryDirectory() as t:
            d, repo = Path(t), Path(t) / "repo"
            shutil.copytree(FW, d / "pjl", ignore=shutil.ignore_patterns("examples", "cache"))
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / "test_a.py").write_text("def test_ok(): pass\n")
            subprocess.run("git add -A && git -c user.name=a -c user.email=a@b commit -qm x", shell=True, cwd=repo, check=True)
            env = {**os.environ, "PJL_CAP_MODE": "none", "PJL_SLOT_DIR": f"{t}/slots"}

            r = subprocess.run(
                [
                    sys.executable,
                    str(d / "pjl/suite.py"),
                    "--repo",
                    str(repo),
                    "--rev",
                    "HEAD",
                    "--py",
                    str(d / "no-such-python"),
                ],
                cwd=d,
                text=True,
                capture_output=True,
                env=env,
            )
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("cannot start", r.stderr)

            bad_py = d / "bad_py.sh"
            bad_py.write_text("#!/bin/sh\necho 'broken interpreter' >&2\nexit 7\n")
            bad_py.chmod(0o755)
            r = subprocess.run(
                [sys.executable, str(d / "pjl/suite.py"), "--repo", str(repo), "--rev", "HEAD", "--py", str(bad_py)],
                cwd=d,
                text=True,
                capture_output=True,
                env=env,
            )
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("exit 7", r.stderr)
            self.assertIn("broken interpreter", r.stderr)


class RobosuiteExample(unittest.TestCase):
    def test_video_load_log(self):
        class FakeRL:
            @staticmethod
            def Log(*args):
                return args

        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            seed_dir = d / "runs" / "seed_0"
            (seed_dir / "log").mkdir(parents=True)
            normal_dir = d / "runs" / "as_is"
            (normal_dir / "log").mkdir(parents=True)
            npz = normal_dir / "log" / "seed_0003.npz"
            npz.write_bytes(b"")

            self.assertEqual(example_video.load_log(FakeRL, str(seed_dir)), (seed_dir,))
            self.assertEqual(example_video.load_log(FakeRL, str(normal_dir)), (normal_dir,))
            self.assertEqual(example_video.load_log(FakeRL, str(normal_dir / "log" / "seed_0003")), (normal_dir / "log", 3))
            self.assertEqual(example_video.load_log(FakeRL, str(npz)), (normal_dir / "log", 3))
            self.assertEqual(
                example_video.load_log(FakeRL, str(normal_dir / "log" / "seed_0003.mjb.gz")), (normal_dir / "log", 3)
            )
            for bad in (str(d / "runs" / "missing"), str(d / "runs" / "seed_0_missing"), str(d / "runs" / "seed_9") + "/"):
                with self.assertRaises(SystemExit, msg=bad):
                    example_video.load_log(FakeRL, bad)

    def test_run_export_cache_dir(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t) / "ws"
            repo = ws / "sim" / "sim-repo"
            (repo / "pkg").mkdir(parents=True)
            (repo / "pkg" / "__init__.py").write_text("X = 1\n")
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
            subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "init"], cwd=repo, check=True)
            commit = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, text=True, capture_output=True, check=True
            ).stdout.strip()
            v = {"package": "pkg", "commit": commit, "clone": repo}
            name = f"pkg-{commit[:12]}-pinned-nodiff"

            env_clean = {k: val for k, val in os.environ.items() if k != "PJL_TMP"}
            with mock.patch.object(example_run, "WS", ws), mock.patch.dict(os.environ, env_clean, clear=True):
                dest = example_run.get_export(v, None, None)
                self.assertEqual(dest, ws / "sim" / ".exports" / name)
                self.assertTrue((dest / example_run.MARKER).is_file())
                self.assertTrue((dest / "pkg" / "__init__.py").is_file())

            with mock.patch.object(example_run, "WS", ws), mock.patch.dict(os.environ, {**env_clean, "PJL_TMP": ""}, clear=True):
                self.assertEqual(example_run.export_root(), ws / "sim" / ".exports")

            custom = Path(t) / "custom-exports"
            with (
                mock.patch.object(example_run, "WS", ws),
                mock.patch.dict(os.environ, {**env_clean, "PJL_TMP": str(custom)}, clear=True),
            ):
                dest = example_run.get_export(v, None, None)
                self.assertEqual(dest, custom / name)
                self.assertTrue((dest / example_run.MARKER).is_file())

    def test_run_export_applies_diff_inside_git_workspace(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t) / "ws"
            ws.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=ws, check=True)
            repo = ws / "sim" / "sim-repo"
            (repo / "pkg").mkdir(parents=True)
            (repo / "pkg" / "__init__.py").write_text("X = 1\n")
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
            subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "init"], cwd=repo, check=True)
            commit = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=repo, text=True, capture_output=True, check=True
            ).stdout.strip()
            (repo / "pkg" / "__init__.py").write_text("X = 2\n")
            patch = subprocess.run(["git", "diff"], cwd=repo, text=True, capture_output=True, check=True).stdout
            subprocess.run(["git", "checkout", "--", "pkg/__init__.py"], cwd=repo, check=True)
            diff_file = ws / "fix.diff"
            diff_file.write_text(patch)
            bad_diff = ws / "bad.diff"
            bad_diff.write_text(patch.replace("X = 1", "X = 999"))
            v = {"package": "pkg", "commit": commit, "clone": repo}

            env_clean = {k: val for k, val in os.environ.items() if k != "PJL_TMP"}
            with mock.patch.object(example_run, "WS", ws), mock.patch.dict(os.environ, env_clean, clear=True):
                dest = example_run.get_export(v, None, diff_file)
                self.assertEqual(dest.parent, ws / "sim" / ".exports")
                self.assertEqual((dest / "pkg" / "__init__.py").read_text(), "X = 2\n")
                with self.assertRaises(Exception) as ctx:
                    example_run.get_export(v, None, bad_diff)
                self.assertEqual(getattr(ctx.exception, "code", None), 4)


if __name__ == "__main__":
    unittest.main()

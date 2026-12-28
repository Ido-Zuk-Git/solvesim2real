"""frameworks/physicist-judge-loop/export.py: the state it gives a finding, what it keeps private, and what it refuses."""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("export_under_test", FW / "export.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)

APPROVED = "## answers\n| F1 | yes | r |\n## outcome\napprove\nreturned before: no\n"


class ExportCommand(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve()
        self.ws, self.repo = self.d / "ws", self.d / "repo"
        self.pjl = self.ws / "pjl"
        (self.pjl / "logs").mkdir(parents=True)
        (self.repo / "contributions").mkdir(parents=True)
        p = mock.patch.object(export, "REMOVED", [])
        p.start()
        self.addCleanup(p.stop)

    def write(self, files):
        for name, text in files.items():
            f = self.pjl / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)

    def case(self, n=1, ruling="bug", **files):
        texts = {"case": "## claim\nIt is wrong.\n", "ruling": f"## answers\n| Q8 | yes | r |\n## overall\n{ruling}\n", **files}
        self.write({f"cases/s-R{n:02d}/{k}.md": v for k, v in texts.items() if v is not None})

    def fix(self, n=1, **files):
        texts = {"fix": "## level\nmodel\n## cost\npass: run time +0.1 % (98 % interval -1 to +1 %)\n", **files}
        self.write({f"fixes/s-F{n:02d}/{k}.md": v for k, v in texts.items() if v is not None})

    def launches(self, *lines):
        base = {"nn": 1, "case": None, "fix": None, "start": "2026-12-14T10:00:00Z", "end": None, "seconds": 5.0, "exit": 0}
        self.write({"logs/launches.jsonl": "".join(json.dumps({**base, **x}) + "\n" for x in lines)})

    def run_export(self, *args, orchestrator="human"):
        """-> (exit code or the message it stops with, stdout, stderr)"""
        out, err = io.StringIO(), io.StringIO()
        argv = ["--workspace", str(self.ws), "--repo", str(self.repo), "--benchmark", "b", "--case", "c", "--run-id", "r1"]
        argv += ["--orchestrator", orchestrator] if orchestrator else []
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = export.main([*argv, *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def exported(self, *args):
        """-> the run in the record"""
        code, _, err = self.run_export(*args)
        self.assertEqual(code, 0, err)
        return json.loads((self.repo / "registry/progress/b/c.json").read_text())["runs"][0]

    def published(self, name):
        return (self.repo / "contributions/b/c/r1" / name).read_text()

    def test_state_of_a_finding(self):
        accept, review = "ACCEPT s | BASE no\n", APPROVED.replace("approve", "{}")
        for n, (want, files, fix) in enumerate(
            (
                ("investigating", {"case": "", "ruling": None}, None),
                ("under_review", {"ruling": None}, None),
                ("awaiting_verification", {}, None),
                ("not_a_bug", {"ruling": "## overall\nnot a bug\n"}, None),
                ("withdrawn", {"ruling": None, "WITHDRAWN": "My mistake.\n", "verdict": accept}, None),
                ("rejected", {"verdict": "REJECT s: no\n"}, None),
                ("stopped", {"verdict": "STOP\n"}, None),
                ("awaiting_verification", {"verdict": "maybe\n"}, None),  # not a verdict
                ("verified", {"verdict": accept}, None),
                ("correcting", {"verdict": accept}, {"fix": None, "notes": "x"}),
                ("correcting", {"verdict": accept}, {}),
                ("correcting", {"verdict": accept}, {"BLOCKED": "x\n"}),
                ("correction_rejected", {"verdict": accept}, {"fix_review": review.format("reject")}),
                ("awaiting_send", {"verdict": accept}, {"fix_review": APPROVED}),
                ("held", {"verdict": accept}, {"fix_review": APPROVED, "send_verdict": "SEND s\nHOLD s: wait\n"}),
                ("ready_to_send", {"verdict": accept}, {"fix_review": APPROVED, "send_verdict": "HOLD s\nSEND s\n"}),
            ),
            1,
        ):
            self.case(n, **files)
            if fix is not None:
                self.fix(n, **fix)
            with self.subTest(finding=n, want=want):
                run = self.exported()
                self.assertEqual((run["findings"][-1]["id"], run["findings"][-1]["status"]), (f"s-R{n:02d}", want))
        self.assertEqual(run["status"], "active")
        self.assertEqual(run["findings"][4]["claim"], "It is wrong.")
        states = [f["status"] for f in run["framework_detail"]["fixes"]]
        self.assertEqual(states, ["in_progress", "in_review", "blocked", "rejected", "approved", "approved", "approved"])
        waiting = [(p["phase"], p["finding"]) for p in run["phases"] if p["status"] == "waiting"]
        self.assertEqual(waiting, [("human_verdict", "s-R03"), ("human_verdict", "s-R08"), ("send_verdict", "s-R14")])

    def test_angle_videos_stay_in_the_workspace(self):
        command = 'V a b --angles $CASE/evidence/angles --labels "x"\nV a b --angles \\\n  "$CASE/evidence/angles" --t0 1\n'
        self.case(1, case=f"## claim\nIt is wrong.\nSee evidence/angles/.\n- angles/top.mp4 | clip\n{command}")
        self.case(2, case="## claim\nIt too.\nAll of evidence/: evidence/angles/top.mp4 and evidence/angles/side.mp4.\n")
        self.write(
            {
                f"cases/s-R{n:02d}/evidence/{f}": f"{n} {f}"
                for n in (1, 2)
                for f in ("key.mp4", "angles/top.mp4", "angles/notes.md")
            }
        )
        self.write(
            {
                "cases/s-R01/explanation.html": "<li>[E4] evidence/angles/: every camera; angles at joint 1</li>",
                "cases/s-R02/evidence/angles/side.mp4": "another film",
                "cases/s-R02/explanation.html": '<video src="evidence/angles/side.mp4"></video>',
            }
        )
        self.exported()
        out = self.repo / "contributions/b/c/r1"
        films = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.mp4"))
        self.assertEqual(
            films, ["cases/s-R01/evidence/key.mp4", "cases/s-R02/evidence/angles/side.mp4", "cases/s-R02/evidence/key.mp4"]
        )
        self.assertTrue((out / "cases/s-R01/evidence/angles/notes.md").is_file())
        text = self.published("cases/s-R02/case.md")
        self.assertIn("evidence/angles/top.mp4 (not included) and evidence/angles/side.mp4.\n", text)
        self.assertIn('src="evidence/angles/side.mp4"', self.published("cases/s-R02/explanation.html"))
        text = self.published("cases/s-R01/case.md")
        self.assertIn(command, text)  # it writes there: nothing is missing
        self.assertIn("angles/top.mp4 (not included) | clip", text)
        self.assertTrue((self.pjl / "cases/s-R01/evidence/angles/top.mp4").is_file())

    def test_mentions_of_angle_videos(self):
        for before, after in (
            ("evidence/angles/.", "evidence/angles/ (not included)."),
            ("`pjl/cases/s-R01/evidence/angles`", "`pjl/cases/s-R01/evidence/angles (not included)`"),
            ("evidence/angles/*.mp4", "evidence/angles/*.mp4 (not included)"),
        ):
            self.assertEqual(export.mark_angle_videos(before, set()), after)
            self.assertEqual(export.mark_angle_videos(after, set()), after)  # said once
            self.assertEqual(export.mark_angle_videos(before, {"top.mp4"}), before)
        for text in (
            "right angles/2",
            "evidence/angles.json",
            "evidence/angles_of_attack/",
            "evidence/angles/plot.png",
            "evidence/angles/{a,b}.mp4",
            "--angles=evidence/angles",
        ):
            self.assertEqual(export.mark_angle_videos(text, set()), text)

    def test_what_the_human_wrote_stays_private(self):
        token = "ghp_" + "a1B2" * 9
        quote = f"The human said `HOLD s-F01: the wording is bad`; the wording is bad.\nRun in {self.ws}/sim with {token}.\n"
        self.case(verdict="ACCEPT s-R01 | BASE no: my own words\nother words\ndate: 2026-12-20\n")
        self.fix(fix_review=APPROVED, fix=quote, send_verdict="HOLD s-F01: the wording is bad\nnot yet\n")
        self.write({"export_notes.md": f"Known issue, see /tmp/x/list.txt and {token}\n"})
        _, out, err = self.run_export("--omit", "fixes/s-F01/evidence")
        self.assertEqual(self.published("cases/s-R01/verdict.md"), "ACCEPT s-R01 | BASE no\ndate: 2026-12-20\n")
        self.assertRegex(self.published("fixes/s-F01/send_verdict.md"), r"^HOLD s-F01\ndate: \d{4}-\d\d-\d\d\n$")
        self.assertEqual(
            self.published("fixes/s-F01/fix.md"),
            "The human said `HOLD s-F01`; (the human's reason, not published).\n"
            "Run in <workspace>/sim with <removed: GitHub token>.\n",
        )
        self.assertIn("## Notes on this run\n\nKnown issue, see <tmp>/list.txt and <removed: ", self.published("README.md"))
        self.assertIn("  fixes/s-F01/fix.md: GitHub token\n  export_notes.md: GitHub token\n", err)
        everything = out + "".join(p.read_text() for p in self.repo.rglob("*") if p.is_file())
        for private in ("my own words", "other words", "wording is bad", "not yet", token, str(self.ws)):
            self.assertNotIn(private, everything)

    def test_agents_of_the_launches(self):
        """Old launch lines have only the command; a transcript's first line names the model that really ran."""
        self.launches(
            {"role": "uplift", "cmd": ["/opt/bin/claude", "-p", "x", "--model", "big"]},
            {"role": "scout", "cmd": ["codex", "exec", "-m", "small"]},
            {"role": "judge", "agent": "own-cli", "model": "asked-for", "case": "s-R01"},
            {"role": "investigator", "agent": "own-cli", "model": "asked-for", "case": "s-R01"},
            {"role": "reviewer"},
        )
        with (self.pjl / "logs/launches.jsonl").open("a") as f:
            f.write('{"role": "correc')  # the launcher was killed while it wrote
        self.write({"logs/judge-01.jsonl": '{"model": "really-ran"}\n', "logs/investigator-01.jsonl": "no json\n"})
        got = {p["phase"]: (p["agent"]["cli"], p["agent"]["model"]) for p in self.exported()["phases"]}
        self.assertEqual(
            got,
            {
                "uplift": ("claude-code", "big"),
                "scout": ("codex", "small"),
                "judge": ("own-cli", "really-ran"),
                "investigator": ("own-cli", "asked-for"),
                "reviewer": ("unknown", None),
            },
        )

    def test_a_launch_that_was_stopped_after_its_work(self):
        self.case(ruling=None, WITHDRAWN="Wrong scene.\n")
        self.launches({"role": "judge", "agent": "a", "model": "m", "case": "s-R01"})
        self.write({"logs/investigator-02.jsonl": "{}\n", "logs/investigator-02.txt": "done\n", "logs/investigator-02.err": ""})
        at = datetime.datetime(2026, 12, 14, 11, tzinfo=datetime.timezone.utc).timestamp()
        os.utime(self.pjl / "logs/investigator-02.err", (at, at))  # written at its start, an hour after the Judge's
        phase = next(p for p in self.exported()["phases"] if p["phase"] == "investigator")
        self.assertEqual((phase["finding"], phase["status"], phase["outcome"]), ("s-R01", "done", "withdrawn"))
        self.assertIn("duration unknown; its result files were written before it was stopped", phase["note"])

    def test_simulator_and_candidates(self):
        (self.ws / "sim").mkdir()
        pinned = {"repo": "https://example.org/sim", "commit": "abc", "package": "simpkg", "engine_version": "3"}
        (self.ws / "sim/version.json").write_text(json.dumps(pinned))
        (self.repo / "registry/benchmarks").mkdir(parents=True)
        (self.repo / "registry/benchmarks/b.json").write_text('{"engine": "the engine"}')
        self.write({"candidates.md": "# Round 1\nTop: C02\n\n## Notes\nx\n## C01 First\n- rank: 2\n## C02 Second\n- kind: k\n"})
        run = self.exported()
        sim = run["simulator"]
        self.assertEqual((sim["name"], sim["commit"], sim["engine"], sim["version"]), ("simpkg", "abc", "the engine", None))
        got = [(c["id"], c["title"], c["rank"], c["kind"], c["top"]) for c in run["framework_detail"]["candidates"]]
        self.assertEqual(got, [("C01", "First", 2, None, False), ("C02", "Second", None, "k", True)])
        self.assertIsNone(run["results_dir"])  # nothing to publish yet
        self.assertEqual(list((self.repo / "contributions").iterdir()), [])
        (self.ws / "UPLIFT.md").write_text("## to\nSim 1.5 commit abc, Python 3.11\n")
        sim = self.exported()["simulator"]
        self.assertEqual((sim["name"], sim["version"], sim["python"]), ("Sim", "1.5", "3.11"))

    def test_refusals_write_nothing(self):
        self.case(verdict="ACCEPT s-R01 | BASE no\n")
        self.fix(send_verdict="SEND s-F01\n")  # the Reviewer has not approved it
        self.assertIn("s-F01 has send_verdict.md but is not approved", self.run_export()[0])
        self.fix(fix_review=APPROVED, send_verdict="HOLD s-F01\n")
        pr = ("--pr", "s-F01=https://github.com/x/y/pull/1")
        self.assertIn("the human has not replied SEND s-F01", self.run_export(*pr)[0])
        self.assertIn("who was the orchestrator?", self.run_export(orchestrator=None)[0])
        self.assertIn("is longer than 64 characters", self.run_export("--run-id", "r" * 65)[0])
        self.assertIn("only letters, digits", self.run_export("--run-id", "../x")[0])
        self.assertEqual([p.name for p in self.repo.rglob("*")], ["contributions"])
        (self.d / "elsewhere").mkdir()
        (self.d / "elsewhere/mine").write_text("x")
        (self.repo / "contributions/b").symlink_to(self.d / "elsewhere")
        self.assertIn("contributions/b/c/r1 is outside contributions/", self.run_export()[0])
        self.assertEqual([p.name for p in (self.d / "elsewhere").iterdir()], ["mine"])

    def test_record_only(self):
        self.case(verdict="ACCEPT s-R01 | BASE no\n")
        code, _, err = self.run_export("--record-only", "--record-out", str(self.d / "rec.json"), "--note", "a note")
        self.assertEqual(code, 0, err)
        run = json.loads((self.d / "rec.json").read_text())["runs"][0]
        self.assertEqual((run["note"], run["results_dir"], run["findings"][0]["links"]), ("a note", None, []))
        self.assertEqual([p.name for p in self.repo.rglob("*")], ["contributions"])


class Helpers(unittest.TestCase):
    def test_times(self):
        utc = datetime.timezone.utc
        self.assertEqual(export.when("2026-12-14"), datetime.datetime(2026, 12, 14, tzinfo=utc))
        self.assertEqual(export.when("2026-12-14T12:00:00+02:00"), datetime.datetime(2026, 12, 14, 10, tzinfo=utc))
        local = datetime.datetime(2026, 12, 14, 12).astimezone()  # a time without an offset is local
        self.assertEqual(export.when("2026-12-14T12:00:00"), local)
        self.assertEqual((export.when("soon"), export.when(None)), (None, None))
        self.assertEqual(export.utc("2026-12-14T12:00:00+02:00"), "2026-12-14T10:00:00Z")
        self.assertEqual([export.utc(t) for t in ("2026-12-14", None, "some other day")], ["2026-12-14", None, "some other day"])

    def test_paths_without_a_known_home(self):
        """Workspace and temporary paths are still taken out when the home folder is not known."""
        with mock.patch.object(export, "path_aliases", return_value=[]):
            self.assertIsNone(export._home_re())
        with mock.patch.object(export, "HOME_PATH", None), mock.patch.object(export, "WS_PATHS", ["/w/s"]):
            self.assertEqual(export.scrub("/w/s/a /tmp/b/c.txt /tmp"), "<workspace>/a <tmp>/c.txt <tmp>")

    def test_a_transcript_that_cannot_be_read(self):
        with tempfile.TemporaryDirectory() as t:
            logs = Path(t)
            for text, model in (('{"model": "m"}\n', "m"), ("[1]\n", None), ('{"model": 5}\n', None), ("{cut", None), ("", None)):
                (logs / "judge-01.jsonl").write_text(text)
                self.assertEqual(export.resolved_model(logs, "judge", 1), model, text)
            self.assertIsNone(export.resolved_model(logs, "judge", 2))


if __name__ == "__main__":
    unittest.main()

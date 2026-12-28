"""tools/ss2r_registry.py: each rule of the registry, by the one change that breaks it, and tools/validate.py on it."""

import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import ss2r_registry as R
import test_repo as T
import validate as V

PJL = "physicist-judge-loop"
RECORD = f"registry/progress/{T.TB}/{T.TS}.json"
RUN = f"contributions/{T.TB}/{T.TS}/2026-12-14-r1"


class Small(unittest.TestCase):
    """A repository with one benchmark, one framework and one record: the Lift run, with its pull request sent."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "frameworks").symlink_to(T.REPO / "frameworks")
        self.bench = json.loads((T.REPO / "registry/benchmarks/robosuite.json").read_text())
        self.bench.update(id=T.TB, n_cases=1, cases=[{"id": T.TC, "name": "pick up the cube"}])
        self.write(f"registry/benchmarks/{T.TB}.json", self.bench)
        self.rec = T.midrun(json.loads(T.LIFT.read_text()))
        self.rec.update(benchmark=T.TB, case=T.TC)
        self.sent = copy.deepcopy(self.rec)
        T.verified_with_pr(self.sent)
        self.write(RECORD, self.sent)

    def write(self, name, doc):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        return p

    def validate(self):
        return R.validate(R.Registry(self.root).load())


class Records(Small):
    def check(self, base, change):
        """-> (errors, warnings) of a copy of the record after change(record, run, finding)"""
        rec = copy.deepcopy(base)
        run = rec["runs"][0]
        change(rec, run, run["findings"][0])
        self.write(RECORD, rec)
        return self.validate()

    def test_the_records_these_tests_start_from_are_valid(self):
        for base in (self.rec, self.sent):
            self.assertEqual(self.check(base, lambda *_: None)[0], [])

    def test_a_finding(self):
        """The human's verdicts, the correction, the status and the upstream PR must fit each other."""
        url = "https://example.org/x"
        for base, change, needle in (
            (self.rec, lambda f: f["human_verification"].update(finding_date=None), "finding_date is required"),
            (self.sent, lambda f: f["human_verification"].update(correction_date=None), "correction_date is required"),
            (self.sent, lambda f: f["human_verification"].update(finding_real=False), "correction_ok needs finding_real true"),
            (self.sent, lambda f: f["correction"].update(status="in_progress"), "needs a correction with status approved"),
            (
                self.sent,
                lambda f: f["human_verification"].update(correction_date="2026-12-01"),
                "correction verified before the finding was",
            ),
            (self.rec, lambda f: f.update(status="held"), "status 'held' does not match"),
            (self.rec, lambda f: f.update(status="ready_to_send"), "status 'ready_to_send' does not match"),
            (self.sent, lambda f: f.update(status="ready_to_send"), "has an upstream PR, so its status must be 'sent'"),
            (self.sent, lambda f: f.update(upstream_pr=None), "status 'sent' does not match"),
            (self.sent, lambda f: f.update(explanation=None), "needs, first: the explanation file"),
            (self.sent, lambda f: f.update(contributor=None), "needs, first: the contributor's GitHub handle"),
            (self.sent, lambda f: f["upstream_pr"].update(state="merged"), "state merged needs merged_at"),
            (self.rec, lambda f: f.update(videos={"before": url, "made_with": "demo"}), "videos need before and after"),
        ):
            with self.subTest(needle=needle):
                errors, _ = self.check(base, lambda _rec, _run, f, change=change: change(f))
                self.assertIn(needle, "\n".join(errors))

    def test_a_pull_request_of_someone_else_is_pointed_out(self):
        errors, warnings = self.check(self.sent, lambda _rec, _run, f: f["upstream_pr"].update(author="eve"))
        self.assertEqual(errors, [])
        self.assertIn("PR author eve is not the contributor octocat", "\n".join(warnings))
        _, warnings = self.check(self.sent, lambda _rec, _run, f: f["upstream_pr"].update(author="OctoCat"))
        self.assertNotIn("PR author", "\n".join(warnings))

    def test_a_run(self):
        def extra_slot(run):
            run["agents"]["barista"] = dict(run["agents"]["judge"])

        def twice(run):
            run["findings"].append({**copy.deepcopy(run["findings"][0]), "id": run["findings"][0]["id"].upper()})

        for change, needle in (
            (lambda r: r["framework"].update(id="nope"), "unknown framework 'nope'"),
            (lambda r: r["agents"]["judge"].update(model=None), "agents.judge: a recorded slot needs cli and model"),
            (extra_slot, "agents.barista: not a slot of " + PJL),
            (twice, "duplicate finding ids"),
            (lambda r: r["phases"][0].update(agent=None), "phases[0] uplift: agent is required"),
            (lambda r: r["phases"][2].update(finding="other"), "finding 'other' is not in this run"),
            (lambda r: r.update(results_dir="contributions/x/y/z"), f"results_dir must be {RUN}"),
            (lambda r: r.update(results_dir=RUN), f"results_dir {RUN} does not exist"),
        ):
            with self.subTest(needle=needle):
                errors, _ = self.check(self.rec, lambda _rec, run, _f, change=change: change(run))
                self.assertIn(needle, "\n".join(errors))

    def test_a_person_needs_no_model(self):
        change = {"status": "recorded", "cli": "human", "model": None}
        self.assertEqual(self.check(self.rec, lambda _rec, run, _f: run["agents"]["orchestrator"].update(change))[0], [])

    def test_an_outcome_the_framework_does_not_name(self):
        errors, warnings = self.check(self.rec, lambda _rec, run, _f: run["phases"][0].update(outcome="splendid"))
        self.assertEqual(errors, [])
        self.assertIn("phases[0] uplift: outcome 'splendid' not in ['passed', 'blocked']", "\n".join(warnings))

    def test_links_and_the_results_folder(self):
        self.write(f"{RUN}/notes.md", "x\n")

        def link(href):
            return lambda _rec, run, f: (run.update(results_dir=RUN), f.update(links=[{"label": "notes", "href": href}]))

        for href, needle in (
            (f"{RUN}/none.md", f"links[0] notes: {RUN}/none.md does not exist"),
            ("/etc/passwd", "must be a path relative to the repository root"),
            (f"{RUN}/../../secret.md", "must be a path relative to the repository root"),
            ("http://example.org", "must be a path relative to the repository root or an https URL"),
        ):
            self.assertIn(needle, "\n".join(self.check(self.rec, link(href))[0]))
        errors = "\n".join(self.check(self.rec, link(f"{RUN}/notes.md"))[0])
        self.assertNotIn("links[0]", errors)
        self.assertIn("a verified finding in submitted results needs its explanation file", errors)
        self.assertIn("results folder lacks cases/cube_lifting-R01/case.md", errors)

    def test_sizes_of_the_results_folder(self):
        with self.write(f"{RUN}/big.csv", "").open("wb") as f:
            f.truncate(R.MAX_FILE_MB * 1_000_000 + 1)
        change = lambda _rec, run, _f: run.update(results_dir=RUN)  # noqa: E731
        self.assertIn("big.csv: 3.0 MB > 3 MB per file", "\n".join(self.check(self.rec, change)[0]))
        with mock.patch.object(R, "MAX_RUN_MB", 2):
            self.assertIn("results folder is 3.0 MB > 2 MB", "\n".join(self.check(self.rec, change)[0]))

    def test_a_folder_without_a_run(self):
        self.write(f"contributions/{T.TB}/{T.TS}/r9/x.md", "x\n")
        self.write("contributions/other/case/r1/x.md", "x\n")
        errors = "\n".join(self.validate()[0])
        self.assertIn(f"no run 'r9' in a progress record {RECORD}", errors)
        self.assertIn("no run 'r1' in a progress record registry/progress/other/case.json", errors)


class Files(Small):
    def test_files_that_are_not_json(self):
        (self.root / "frameworks").unlink()
        names = (
            "registry/benchmarks/x.json",
            "registry/removed.json",
            "frameworks/f/framework.json",
            "registry/progress/b/c.json",
        )
        for name in names:
            self.write(name, "{")
        reg = R.Registry(self.root).load()
        self.assertEqual(len(reg.load_errors), 4)
        for name in names:
            self.assertIn(f"{name}: not valid JSON", "\n".join(reg.load_errors))
        self.assertEqual(sorted(reg.benchmarks), [T.TB])  # the others are read all the same
        self.assertEqual(R.validate(reg)[0][:4], reg.load_errors)

    def test_a_benchmark(self):
        f = f"registry/benchmarks/{T.TB}.json"
        cases = [{"id": i, "name": i} for i in (T.TC, "a b", "a_b", "a_b")]
        self.write(f, {**self.bench, "cases": cases, "n_cases": 9})
        errors, warnings = self.validate()
        self.assertEqual(errors, [])
        text = "\n".join(warnings)
        for needle in (
            "duplicate case ids ['a_b'] (the first one is used)",
            "case ids 'a b' and 'a_b' share the file name a_b.json",
            "n_cases 9 but 4 cases listed",
        ):
            self.assertIn(f"{f}: {needle}", text)
        self.write("registry/benchmarks/other-name.json", {**self.bench, "id": "third"})
        self.assertIn("other-name.json: file name must be <id>.json (third.json)", "\n".join(self.validate()[0]))

    def test_a_path_outside_the_repository_is_named_in_full(self):
        reg = R.Registry(self.root)
        self.assertEqual((reg.rel(self.root / "a/b"), reg.rel(Path("/x/y"))), ("a/b", "/x/y"))


class Manifest(Small):
    def test_a_framework_that_misses_the_contract(self):
        reg = R.Registry(self.root)
        good = json.loads((T.FW / "framework.json").read_text())
        self.assertEqual(R.check_manifest(reg, PJL, good), [])

        def phase(m, **kw):
            m["phases"][1].update(kw)

        def slot(m, **kw):
            m["agent_signature"][1].update(kw)

        for change, needle in (
            (lambda m: m.update(id="x"), f"id 'x' must equal the folder name '{PJL}'"),
            (lambda m: m.pop("setup"), "missing 'setup'"),
            (lambda m: phase(m, id="uplift"), "duplicate phase ids"),
            (lambda m: phase(m, actor="robot"), "phase scout: actor must be agent or human"),
            (lambda m: slot(m, does=""), "slot uplift: missing 'does'"),
            (lambda m: slot(m, launched_by="cron"), "slot uplift: launched_by must be framework or user"),
            (lambda m: slot(m, phase="nap"), "slot uplift: phase 'nap' is not declared"),
            (lambda m: m["contract"]["explanation"]["sections"].pop("cause"), "sections lacks 'cause'"),
            (lambda m: m["contract"]["explanation"].pop("file"), "contract.explanation.file missing"),
            (lambda m: m["contract"].pop("videos"), "contract.videos.made_with_correction missing"),
            (
                lambda m: m["contract"]["human_verification"].update(finding="judge"),
                "contract.human_verification.finding must name a phase with actor human",
            ),
            (lambda m: m["improvement"].pop("issue"), "improvement.issue missing"),
            (lambda m: m.update(readme="NONE.md"), "readme NONE.md not found"),
            (lambda m: m.update(simulator_agnostic=False), "'simulator_agnostic' must be true"),
            (lambda m: m.update(examples=[{"path": "examples/robosuite-lift"}]), "each entry needs 'path' and 'note'"),
            (lambda m: m.update(examples=[{"path": "lib", "note": "x"}]), "lib must be a folder under"),
        ):
            with self.subTest(needle=needle):
                m = copy.deepcopy(good)
                change(m)
                self.assertIn(needle, "\n".join(R.check_manifest(reg, PJL, m)))


class Pages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.page = self.d / "e.html"

    def explain(self, extra, name="e.html"):
        body = "".join(f'<p id="{k}">x</p>' for k in R.EXPLANATION_SECTIONS)
        (self.d / name).write_text(f"<html><body>{body}{extra}</body></html>")
        return "\n".join(R.check_explanation(self.d / name, self.d))

    def test_an_explanation(self):
        (self.d / "data.zip").write_text("x")
        for ok in (
            "",
            '<img src="data:image/png;base64,AA=="><img src=""><svg><use href="#a"/></svg>',
            '<a href="https://x.org">x</a>',
        ):
            self.assertEqual(self.explain(ok), "", ok)
        for bad, needle in (
            ("<style>@import 'x.css';</style>", "CSS loads an external resource"),
            ("<style>p{background:url(//x.org/a.png)}</style>", "CSS loads an external resource"),
            ('<a href=" JavaScript:alert(1)">x</a>', "href=javascript:...> is not allowed"),
            ('<img src="data.zip">', "the website does not serve this file type"),
            (" " * (R.EXPLANATION_MAX_MB * 1_000_000), "3.0 MB > 3 MB"),
        ):
            self.assertIn(needle, self.explain(bad))
        self.assertIn("must be one .html file", self.explain("", "e.md"))

    def test_a_video(self):
        v = self.d / "v.mp4"
        v.write_bytes(b"not a video")
        self.assertEqual(R.check_video(v), ["v.mp4: not an MP4 file"])
        v.write_bytes(b"\0\0\0\x18ftypisom" + b"avc1" + b"\0" * R.VIDEO_MAX_MB * 1_000_000)
        (problem,) = R.check_video(v)
        self.assertIn("v.mp4: 3.0 MB > 3 MB in the repository; host it elsewhere", problem)


class Values(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(R.schema_errors(1, {"const": 2}), ["$: must be 2"])
        self.assertEqual(R.schema_errors("", {"minLength": 1}), ["$: must not be empty"])
        self.assertEqual(R.schema_errors(-1, {"minimum": 0}), ["$: -1 < 0"])
        self.assertEqual(R.schema_errors(True, {"type": "integer"}), ["$: expected integer, got bool"])
        closed = {"properties": {"a": {}}, "additionalProperties": False}
        self.assertEqual(R.schema_errors({"a": 1, "b": 2}, closed), ["$: unknown field 'b'"])
        either = {"anyOf": [{"required": ["a", "b"]}, {"required": ["c"]}]}
        self.assertEqual(R.schema_errors({"c": 1}, either), [])
        self.assertEqual(R.schema_errors({}, either), ["$: missing 'c'"])  # the alternative that is nearest

    def test_which_came_first(self):
        for a, b, before in (
            ("2026-12-14T10:00:00Z", "2026-12-14T12:30:00+02:00", True),  # 10:30 UTC
            ("2026-12-14T11:00:00Z", "2026-12-14T12:30:00+02:00", False),
            ("2026-12-13", "2026-12-14T12:00:00Z", False),  # a bare date: its time zone is unknown
            ("2026-12-12", "2026-12-14T12:00:00Z", True),
            ("soon", "2026-12-14", False),
        ):
            self.assertEqual(R._before(a, b), before, (a, b))

    def test_a_simulation_seen_from_its_record(self):
        first = {"id": "r1", "started": "2026-12-01", "updated": "2026-12-09", "findings": [], "phases": [{"phase": "x", "n": 0}]}
        phases = [{"phase": "scout", "n": 1}, {"phase": "judge", "n": 2}, {"phase": "scout", "n": 3}]
        rec = {"runs": [first, {"id": "r2", "started": "2026-12-05", "findings": [], "phases": phases}]}
        self.assertEqual(R.status(rec), "in progress")
        self.assertEqual(R.updated(rec), "2026-12-09")
        self.assertEqual({k: v["n"] for k, v in R.last_phases(rec).items()}, {"scout": 3, "judge": 2})
        self.assertEqual((R.updated(None), R.updated({"runs": [{}]}), R.last_phases(None)), (None, None, {}))


class Command(Small):
    """tools/validate.py: what CI reads."""

    def main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = V.main(["--root", str(self.root), *args])
        return code, out.getvalue()

    def test_exit_codes(self):
        code, out = self.main()
        self.assertEqual(code, 0)
        self.assertIn("1 benchmarks (1 cases), 1 frameworks, 1 progress records: 0 errors", out)
        self.write(f"registry/benchmarks/{T.TB}.json", {**self.bench, "n_cases": 5})
        code, out = self.main()
        self.assertEqual(code, 0)
        self.assertIn(f"warning: registry/benchmarks/{T.TB}.json: n_cases 5 but 1 cases listed", out)
        self.assertEqual(self.main("--strict")[0], 1)
        shutil.rmtree(self.root / "registry/benchmarks")
        code, out = self.main()
        self.assertEqual(code, 1)
        self.assertIn(f"error: {RECORD}: unknown benchmark '{T.TB}'", out)


if __name__ == "__main__":
    unittest.main()

"""site/build.py: the pages of records that the live registry rarely has (stdlib unittest; an own small registry)."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
import build  # noqa: E402

RESULTS = "contributions/bench/lift/r1"


class Build(unittest.TestCase):
    """One benchmark, two cases, one run; each test changes the run's finding before it builds the site."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="ss2r-build-")).resolve()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "frameworks").symlink_to(ROOT / "frameworks")
        for d in ("registry/benchmarks", "registry/progress/bench", RESULTS):
            (self.root / d).mkdir(parents=True)
        cases = [{"id": "lift", "name": "Lift"}, {"id": "lift", "name": "Lift again"}, {"id": "push", "name": "Push"}]
        self.put(
            "registry/benchmarks/bench.json",
            {"id": "bench", "name": "Bench", "simulator": "sim 1.4 (pinned)", "engine": "eng 2; closed", "cases": cases},
        )
        for name in ("before.mp4", "after.mp4"):
            (self.root / RESULTS / name).write_bytes(b"video")
        self.finding = {
            "id": "F1",
            "title": "It turns",
            "claim": "It turns.",
            "status": "sent",
            "videos": {"before": f"{RESULTS}/before.mp4", "after": f"{RESULTS}/after.mp4", "made_with": "correction"},
            "human_verification": {"finding_real": True, "correction_ok": True},
            "upstream_pr": {"url": "https://github.com/o/r/pull/7", "state": "open", "created_at": "2026-12-14T10:00:00Z"},
        }
        self.run_ = {
            "id": "r1",
            "framework": {"id": "physicist-judge-loop", "version": "0.5.1"},
            "contributor": "octocat",
            "status": "finished",
            "phases": [],
            "agents": {},
            "findings": [self.finding],
        }

    def put(self, path, data):
        (self.root / path).write_text(json.dumps(data))

    def build(self):
        """-> the statistics that the program prints."""
        self.put(
            "registry/progress/bench/lift.json",
            {"schema_version": 1, "benchmark": "bench", "case": "lift", "runs": [self.run_]},
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(build.main(["--root", str(self.root), "--out", str(self.root / "dist"), "--no-cname"]), 0)
        return json.loads(out.getvalue())

    def page(self, path):
        return (self.root / "dist" / path).read_text(encoding="utf-8")

    def test_a_case_listed_twice_counts_once(self):
        stats = self.build()
        self.assertEqual(stats["simulations"], 2)
        self.assertEqual(stats["states"], {"not started": 1, "work started": 0, "PR sent": 1, "PR merged": 0})
        self.assertFalse((self.root / "dist/CNAME").exists())

    def test_separate_videos_before_and_after(self):
        self.build()
        page = self.page("sim/bench/lift/r1/F1.html")
        self.assertIn(f'src="../../../../files/{RESULTS}/before.mp4"></video><figcaption><span>as is</span>', page)
        self.assertIn(f'src="../../../../files/{RESULTS}/after.mp4"></video><figcaption><span>with the correction</span>', page)
        self.assertEqual((self.root / "dist/files" / RESULTS / "after.mp4").read_bytes(), b"video")

    def test_videos_of_a_demo_correction_say_so(self):
        self.finding["videos"].update(made_with="demo", note="Slowed down.")
        self.build()
        page = self.page("sim/bench/lift/r1/F1.html")
        self.assertIn("with a demo correction (provisional)", page)
        self.assertIn("Slowed down. Made with the framework&#x27;s demo correction", page)

    def test_two_findings_of_one_pull_request_are_one_example(self):
        self.run_["findings"].append({**self.finding, "id": "F2", "title": "It slides"})
        stats = self.build()
        page = self.page("examples/index.html")
        self.assertEqual((page.count('<div class="box ex">'), stats["prs"]["sent"]), (1, 1))
        self.assertIn("It turns", page)

    def test_a_link_to_a_folder_goes_to_github(self):
        self.finding["links"] = [{"label": "evidence", "href": RESULTS}, {"label": "gone", "href": f"{RESULTS}/none.md"}]
        self.build()
        page = self.page("sim/bench/lift/r1/F1.html")
        self.assertIn(f'<a href="{build.REPO_URL}/tree/main/{RESULTS}">evidence</a>', page)
        self.assertNotIn("gone", page)

    def test_simulations_a_framework_ran_on(self):
        self.build()
        site = build.Site(self.root, self.root / "dist", build.REPO_URL)
        self.assertEqual(site.ran_on("physicist-judge-loop"), ["sim 1.4 Lift on eng 2"])
        self.assertEqual(site.ran_on("another-framework"), [])

    def test_durations(self):
        self.assertEqual([build.duration(s) for s in (None, 5, 600, 7200)], ["", "5 s", "10 min", "2.0 h"])


if __name__ == "__main__":
    unittest.main()

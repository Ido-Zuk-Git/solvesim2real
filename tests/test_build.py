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

    def test_simulation_page_embeds_visuals_with_correct_depth(self):
        (self.root / RESULTS / "explanation.html").write_text(
            '<main><video src="before.mp4"></video><p>Explained.</p></main>', encoding="utf-8"
        )
        self.finding["explanation"] = f"{RESULTS}/explanation.html"
        self.finding["correction"] = {"status": "approved", "cost_pct": 1.2, "diff": f"{RESULTS}/fix.diff"}
        (self.root / RESULTS / "fix.diff").write_text("diff\n", encoding="utf-8")
        self.finding["links"] = [{"label": "case", "href": f"{RESULTS}/fix.diff"}]
        self.build()
        sim = self.page("sim/bench/lift.html")
        self.assertIn(f'src="../../files/{RESULTS}/before.mp4"', sim)
        self.assertIn(f'src="../../files/{RESULTS}/after.mp4"', sim)
        self.assertIn('class="expl"', sim)
        self.assertIn(f"../../files/{RESULTS}/before.mp4", sim)
        self.assertNotIn("allow-scripts", sim)
        self.assertIn("Phase timeline &amp; agents", sim)
        self.assertIn("1.2 % cost", sim)
        self.assertIn(f'href="../../files/{RESULTS}/fix.diff">diff</a>', sim)

    def test_simulation_page_ranks_visuals_and_excludes_examined(self):
        (self.root / RESULTS / "e1.html").write_text("<main>one</main>", encoding="utf-8")
        (self.root / RESULTS / "e2.html").write_text("<main>two</main>", encoding="utf-8")
        withdrawn = {
            "id": "W1",
            "title": "False alarm",
            "claim": "Not a bug.",
            "status": "withdrawn",
            "videos": {"before": f"{RESULTS}/before.mp4", "made_with": "demo"},
        }
        verified = {
            "id": "V1",
            "title": "Verified only",
            "claim": "Real gap.",
            "status": "verified",
            "explanation": f"{RESULTS}/e1.html",
            "human_verification": {"finding_real": True, "correction_ok": None},
        }
        merged = {
            "id": "M1",
            "title": "Merged fix",
            "claim": "Fixed upstream.",
            "status": "merged",
            "explanation": f"{RESULTS}/e2.html",
            "videos": {"side_by_side": f"{RESULTS}/after.mp4", "made_with": "correction"},
            "human_verification": {"finding_real": True, "correction_ok": True},
            "upstream_pr": {"url": "https://github.com/o/r/pull/9", "state": "merged", "created_at": "2026-12-15T10:00:00Z"},
        }
        self.run_["findings"] = [withdrawn, verified, merged]
        self.build()
        sim = self.page("sim/bench/lift.html")
        # Merged finding is active first; verified finding is second; withdrawn is kept out of visuals.
        self.assertIn('class="fswitch"', sim)
        self.assertIn('data-fpanel="0" data-fid="M1" aria-current=true><span class="mono">M1</span>', sim)
        self.assertIn('data-fpanel="1" data-fid="V1"><span class="mono">V1</span>', sim)
        self.assertNotIn('data-fpanel="2"', sim)
        self.assertIn("case examined: withdrawn", sim)
        self.assertIn("Other findings &amp; cases examined (1)", sim)

    def test_same_run_tied_visuals_keep_chronological_order(self):
        (self.root / RESULTS / "r1.html").write_text("<main>round 1</main>", encoding="utf-8")
        (self.root / RESULTS / "r2.html").write_text("<main>round 2</main>", encoding="utf-8")
        f1 = {
            **self.finding,
            "id": "case-R01",
            "title": "First round fix",
            "explanation": f"{RESULTS}/r1.html",
        }
        f2 = {
            **self.finding,
            "id": "case-R02",
            "title": "Second round fix",
            "explanation": f"{RESULTS}/r2.html",
            "upstream_pr": {"url": "https://github.com/o/r/pull/8", "state": "open", "created_at": "2026-12-15T10:00:00Z"},
        }
        self.run_["findings"] = [f1, f2]
        self.build()
        sim = self.page("sim/bench/lift.html")
        self.assertIn('data-fpanel="0" data-fid="case-R01" aria-current=true><span class="mono">case-R01</span>', sim)
        self.assertIn('data-fpanel="1" data-fid="case-R02"><span class="mono">case-R02</span>', sim)

    def test_two_runs_same_date_puts_later_run_first_and_shows_empty_run(self):
        (self.root / RESULTS / "old.html").write_text("<main>old</main>", encoding="utf-8")
        (self.root / RESULTS / "new.html").write_text("<main>new</main>", encoding="utf-8")
        old_run = {
            **self.run_,
            "id": "r1",
            "updated": "2026-12-15",
            "findings": [{**self.finding, "id": "OLD", "title": "Old run", "explanation": f"{RESULTS}/old.html"}],
        }
        new_run = {
            **self.run_,
            "id": "r2",
            "updated": "2026-12-15",
            "findings": [{**self.finding, "id": "NEW", "title": "New run", "explanation": f"{RESULTS}/new.html"}],
        }
        empty_run = {**self.run_, "id": "r0", "updated": "2026-12-14", "findings": []}
        self.put(
            "registry/progress/bench/lift.json",
            {"schema_version": 1, "benchmark": "bench", "case": "lift", "runs": [empty_run, old_run, new_run]},
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(
                build.main(
                    [
                        "--root",
                        str(self.root),
                        "--out",
                        str(self.root / "dist"),
                        "--no-cname",
                        "--single-file",
                        str(self.root / "prev"),
                        "--page",
                        "sim/bench/lift.html=lift.html",
                    ]
                ),
                0,
            )
        sim = self.page("sim/bench/lift.html")
        self.assertIn('data-fpanel="0" data-fid="NEW" aria-current=true><span class="mono">NEW</span>', sim)
        self.assertIn('data-fpanel="1" data-fid="OLD"><span class="mono">OLD</span>', sim)
        self.assertIn("No findings yet.", sim)
        # In --single-file previews, switcher tabs stay focusable links without the "Not part of this preview" tooltip.
        prev = (self.root / "prev/lift.html").read_text(encoding="utf-8")
        self.assertIn('class="fswitch-tab" href="#" data-fpanel="1" data-fid="OLD"', prev)
        self.assertNotIn('data-fpanel="1" data-fid="OLD" title="Not part of this preview"', prev)

    def test_visual_rank_orders_all_tiers(self):
        tiers = [
            build.visual_rank({"pr": {"url": "https://github.com/o/r/pull/1", "state": "merged"}}),
            build.visual_rank({"pr": {"url": "https://github.com/o/r/pull/2", "state": "open"}}),
            build.visual_rank({"hv": {"finding_real": True}}),
            build.visual_rank({"explanation_doc": "<p>x</p>"}),
            build.visual_rank({"explanation_href": "https://example.org/e"}),
            build.visual_rank({"videos": [{"label": "as is", "href": "a.mp4"}]}),
        ]
        self.assertEqual(tiers, [0, 1, 2, 3, 3, 4])

    def test_simulation_page_without_visuals_keeps_classic_layout(self):
        self.finding.pop("videos")
        self.finding.pop("upstream_pr")
        self.finding["status"] = "withdrawn"
        self.build()
        sim = self.page("sim/bench/lift.html")
        self.assertNotIn('class="visuals"', sim)
        self.assertNotIn('class="run-fold"', sim)
        self.assertIn('href="../../sim/bench/lift/r1/F1.html"><span class="mono">F1</span> It turns</a>', sim)


if __name__ == "__main__":
    unittest.main()

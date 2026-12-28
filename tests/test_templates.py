"""site/templates.py: what the parts of a page show for the records a run can leave, complete or not (stdlib unittest)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
import templates as T


def finding(**kw):
    """The values of a finding page: a finding just written, nothing else submitted yet."""
    v = {
        "b": {"name": "Bench", "website": "https://bench.example"},
        "case": {"id": "lift"},
        "sim_href": "sim/bench/lift.html",
        "run_id": "r1",
        "f": {"id": "F1", "title": "The cube <turns>", "claim": "It turns & turns.", "status": "case_open"},
        "videos": [],
        "video_note": "",
        "links": [],
    }
    return T.finding_page({**v, **kw}, "../../")


class FindingPage(unittest.TestCase):
    def test_nothing_submitted_yet(self):
        page = finding()
        for text in (
            "Before / after videos: not submitted yet.",
            "Explanation: not submitted yet.",
            "Not asked yet.",
            "No correction yet.",
            "Not sent. An upstream PR is opened only after a human verified the finding and the correction.",
            "<h1>The cube &lt;turns&gt;</h1>",
            "It turns &amp; turns.",
            "Finding · run r1 · case open",
        ):
            self.assertIn(text, page)
        self.assertNotIn('<p class="links">', page)
        self.assertNotIn("\\", page)  # the line breaks of the source are not in the page

    def test_complete(self):
        page = finding(
            videos=[{"label": "before", "href": "a.mp4"}, {"label": "after", "href": "b.mp4"}],
            video_note="same seed",
            explanation_href="https://example.org/why",
            hv={"by": "octocat", "finding_real": True, "finding_date": "2026-12-14T10:00", "correction_ok": None, "note": "ok"},
            correction={"status": "approved", "cost_pct": 1.2, "diff_href": "x.diff", "review": {"outcome": "approve"}},
            pr={"url": "https://github.com/o/r/pull/7", "state": "merged", "merged_at": "2026-12-20T01:02:03Z"},
            contributor="octocat",
            links=[{"label": "case", "href": "case.md"}, {"label": "lost", "href": None}],
        )
        for text in (
            '<div class="vbig"><figure>',
            '<a href="https://example.org/why">Read the explanation (not on this website)</a>',
            "<dt>verified by</dt><dd>@octocat</dd>",
            "<dt>finding is real</dt><dd>yes 2026-12-14</dd>",
            "<dt>correction may be sent</dt><dd>not asked yet </dd>",
            "<dt>run-time cost</dt><dd>1.2 % (limit 5 %)</dd>",
            '<a href="x.diff">diff</a>',
            '<a href="https://github.com/o/r/pull/7">o/r/pull/7</a>',
            "<dt>state</dt><dd>merged 2026-12-20</dd>",
            '<p class="links"><a href="case.md">case</a></p>',  # a link without an address is left out
        ):
            self.assertIn(text, page)

    def test_run_time_cost_without_a_number(self):
        review = {"outcome": "approve", "summary": "F1 yes F2 yes"}
        self.assertIn("within the limit, by the Reviewer's F2", finding(correction={"review": review}))
        self.assertIn("<dd>not reported (limit 5 %)</dd>", finding(correction={"status": "in_progress"}))

    def test_a_case_that_is_no_finding(self):
        page = finding(f={"id": "F1", "claim": "c", "status": "not_a_bug"})
        self.assertIn("Case examined · run r1 · not a bug", page)
        self.assertIn("F1, case examined (Bench)", page)


class Tables(unittest.TestCase):
    ROW = {
        "id": "bench",
        "i": 0,
        "name": "Bench",
        "website": None,
        "year": 2025,
        "sim": "sim",
        "sim_full": "sim 1.0",
        "engine": "eng",
        "engine_full": "eng 2",
        "n": 1200,
        "counts": [1196, 3, 1, 0],
        "progress": 4 / 1200,
        "b": {"engine_closed": True},
    }

    def test_benchmark_row(self):
        table = T.bench_table([self.ROW], T.STATES, "bt", sat=False)
        self.assertIn('<table class="btab" id=bt>', table)
        self.assertIn('data-c="1196,3,1,0" data-year="2025" data-n="1200" data-p="0.003333"', table)
        self.assertIn("4 started · 1 with PR sent", table)
        self.assertIn("engine closed", table)
        self.assertIn('<span class="scene">Bench</span>', table)  # no website recorded: no link
        self.assertNotIn("Saturation", table)

    def test_saturation_column(self):
        for sat, cell in (
            (None, '<span class="sub">–</span>'),
            ({"status": "not_saturated"}, '<span class="sat ok" title="">not saturated</span>'),
            ({"status": "new"}, '<span class="sat na" title="">new</span>'),
            ({}, '<span class="sub">–</span>'),
            (
                {"status": "saturated", "best_reported": '99 % "A"', "source": "https://example.org/a"},
                '<span class="sat bd" title="99 % &quot;A&quot;">saturated</span> <a class="src" href="https://example.org/a"',
            ),
            ({"status": "borderline", "source": "javascript:x()"}, '<span class="sat bd" title="">borderline</span></td>'),
        ):
            with self.subTest(sat=sat):
                table = T.bench_table([{**self.ROW, "saturation": sat}], T.STATES)
                self.assertIn("<th>Saturation</th>", table)
                self.assertIn('data-l="Saturation">' + cell, table)

    def test_phase_strip(self):
        self.assertIn("not started", T.phase_strip([]))
        cells = T.phase_strip([{"short": "J", "title": "Judge: done", "cls": "d", "code": "cc"}], "Loop")
        self.assertIn('<li class="d" title="Judge: done"><i>J</i><b>cc</b></li>', cells)
        self.assertIn('<span class="fw">Loop</span>', cells)

    def test_plural(self):
        self.assertEqual([T.plural(n, "case") for n in (0, 1, 1200)], ["0 cases", "1 case", "1,200 cases"])


if __name__ == "__main__":
    unittest.main()

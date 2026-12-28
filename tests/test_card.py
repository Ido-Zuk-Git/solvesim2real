"""card.py: the page a person reads before accepting a case or sending a fix, from complete, incomplete and malformed
case and fix folders, and what it does with the explanation's own HTML and CSS."""

import base64
import contextlib
import io
import re
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
sys.path.insert(0, str(FW))
import card  # noqa: E402

CASE = """# Case
## id
s-R01
## simulator
Sim `1.2`
## scene
lift
## kind
wrong parameter
## claim
The cube <slips> although it should not.

more text that the card leaves out
## bug_location
a/b.py:12
## bug
The friction is `0.1`.
## parts
- friction | too low | a/b.py:12 | kept (Q1)
- damping | none | a/c.py:3 | dropped: no effect
- gains | unknown | - | open
## demo_correction
Set the friction to 1.
## evidence
- evidence/plot.png | figure | as is | Q1 | force over time
- numbers.csv | table | both | Q2 | slip per seed
- gone.png | figure | both | Q3 | lost
- key.mp4 | video | both | Q1 | already on top of the card
not an item
## sources
- Handbook | https://example.org/p?a=1&b=2 | p. 4 | 0.9
- Trap | javascript:alert(1) | p. 5 | 1
## strongest_objection
The pads may be wet.
## flips
9 of 10 seeds
## alternatives
- timestep | slip shrinks | halved it, evidence/plot.png | refuted
- mesh | jitter | not tested | open
"""
RULING = """## answers
| Q1 | yes | measured twice |
| Q2 | no | one seed |
| Q3 | unclear | noisy |
| Q6 | no | nothing else explains it |
## explanation_check
Matches the code.
## alternatives_tried
Halved the step.
## sources_check
- Handbook | confirmed on p. 4
- Trap | not found
- Third
## flips
10 of 10 seeds
## overall
bug
## deciding_reason
The force is wrong.
## open_doubts
None.
"""
IDS = "".join(f'<section id="{i}"></section>' for i in card.SECTION_IDS)
EXPLANATION = f"""<!doctype html><html><head><title>t</title><style>body{{color:red}}</style></head><body>
<!-- <script>old()</script> -->{IDS}<p>The cube slips.</p><img src="evidence/plot.png" alt="p"></body></html>"""
DIFF = """diff --git a/a/b.py b/a/b.py
index 111..222 100644
--- a/a/b.py
+++ b/a/b.py
@@ -1,2 +1,2 @@
 keep <this>
-friction = 0.1
+friction = 1
--- a removed line that looks like a header
"""
PNG = b"\x89PNG fake"


def data_uri(mime, content):
    return f"data:{mime};base64,{base64.b64encode(content).decode()}"


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-card-test-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = self.root / "cases" / "s-R01"
        self.case.mkdir(parents=True)

    def write(self, files, at=None):
        for name, content in files.items():
            f = (at or self.case) / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(content if isinstance(content, bytes) else content.encode())

    def full_case(self):
        self.write(
            {
                "case.md": CASE,
                "ruling.md": RULING,
                "explanation.html": EXPLANATION,
                "demo.diff": DIFF,
                "review.md": "Step 2 is <unclear>.",
                "evidence/key.mp4": b"key clip",
                "evidence/angles/top.mp4": b"top clip",
                "evidence/plot.png": PNG,
                "evidence/numbers.csv": "1",
            }
        )

    def build(self, embed="shadow"):
        """-> the case's card"""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            card.main(self.case, embed)
        self.assertIn(f"card.html 0.0 MB (embed: {embed})", out.getvalue())
        return (self.case / "card.html").read_text()

    def embedded(self, page):
        """-> (what the card embeds of this explanation, the notes above it)"""
        self.write({"explanation.html": page})
        return card.explanation(self.case, "shadow", card.Budget(10**6))


class CaseCard(Folder):
    def test_complete_case(self):
        self.full_case()
        page = self.build()
        for part in (
            '<h1 class="c-h1">The cube &lt;slips&gt; although it should not.</h1>',
            '<div class="meta">s-R01 &middot; Sim <code class="c-code">1.2</code> &middot; scene lift',
            '<p>The friction is <code class="c-code">0.1</code>. &mdash; <code class="c-code">a/b.py:12</code></p>',
            "(the Judge's own test):</b> 10 of 10 seeds",
            "In the case:</b> 9 of 10 seeds",
            '<p class="c-desc">Set the friction to 1.</p>',
            '<b class="good">Overall: bug</b> &mdash; The force is wrong.',
            "Explanation check.</b> Matches the code.",
            "Alternatives tried.</b> Halved the step.",
            "Step 2 is &lt;unclear&gt;.",
            "Open doubts.</b> None.",
            "Strongest objection.</b> The pads may be wet.",
            "ACCEPT s-R01 | BASE yes",
        ):
            self.assertIn(part, page)
        self.assertNotIn("more text that the card leaves out", page)
        self.assertNotIn(card.MISSING, page)
        self.assertEqual(page.count("<script>"), 1)  # the card's own buttons
        self.assertLess(page.index(data_uri("video/mp4", b"key clip")), page.index(data_uri("video/mp4", b"top clip")))

    def test_answers_are_coloured_by_their_meaning(self):
        self.full_case()
        page = self.build()
        for cls, mark in (("good", "Q1 ✓"), ("bad", "Q2 ✗"), ("unc", "Q3 ?"), ("na", "Q4 –"), ("good", "Q6 ✗")):  # Q6: no is good
            self.assertRegex(page, rf'<span class="mark {cls}" title="[^"]*">{re.escape(mark)}</span>')
        self.assertIn("<b>Q4 missing</b>", page)
        for cls, text in (
            ("good", "refuted"),
            ("bad", "open"),
            ("good", "kept (Q1)"),
            ("bad", "dropped: no effect"),
            ("unc", "open"),
        ):
            self.assertIn(f'<td class="{cls}"><b>{text}</b></td>', page)
        for cls, text in (("good", "confirmed on p. 4"), ("bad", "not found"), ("bad", "no result")):
            self.assertIn(f'<span class="{cls}">{text}</span>', page)

    def test_overall_ruling_is_coloured(self):
        for overall, cls in (("bug", "good"), ("not a bug", "bad"), ("undecided", "na")):
            self.write({"ruling.md": f"## overall\n{overall}\n"})
            self.assertIn(f'<b class="{cls}">Overall: {overall}</b>', self.build())

    def test_evidence_list(self):
        self.full_case()
        page = self.build()
        self.assertIn("+3 more evidence", page)  # the clip on top is not listed again
        self.assertIn(f'<img class="c-img" src="{data_uri("image/png", PNG)}" alt="plot.png">', page)
        self.assertIn('<a href="evidence/numbers.csv">numbers.csv</a> &middot; table', page)
        self.assertRegex(page, r'gone\.png</a>.*lost <span class="miss">file missing</span>')

    def test_only_web_addresses_become_links(self):
        self.full_case()
        page = self.build()
        self.assertIn('<a href="https://example.org/p?a=1&amp;b=2" rel="noopener noreferrer">', page)
        self.assertIn("<b>Trap</b> javascript:alert(1) &mdash;", page)
        self.assertNotIn('href="javascript', page)

    def test_empty_case_says_what_is_missing(self):
        page = self.build()
        for part in (
            f'<h1 class="c-h1">{card.MISSING}</h1>',
            "video missing: evidence/key.mp4",
            "missing: explanation.html was not written",
            "demo.diff in the case directory missing",
            f"Alternative explanations</h2>{card.MISSING}",
            f"Sources check.</b> {card.MISSING}",
            f"Overall: {card.MISSING}</b>",
            "+0 more evidence",
            "Q8 –",
        ):
            self.assertIn(part, page)
        self.assertNotIn("Parts</h2>", page)
        self.assertNotIn("Camera angles", page)
        self.assertIn("ACCEPT s-R01 | BASE yes", page)  # the folder's name stands in for the id

    def test_malformed_sections(self):
        self.write(
            {
                "case.md": b"## claim\nbad byte \xff here\n## parts\nin words only\n## evidence\nnone\n"
                b"## Alternatives\n- only a name\n",
                "ruling.md": "## sources_check\nall fine\n## answers\nQ1 yes\n",
            }
        )
        page = self.build()
        for part in ("bad byte \ufffd here", "Parts</h2><p>in words only</p>", "(Judge).</b>all fine", "Q1 missing"):
            self.assertIn(part, page)
        self.assertIn('<tr><td>only a name</td><td></td><td></td><td class="bad"><b>none</b></td></tr>', page)
        for text in ("none", "None.", "`none`"):
            self.write({"case.md": f"## parts\n{text}\n"})
            self.assertNotIn("Parts</h2>", self.build())

    def test_an_id_cannot_end_the_script(self):
        self.write({"case.md": "## id\nx</script><script>alert(1)\n"})
        page = self.build()
        self.assertEqual(page.count("</script>"), 1)
        self.assertIn(r'var T="x<\/script><script>alert(1)"', page)

    def test_clips_when_there_is_no_key_clip(self):
        self.write({"evidence/before.mp4": b"b"})
        page = self.build()
        self.assertIn("Simulator as is</figcaption><video", page)
        self.assertIn("video missing: evidence/after.mp4", page)
        (self.case / "evidence/before.mp4").rename(self.case / "evidence/side_by_side.mp4")
        page = self.build()
        self.assertIn('<div class="vids one">', page)
        self.assertIn("vs. with demo correction (right)</figcaption><video", page)

    def test_a_clip_that_is_too_large_is_a_link(self):
        self.write({"evidence/key.mp4": b"12345", "evidence/angles/a.mp4": b"1", "evidence/angles/b.mp4": b"1"})
        with mock.patch.object(card, "MAXVID", 4):
            page = self.build()
        self.assertIn('MB &gt; 12 MB): <a href="evidence/key.mp4">', page)
        with mock.patch.object(card, "MAXTOTAL", 400_003):  # room for one of the small clips, not for the first
            page = self.build()
        self.assertEqual(page.count("card size limit of about 15 MB reached"), 3)  # nor for any clip after it
        self.assertNotIn("data:video", page)

    def test_a_card_over_the_limit_fails(self):
        with (
            mock.patch.object(card, "HARD_LIMIT", 100),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(SystemExit, "over the 16 MB limit"),
        ):
            card.main(self.case)


class Explanation(Folder):
    def test_shadow_embedding(self):
        self.full_case()
        page = self.build()
        found = re.search(r'<template shadowrootmode="open">(.*?)</template><p class="note">', page, re.S)
        self.assertTrue(found[1].startswith('<style>body{color:red}</style><section id="map">'))
        self.assertNotIn("old()", page)
        self.assertNotIn("<title>t</title>", page)
        uri = data_uri("image/png", PNG)
        self.assertIn(f'<img src="{uri}" alt="p">', found[1])
        self.assertIn(uri, (self.case / "explanation_inlined.html").read_text())
        self.assertIn('<ul class="c-notes"><li class="note">Text limit: 3 words', page)

    def test_scoped_embedding(self):
        self.full_case()
        page = self.build("scoped")
        self.assertIn('<div class="expl pjl-expl"><style>.pjl-expl{color:red}</style><section', page)
        self.assertNotIn("<template", page)

    def test_media_that_stay_out_are_named(self):
        self.write({"a.png": b"123456", "b.mp4": b"123", "notes.txt": "x", "c.jpg": b"1" * 90, "../secret.png": b"s"})
        page = (
            '<img src="a.png?v=1"><video poster="b.mp4" src="b.mp4"></video><video poster="a.png"></video><img src="notes.txt">'
            '<img src="../secret.png"><img src="https://e.org/x.png">'
            '<img src=""><img poster="a.png" src="no.png"><img src="c.jpg">'
        )
        with mock.patch.object(card, "MAXEXPLIMG", 50):
            doc, notes = card.inline_media(self.case, page, card.Budget(1000))
        self.assertEqual(doc.count(data_uri("image/png", b"123456")), 2)
        self.assertEqual(doc.count(data_uri("video/mp4", b"123")), 1)
        for kept in ('poster="b.mp4"', 'src="https://e.org/x.png"', 'src=""', 'poster="a.png" src="no.png"', "../secret.png"):
            self.assertIn(kept, doc)
        self.assertEqual([n.split(" (")[0] for n in notes], ["b.mp4", "notes.txt", "../secret.png", "no.png", "c.jpg"])
        self.assertIn("MB > ", notes[-1])
        doc, notes = card.inline_media(self.case, '<img src="a.png">', card.Budget(1))
        self.assertEqual((doc, notes), ('<img src="a.png">', ["a.png (card size limit reached)"]))
        self.assertIn("Media not embedded: no.png (not found", self.embedded('<img src="no.png">')[1])

    def test_forbidden_parts_are_reported_and_do_not_run(self):
        html, notes = self.embedded(
            '<script>alert(1)</script><p onclick="x()" onfocus=y()>a</p>'
            '<img src="https://e.org/a.png"><svg><use href="#a"/></svg>'
            '</template><a href="javascript:x()">b</a>'
        )
        for text in (
            "contains 1 &lt;script&gt; element(s)",
            "event-handler attributes in the explanation: onclick, onfocus",
            "external src in the explanation (network use is not allowed): https://e.org/a.png",
            "uses &lt;marker&gt;, url(#id) or &lt;use&gt;",
            "contains &lt;/template&gt;",
            "section ids missing from the explanation: map, roadmap",
        ):
            self.assertIn(text, notes)
        for gone in ("alert(1)", "onclick", "onfocus", "javascript:"):
            self.assertNotIn(gone, html)

    def test_a_handler_without_a_value_does_not_hang(self):
        def late(*_):
            raise TimeoutError("defang() does not end")

        before = signal.signal(signal.SIGALRM, late)
        self.addCleanup(signal.signal, signal.SIGALRM, before)
        signal.alarm(5)
        self.addCleanup(signal.alarm, 0)
        self.assertEqual(card.defang('<p onclick=>a</p><p id="b" onclick= onfocus=>b</p>'), '<p>a</p><p id="b">b</p>')

    def test_text_limit(self):
        limit = card.text_limit
        self.assertEqual(limit("<p>One two. Three four! Five</p>"), (5, 3))
        self.assertEqual(limit("<p>See Fig. 2 and eq. A here.</p>"), (7, 1))  # abbreviations end no sentence
        self.assertEqual(limit("<p>A b.</p><p>C d.</p><figure><p>not counted</p></figure><p>E f.</p>"), (6, 2))
        self.assertEqual(limit("<p>A b.<p>C d.</p><ul><li>E<li>F</ul>"), (6, 4))  # unclosed paragraphs and items
        self.assertEqual(
            limit('<div id="map"><p>no</p></div><p class="claim">no</p><details><p>no</p></details><p>yes</p>'), (1, 1)
        )
        self.assertEqual(limit("<p>a <math><mi>q</mi></math> b<br>c</p>"), (4, 1))  # inline mathematics is one word
        self.assertEqual(limit('<p>A.</p><math display="block"><mi>q</mi></math><p>B.</p><img src="x"><p>C.</p></b>'), (3, 1))
        self.assertEqual(limit("<p>never closed"), (2, 1))
        long = "<p>" + "Go on. " * 501 + "</p>"
        self.assertEqual(card.check_explanation(long)[2], True)
        self.assertIn('<li class="bad">Text limit: 1002 words', self.embedded(long)[1])


class ScopedCss(unittest.TestCase):
    def test_selectors(self):
        for css, want in (
            (":root{--a:1}", ".pjl-expl{--a:1}"),
            ("html body > p, h1{x:y}", ".pjl-expl > p,.pjl-expl h1{x:y}"),
            ("body, :host(.a), html{x:y}", ".pjl-expl{x:y}"),  # the same selector once
            ("body-part a{x:y}", ".pjl-expl body-part a{x:y}"),
            (":is(a, b) i{x:y}", ".pjl-expl :is(a, b) i{x:y}"),
            ("/* a{} */p{x:y}", ".pjl-expl p{x:y}"),
            ("@media (width>1px){p{x:y}}", "@media (width>1px){.pjl-expl p{x:y}}"),
            ("@font-face{font-family:F}", "@font-face{font-family:F}"),
            ("p{x:y} trailing", ".pjl-expl p{x:y} trailing"),
        ):
            self.assertEqual(card.scope_css(css), want)

    def test_animation_names(self):
        css = "@keyframes spin{to{x:y}}p{animation:spin 1s;color:spin}q{animation-name:other}"
        self.assertEqual(
            card.scope_css(css),
            "@keyframes pjl-spin{to{x:y}}.pjl-expl p{animation:pjl-spin 1s;color:spin}.pjl-expl q{animation-name:other}",
        )


class Diff(Folder):
    def test_coloured_lines(self):
        self.write({"d.diff": DIFF})
        html = card.diff_block(self.case / "d.diff", "d.diff")
        self.assertIn('<h3 class="c-h3"><code class="c-code">a/b.py</code></h3>', html)
        self.assertEqual(
            re.findall(r'<span class="dl (\w)">(.*?)</span>', html),
            [
                ("h", "@@ -1,2 +1,2 @@"),
                ("n", " keep &lt;this&gt;"),
                ("d", "-friction = 0.1"),
                ("a", "+friction = 1"),
                ("d", "--- a removed line that looks like a header"),
            ],
        )
        self.assertEqual((html.count("<pre"), html.count("</pre>")), (1, 1))

    def test_long_and_empty_files(self):
        self.write({"long.diff": "+x\n" * 250, "empty.diff": ""})
        html = card.diff_block(self.case / "long.diff", "long.diff")
        self.assertEqual(html.count("<span"), 200)
        self.assertIn("50 more diff lines are not shown (first 200 of 250); see long.diff.", html)
        self.assertIn("empty.diff is empty", card.diff_block(self.case / "empty.diff", "empty.diff"))


class FixCard(Folder):
    def setUp(self):
        super().setUp()
        self.fix = self.root / "fixes" / "s-F01"
        self.fix.mkdir(parents=True)

    def build_fix(self):
        with contextlib.redirect_stdout(io.StringIO()):
            card.fix_card(self.fix)
        return (self.fix / "send_card.html").read_text()

    def test_approved_fix(self):
        self.full_case()
        self.write(
            {
                "fix.md": "## level\nmodel defaults\n## generality\nall scenes\n## cost\n1 % <ok>\n## pr_text\nFix friction\n",
                "fix_review.md": "## answers\n| F1 | yes | all |\n| F2 | no | slow |\n## outcome\napprove\n",
                "fix.diff": DIFF,
                "evidence/key.mp4": b"fixed",
            },
            self.fix,
        )
        page = self.build_fix()
        for part in (
            "s-F01 &middot; case s-R01 &middot; Sim",
            "The cube &lt;slips&gt;",
            data_uri("video/mp4", b"fixed"),
            "+friction = 1",
            "<p>model defaults</p>",
            "1 % &lt;ok&gt;",
            "<p>all scenes</p>",
            "Fix friction",
            "The cube slips.",
            "SEND s-F01",
            '<li class="c-li good"><b>F1 general: yes</b> all</li>',
            '<li class="c-li bad"><b>F2 cost: no</b> slow</li>',
            '<li class="c-li na"><b>F5 balance: missing</b>',
        ):
            self.assertIn(part, page)
        self.assertNotIn("has not approved", page)

    def test_without_approval_the_card_warns(self):
        (self.root / "cases").rename(self.root / "moved")
        page = self.build_fix()
        self.assertIn("has not approved this fix (outcome: missing). It must not be sent.", page)
        for part in ("case directory missing", "fix.diff in the fix directory missing", "video missing: evidence/key.mp4"):
            self.assertIn(part, page)
        self.write({"fix_review.md": "## outcome\nreturn\n"}, self.fix)
        self.assertIn("(outcome: return)", self.build_fix())

    def test_a_card_over_the_limit_fails(self):
        with mock.patch.object(card, "HARD_LIMIT", 100), self.assertRaisesRegex(SystemExit, "over the 16 MB limit"):
            self.build_fix()


class CommandLine(Folder):
    def run_card(self, *args):
        return subprocess.run([sys.executable, str(FW / "card.py"), *map(str, args)], text=True, capture_output=True)

    def test_builds_the_card(self):
        self.full_case()
        r = self.run_card(self.case, "--embed", "scoped")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertEqual(r.stdout, f"{self.case / 'card.html'} 0.0 MB (embed: scoped)\n")

    def test_wrong_arguments(self):
        for args, code, text in (
            ([], 2, "give a case directory, or --fix FIXDIR"),
            ([self.root / "none"], 1, "none is not a directory"),
            (["--fix", self.root / "none"], 1, "none is not a directory"),
        ):
            r = self.run_card(*args)
            self.assertEqual(r.returncode, code)
            self.assertIn(text, r.stderr)


if __name__ == "__main__":
    unittest.main()

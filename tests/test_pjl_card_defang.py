"""Regression tests for card.py defang and shadow embedding (issue #86)."""

import importlib.util
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("pjl_card_under_test", FW / "card.py")
card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, attrs))


class CardDefang(unittest.TestCase):
    def test_slash_separated_and_normal_event_handlers(self):
        got = card.defang('<img src="x"/onerror="window.__pjl_pwn = 1" alt="ok">')
        self.assertNotIn("onerror", got)
        self.assertIn('src="x"', got)
        self.assertIn('alt="ok"', got)

        got = card.defang('<img src="x"onerror="window.__pjl_pwn = 1" alt="ok">')
        self.assertNotIn("onerror", got)
        self.assertIn('src="x"', got)
        self.assertIn('alt="ok"', got)

        got = card.defang('<p onclick="x()" onmouseover=y>a</p>')
        self.assertNotIn("onclick", got)
        self.assertNotIn("onmouseover", got)
        self.assertIn("<p>a</p>", got)

    def test_multiple_handlers_with_slash(self):
        got = card.defang('<p onclick="x()"/onmouseover="y()">a</p>')
        self.assertNotIn("onclick", got)
        self.assertNotIn("onmouseover", got)
        self.assertIn("<p>a</p>", got)

        got = card.defang('<p onclick="x()"onmouseover="y()">a</p>')
        self.assertNotIn("onclick", got)
        self.assertNotIn("onmouseover", got)
        self.assertIn("<p>a</p>", got)

    def test_ordinary_markup_is_kept(self):
        for text in (
            '<a href="https://x.org/online=1">t</a>',
            '<a href="#map" title="a &gt; b">t</a>',
            "<p>a &lt; b &amp; c</p>",
            '<img src="data:image/png;base64,AA==" alt="x">',
            '<svg viewbox="0 0 1 1"><path d="M0 0"/><animate attributename="cx" values="0;1" dur="2s"/></svg>',
            '<video src="evidence/key.mp4" controls muted></video>',
            '<a href="notes/a:b.html">t</a>',
        ):
            self.assertEqual(card.defang(text), text)

    def test_nothing_that_runs_is_kept(self):
        for text in (
            '<img alt=">" src=x onerror=a()>',
            "<img alt='>' src=x onerror=a()>",
            "<svg/onload=a()>",
            '<a href="java&#115;cript:a()">t</a>',
            '<a href=" java\tscript:a()">t</a>',
            '<a href="JaVaScRiPt&colon;a()">t</a>',
            '<a href="vbscript:a()">t</a>',
            '<a href="data:text/html,a()">t</a>',
            '<svg><a xlink:href="javascript:a()">t</a></svg>',
            '<svg><a><set attributeName="href" to="javascript:a()"/>t</a></svg>',
            '<svg><set attributeName="onclick" to="a()"/></svg>',
            '<button formaction="javascript:a()">t</button>',
            '<object data="x" title=">"><p>a()</p></object>',
            "<scr<script>x</script>ipt>",
            "<title><img src=x onerror=a()></title>",
            "<math><mtext><style><img src=x onerror=a()></style></mtext></math>",
        ):
            with self.subTest(text=text):
                got = card.defang(text)
                tags = Tags()
                tags.feed(got)
                for tag, attrs in tags.found:
                    self.assertNotIn(tag, ("script", "object", "button", "style", "set"))
                    for name, value in attrs:
                        self.assertFalse(name.startswith("on"), got)
                        self.assertNotRegex("".join((value or "").split()).lower(), r"^(java|vb)script:|^data:text")
                self.assertEqual(card.defang(got), got)  # nothing new appears when it is read again

    def test_unclosed_element_does_not_take_the_page_with_it(self):
        self.assertIn("<p>rest</p>", card.defang("<form><p>rest</p>"))
        self.assertIn("<p>rest</p>", card.defang("<iframe src='a'></iframe><object><p>rest</p>"))

    def test_style_attributes_do_not_run(self):
        styles, body = card.split_doc(
            '<style onload="a()" media="print">p{color:red}</style><style title=">" onload=a()>b{}</style><p>x</p>'
        )
        self.assertEqual(styles[0], '<style media="print">p{color:red}</style>')
        self.assertTrue(styles[1].startswith("<style>"))
        self.assertEqual(body, "<p>x</p>")

    def test_what_is_left_out_is_reported(self):
        notes = " ".join(
            card.check_explanation(
                '<img alt=">" src=x onerror=a()><a href="java&#115;cript:a()">t</a><blink>x</blink><p srcset="a">y</p>'
            )[0]
        )
        for text in ("onerror", "javascript:", "&lt;blink&gt;", "srcset"):
            self.assertIn(text, notes)
        notes = " ".join(
            card.check_explanation(
                '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title><style>p{}</style>'
                '</head><body><a href="https://x.org/online=1">t</a></body></html>'
            )[0]
        )
        self.assertNotIn("event-handler", notes)
        self.assertNotIn("left out", notes)

    def test_published_explanations_are_unchanged(self):
        pages = sorted((FW.parent.parent / "contributions").glob("*/*/*/cases/*/explanation.html"))
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page=str(page)):
                cleaner = card.Sanitizer()
                cleaner.run(page.read_text(encoding="utf-8"))
                self.assertEqual(cleaner.removed, set())

    def test_shadow_embedding_escapes_closing_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            case.mkdir()
            (case / "explanation.html").write_text(
                '<!doctype html><html><body><p id="map">ok</p></template><p>still inside the shadow root</p></body></html>',
                encoding="utf-8",
            )
            card.main(case, embed="shadow")
            doc = (case / "card.html").read_text(encoding="utf-8")
            self.assertEqual(doc.count("</template"), 1)
            self.assertIn("it would break the embedding", doc)


if __name__ == "__main__":
    unittest.main()

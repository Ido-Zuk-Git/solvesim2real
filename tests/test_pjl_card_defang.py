"""Regression tests for card.py defang and shadow embedding (issue #86)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("pjl_card_under_test", FW / "card.py")
card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card)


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

    def test_shadow_embedding_escapes_closing_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            case.mkdir()
            (case / "explanation.html").write_text(
                "<!doctype html><html><body><p id=\"map\">ok</p></template>"
                "<p>still inside the shadow root</p></body></html>", encoding="utf-8")
            card.main(case, embed="shadow")
            doc = (case / "card.html").read_text(encoding="utf-8")
            self.assertEqual(doc.count("</template"), 1)
            self.assertIn("&lt;/template", doc)
            self.assertIn("it would break the embedding", doc)


if __name__ == "__main__":
    unittest.main()

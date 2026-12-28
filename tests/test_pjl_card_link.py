"""Regression tests for external <link> handling in card.py (issue #105)."""

import importlib.util
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("pjl_card_under_test", FW / "card.py")
card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card)


class CardExternalLink(unittest.TestCase):
    def test_defang_removes_link(self):
        got = card.defang('<link rel="stylesheet" href="https://example.com/x.css"><p>ok</p>')
        self.assertNotIn("<link", got.lower())
        self.assertNotIn("example.com", got)
        self.assertIn("<p>ok</p>", got)

    def test_check_explanation_reports_external_link(self):
        doc = '<p id="map">x</p><link rel="stylesheet" href="https://example.com/x.css">'
        notes, _, _ = card.check_explanation(doc)
        joined = "\n".join(notes).lower()
        self.assertIn("external", joined)
        self.assertIn("link", joined)
        self.assertIn("example.com", joined)

    def test_unquoted_external_resources_are_reported(self):
        for doc in (
            '<p id="map">x</p><link rel=stylesheet href=https://example.com/x.css>',
            '<p id="map">x</p><img src=https://example.com/a.png>',
        ):
            notes, _, _ = card.check_explanation(doc)
            joined = "\n".join(notes).lower()
            self.assertIn("external", joined)
            self.assertIn("example.com", joined)

    def test_ordinary_anchor_is_not_flagged(self):
        doc = '<p id="map"><a href="https://example.com/page">source</a></p>'
        notes, _, _ = card.check_explanation(doc)
        joined = "\n".join(notes).lower()
        self.assertNotIn("external", joined)
        self.assertNotIn("example.com", joined)


if __name__ == "__main__":
    unittest.main()

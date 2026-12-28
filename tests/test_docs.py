"""The links inside the repository's own texts lead somewhere: the file exists, and so does the heading."""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")


def anchors(text: str) -> set[str]:
    """The anchors GitHub gives the headings of a Markdown text."""
    out: dict[str, int] = {}
    for title in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*#*$", re.sub(r"(?ms)^```.*?^```", "", text)):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", plain.replace("`", "")).strip().lower().replace(" ", "-")
        out[slug] = out.get(slug, -1) + 1
    return {slug if i == 0 else f"{slug}-{i}" for slug, n in out.items() for i in range(n + 1)}


class Links(unittest.TestCase):
    def test_links_inside_the_repository(self):
        files = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, text=True, capture_output=True, check=True).stdout.split(
            "\n"
        )
        texts = [ROOT / f for f in files if f and not f.startswith("contributions/")] + [ROOT / "contributions/README.md"]
        self.assertGreater(len(texts), 10)
        for source in texts:
            for target in LINK.findall(re.sub(r"(?ms)^```.*?^```|`[^`\n]*`", "", source.read_text(encoding="utf-8"))):
                if re.match(r"[a-z]+:|<", target):  # another site, or a placeholder
                    continue
                path, _, anchor = target.partition("#")
                f = (source.parent / path).resolve() if path else source
                with self.subTest(source=str(source.relative_to(ROOT)), target=target):
                    self.assertTrue(f.exists())
                    if anchor and f.suffix == ".md":
                        self.assertIn(anchor, anchors(f.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()

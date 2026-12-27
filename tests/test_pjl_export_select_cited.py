"""Regression checks for export.py select_cited(): same citations and dedup as before, without quadratic rescanning."""
import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export = load("pjl_export_select_under_test", FW / "export.py")


def baseline_select_cited(sources: dict, left_out) -> list[str]:
    """The original select_cited(), kept as the reference behaviour."""
    import fnmatch
    import hashlib
    CORE = export.CORE
    CITING = export.CITING
    by_dir = {}
    for rel in sources:
        kind, name, inner = rel.split("/", 2)
        by_dir.setdefault((kind, name), []).append(inner)
    keep = {rel for rel in sources if not left_out(rel)
            and rel.split("/", 2)[2] in CORE.get(rel.split("/", 1)[0], ())}
    explicit, todo = set(keep), list(keep)
    while todo:
        rel = todo.pop()
        if not rel.endswith(CITING):
            continue
        text = sources[rel].read_text(encoding="utf-8", errors="replace")
        globs = re.findall(r"[\w$./-]*\*[\w*./-]*", text)
        for (kind, name), inners in by_dir.items():
            here = rel.startswith(f"{kind}/{name}/")
            names = {}
            for i in inners:
                names.setdefault(i.rsplit("/", 1)[-1], []).append(i)
            dirs = {i.rsplit("/", 1)[0] for i in inners if "/" in i}
            dirs |= {d.rsplit("/", k)[0] for d in list(dirs) for k in range(1, d.count("/") + 1)}
            pre = "" if here else re.escape(name) + "/"
            for inner in inners:
                full = f"{kind}/{name}/{inner}"
                if full in keep or left_out(full):
                    continue
                base = inner.rsplit("/", 1)[-1]
                how = None
                if re.search(r"(?<![\w.-])(?:[\w$.-]+/)*" + pre + re.escape(inner) + r"(?![\w-])", text) or \
                        (here and len(names[base]) == 1 and re.search(r"(?<![\w.-])" + re.escape(base) + r"(?![\w-])", text)):
                    how = "explicit"
                elif any(re.search(r"(?<![\w.-])(?:[\w$.-]+/)*" + pre + re.escape(d) + ("/?" if "/" in d else "/")
                                   + r"""(?=$|[\s`'")\],;:]|\.(?:\s|$))""", text, re.M)
                         for d in dirs if inner.startswith(d + "/")) or \
                        any(fnmatch.fnmatch(inner, re.sub(r"^.*?(?=evidence/|scripts/)", "", g.split(name + "/", 1)[-1]))
                            for g in globs if "/" in g and (here or name + "/" in g)):
                    how = "folder"
                if how:
                    keep.add(full)
                    todo.append(full)
                    if how == "explicit":
                        explicit.add(full)
    digest = {}
    for rel in sorted(explicit):
        digest.setdefault(hashlib.sha256(sources[rel].read_bytes()).hexdigest(), rel)
    out = []
    for rel in sorted(keep):
        h = hashlib.sha256(sources[rel].read_bytes()).hexdigest()
        if rel not in explicit and h in digest:
            continue
        digest.setdefault(h, rel)
        out.append(rel)
    return out


class SelectCited(unittest.TestCase):
    def make_sources(self, root: Path):
        files = {
            "cases/c-R01/case.md": (
                "# Case\n"
                "Data: evidence/data.json and unique.txt.\n"
                "Shared name: same.txt should not match.\n"
                "Traces: evidence/traces/.\n"
                "Probes: `evidence/probes/s*_*.json`.\n"
                "Copies: evidence/copies/.\n"
                "Duplicate folder: evidence/dups/.\n"
                "Line end folder: evidence/line/\n"
                "Cross folder: pjl/fixes/c-F01/evidence/fix_extra.txt.\n"
                "Omitted: evidence/omit/secret.txt.\n"
            ),
            "cases/c-R01/unique.txt": "unique",
            "cases/c-R01/dup1/same.txt": "dup one",
            "cases/c-R01/dup2/same.txt": "dup two",
            "cases/c-R01/evidence/data.json": '{"v": 1}',
            "cases/c-R01/evidence/traces/t1.json": "trace1",
            "cases/c-R01/evidence/traces/deep/t2.json": "trace2",
            "cases/c-R01/evidence/copies/copy.json": '{"v": 1}',
            "cases/c-R01/evidence/dups/a.json": "identical",
            "cases/c-R01/evidence/dups/z.json": "identical",
            "cases/c-R01/evidence/line/line.txt": "line end folder",
            "cases/c-R01/evidence/probes/s1_a.json": "probe",
            "cases/c-R01/evidence/probes/other.json": "probe other",
            "cases/c-R01/evidence/notcited.txt": "never cited",
            "cases/c-R01/evidence/omit/secret.txt": "secret",
            "fixes/c-F01/fix.md": (
                "Transitive: evidence/transitive.txt\n"
                "Glob: evidence/g*/g*.txt\n"
            ),
            "fixes/c-F01/evidence/transitive.txt": "transitive",
            "fixes/c-F01/evidence/fix_extra.txt": "extra",
            "fixes/c-F01/evidence/g1/g1a.txt": "glob one",
            "fixes/c-F01/evidence/g1/other.txt": "glob other",
        }
        sources = {}
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            sources[rel] = p
        return sources

    def test_selection_matches_baseline_on_representative_set(self):
        with tempfile.TemporaryDirectory() as t:
            sources = self.make_sources(Path(t))
            left_out = lambda rel: "/omit/" in rel
            got = export.select_cited(sources, left_out)
            expected = baseline_select_cited(sources, left_out)
        self.assertEqual(got, expected)
        self.assertEqual(got, sorted([
            "cases/c-R01/case.md",
            "cases/c-R01/unique.txt",
            "cases/c-R01/evidence/data.json",
            "cases/c-R01/evidence/traces/t1.json",
            "cases/c-R01/evidence/traces/deep/t2.json",
            "cases/c-R01/evidence/dups/a.json",
            "cases/c-R01/evidence/line/line.txt",
            "cases/c-R01/evidence/probes/s1_a.json",
            "fixes/c-F01/fix.md",
            "fixes/c-F01/evidence/transitive.txt",
            "fixes/c-F01/evidence/g1/g1a.txt",
            "fixes/c-F01/evidence/fix_extra.txt",
        ]))
        self.assertNotIn("cases/c-R01/evidence/copies/copy.json", got)
        self.assertNotIn("cases/c-R01/evidence/dups/z.json", got)
        self.assertNotIn("cases/c-R01/evidence/omit/secret.txt", got)
        self.assertNotIn("cases/c-R01/dup1/same.txt", got)
        self.assertNotIn("cases/c-R01/dup2/same.txt", got)
        self.assertNotIn("cases/c-R01/evidence/probes/other.json", got)
        self.assertNotIn("cases/c-R01/evidence/notcited.txt", got)

    def test_omitted_citing_file_is_not_followed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            files = {
                "cases/c-R01/case.md": "See private/notes.md.\n",
                "cases/c-R01/private/notes.md": "See evidence/hidden.txt.\n",
                "cases/c-R01/evidence/hidden.txt": "hidden",
            }
            sources = {}
            for rel, text in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
                sources[rel] = p
            left_out = lambda rel: rel.startswith("cases/c-R01/private/")
            got = export.select_cited(sources, left_out)
            expected = baseline_select_cited(sources, left_out)
        self.assertEqual(got, expected)
        self.assertEqual(got, ["cases/c-R01/case.md"])


if __name__ == "__main__":
    unittest.main()

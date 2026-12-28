"""Regression tests for suite.py checkout: export tree content without a per-tree .git."""

import contextlib
import importlib.util
import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


suite = load("pjl_suite_archive_under_test", FW / "suite.py")


class SuiteArchiveCheckout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "tester")
        self.git("config", "user.email", "tester@example.com")
        self.git("config", "core.filemode", "true")

        (self.repo / "plain.txt").write_text("one\n")
        (self.repo / "gone.txt").write_text("gone\n")
        bin_dir = self.repo / "bin"
        bin_dir.mkdir()
        script = bin_dir / "run.sh"
        script.write_text("#!/bin/sh\necho one\n")
        script.chmod(0o755)
        (self.repo / "link").symlink_to("plain.txt")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        self.c1 = self.rev("HEAD")

        (self.repo / "plain.txt").write_text("two\n")
        (self.repo / "gone.txt").unlink()
        (self.repo / "new.txt").write_text("new\n")
        script.write_text("#!/bin/sh\necho two\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "two")
        self.c2 = self.rev("HEAD")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, text=True, capture_output=True).stdout.strip()

    def rev(self, spec):
        return self.git("rev-parse", spec)

    def test_export_without_git_preserves_files_exec_and_symlink(self):
        cache = self.root / "cache"
        with mock.patch.object(suite, "CACHE", cache):
            tree, folder = suite.checkout(self.repo, self.c1)
            self.assertEqual(tree, self.rev(self.c1 + "^{tree}"))
            self.assertEqual(folder, cache / "trees" / tree[:16])
            self.assertEqual((folder / "plain.txt").read_text(), "one\n")
            self.assertEqual((folder / "gone.txt").read_text(), "gone\n")
            self.assertTrue((folder / "bin/run.sh").stat().st_mode & 0o111)
            self.assertEqual((folder / "bin/run.sh").read_text(), "#!/bin/sh\necho one\n")
            self.assertTrue((folder / "link").is_symlink())
            self.assertEqual(str((folder / "link").readlink()), "plain.txt")
            self.assertFalse((folder / ".git").exists())
            self.assertEqual([p for p in folder.rglob("*") if p.name == ".git"], [])

            # a second call reuses the folder
            (folder / "marker").write_text("kept\n")
            tree_again, folder_again = suite.checkout(self.repo, self.c1)
            self.assertEqual((tree_again, folder_again), (tree, folder))
            self.assertEqual((folder_again / "marker").read_text(), "kept\n")

            # a second commit gets its own folder and content
            tree2, folder2 = suite.checkout(self.repo, self.c2)
            self.assertEqual(tree2, self.rev(self.c2 + "^{tree}"))
            self.assertNotEqual(folder2, folder)
            self.assertEqual((folder2 / "plain.txt").read_text(), "two\n")
            self.assertFalse((folder2 / "gone.txt").exists())
            self.assertEqual((folder2 / "new.txt").read_text(), "new\n")
            self.assertFalse((folder2 / ".git").exists())

    def test_export_attributes_do_not_change_the_content(self):
        (self.repo / ".gitattributes").write_text("tests export-ignore\nversion.txt export-subst\n")
        (self.repo / "tests").mkdir()
        (self.repo / "tests/test_a.py").write_text("def test_a(): pass\n")
        (self.repo / "version.txt").write_text("$Format:%H$\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "attributes")
        with mock.patch.object(suite, "CACHE", self.root / "cache"):
            _, folder = suite.checkout(self.repo, "HEAD")
        self.assertEqual((folder / "tests/test_a.py").read_text(), "def test_a(): pass\n")
        self.assertEqual((folder / "version.txt").read_text(), "$Format:%H$\n")
        self.assertFalse((folder / ".git").exists())

    def test_repo_state_and_subfolder_play_no_part(self):
        (self.repo / "plain.txt").write_text("not committed\n")
        (self.repo / "new.txt").write_text("staged\n")
        self.git("add", "new.txt")
        before = self.git("status", "--porcelain")
        with mock.patch.object(suite, "CACHE", self.root / "cache"):
            _, folder = suite.checkout(self.repo / "bin", self.c2)  # --repo may be a folder inside the clone
        self.assertEqual((folder / "plain.txt").read_text(), "two\n")
        self.assertEqual((folder / "new.txt").read_text(), "new\n")
        self.assertTrue((folder / "bin/run.sh").is_file())
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_existing_folder_is_reused_without_leftovers(self):
        cache = self.root / "cache"
        tree = self.rev(self.c2 + "^{tree}")
        target = cache / "trees" / tree[:16]
        target.mkdir(parents=True)
        (target / "sentinel").write_text("x\n")
        with mock.patch.object(suite, "CACHE", cache):
            tree_got, folder = suite.checkout(self.repo, self.c2)
        self.assertEqual((tree_got, folder), (tree, target))
        self.assertEqual((folder / "sentinel").read_text(), "x\n")
        self.assertEqual(list((cache / "trees").glob("new-*")), [])

    def test_race_when_target_appears_during_rename(self):
        cache = self.root / "cache"
        real_rename = Path.rename

        def racing_rename(self_path, target):
            if self_path.name.startswith("new-"):
                shutil.copytree(self_path, target, symlinks=True)
                raise OSError("target appeared")
            return real_rename(self_path, target)

        with mock.patch.object(suite, "CACHE", cache), mock.patch.object(Path, "rename", racing_rename):
            tree, folder = suite.checkout(self.repo, self.c1)
        self.assertEqual((folder / "plain.txt").read_text(), "one\n")
        self.assertEqual(folder, cache / "trees" / tree[:16])
        self.assertEqual(list((cache / "trees").glob("new-*")), [])

    def test_unusable_commit_or_cache_is_an_error_without_leftovers(self):
        dest = self.root / "dest"
        dest.mkdir()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            suite.export_tree(self.repo, "0" * 40, dest)
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("git read-tree", err.getvalue())
        cache = self.root / "cache"
        with (
            mock.patch.object(suite, "CACHE", cache),
            mock.patch.object(Path, "rename", side_effect=OSError("disk full")),
            self.assertRaisesRegex(OSError, "disk full"),  # nobody else made the folder: do not go on without it
        ):
            suite.checkout(self.repo, self.c1)
        self.assertEqual(list((cache / "trees").iterdir()), [])

    def test_failure_cleans_up_tmp(self):
        cache = self.root / "cache"
        with (
            mock.patch.object(suite, "CACHE", cache),
            mock.patch.object(suite, "export_tree", side_effect=RuntimeError("boom")),
            self.assertRaises(RuntimeError),
        ):
            suite.checkout(self.repo, self.c1)
        self.assertEqual(list((cache / "trees").glob("new-*")), [])
        if (cache / "trees").is_dir():
            self.assertEqual([p for p in (cache / "trees").iterdir() if p.name.startswith("new-")], [])


if __name__ == "__main__":
    unittest.main()

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

from guard import (
    create_snapshot,
    diff_snapshot,
    install_hook,
    list_snapshots,
    restore_file,
    restore_snapshot,
    should_block_commit,
)


class SnapshotTests(unittest.TestCase):
    def test_snapshot_copies_project_file(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "src"))
            with open(os.path.join(root, "src", "a.py"), "w", encoding="utf-8") as f:
                f.write("print('hello')\n")

            path = create_snapshot(root, "20260101-120000")

            copied = os.path.join(path, "src", "a.py")
            self.assertTrue(os.path.exists(copied))
            with open(copied, encoding="utf-8") as f:
                self.assertEqual(f.read(), "print('hello')\n")

    def test_restore_restores_original_file_content(self):
        with tempfile.TemporaryDirectory() as root:
            target = os.path.join(root, "a.py")
            with open(target, "w", encoding="utf-8") as f:
                f.write("original\n")
            create_snapshot(root, "20260101-120000")
            with open(target, "w", encoding="utf-8") as f:
                f.write("broken\n")

            restore_snapshot(root, "20260101-120000")

            with open(target, encoding="utf-8") as f:
                self.assertEqual(f.read(), "original\n")


class CommitHookTests(unittest.TestCase):
    def test_blocks_commit_when_over_30_percent_files_deleted(self):
        self.assertTrue(should_block_commit(deleted=4, total=10))

    def test_allows_commit_under_threshold(self):
        self.assertFalse(should_block_commit(deleted=2, total=10))

    def test_allows_commit_when_forced(self):
        self.assertFalse(should_block_commit(deleted=4, total=10, force=True))


class CliTests(unittest.TestCase):
    def test_cli_snap_and_restore_roundtrip(self):
        package = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(package, "guard_cli.py")
        with tempfile.TemporaryDirectory() as root:
            target = os.path.join(root, "a.txt")
            with open(target, "w", encoding="utf-8") as f:
                f.write("safe\n")

            snap = subprocess.run(
                [sys.executable, script, "snap", root],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(snap.returncode, 0)
            stamp = snap.stdout.strip().splitlines()[-1]

            with open(target, "w", encoding="utf-8") as f:
                f.write("wiped\n")
            restore = subprocess.run(
                [sys.executable, script, "restore", root, stamp],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(restore.returncode, 0)
            with open(target, encoding="utf-8") as f:
                self.assertEqual(f.read(), "safe\n")


class HookInstallTests(unittest.TestCase):
    def test_install_hook_creates_executable_pre_commit_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = install_hook(root)

            self.assertEqual(path, os.path.join(root, ".git", "hooks", "pre-commit"))
            self.assertTrue(os.path.isfile(path))
            if os.name != "nt":
                self.assertTrue(os.stat(path).st_mode & 0o111)


class HookCheckTests(unittest.TestCase):
    def test_hook_blocks_deletions_above_threshold(self):
        package = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(package, "hook_check.py")
        env = dict(os.environ, GUARD_DELETED="4", GUARD_TOTAL="10")
        env.pop("GUARD_FORCE", None)

        result = subprocess.run(
            [sys.executable, script], capture_output=True, text=True,
            check=False, env=env,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("blocked", result.stdout.lower())

    def test_hook_allows_deletions_when_forced(self):
        package = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(package, "hook_check.py")
        env = dict(os.environ, GUARD_DELETED="4", GUARD_TOTAL="10", GUARD_FORCE="1")

        result = subprocess.run(
            [sys.executable, script], capture_output=True, text=True,
            check=False, env=env,
        )

        self.assertEqual(result.returncode, 0)


class ManifestTests(unittest.TestCase):
    def test_snapshot_writes_manifest_with_sha256(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "a.py"), "w", encoding="utf-8") as f:
                f.write("print('hello')\n")

            create_snapshot(root, "20260101-120000")

            manifest_path = os.path.join(root, ".guard", "manifests", "20260101-120000.json")
            self.assertTrue(os.path.isfile(manifest_path))
            with open(manifest_path, encoding="utf-8") as f:
                manifest = json.load(f)
            with open(os.path.join(root, "a.py"), "rb") as f:
                expected = hashlib.sha256(f.read()).hexdigest()
            self.assertEqual(manifest["files"]["a.py"], expected)

    def test_list_snapshots_returns_stamps_sorted(self):
        with tempfile.TemporaryDirectory() as root:
            create_snapshot(root, "20260101-120000")
            create_snapshot(root, "20260102-120000")

            self.assertEqual(list_snapshots(root), ["20260101-120000", "20260102-120000"])


class DiffTests(unittest.TestCase):
    def test_diff_reports_modified_added_and_deleted(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "keep.py"), "w", encoding="utf-8") as f:
                f.write("keep\n")
            with open(os.path.join(root, "gone.py"), "w", encoding="utf-8") as f:
                f.write("gone\n")
            create_snapshot(root, "20260101-120000")

            with open(os.path.join(root, "keep.py"), "w", encoding="utf-8") as f:
                f.write("changed\n")
            os.remove(os.path.join(root, "gone.py"))
            with open(os.path.join(root, "new.py"), "w", encoding="utf-8") as f:
                f.write("new\n")

            diff = diff_snapshot(root, "20260101-120000")

            self.assertEqual(diff["modified"], ["keep.py"])
            self.assertEqual(diff["deleted"], ["gone.py"])
            self.assertEqual(diff["added"], ["new.py"])

    def test_diff_is_empty_when_nothing_changed(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "a.py"), "w", encoding="utf-8") as f:
                f.write("same\n")
            create_snapshot(root, "20260101-120000")

            diff = diff_snapshot(root, "20260101-120000")

            self.assertEqual(diff, {"modified": [], "deleted": [], "added": []})


class SingleFileRestoreTests(unittest.TestCase):
    def test_restore_file_restores_only_the_requested_path(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ("one.txt", "two.txt"):
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write(f"original {name}\n")
            create_snapshot(root, "20260101-120000")

            for name in ("one.txt", "two.txt"):
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write(f"broken {name}\n")

            restore_file(root, "20260101-120000", "one.txt")

            with open(os.path.join(root, "one.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "original one.txt\n")
            with open(os.path.join(root, "two.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "broken two.txt\n")

    def test_restore_file_raises_for_missing_path(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "a.txt"), "w", encoding="utf-8") as f:
                f.write("a\n")
            create_snapshot(root, "20260101-120000")

            with self.assertRaises(FileNotFoundError):
                restore_file(root, "20260101-120000", "missing.txt")


class IncludeFilterTests(unittest.TestCase):
    def test_snap_include_copies_only_matching_files(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "keep.py"), "w", encoding="utf-8") as f:
                f.write("keep\n")
            with open(os.path.join(root, "skip.txt"), "w", encoding="utf-8") as f:
                f.write("skip\n")

            path = create_snapshot(root, "20260101-120000", include=["*.py"])

            self.assertTrue(os.path.isfile(os.path.join(path, "keep.py")))
            self.assertFalse(os.path.exists(os.path.join(path, "skip.txt")))


if __name__ == "__main__":
    unittest.main()

import os
import subprocess
import sys
import tempfile
import unittest

from guard import create_snapshot, install_hook, restore_snapshot, should_block_commit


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


if __name__ == "__main__":
    unittest.main()

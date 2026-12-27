"""Exercise the guard against real Git commits without touching the caller's repo."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check_git_size.py"
MIB = 1024**2


class GitSizeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            PYTHONIOENCODING="utf-8",
        )
        self.git("init", "-q")
        self.git("config", "user.email", "tests@example.invalid")
        self.git("config", "user.name", "Local Tests")
        self.git("commit", "--allow-empty", "-qm", "base")

    def git(self, *args):
        return subprocess.check_output(
            ["git", *args], cwd=self.root, env=self.env
        ).strip()

    def check(self, code, *args):
        result = subprocess.run(
            [sys.executable, str(CHECK), "--limit-mib", "1", *args],
            cwd=self.root,
            env=self.env,
            encoding="utf-8",
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def stage(self, size):
        path = self.root / "视频 test.bin"
        path.write_bytes(bytes(size))
        self.git("add", "--", path.name)
        return path

    def test_inclusive_limit(self):
        self.stage(MIB)
        self.check(0, "--staged")
        self.stage(MIB + 1)
        self.assertIn("视频 test.bin", self.check(1, "--staged"))

    def test_index_only(self):
        self.stage(MIB + 1).write_bytes(b"small")
        self.check(1, "--staged")
        self.git("add", ".")
        self.check(0, "--staged")

    def test_deleted_before_tip(self):
        path = self.stage(MIB + 1)
        self.git("commit", "-qm", "add")
        path.unlink()
        self.git("commit", "-qam", "delete")
        self.assertEqual(self.git("diff", "--stat", "HEAD~2", "HEAD"), b"")
        self.assertIn("1048577", self.check(1, "--base", "HEAD~2", "--head", "HEAD"))
        self.check(1, "--all")

    def test_existing_blob_is_not_a_new_upload(self):
        self.stage(MIB + 1)
        self.git("commit", "-qm", "existing")
        self.stage(4)
        self.git("commit", "-qm", "shrink")
        self.assertIn("1 distinct", self.check(0, "--base", "HEAD~"))
        self.check(1, "--all")

    @unittest.skipIf(os.name == "nt", "LF is invalid in Windows filenames")
    def test_history_with_leading_line_break(self):
        self.stage(MIB + 1).rename(self.root / "\nfile")
        self.git("add", "-A")
        self.git("commit", "-qm", "unusual filename")
        self.check(1, "--all")

    def test_missing_base_is_an_error(self):
        self.check(2, "--base", "does-not-exist")

    def test_shallow_clone_is_an_error(self):
        self.git("commit", "--allow-empty", "-qm", "tip")
        self.git("clone", "-q", "--depth=1", self.root.as_uri(), "shallow")
        self.root /= "shallow"
        self.check(2, "--all")


if __name__ == "__main__":
    unittest.main()

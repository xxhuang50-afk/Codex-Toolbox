"""Test the release gate using tiny stand-ins, never uploaded binaries."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

TOOL = Path(__file__).resolve().parents[1] / "tools" / "VideoNotes-Local"
sys.path.insert(0, str(TOOL))
import verify_release as release  # noqa: E402


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.version = release.read_version()
        for target in release.ASSETS:
            self.write_pair(target)

    def write_pair(self, target, extra=None, version=None):
        manifest, installer, portable = release.ASSETS[target]
        windows = target == "Windows"
        base = "" if windows else "VideoNotes Local/"
        resources = (
            "_internal/" if windows else base + "VideoNotes.app/Contents/Resources/"
        )
        exe = (
            "VideoNotes.exe"
            if windows
            else base + "VideoNotes.app/Contents/MacOS/VideoNotes"
        )
        (self.folder / installer).write_bytes(b"synthetic")
        with ZipFile(self.folder / portable, "w") as archive:
            archive.writestr(resources + "VERSION", version or self.version)
            archive.writestr(resources + "requirements-speech.txt", "speech lock")
            archive.writestr(exe, b"dummy")
            for name in ("LICENSE", "THIRD_PARTY_NOTICES.txt", "demo.srt"):
                archive.writestr(base + name, "test")
            if extra:
                archive.writestr(extra, "forbidden")
        lines = []
        for name in (installer, portable):
            digest = hashlib.sha256((self.folder / name).read_bytes()).hexdigest()
            lines.append(f"{digest}  {name}")
        (self.folder / manifest).write_bytes(
            ("\r\n".join(lines) + "\r\n").encode("ascii")
        )

    def test_six_files_and_version(self):
        self.assertEqual(
            release.read_version("videonotes-v" + self.version), self.version
        )
        release.verify_assets(self.folder, self.version)

    def test_bad_version_or_tag(self):
        with self.assertRaises(ValueError):
            release.read_version("videonotes-v" + self.version + "-old")
        with patch.object(release, "ROOT", self.folder):
            for version in ("0.03.0", "0.4", "1.2.65536", "latest"):
                (self.folder / "VERSION").write_text(version, encoding="ascii")
                with self.assertRaises(ValueError):
                    release.read_version()

    def test_missing_platform_and_unexpected_files(self):
        for name in release.ASSETS["Windows"]:
            (self.folder / name).unlink()
        with self.assertRaises(ValueError):
            release.verify_assets(self.folder, self.version)
        release.verify_assets(self.folder, self.version, "macOS")
        (self.folder / "old.dmg").touch()
        with self.assertRaises(ValueError):
            release.verify_assets(self.folder, self.version, "macOS")

    def test_modified_installer(self):
        (self.folder / release.ASSETS["Windows"][1]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            release.verify_assets(self.folder, self.version)

    def test_mismatched_embedded_version(self):
        self.write_pair("macOS", version="stale")
        with self.assertRaisesRegex(ValueError, "version"):
            release.verify_assets(self.folder, self.version)

    def test_private_payload(self):
        self.write_pair("Windows", extra="_internal/models/model.bin")
        with self.assertRaisesRegex(ValueError, "payload"):
            release.verify_assets(self.folder, self.version)

    def test_platforms_share_demo_and_languages(self):
        for name in ("demo.srt", "i18n.py", "test_engine.py"):
            self.assertEqual(
                (TOOL / "Windows" / name).read_bytes(),
                (TOOL / "macOS" / name).read_bytes(),
            )


if __name__ == "__main__":
    unittest.main()

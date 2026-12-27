"""Keep the bilingual catalog, the tool page and the dependency locks aligned."""

import re
import tomllib
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "VideoNotes-Local"
PEAKLAB = ROOT / "tools" / "PeakLab"


class CatalogTests(unittest.TestCase):
    def test_relative_markdown_links(self):
        pages = [
            *ROOT.glob("*.md"),
            *(ROOT / "docs").glob("*.md"),
            *(ROOT / "tools").glob("*/*.md"),
            *(ROOT / "tools").glob("*/*/*.md"),
        ]
        for page in pages:
            for link in re.findall(
                r"\]\(([^)\s]+)\)", page.read_text(encoding="utf-8")
            ):
                path = urlsplit(link)
                if not path.scheme and path.path:
                    self.assertTrue(
                        (page.parent / unquote(path.path)).exists(),
                        f"Missing target {link} in {page.name}",
                    )

    def test_download_tables_match(self):
        def downloads(page, prefix):
            urls = re.findall(
                r"https://github\.com/xxhuang50-afk/Codex-Toolbox/releases/download/"
                + re.escape(prefix)
                + r"-v(\d+\.\d+\.\d+)/([^)/\s]+)",
                page.read_text(encoding="utf-8"),
            )
            self.assertEqual(len({version for version, _ in urls}), 1, page)
            self.assertEqual(len({name for _, name in urls}), 6, page)
            return set(urls)

        pages = {
            "videonotes": TOOL / "README.md",
            "peaklab": PEAKLAB / "desktop" / "RELEASE.md",
        }
        for prefix, page in pages.items():
            with self.subTest(project=prefix):
                expected = downloads(page, prefix)
                for name in ("README.md", "README_zh-CN.md"):
                    self.assertEqual(expected, downloads(ROOT / name, prefix))

    def test_peaklab_source_and_desktop_versions(self):
        with (PEAKLAB / "pyproject.toml").open("rb") as source:
            version = tomllib.load(source)["project"]["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        metadata = (PEAKLAB / "peaklab/__init__.py").read_text(encoding="utf-8")
        self.assertIn(f'__version__ = "{version}"', metadata)
        desktop = PEAKLAB / "desktop"
        installer = (desktop / "PeakLab.iss").read_text(encoding="utf-8")
        self.assertIn(f"AppVersion={version}", installer.splitlines())
        self.assertIn(f"VersionInfoVersion={version}.0", installer.splitlines())
        windows = (desktop / "version.txt").read_text(encoding="utf-8")
        for key in ("ProductVersion", "FileVersion"):
            self.assertIn(f"StringStruct('{key}', '{version}')", windows)
        mac = (desktop / "build-macos.sh").read_text(encoding="utf-8")
        for key in ("CFBundleShortVersionString", "CFBundleVersion"):
            self.assertIn(f"-replace {key} -string {version} ", mac)

    def test_pinned_build_and_core(self):
        for platform in ("Windows", "macOS"):
            for group in ("build", "core"):
                path = TOOL / platform / f"requirements-{group}.txt"
                lines = path.read_text(encoding="ascii").splitlines()
                self.assertIn("--only-binary=:all:", lines)
                if group == "build":
                    self.assertIn("-r requirements-core.txt", lines)
                for line in lines:
                    if line and not line.startswith(
                        ("#", "--only-binary=", "-r requirements-core.txt")
                    ):
                        self.assertRegex(
                            line, r"^[\w.-]+==[\w.]+ --hash=sha256:[0-9a-f]{64}$"
                        )

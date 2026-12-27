"""Keep the bilingual catalog, the tool page and the dependency locks aligned."""

import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "VideoNotes-Local"


class CatalogTests(unittest.TestCase):
    def test_relative_markdown_links(self):
        pages = [
            *ROOT.glob("*.md"),
            *(ROOT / "docs").glob("*.md"),
            TOOL / "README.md",
            TOOL / "CHANGELOG.md",
            *TOOL.glob("*/*.md"),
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
        groups = []
        for page in (ROOT / "README.md", ROOT / "README_zh-CN.md", TOOL / "README.md"):
            urls = re.findall(
                r"https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/[^)\s]+",
                page.read_text(encoding="utf-8"),
            )
            self.assertEqual(len(set(urls)), 6)
            self.assertEqual(len({url.rsplit("/", 1)[0] for url in urls}), 1)
            groups.append(set(urls))
        self.assertEqual(groups[0], groups[1])
        self.assertEqual(groups[0], groups[2])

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

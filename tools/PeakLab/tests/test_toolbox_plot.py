import unittest
from pathlib import Path
from peaklab import desktop


class TestToolboxEntry(unittest.TestCase):
    def test_shortcuts_and_finder(self):
        self.assertEqual(desktop.start_route([]), "static/quick.html?mode=plot")
        self.assertEqual(desktop.start_route(["-psn_0_12345"]), desktop.PLOT_ROUTE)
        self.assertEqual(desktop.start_route(["--research"]), "static/research.html")
        self.assertEqual(desktop.start_route(["--workbench"]), "")
        root = Path(desktop.__file__).parent
        for path in (desktop.PLOT_ROUTE,desktop.FIGURE_ROUTE,desktop.GUIDE_ROUTE):
            self.assertTrue((root/path.partition("?")[0]).is_file(), path)
        self.assertIn("bench-ui.js",(root/"static/quick.js").read_text("utf8"))

    def test_offline_help(self):
        root = Path(desktop.__file__).parent
        html=(root/desktop.GUIDE_ROUTE).read_text("utf8")
        for name in ("Apple Silicon", "XRD", "log₁₀", ".toolbox", "PeakLab.app", "Windows x64"):
            self.assertIn(name,html)
        self.assertNotIn('src="https:',html)

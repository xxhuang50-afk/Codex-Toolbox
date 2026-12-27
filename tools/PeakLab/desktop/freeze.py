"""Run from the PeakLab directory, with the locked dependencies in a fresh venv."""
import importlib.metadata
from pathlib import Path
import subprocess
import sys
import sysconfig

root = Path(__file__).resolve().parents[1]
out = root / "build" / "notices"


def collect_notices():
    out.mkdir(parents=True, exist_ok=True)
    data = ["PeakLab · MIT\n", (root / "LICENSE").read_text(encoding="utf-8"),
            "\nCPython " + sys.version.split()[0]]
    paths = [Path(sys.base_prefix) / "LICENSE.txt", Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"]
    for path in paths:
        if path.is_file():
            data.append(path.read_text(encoding="utf-8", errors="replace"))
            break
    data.append("https://docs.python.org/3/license.html")
    for dist in sorted(importlib.metadata.distributions(), key=lambda d: d.name.lower()):
        data.append(f"\n{'=' * 68}\n{dist.name} {dist.version}\n")
        data.append(dist.metadata.get("License-Expression") or dist.metadata.get("License") or "")
        for f in dist.files or []:
            if f.name.lower().startswith(("license", "copying", "notice", "copyright")):
                p = Path(dist.locate_file(f))
                if p.is_file() and p.suffix.lower() not in (".py", ".pyc", ".so", ".dll", ".pyd"):
                    data.append(p.read_text(encoding="utf-8", errors="replace"))
    (out / "THIRD_PARTY_NOTICES.txt").write_text("\n".join(data), encoding="utf-8")


if __name__ == "__main__":
    collect_notices()
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir",
           "--windowed", "--noupx", "--name", "PeakLab", "--paths", str(root),
           "--add-data", "peaklab/static:peaklab/static", "--add-data", "peaklab/examples:peaklab/examples",
           "--add-data", "LICENSE:.", "--add-data", "build/notices/THIRD_PARTY_NOTICES.txt:.",
           "--hidden-import", "matplotlib.backends.backend_svg",
           "--hidden-import", "matplotlib.backends.backend_pdf",
           "--hidden-import", "matplotlib.backends.backend_agg",
           "--collect-data", "docx", "--copy-metadata", "scikit-learn",
           "--copy-metadata", "pdfminer.six", "--copy-metadata", "pdfplumber"]
    if sys.platform == "win32":
        cmd += ["--icon", "desktop/PeakLab.ico", "--version-file", "desktop/version.txt"]
    elif sys.platform == "darwin":
        cmd += ["--icon", "desktop/PeakLab.icns", "--osx-bundle-identifier",
                "io.github.xxhuang50-afk.peaklab", "--target-arch", "arm64"]
    subprocess.run([*cmd, "desktop/launch.py"], cwd=root, check=True)

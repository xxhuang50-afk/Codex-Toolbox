"""Run from the PeakLab directory, with the locked dependencies in a fresh venv."""
import importlib.metadata
import os
import shutil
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
        if dist.name.lower() == "gemmi":
            data.append("Gemmi (unmodified), MPL-2.0. Source distribution and license available at")
            data.append(f"https://pypi.org/project/gemmi/{dist.version}/#files")
        for f in dist.files or []:
            if f.name.lower().startswith(("license", "copying", "notice", "copyright")):
                p = Path(dist.locate_file(f))
                if p.is_file() and p.suffix.lower() not in (".py", ".pyc", ".so", ".dll", ".pyd"):
                    data.append(p.read_text(encoding="utf-8", errors="replace"))
    (out / "THIRD_PARTY_NOTICES.txt").write_text("\n".join(data), encoding="utf-8")


if __name__ == "__main__":
    collect_notices()
    if sys.platform == "win32":
        # Some packaged Python runtimes cannot initialize Tcl from WindowsApps.
        # Check the interpreter before letting the freezer silently omit tkinter.
        import tkinter
        try:
            tkinter.Tcl()
        except tkinter.TclError:
            origin = Path(sys.base_prefix) / "tcl"
            local = root / "build" / "tk-runtime"
            for folder in ("tcl8", "tcl8.6", "tk8.6"):
                shutil.copytree(origin / folder, local / folder, dirs_exist_ok=True)
            os.environ["TCL_LIBRARY"] = str(local / "tcl8.6")
            os.environ["TK_LIBRARY"] = str(local / "tk8.6")
            tkinter.Tcl()
    ui = root.parent / "SharedUI"
    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "--onedir",
           "--windowed", "--noupx", "--name", "PeakLab", "--paths", str(root), "--paths", str(ui),
           "--add-data", "peaklab/static:peaklab/static", "--add-data", "peaklab/examples:peaklab/examples",
           "--add-data", "LICENSE:.", "--add-data", "build/notices/THIRD_PARTY_NOTICES.txt:.",
           "--hidden-import", "matplotlib.backends.backend_svg",
           "--hidden-import", "matplotlib.backends.backend_pdf",
           "--hidden-import", "matplotlib.backends.backend_agg",
           "--hidden-import", "gemmi.gemmi_ext",
           "--collect-binaries", "spglib", "--collect-data", "docx", "--copy-metadata", "scikit-learn",
           "--copy-metadata", "pdfminer.six", "--copy-metadata", "pdfplumber"]
    if sys.platform == "win32":
        cmd += ["--manifest", str(ui / "desktop.manifest"), "--icon", "desktop/PeakLab.ico", "--version-file", "desktop/version.txt"]
    elif sys.platform == "darwin":
        cmd += ["--icon", "desktop/PeakLab.icns", "--osx-bundle-identifier",
                "io.github.xxhuang50-afk.peaklab", "--target-arch", "arm64"]
    subprocess.run([*cmd, "desktop/launch.py"], cwd=root, check=True)

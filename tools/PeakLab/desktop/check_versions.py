"""Static release consistency checks, runnable without GUI or native toolchains."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    def read(path):
        return (root / path).read_text(encoding="utf8")

    matches = re.findall(r'(?m)^__version__\s*=\s*"(\d+\.\d+\.\d+)"\s*$', read("peaklab/__init__.py"))
    if len(matches) != 1:
        raise ValueError("Invalid PeakLab source version")
    version, = matches
    win = version.replace(".", ",") + ",0"
    values = {
        "pyproject.toml": [f'version = "{version}"'],
        "desktop/check.py": [f'"PeakLab {version} OK"'],
        "desktop/Start.txt": [f"PeakLab {version} "],
        "desktop/PeakLab.iss": [f"AppVersion={version}\n", f"VersionInfoVersion={version}.0\n"],
        "desktop/version.txt": [f"filevers=({win})", f"prodvers=({win})",
                                f"'FileVersion', '{version}'", f"'ProductVersion', '{version}'"],
        "desktop/build-macos.sh": [f'CFBundleShortVersionString -string {version} "$info"',
                                   f'CFBundleVersion -string {version} "$info"'],
        "peaklab/static/research.html": [f"PeakLab {version.rsplit('.',1)[0]}　/"],
    }
    for path, markers in values.items():
        content = read(path)
        if not all(token in content for token in markers):
            raise ValueError(f"{path} does not match PeakLab {version}")
    return version


if __name__ == "__main__":
    print("Desktop metadata consistent:", check(), "(static check only)")

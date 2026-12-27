"""Test an actual frozen executable in a temporary working directory."""
from pathlib import Path
import subprocess
import sys
import tempfile


def verify(executable):
    executable = Path(executable).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="PeakLab check ") as work:
        report = Path(work) / "report.txt"
        child = subprocess.run([str(executable), "--self-test", str(report)], cwd=work, timeout=200)
        text = report.read_text(encoding="utf-8") if report.exists() else "No self-test report"
        if child.returncode != 0 or "PeakLab 2.0.0 OK" not in text.splitlines():
            raise RuntimeError(f"{executable} exited with {child.returncode}\n{text}")
        print(f"{executable.name} • PeakLab 2.0.0 OK • Excel, PNG, silicon XRD, PCA, SVG, PDF and PNG")


if __name__ == "__main__":
    verify(sys.argv[1])

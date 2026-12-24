"""Make missing license texts a build failure, including OpenCC's package-level NOTICE."""

from importlib.metadata import distribution
from pathlib import Path
import ssl
import sys
import tkinter


def main(inno_dir):
    base = Path(sys.base_prefix)
    text = [
        "VideoNotes Local | Third-party software\n",
        "The MIT license in LICENSE applies to VideoNotes Local sources. Each runtime component retains its own terms.",
        "Optional speech packages, FFmpeg, Ollama and model files are obtained separately. See THIRD_PARTY.md.",
        "Built with PyInstaller (bootloader exception) and Inno Setup by Jordan Russell and Martijn Laan, https://jrsoftware.org/.",
        "This product contains software developed by the OpenSSL Project. https://www.openssl.org/",
        "Microsoft Visual C++ runtime DLLs accompany CPython on Windows. Copyright Microsoft Corporation.",
        "SQLite is in the public domain. liblzma is used through CPython. The Python runtime and standard library are bundled without source modifications.",
    ]

    def include(label, path):
        body = path.read_text(encoding="utf8", errors="replace").strip()
        if not body:
            raise RuntimeError("Empty notice " + label)
        text.append(f"\n===== {label} =====\n" + body)

    include("Python " + sys.version.split()[0], base / "LICENSE.txt")
    include("Tcl " + tkinter.Tcl().eval("info patchlevel"), Path("licenses/tcl.txt"))
    include("Tk", base / "tcl/tk8.6/license.terms")
    include(ssl.OPENSSL_VERSION, Path("licenses/openssl.txt"))
    include("libffi", Path("licenses/ffi.txt"))
    include("Expat", Path("licenses/expat.txt"))
    include("Inno Setup", Path(inno_dir) / "license.txt")
    for name in ("opencc-python-reimplemented", "yt-dlp", "pyinstaller", "packaging"):
        dist = distribution(name)
        found = False
        for entry in dist.files or []:
            if entry.name.lower().startswith(
                ("license", "copying", "notice")
            ) and entry.suffix not in (".py", ".pyc"):
                include(
                    name + " " + dist.version + " / " + entry.name,
                    Path(dist.locate_file(entry)),
                )
                found = True
        if not found:
            raise RuntimeError("Missing license for " + name)
    Path("THIRD_PARTY_NOTICES.txt").write_text("\n".join(text) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

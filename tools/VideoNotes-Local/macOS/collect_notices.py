"""Make missing license texts a build failure, including OpenCC's package-level NOTICE."""

from importlib.metadata import distribution
from pathlib import Path
import ssl
import sys
import tkinter


def main():
    base = Path(sys.base_prefix)
    text = [
        "VideoNotes Local | Third-party software\n",
        "The MIT license in LICENSE applies to VideoNotes Local sources. Each runtime component retains its own terms.",
        "Optional speech packages, FFmpeg, Ollama and model files are obtained separately. See THIRD_PARTY.md.",
        "This product contains software developed by the OpenSSL Project. https://www.openssl.org/",
        "SQLite is in the public domain. liblzma is used through CPython. The Python runtime and standard library are bundled without source modifications.",
    ]

    def include(label, path):
        body = path.read_text(encoding="utf8", errors="replace").strip()
        if not body:
            raise RuntimeError("Empty notice " + label)
        text.append(f"\n===== {label} =====\n" + body)

    include("Python " + sys.version.split()[0], Path("licenses/python.txt"))
    include("Tcl " + tkinter.Tcl().eval("info patchlevel"), Path("licenses/tcl.txt"))
    include("Tk", Path("licenses/tk.txt"))
    include(ssl.OPENSSL_VERSION, Path("licenses/openssl.txt"))
    include("libffi", Path("licenses/ffi.txt"))
    include("Expat", Path("licenses/expat.txt"))
    for name in ("opencc-python-reimplemented", "yt-dlp", "pyinstaller", "packaging","certifi"):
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
    main()

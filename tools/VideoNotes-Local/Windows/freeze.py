"""Freeze the subtitle application and the standard modules used by optional speech wheels."""

import sys
from pathlib import Path
from PyInstaller.__main__ import run

def version_resource():
    # Build_Windows validates the common VERSION before invoking PyInstaller.
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable,
        VarFileInfo, VarStruct, VSVersionInfo,
    )

    version = Path("../VERSION").read_text(encoding="ascii").strip()
    numbers = (*map(int, version.split(".")), 0)
    values = [
        StringStruct("FileDescription", "VideoNotes Local"),
        StringStruct("FileVersion", version),
        StringStruct("ProductName", "VideoNotes Local"),
        StringStruct("ProductVersion", version),
    ]
    info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers, OS=0x40004, fileType=1),
        kids=[
            StringFileInfo([StringTable("040904B0", values)]),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )
    path = Path("build/version.txt")
    path.parent.mkdir(exist_ok=True)
    path.write_text(str(info), encoding="utf-8")
    return str(path.resolve())


if __name__ == "__main__":
    # Dynamic speech imports need stdlib modules that are invisible to static analysis.
    extra = """asyncio asyncio.windows_events array ast audioop bisect bz2 calendar cmath
    concurrent.futures concurrent.futures.process concurrent.futures.thread contextvars
    configparser copy ctypes.util ctypes.wintypes csv dataclasses decimal dis distutils
    email email.message faulthandler fractions ftplib functools gettext gzip hashlib hmac
    html.parser http.client http.cookiejar http.server importlib.metadata importlib.resources
    inspect io ipaddress json logging.config logging.handlers lzma mmap multiprocessing
    multiprocessing.shared_memory multiprocessing.pool numbers operator pathlib pickle
    pkgutil platform plistlib queue random re secrets selectors shlex shutil signal
    socket socketserver sqlite3 ssl statistics string stringprep struct subprocess
    sysconfig tarfile tempfile textwrap threading timeit token tokenize traceback
    types typing unittest.mock urllib.parse urllib.request uuid warnings weakref
    webbrowser xml.etree.ElementTree xml.parsers.expat xml.sax zipfile zipimport zlib
    _asyncio _ctypes _decimal _elementtree _multiprocessing _overlapped _queue _socket
    _ssl _winapi _wmi _zoneinfo zoneinfo pydoc pydoc_data.topics difflib encodings.idna
    code codecs glob getpass ntpath fnmatch colorsys concurrent.futures._base
    contextlib dataclasses filecmp fileinput gc gzip itertools locale multiprocessing.util
    multiprocessing.synchronize nt pickletools pipes posixpath pprint profile pstats
    random runpy sched socketserver struct symtable sys sysconfig tokenize tracemalloc
    unicodedata urllib urllib.error urllib.response venv winreg winsound xml.dom.minidom
    xmlrpc.client zipapp _uuid _datetime _hashlib _socket _struct _thread _lzma
    """.split()
    hidden = sorted(
        set(extra) & sys.stdlib_module_names | {x for x in extra if "." in x}
    )
    run(
        [
            "--noconfirm",
            "--clean",
            "--onedir",
            "--version-file",
            version_resource(),
            "--windowed",
            "--name",
            "VideoNotes",
            "--add-data",
            "../VERSION:.",
            "--collect-all",
            "opencc",
            "--collect-submodules",
            "yt_dlp",
            "--copy-metadata",
            "yt-dlp",
            # Stable ABI wheels such as tokenizers require python3.dll too.
            "--add-binary",
            str(Path(sys.base_prefix) / "python3.dll") + ";.",
            "--add-data",
            "requirements-speech.txt;.",
            *["--hidden-import=" + module for module in hidden],
            *[
                "--exclude-module=" + module
                for module in [
                    "pip",
                    "setuptools",
                    "pkg_resources",
                    "av",
                    "numpy",
                    "faster_whisper",
                    "ctranslate2",
                    "onnxruntime",
                    "huggingface_hub",
                    "tokenizers",
                ]
            ],
            "app.py",
        ]
    )

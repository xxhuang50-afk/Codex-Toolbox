"""Freeze the subtitle application and the standard modules used by optional speech wheels."""

import sys
from PyInstaller.__main__ import run

if __name__ == "__main__":
    # Dynamic speech imports need stdlib modules that are invisible to static analysis.
    extra = """asyncio asyncio.unix_events array ast audioop bisect bz2 calendar cmath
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
            "--target-arch","arm64",
            "--osx-bundle-identifier","org.videonotes.local",
            "--collect-data","certifi",
            "--add-data","demo.srt:.",
            "--add-data","requirements-speech.txt:.",
            "--hidden-import","multiprocessing.popen_spawn_posix",
            "--hidden-import","multiprocessing.resource_tracker",
            "--hidden-import","fcntl",
            "--hidden-import","pwd",
            "--hidden-import","grp",
            "--hidden-import","termios",
            "--hidden-import","resource",
            "--hidden-import","pty",
            "--hidden-import","posix",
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

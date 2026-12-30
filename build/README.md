# Rebuild the standalone preview

The ZIP is assembled from the same Toolbox sources as the native PyInstaller build, using a relocatable CPython runtime. The app is fully local. Only the packaging steps require internet access. Use a fresh short working path on Windows with Python 3.12 and packaging, Zig 0.14.1, and rcodesign 0.29.0 on PATH. Run from a fresh copy of this build folder **outside the downloads checkout**.

```powershell
git clone --no-checkout https://github.com/xxhuang50-afk/Codex-Toolbox.git public
git -C public -c core.autocrlf=false checkout --detach 2ede0e39ea40da63706a4587a71863b934d21f9c
python arm_load.py
zig cc -target aarch64-macos.14.0 -Os -Werror -Wall -Wextra -o PeakLab launcher.c
python portable.py
$env:MAC_SIGN=Join-Path $env:TEMP ("PeakLab-"+[guid]::NewGuid().ToString("N").Substring(0,8))
python extract.py
rcodesign sign --shallow --timestamp-url none "$env:MAC_SIGN\PeakLab.app"
python release-zip.py
python verify-pages.py download/PeakLab-2.7.2-AppleSilicon.zip
```

The runtime archive and wheels must match the recorded SHA-256 values. Each program must succeed before continuing. Only third-party package test directories and build dependencies are omitted from the runtime. The original license files are preserved. A locally rebuilt ZIP can differ in its ad hoc signature, file encodings or compression. The page checks validate file digests for the arm64 slices, the launcher info and the sealed resources. They do not test Apple trust or launch behavior.

On an Apple Silicon Mac, verify the downloaded ZIP digest against SHA256SUMS.txt. Extract the ZIP and check the exact app in the extracted directory with Apple's tools and the source tree's desktop test.

```bash
codesign --verify --deep --strict --verbose=2 PeakLab.app
python3 /path/to/Codex-Toolbox/tools/PeakLab/desktop/check.py "$PWD/PeakLab.app/Contents/MacOS/PeakLab"
```

Build tools and upstream sources are available from [Zig](https://ziglang.org/download/), [apple-platform-rs](https://github.com/indygreg/apple-platform-rs), [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) and [PyPI](https://pypi.org/).

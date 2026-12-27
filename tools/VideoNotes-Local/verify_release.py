"""Validate the source version, optional tag and flat release directory offline."""

import argparse
import re
from hashlib import file_digest
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
ASSETS = {
    "Windows": (
        "SHA256SUMS_Windows_x64.txt",
        "VideoNotes_Setup_Windows_x64.exe",
        "VideoNotes_Windows_x64_Portable.zip",
    ),
    "macOS": (
        "SHA256SUMS_macOS_arm64.txt",
        "VideoNotes_macOS_arm64.dmg",
        "VideoNotes_macOS_arm64_Portable.zip",
    ),
}


def read_version(tag=None):
    version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
    if not re.fullmatch(
        r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version
    ):
        raise ValueError("VERSION must be X.Y.Z")
    if any(int(component) > 65535 for component in version.split(".")):
        raise ValueError("Windows version components must fit in 16 bits")
    if tag is not None and tag != "videonotes-v" + version:
        raise ValueError(f"Expected tag videonotes-v{version}")
    return version


def verify_zip(path, target, version):
    windows = target == "Windows"
    base = "" if windows else "VideoNotes Local/"
    resources = "_internal/" if windows else base + "VideoNotes.app/Contents/Resources/"
    exe = (
        "VideoNotes.exe"
        if windows
        else base + "VideoNotes.app/Contents/MacOS/VideoNotes"
    )
    with ZipFile(path) as package:
        names = set(package.namelist())
        required = {
            base + item for item in ("LICENSE", "THIRD_PARTY_NOTICES.txt", "demo.srt")
        }
        required.update(
            {exe, resources + "VERSION", resources + "requirements-speech.txt"}
        )
        if missing := required - names:
            raise ValueError(f"Missing files in {path.name}: {sorted(missing)}")
        for name in names:
            if re.search(
                r"\.(bin|gguf|onnx|pt|pth|safetensors|mp4|wav|mp3|flac|whl|pfx|key)$"
                r"|(^|/)(\.env|\.videonotes/|models/|(?:lib)?avcodec[-.])",
                name,
                re.I,
            ):
                raise ValueError(f"Unexpected payload in {path.name}: {name}")
        if package.read(resources + "VERSION").decode("ascii").strip() != version:
            raise ValueError(f"Wrong application version in {path.name}")
        if package.testzip() is not None:
            raise ValueError(f"Corrupt archive: {path.name}")


def verify_assets(directory, version, target=None):
    targets = [target] if target else ASSETS
    expected = {name for kind in targets for name in ASSETS[kind]}
    actual = {path.name for path in directory.iterdir()}
    if actual != expected:
        raise ValueError(
            f"Missing or unexpected release entries: {sorted(actual ^ expected)}"
        )
    for name in expected:
        path = directory / name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Expected a nonempty regular file: {name}")
    for kind in targets:
        manifest, installer, portable = ASSETS[kind]
        lines = (directory / manifest).read_text(encoding="ascii").splitlines()
        calculated = []
        for name in (installer, portable):
            with (directory / name).open("rb") as stream:
                calculated.append(
                    f"{file_digest(stream, 'sha256').hexdigest()}  {name}"
                )
        if sorted(lines) != sorted(calculated):
            raise ValueError(f"Incorrect names or SHA-256 hashes in {manifest}")
        verify_zip(directory / portable, kind, version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag")
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--target", choices=ASSETS)
    args = parser.parse_args()
    if args.target and not args.assets:
        parser.error("--target requires --assets")
    try:
        version = read_version(args.tag)
        if args.assets:
            verify_assets(args.assets, version, args.target)
        print(version)
    except (ValueError, OSError, BadZipFile) as error:
        parser.error(str(error))

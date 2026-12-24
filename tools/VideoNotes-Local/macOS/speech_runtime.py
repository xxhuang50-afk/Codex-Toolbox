"""Fetch only on request. The frozen application never distributes the ASR wheels."""

import hashlib
import io
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

_runtime = None


def wheels():
    path = Path(__file__).with_name("requirements-speech.txt")
    for line in path.read_text(encoding="ascii").splitlines():
        if not line or line.startswith(("#", "--")):
            continue
        match = re.fullmatch(
            r"[\w-]+ @ (https://files\.pythonhosted\.org/packages/[a-f0-9/]+/([\w.-]+\.whl))#sha256=([a-f0-9]{64})",
            line,
        )
        if not match:
            raise ValueError("Unexpected speech dependency in lock file.")
        yield match.groups()


def wheel_dir(model_dir):
    return Path(model_dir) / ".videonotes" / "cp313-macos-arm64"


def fetch_wheels(model_dir, log):
    cache = wheel_dir(model_dir)
    cache.mkdir(parents=True, exist_ok=True)
    for url, name, digest in wheels():
        dest = cache / name
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == digest:
            continue
        log("PyPI · " + name.split("-")[0])
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as stream:
            part = Path(stream.name)
        try:
            with urlopen(url, timeout=90) as remote, part.open("wb") as stream:
                shutil.copyfileobj(remote, stream)
            if hashlib.sha256(part.read_bytes()).hexdigest() != digest:
                raise ValueError("SHA-256 mismatch · " + name)
            part.replace(dest)
        finally:
            part.unlink(missing_ok=True)


def load_speech(model_dir):
    """No networking. Load only pinned archives, never arbitrary code from a media folder."""
    global _runtime
    if not getattr(sys, "frozen", False) or _runtime:
        return
    cache = wheel_dir(model_dir)
    # Keep wheels and native libraries on the chosen drive. Use a separate
    # directory for every lock version. Never put the model directory itself
    # on sys.path. Verify cached files against the trusted wheel before use.
    lock = list(wheels())
    fingerprint = hashlib.sha256(str(lock).encode()).hexdigest()[:16]
    folder = cache / ("runtime-" + fingerprint)
    expected = set()
    for _, name, digest in lock:
        wheel = cache / name
        if not wheel.is_file():
            raise FileNotFoundError("Prepare speech first / 请先点击“准备语音识别”")
        data = wheel.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Speech file damaged, run Prepare speech again · " + name)
        with ZipFile(io.BytesIO(data)) as archive:
            for item in archive.infolist():
                if item.is_dir():
                    continue
                path = folder / item.filename
                expected.add(path)
                if path.is_file():
                    if path.read_bytes() != archive.read(item):
                        raise ValueError(
                            "Unexpected file in speech runtime · " + item.filename
                        )
                else:
                    archive.extract(item, folder)
    for path in folder.rglob("*"):
        if (
            path.is_symlink()
            or path.is_junction()
            or (path.is_file() and path not in expected)
        ):
            raise ValueError("Unexpected entry in speech runtime · " + path.name)
    sys.dont_write_bytecode = True
    sys.path.append(str(folder))
    _runtime = folder


# Public Systran/faster-whisper-small snapshot. Keep authentic, complete
# user-supplied models usable and never overwrite a different partial model.
MODEL_REVISION = "536b0662742c02347bc0e980a01041f333bce120"
MODEL_HASHES = {
    "config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
    "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
    "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
}


def download_default_model(dst, log):
    if all(
        (dst / name).is_file() and (dst / name).stat().st_size
        for name in ("config.json", "tokenizer.json", "model.bin")
    ):
        log("Using existing model / 已使用本机模型")
        return
    for name, digest in MODEL_HASHES.items():
        path = dst / name
        if path.exists():
            with path.open("rb") as fh:
                if hashlib.file_digest(fh, "sha256").hexdigest() != digest:
                    raise ValueError(
                        "Incomplete custom model. Choose an empty folder / 请改用空目录。"
                    )
            continue
        url = f"https://huggingface.co/Systran/faster-whisper-small/resolve/{MODEL_REVISION}/{name}"
        log("Hugging Face · " + name)
        with tempfile.NamedTemporaryFile(dir=dst, delete=False) as stream:
            part = Path(stream.name)
        try:
            with urlopen(url, timeout=120) as remote, part.open("wb") as stream:
                shutil.copyfileobj(remote, stream, 1024 * 1024)
            with part.open("rb") as fh:
                if hashlib.file_digest(fh, "sha256").hexdigest() != digest:
                    raise ValueError("Model SHA-256 mismatch · " + name)
            part.rename(path)
        finally:
            part.unlink(missing_ok=True)
    log("Model ready / 模型已就绪")

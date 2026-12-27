"""Fetch the optional speech test data only for a requested native CI run."""

import argparse
import shutil
import sys
from hashlib import file_digest
from pathlib import Path
from urllib.request import urlopen

FIXTURE_URL = "https://raw.githubusercontent.com/openai/whisper/main/tests/jfk.flac"
FIXTURE_SHA256 = "63a4b1e4c1dc655ac70961ffbf518acd249df237e5a0152faae9a4a836949715"


def prepare(target, directory):
    sys.path.insert(0, str(Path(__file__).resolve().parent / target))
    from speech_runtime import download_default_model, fetch_wheels

    directory.mkdir(parents=True, exist_ok=False)
    fixture = directory / "jfk.flac"
    with urlopen(FIXTURE_URL, timeout=90) as source, fixture.open("xb") as out:
        shutil.copyfileobj(source, out)
    with fixture.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != FIXTURE_SHA256:
            raise ValueError("Unexpected speech fixture digest")
    model = directory / "model"
    fetch_wheels(model, print)
    download_default_model(model, print)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("Windows", "macOS"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    prepare(args.target, args.directory)

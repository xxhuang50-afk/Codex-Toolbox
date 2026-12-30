import argparse
import json
import threading
import webbrowser
from pathlib import Path

from .models import Batch, Job, Settings, Style
from .importers import load_files


def main():
    cli = argparse.ArgumentParser(prog="peaklab")
    cli.add_argument("--port", type=int, default=8765)
    cli.add_argument("--no-browser", action="store_true")
    commands = cli.add_subparsers(dest="cmd")
    batch = commands.add_parser("batch", help="Process text spectra and write a ZIP")
    batch.add_argument("files", nargs="+", type=Path)
    batch.add_argument("--settings", type=Path, help="JSON settings for all files")
    batch.add_argument("--style", type=Path)
    batch.add_argument("--format", choices=["png", "pdf", "svg"], default="svg")
    batch.add_argument("--overlay", action="store_true")
    batch.add_argument("--output", type=Path, required=True)
    check = commands.add_parser("verify", help="Check a batch ZIP against its internal manifest")
    check.add_argument("archive", type=Path)
    args = cli.parse_args()
    if args.cmd == "verify":
        from .provenance import verify
        from zipfile import BadZipFile
        try:
            result = verify(args.archive)
        except (OSError, ValueError, BadZipFile, KeyError, AttributeError, TypeError) as exc:
            cli.error(str(exc))
        print(f"SHA-256 OK · {len(result['sha256'])} files · internal consistency only")
        return
    if args.cmd == "batch":
        from .batch import bundle
        try:
            jobs = []
            preset = json.loads(args.settings.read_text(encoding="utf-8-sig")) if args.settings else {}
            if not isinstance(preset, dict):
                raise ValueError("Expected JSON object")
            style = Style.model_validate(preset.get("style", {}))
            if args.style:
                style = Style.model_validate_json(args.style.read_bytes())
            for file in args.files:
                loaded = load_files(file.name, file.read_bytes())
                for message in loaded["warnings"]:
                    print(f"{file} · {message}")
                for item in loaded["files"]:
                    for message in item["notices"]:
                        print(f"{file} · {message}")
                    s = item["settings"]
                    if args.settings:
                        s = Settings.model_validate(preset.get("settings", preset))
                    jobs.append(Job(data=item["data"], settings=s))
            contents = bundle(Batch(jobs=jobs, fmt=args.format, style=style, overlay=args.overlay))
            with args.output.open("xb") as stream:
                stream.write(contents)
            print(f"{args.output} · see summary.csv for individual results")
        except (ValueError, OSError) as exc:
            cli.error(str(exc))
        return
    import uvicorn
    from .server import app
    if not args.no_browser:
        threading.Timer(1.2, webbrowser.open, args=[f"http://127.0.0.1:{args.port}"]).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()

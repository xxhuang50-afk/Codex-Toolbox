"""Exercise actual Tk controls and file export in a packaged copy."""

import argparse
import json
import tempfile
import threading
import time
import traceback
from pathlib import Path
from unittest.mock import patch


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def exercise(App, args, result):
    from tkinter import messagebox

    from yt_dlp import YoutubeDL

    from engine import BASE, Cue, normalize_chinese, parse_subtitle, process
    from i18n import UI_LANGS

    sample = Path(__file__).with_name("demo.srt")
    cues = parse_subtitle(sample)
    check(
        len(cues) == 3
        and [(c.start, c.end) for c in cues] == [(0, 5), (5, 12), (12, 18)],
        "Demo timings",
    )
    check(cues[0].text.startswith("本示例用于离线测试字幕解析。"), "Demo text")
    check(normalize_chinese([Cue(0, 1, "簡體")], "zh-Hans")[0].text == "简体", "OpenCC")
    with YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
        check(bool(ydl), "yt-dlp initialization")
    with tempfile.TemporaryDirectory(prefix="VideoNotes 测试 ") as tmp:
        result["interfaces"] = []
        app = App()
        app.geometry("+10+10")
        app.deiconify()
        try:
            for lang in UI_LANGS:
                app.ui.set(lang)
                app.switch_language()
                app.update()
                check(
                    app.go.winfo_ismapped() and app.go.cget("text") == app.t("start"),
                    "UI " + lang,
                )
                result["interfaces"].append(lang)
            app.ui.set("English")
            app.switch_language()
            app.source.set(str(sample))
            app.output.set(tmp)
            app.online.set(True)
            app.source.set(str(sample))
            check(not app.online.get(), "Network consent persisted")
            errors = []
            with (
                patch.object(
                    messagebox,
                    "showwarning",
                    side_effect=lambda _, text: errors.append(text),
                ),
                patch.object(
                    messagebox,
                    "showinfo",
                    side_effect=lambda _, text: errors.append(text),
                ),
            ):
                app.go.invoke()
                deadline = time.monotonic() + 20
                while app.busy and time.monotonic() < deadline:
                    app.update()
                    time.sleep(0.02)
            check(
                not errors and app.result and not app.busy,
                f"GUI processing failed {errors}",
            )
            folder = app.result
            check(
                (folder / "transcript.txt").read_text(encoding="utf-8-sig").splitlines()
                == [c.text for c in cues],
                "TXT output",
            )
            for ext in ("srt", "json"):
                check(
                    parse_subtitle(folder / f"transcript.{ext}") == cues,
                    ext + " round trip",
                )
            for filename in ("GPT_prompt.txt", "notes.md"):
                check(
                    "[00:00:12]" in (folder / filename).read_text(encoding="utf-8-sig"),
                    filename,
                )
            result["cues"] = len(cues)
            result["last_end"] = cues[-1].end
        finally:
            app.destroy()
        if args.speech_model:
            check(args.speech_fixture, "Specify a test audio clip")
            f = process(
                str(args.speech_fixture),
                tmp,
                "en",
                "cpu",
                True,
                True,
                "none",
                "",
                lambda _: None,
                threading.Event(),
                model_dir=args.speech_model,
            )
            text = (f / "transcript.txt").read_text(encoding="utf-8-sig")
            check("fellow americans" in text.lower(), "Expected Whisper JFK fixture")
            result["speech_words"] = len(
                json.loads((f / "words.json").read_text(encoding="utf8"))
            )
            check(result["speech_words"] > 0, "Empty word timestamps")


def run_test(App, argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", type=Path, required=True)
    parser.add_argument("--speech-model", type=Path)
    parser.add_argument("--speech-fixture", type=Path)
    args = parser.parse_args(argv)
    result = {"success": False}
    try:
        with patch(
            "socket.socket.connect",
            side_effect=RuntimeError("Unexpected network access"),
        ) as connect:
            exercise(App, args, result)
            check(not connect.called, "Unexpected network attempt")
        result["success"] = True
    except Exception:
        result["error"] = traceback.format_exc()
    args.self_test.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0 if result["success"] else 1

import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import (
    Cue,
    chunks,
    extractive_notes,
    parse_subtitle,
    process,
    stamp,
)


class Tests(unittest.TestCase):
    def test_srt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.srt"
            p.write_text(
                "1\n00:00:00,500 --> 00:00:02,300\n你好世界\n\n2\n00:00:03,000 --> 00:00:05,010\n第二句\n",
                encoding="utf8",
            )
            c = parse_subtitle(p)
            self.assertEqual([x.text for x in c], ["你好世界", "第二句"])
            self.assertEqual(c[0].start, 0.5)
            self.assertEqual(stamp(c[1].end, True), "00:00:05,010")

    def test_vtt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.vtt"
            p.write_text(
                "WEBVTT\n\n00:00.100 --> 00:01.200\nHello\n\n00:01.200 --> 00:02.200\nWorld\n",
                encoding="utf8",
            )
            self.assertEqual([x.text for x in parse_subtitle(p)], ["Hello", "World"])

    def test_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.json"
            p.write_text(
                json.dumps({"body": [{"from": 0, "to": 1.8, "content": "你好"}]}),
                encoding="utf8",
            )
            self.assertEqual(parse_subtitle(p)[0].text, "你好")

    def test_no_network_text_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.srt"
            p.write_text(
                "1\n00:00:00,000 --> 00:00:01,000\n这里是一句示例。\n\n2\n00:00:02,000 --> 00:00:05,000\n另一个示例。",
                encoding="utf8",
            )
            with (
                patch(
                    "engine.download_link",
                    side_effect=AssertionError("unexpected network"),
                ),
                patch("engine.ollama", side_effect=AssertionError("unexpected AI")),
            ):
                result = process(
                    str(p),
                    d,
                    "auto",
                    "cpu",
                    False,
                    False,
                    "extract",
                    "qwen3:4b",
                    lambda s: None,
                    threading.Event(),
                )
            self.assertTrue((result / "transcript.srt").exists())
            self.assertTrue((result / "GPT_prompt.txt").exists())
            self.assertIn(
                "非大模型", (result / "notes.md").read_text(encoding="utf-8-sig")
            )

    def test_link_offline_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                process(
                    "https://example.com/video",
                    d,
                    "auto",
                    "cpu",
                    False,
                    False,
                    "none",
                    "qwen3:4b",
                    lambda s: None,
                    threading.Event(),
                )

    def test_chunking(self):
        c = [Cue(i, i + 1, "长" * 3000) for i in range(4)]
        self.assertEqual(len(chunks(c)), 2)

    def test_force_asr_preserves_both_sources(self):
        with tempfile.TemporaryDirectory() as d:
            media = Path(d) / "example.mp4"
            media.touch()
            media.with_suffix(".srt").write_text(
                "1\n00:00:00,000 --> 00:00:02,000\n平台字幕", encoding="utf8"
            )
            with patch(
                "engine.transcribe",
                return_value=(
                    [Cue(0, 2, "独立识别")],
                    [{"start": 0, "end": 1, "text": "独立"}],
                ),
            ) as recognizer:
                result = process(
                    str(media),
                    d,
                    "zh",
                    "cpu",
                    True,
                    True,
                    "none",
                    "qwen3:4b",
                    lambda s: None,
                    threading.Event(),
                )
            recognizer.assert_called_once()
            self.assertIn(
                "平台字幕",
                (result / "platform_subtitles.txt").read_text(encoding="utf-8-sig"),
            )
            self.assertIn(
                "独立识别", (result / "transcript.txt").read_text(encoding="utf-8-sig")
            )
            self.assertTrue((result / "words.json").exists())

    def test_ollama_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.txt"
            p.write_text("示例语句", encoding="utf8")
            with (
                patch("engine.ensure_local_model", return_value=None),
                patch("engine.ollama", side_effect=OSError("offline service absent")),
            ):
                result = process(
                    str(p),
                    d,
                    "auto",
                    "cpu",
                    False,
                    False,
                    "ollama",
                    "qwen3:4b",
                    lambda s: None,
                    threading.Event(),
                )
            self.assertIn("回退", (result / "notes.md").read_text(encoding="utf-8-sig"))
            self.assertFalse((result / "transcript.srt").exists())

    def test_correction_preserves_raw_and_timestamps(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.json"
            p.write_text(
                json.dumps(
                    [
                        {"start": 14, "end": 16, "text": "大祸全胜"},
                        {"start": 42, "end": 45, "text": "义气风发的自己"},
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            with (
                patch("engine.ensure_local_model", return_value=None),
                patch(
                    "engine.local_corrections",
                    return_value=[
                        {"id": 1, "text": "大获全胜"},
                        {"id": 2, "text": "意气风发的自己"},
                    ],
                ),
            ):
                result = process(
                    str(p),
                    d,
                    "zh",
                    "cpu",
                    False,
                    False,
                    "extract",
                    "qwen3:4b",
                    lambda _: None,
                    threading.Event(),
                    False,
                    True,
                )
            raw = json.loads((result / "transcript.json").read_text(encoding="utf-8"))
            fixed = json.loads((result / "corrected.json").read_text(encoding="utf-8"))
            self.assertEqual(raw[0]["text"], "大祸全胜")
            self.assertEqual(fixed[0]["text"], "大获全胜")
            self.assertEqual(raw[0]["start"], fixed[0]["start"])
            self.assertEqual(raw[0]["end"], fixed[0]["end"])
            self.assertIn(
                "大获全胜", (result / "GPT_prompt.txt").read_text(encoding="utf-8-sig")
            )
            self.assertTrue((result / "correction_review.md").exists())

    def test_correction_guard(self):
        from engine import correct_cues

        cues = [Cue(0, 1, "2026年提出这个方法")]
        with (
            patch("engine.ensure_local_model"),
            patch(
                "engine.local_corrections",
                return_value=[
                    {"id": 1, "text": "2027年提出这个方法"},
                    {"id": 99, "text": "错误条目"},
                ],
            ),
        ):
            fixed, accepted, rejected = correct_cues(
                cues, "qwen3:4b", lambda _: None, threading.Event()
            )
        self.assertEqual(fixed, cues)
        self.assertEqual(len(accepted), 0)
        self.assertEqual(len(rejected), 2)

    def test_correction_failure_preserves_raw(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.txt"
            p.write_text("原始文本", encoding="utf-8")
            with patch(
                "engine.ensure_local_model", side_effect=OSError("model not ready")
            ):
                result = process(
                    str(p),
                    d,
                    "zh",
                    "cpu",
                    False,
                    False,
                    "none",
                    "qwen3:4b",
                    lambda _: None,
                    threading.Event(),
                    False,
                    True,
                )
            self.assertTrue((result / "transcript.txt").exists())
            self.assertFalse((result / "corrected.txt").exists())
            self.assertTrue((result / "correction_error.txt").exists())

    def test_languages(self):
        from i18n import ASR_MODES, ROWS, UI_LANGS, tr

        self.assertEqual(len(UI_LANGS), 5)
        for locale in UI_LANGS.values():
            for key in ROWS:
                self.assertTrue(tr(locale, key))
        self.assertEqual(ASR_MODES["繁體中文 (Mandarin)"], ("zh", "zh-Hant"))
        self.assertEqual(ASR_MODES["日本語"], ("ja", "native"))

    def test_orthography_preserves_timing_and_original(self):
        import sys
        import types

        from engine import normalize_chinese

        class Converter:
            def __init__(self, mode):
                self.mode = mode

            def convert(self, s):
                return s.replace("软件", "軟體")

        with patch.dict(
            sys.modules, {"opencc": types.SimpleNamespace(OpenCC=Converter)}
        ):
            c = [Cue(1, 2, "软件")]
            n = normalize_chinese(c, "zh-Hant")
        self.assertEqual(n[0].text, "軟體")
        self.assertEqual(c[0].text, "软件")
        self.assertEqual((n[0].start, n[0].end), (1, 2))

    def test_report_language(self):
        self.assertIn(
            "Offline extractive notes",
            extractive_notes([Cue(0, 1, "sample speech")], "English"),
        )

    def test_link_api_mock(self):
        import sys
        import types

        from engine import download_link

        class FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def extract_info(self, url, download=False):
                return {"title": "Demo", "subtitles": {}, "automatic_captions": {}}

            def download(self, urls):
                Path(self.opts["outtmpl"].replace("%(ext)s", "m4a")).write_bytes(
                    b"mock"
                )

        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(
                sys.modules, {"yt_dlp": types.SimpleNamespace(YoutubeDL=FakeYDL)}
            ),
        ):
            subtitles, audio, title = download_link(
                "https://example.com/video", Path(d), False, "en", lambda _: None
            )
            self.assertEqual(title, "Demo")
            self.assertTrue(audio.is_file())
            self.assertEqual(subtitles, [])


if __name__ == "__main__":
    unittest.main()

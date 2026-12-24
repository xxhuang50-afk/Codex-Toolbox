"""Regression cases for offline operation, language settings and local AI."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import engine
from engine import Cue
from i18n import ASR_MODES, REPORT_LANGS
from speech_runtime import wheels


class RegressionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_local(self, path, **kwargs):
        return engine.process(
            str(path),
            self.root,
            "auto",
            "cpu",
            False,
            False,
            "extract",
            "",
            lambda _: None,
            threading.Event(),
            **kwargs,
        )

    def test_short_cues_and_repetitions(self):
        cues = [Cue(0.001, 0.017, "repeat"), Cue(1, 1.001, "repeat")]
        engine.write_outputs(self.root, "raw", cues)
        self.assertEqual(cues, engine.parse_subtitle(self.root / "raw.srt"))

    def test_utf16_and_sidecar_without_whisper(self):
        media = self.root / "film.mp4"
        media.touch()
        media.with_suffix(".srt").write_text(
            "1\n00:00:00,000 --> 00:00:02,010\n繁體字幕", encoding="utf-16"
        )
        with (
            patch("engine.transcribe", side_effect=AssertionError),
            patch("socket.socket.connect", side_effect=AssertionError),
        ):
            out = self.run_local(media)
        self.assertEqual(
            engine.parse_subtitle(out / "transcript.srt"), [Cue(0, 2.01, "繁體字幕")]
        )

    def test_json3(self):
        path = self.root / "video.json3"
        path.write_text(
            '{"events":[{"tStartMs":100,"dDurationMs":400,"segs":[{"utf8":"Hello "},{"utf8":"world"}]}]}',
            encoding="utf-8",
        )
        self.assertEqual(engine.parse_subtitle(path), [Cue(0.1, 0.5, "Hello world")])

    def test_invalid_times(self):
        path = self.root / "broken.srt"
        path.write_text("1\n00:00:03,000 --> 00:00:01,000\nbad", encoding="utf-8")
        with self.assertRaises(ValueError):
            engine.parse_subtitle(path)

    def test_no_link_secrets_saved(self):
        with patch(
            "engine.download_link", return_value=([Cue(0, 2, "ok")], None, "Demo")
        ):
            folder = self.run_local(
                "https://example.org/path?session=private", allow_link=True
            )
        self.assertNotIn(
            "private", (folder / "source.txt").read_text(encoding="utf-8-sig")
        )

    def test_reject_remote_model(self):
        with patch("engine._loopback") as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = b'{"models":[{"name":"alias","size":100,"remote_host":"example.org"}]}'
            with self.assertRaises(RuntimeError):
                engine.ensure_local_model("alias")
            with self.assertRaises(ValueError):
                engine.ensure_local_model("qwen:cloud")

    def test_local_service_redirect(self):
        with self.assertRaises(RuntimeError):
            engine._NoRedirect().redirect_request(
                None, None, 302, "", {}, "https://example.org/"
            )

    def test_preserve_sign_and_percent(self):
        self.assertFalse(engine.conservative("rate -12%", "rate 12%"))
        self.assertFalse(engine.conservative("rate 12%", "rate 12"))

    def test_language_options(self):
        self.assertEqual(len({code for code, _ in ASR_MODES.values()} - {"auto"}), 20)
        self.assertEqual(len(REPORT_LANGS), 9)

    def test_speech_lock(self):
        files = [name for _, name, _ in wheels()]
        self.assertIn("av-16.0.1-cp313-cp313-macosx_14_0_arm64.whl", files)
        self.assertTrue(
            all(name.endswith(("arm64.whl", "universal2.whl", "none-any.whl")) for name in files)
        )
        self.assertEqual(len(files), len(set(files)))

    def test_ollama_echo(self):
        with patch("engine._loopback") as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = b'{"response":"<transcript>hello</transcript>"}'
            with self.assertRaises(RuntimeError):
                engine.ollama("hello", "test")

    def test_correction_rejects_pure_deletion(self):
        self.assertFalse(engine.conservative("这次比赛大祸全胜。", "这次比赛全胜。"))
        self.assertTrue(engine.conservative("这次比赛大祸全胜。", "这次比赛大获全胜。"))

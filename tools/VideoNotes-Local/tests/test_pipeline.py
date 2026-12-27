"""Run from each platform directory with unittest discover -s ../tests."""

import json
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import engine
from engine import Cue


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.stop = threading.Event()
        self.log = []

    def process(self, source, *, force=False, online=False):
        return engine.process(
            str(source),
            self.root,
            "auto",
            "cpu",
            force,
            False,
            "extract",
            "",
            self.log.append,
            self.stop,
            allow_link=online,
        )

    def test_empty_cue_does_not_consume_next_index(self):
        path = self.root / "讲义 one.srt"
        path.write_text(
            "1\n00:00:01,000 --> 00:00:02,000\n\n"
            "2\n00:00:03,000 --> 00:00:04,000\n正文\n",
            encoding="utf-8",
        )
        self.assertEqual(engine.parse_subtitle(path), [Cue(3, 4, "正文")])

    def test_comparisons_and_subtitle_markup(self):
        path = self.root / "demo.vtt"
        path.write_text(
            "WEBVTT\n\n00:01.000 --> 00:02.000 align:start\n"
            "<v Speaker><i>3 < 5 and 6 > 4</i> &amp; <c.green>ok</c></v>\n",
            encoding="utf-8",
        )
        self.assertEqual(
            engine.parse_subtitle(path), [Cue(1, 2, "3 < 5 and 6 > 4 & ok")]
        )

    def test_vtt_comments_are_not_cues(self):
        path = self.root / "demo.vtt"
        path.write_text(
            "WEBVTT\n\nNOTE comment\n00:01.000 --> 00:02.000\nhidden\n\n"
            "id\n00:02.000 --> 00:03.000\nvisible\n",
            encoding="utf-8",
        )
        self.assertEqual(engine.parse_subtitle(path), [Cue(2, 3, "visible")])

    def test_bad_json_has_a_useful_error(self):
        path = self.root / "demo.json"
        for data in (
            None,
            [3],
            {"events": None},
            [{"text": 4}],
            [{"start": [], "text": "a"}],
        ):
            with self.subTest(data=data):
                path.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "subtitle"):
                    engine.parse_subtitle(path)

    def test_long_single_line_keeps_all_characters(self):
        text = "工作" * 5000
        parts = engine.chunks([Cue(0, 0, text)], limit=300)
        self.assertLessEqual(max(map(len, parts)), 300)
        self.assertEqual("".join(parts), text)
        with self.assertRaises(ValueError):
            engine.chunks([], limit=0)

    def test_cancelled_link_never_downloads(self):
        self.stop.set()
        with patch("engine.download_link", return_value=([], None, "")) as download:
            with self.assertRaises(InterruptedError):
                self.process("https://example.org/video", online=True)
        download.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_force_speech_despite_invalid_sidecar(self):
        media = self.root / "demo.mp4"
        media.touch()
        media.with_suffix(".srt").write_bytes(b"\xff")
        with patch("engine.transcribe", return_value=([Cue(0, 1, "ok")], [])):
            out = self.process(media, force=True)
        self.assertTrue((out / "transcript.srt").is_file())
        self.assertFalse((out / "platform_subtitles.txt").exists())

    def test_download_diagnostics_do_not_echo_link(self):
        url = "https://example.org/private?session=secret"

        class FakeYDL:
            def __init__(self, options):
                self.logger = options["logger"]

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def extract_info(self, link, download):
                self.logger.warning("warning " + link)
                self.logger.error("error " + link)
                raise RuntimeError("failed " + link)

        with patch.dict(
            sys.modules, {"yt_dlp": types.SimpleNamespace(YoutubeDL=FakeYDL)}
        ):
            with self.assertRaises(RuntimeError) as error:
                self.process(url, online=True)
        self.assertNotIn("secret", str(error.exception) + "".join(self.log))

    def test_download_title_does_not_store_url(self):
        url = "https://example.org/private?session=secret"
        with patch("engine.download_link", return_value=([Cue(0, 1, "a")], None, url)):
            out = self.process(url, online=True)
        self.assertNotIn("secret", (out / "source.txt").read_text(encoding="utf-8-sig"))

    def test_no_audio_stream_fails_before_loading_weights(self):
        for name in ("config.json", "model.bin", "tokenizer.json"):
            (self.root / name).write_bytes(b"placeholder")
        model = Mock()
        with (
            patch.dict(
                sys.modules,
                {
                    "faster_whisper": types.SimpleNamespace(WhisperModel=model),
                    "ctranslate2": types.SimpleNamespace(
                        get_supported_compute_types=lambda _: {"int8"}
                    ),
                    "av": types.SimpleNamespace(),
                },
            ),
            patch("av.open", create=True) as av_open,
        ):
            av_open.return_value.__enter__.return_value.streams.audio = []
            with self.assertRaisesRegex(RuntimeError, "No audio"):
                engine.transcribe(
                    self.root / "silent.mp4",
                    "auto",
                    "cpu",
                    self.log.append,
                    self.stop,
                    model_dir=self.root,
                )
        model.assert_not_called()

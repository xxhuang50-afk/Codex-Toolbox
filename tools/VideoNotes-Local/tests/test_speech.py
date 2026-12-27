"""Exercise download integrity and the local speech path without network access."""

import hashlib
import io
import sys
import tempfile
import threading
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock, patch

import engine
import speech_runtime as speech


class SpeechTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_cached_wheel_and_integrity_failure(self):
        data = b"valid fixture"
        lock = [
            (
                "https://example.org/example",
                "test.whl",
                hashlib.sha256(data).hexdigest(),
            )
        ]
        dest = speech.wheel_dir(self.root) / "test.whl"
        with (
            patch.object(speech, "wheels", return_value=lock),
            patch.object(speech, "urlopen") as download,
        ):
            download.return_value = io.BytesIO(b"invalid")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                speech.fetch_wheels(self.root, lambda _: None)
            self.assertEqual(list(dest.parent.iterdir()), [])
            download.return_value = io.BytesIO(data)
            speech.fetch_wheels(self.root, lambda _: None)
            speech.fetch_wheels(self.root, lambda _: None)
            self.assertEqual(dest.read_bytes(), data)
            self.assertEqual(download.call_count, 2)

    def test_incomplete_custom_model_is_preserved(self):
        config = self.root / "config.json"
        config.write_bytes(b"custom")
        with patch.object(speech, "urlopen") as download:
            with self.assertRaisesRegex(ValueError, "Incomplete custom model"):
                speech.download_default_model(self.root, lambda _: None)
        download.assert_not_called()
        self.assertEqual(config.read_bytes(), b"custom")

    def test_inference_options_and_no_telemetry_events(self):
        for name in ("config.json", "model.bin", "tokenizer.json"):
            (self.root / name).write_bytes(b"placeholder")
        av, ort, whisper, np, ct = (Mock() for _ in range(5))
        ct.get_supported_compute_types.return_value = {"int8"}
        stream = Mock()
        stream.decode.return_value = []
        av.open.return_value = nullcontext(stream)
        av.audio.resampler.AudioResampler.return_value.resample.return_value = [Mock()]
        np.concatenate.return_value = 32768.0
        model = whisper.WhisperModel.return_value

        def recognize(samples, **options):
            ort.disable_telemetry_events.assert_called_once_with()
            self.assertTrue(options["vad_filter"])
            self.assertEqual(samples, 1.0)
            return [], Mock(language="en", duration=1.0)

        model.transcribe.side_effect = recognize
        with patch.dict(
            sys.modules,
            av=av,
            numpy=np,
            ctranslate2=ct,
            onnxruntime=ort,
            faster_whisper=whisper,
        ):
            self.assertEqual(
                engine.transcribe(
                    "sample.mp4",
                    "auto",
                    "cpu",
                    lambda _: None,
                    threading.Event(),
                    model_dir=self.root,
                ),
                ([], []),
            )
        self.assertTrue(whisper.WhisperModel.call_args.kwargs["local_files_only"])
        self.assertEqual(
            av.open.call_args.kwargs["options"]["protocol_whitelist"], "file,pipe"
        )

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import default_model_path, select_compute, transcribe


class MacTests(unittest.TestCase):
    def test_external_model_path(self):
        with (
            patch("engine.sys.platform", "darwin"),
            patch("engine.Path.home", return_value=Path("/Users/demo")),
        ):
            self.assertEqual(
                default_model_path(),
                Path(
                    "/Users/demo/Library/Application Support/VideoNotes Local/models/whisper-small"
                ),
            )

    def test_cpu_int8_and_fallback(self):
        for supported, expected in [
            ({"int8", "float32"}, "int8"),
            ({"float32"}, "float32"),
        ]:
            fake = types.SimpleNamespace(
                get_supported_compute_types=lambda device, result=supported: result
            )
            with (
                patch.dict(sys.modules, {"ctranslate2": fake}),
                patch("engine.sys.platform", "darwin"),
            ):
                self.assertEqual(select_compute(), ("cpu", expected))

    def test_no_cuda(self):
        with (
            patch.dict(sys.modules, {"ctranslate2": types.SimpleNamespace()}),
            patch("engine.sys.platform", "darwin"),
        ):
            with self.assertRaises(ValueError):
                select_compute("cuda")

    def test_local_model_required(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError, "Local Whisper model missing"):
                transcribe(
                    "none.wav",
                    "auto",
                    "cpu",
                    lambda _: None,
                    types.SimpleNamespace(is_set=lambda: False),
                    model_dir=d,
                )


if __name__ == "__main__":
    unittest.main()

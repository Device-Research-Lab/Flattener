import unittest
from unittest.mock import patch

from backends import model_key, select_backend


class BackendTests(unittest.TestCase):
    def test_apple_silicon(self):
        with patch("platform.system", return_value="Darwin"), patch("platform.machine", return_value="arm64"):
            self.assertEqual(select_backend(), "mlx")
            self.assertEqual(select_backend("cpu"), "cpu")

    def test_windows_and_linux(self):
        for system in ("Windows", "Linux"):
            with self.subTest(system=system), patch("platform.system", return_value=system):
                with patch("torch.cuda.is_available", return_value=True):
                    self.assertEqual(select_backend(), "cuda")
                    self.assertEqual(select_backend("cpu"), "cpu")
                with patch("torch.cuda.is_available", return_value=False):
                    self.assertEqual(select_backend(), "cpu")
                    with self.assertRaises(ValueError):
                        select_backend("cuda")
                with self.assertRaises(ValueError):
                    select_backend("mlx")

    def test_cache_separation(self):
        self.assertEqual(model_key("paddle", "mlx"), "paddle")
        for backend in ("cpu", "cuda"):
            self.assertEqual(model_key("olmocr", backend), "torch_olmocr")

    def test_native_imports(self):
        from transformers import (
            AutoModelForImageTextToText,
            AutoProcessor,
            PaddleOCRVLForConditionalGeneration,
            Qwen2_5_VLForConditionalGeneration,
            RTDetrV2ForObjectDetection,
        )
        self.assertIn(select_backend(), ("mlx", "cuda", "cpu"))

import unittest
from unittest.mock import patch

from flattener.ocr.backends import model_key, select_backend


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

    def test_cpu_reader_only_decodes_generated_tokens(self):
        import torch
        from transformers import BatchFeature
        from flattener.ocr.backends import torch_reader

        with patch("transformers.AutoProcessor.from_pretrained") as load_processor, \
             patch("transformers.AutoModelForImageTextToText.from_pretrained") as load_model:
            processor = load_processor.return_value
            processor.return_value = BatchFeature({
                "input_ids": torch.tensor([[1, 2]]),
                "pixel_values": torch.zeros(1, 3, 8, 8),
            })
            processor.decode.return_value = "example"
            model = load_model.return_value.to.return_value.eval.return_value
            model.generate.return_value = torch.tensor([[1, 2, 3, 4, 5]])
            read = torch_reader("synthetic", "OCR:", "cpu")
            self.assertEqual(read(object(), 10), ("example", 3))
            self.assertEqual(processor.decode.call_args.args[0].tolist(), [3, 4, 5])
            self.assertEqual(model.generate.call_args.kwargs["input_ids"].dtype, torch.long)
            self.assertTrue(load_model.call_args.kwargs["local_files_only"])

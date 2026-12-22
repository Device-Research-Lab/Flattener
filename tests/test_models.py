import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flattener.models.cache import ensure_model


class ModelCache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "paddle" / "weights"
        self.enterContext(patch.dict(os.environ, FLATTENER_MODELS=tmp.name, HF_HUB_OFFLINE="0"))
        spec = dict(repo="org/model", revision="fixed", files={"weights": 3})
        self.enterContext(patch("flattener.models.cache.manifest", return_value=spec))
        self.download = self.enterContext(patch("flattener.models.cache.subprocess.run"))

    def test_download_then_reuse(self):
        def download(cmd, check):
            self.assertEqual(cmd[-1], "https://huggingface.co/org/model/resolve/fixed/weights")
            Path(cmd[cmd.index("-o") + 1]).write_bytes(b"abc")

        self.download.side_effect = download
        ensure_model("paddle")
        with patch.dict(os.environ, HF_HUB_OFFLINE="1"):
            ensure_model("paddle")
        self.download.assert_called_once()
        self.assertEqual(self.dest.read_bytes(), b"abc")

    def test_incomplete_download_does_not_replace_existing_file(self):
        self.dest.parent.mkdir()
        self.dest.write_bytes(b"x")
        with self.assertRaises(ValueError):
            ensure_model("paddle")
        self.assertEqual(self.dest.read_bytes(), b"x")
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])

    def test_missing_offline(self):
        with patch.dict(os.environ, HF_HUB_OFFLINE="1"), self.assertRaises(FileNotFoundError):
            ensure_model("paddle")
        self.download.assert_not_called()

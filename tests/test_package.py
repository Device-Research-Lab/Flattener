import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flattener.models.cache import cache_root, manifest


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_launchers_match(self):
        def help_text(*args, cwd):
            return subprocess.check_output(
                [sys.executable, *args, "--help"], cwd=cwd, text=True
            )

        with tempfile.TemporaryDirectory() as tmp:
            script_help = help_text(ROOT / "flatten.py", cwd=tmp)
        self.assertIn("--backend", script_help)
        self.assertEqual(script_help, help_text("-m", "flattener", cwd=ROOT))

    def test_bundled_manifests_and_existing_cache(self):
        with patch.dict(os.environ):
            os.environ.pop("FLATTENER_MODELS", None)
            self.assertEqual(cache_root(), ROOT / "results/models")
        for name in ("heron", "paddle", "olmocr", "torch_paddle", "torch_olmocr"):
            with self.subTest(name=name):
                spec = manifest(name)
                self.assertTrue(spec["files"])
                self.assertRegex(spec["revision"], r"^[0-9a-f]{40}$")

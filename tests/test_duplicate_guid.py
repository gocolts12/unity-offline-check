import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/unity_meta.py"


class DuplicateGuidTest(unittest.TestCase):
    def test_duplicate_guids(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / "Assets"
            assets.mkdir()
            command = [sys.executable, SCRIPT, "--assets", assets]
            guid = "abcdef12" * 4
            for name, value in [("A", guid), ("B", guid.upper()), ("C", "1" * 32)]:
                (assets / name).touch()
                (assets / (name + ".meta")).write_text(
                    f"fileFormatVersion: 2\nguid: {value}\n  reference:\n    guid: {guid}\n", encoding="utf-8"
                )
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(guid, result.stdout)
            report = subprocess.run(command + ["--json"], capture_output=True, text=True)
            self.assertEqual(report.returncode, 1)
            self.assertEqual(json.loads(report.stdout)["duplicate_guids"],
                             {guid: ["Assets/A.meta", "Assets/B.meta"]})
            clean = subprocess.run(command + ["--ignore", "B.meta", "--json"],
                                   capture_output=True, text=True)
            self.assertEqual(clean.returncode, 0)
            self.assertNotIn("duplicate_guids", json.loads(clean.stdout))

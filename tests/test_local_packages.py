import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

GENERATOR = Path(__file__).resolve().parents[1] / "scripts/offline_unity_compile/generate_projects.py"


class LocalPackagesTest(unittest.TestCase):
    def generate(self, files):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        for path, value in files.items():
            file = root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(value) if isinstance(value, dict) else value, encoding="utf-8")
        out = root / "out"
        subprocess.run([sys.executable, GENERATOR, "--project", root, "--cache", root / "cache",
                        "--out", out, "--stubs", root / "stubs"], check=True)
        for target in json.loads((out / "summary.json").read_text())["passes"]:
            self.assertEqual(target["problems"], [])
        return out

    def test_cross_package_references_and_editor_filter(self):
        guid = "abcdef0123456789abcdef0123456789"
        out = self.generate({
            "Assets/Game.asmdef": {"name": "Game", "references": ["Embedded"]},
            "Assets/Game.cs": "",
            "Packages/manifest.json": {"dependencies": {"com.local": "file:../Local Code"}},
            "Packages/embedded/package.json": {"name": "com.embedded"},
            "Packages/embedded/Runtime/E.asmdef": {"name": "Embedded", "references": ["GUID:" + guid]},
            "Packages/embedded/Runtime/E.cs": "",
            "Packages/embedded/Editor/Tools.asmdef": {"name": "Tools", "includePlatforms": ["Editor"]},
            "Packages/embedded/Editor/Tools.cs": "",
            "Packages/embedded/Loose.cs": "",
            "Packages/embedded/Samples~/Bad.asmdef": "ignored",
            "Local Code/package.json": {"name": "com.local", "version": "1.0.0"},
            "Local Code/L.asmdef": {"name": "Local"},
            "Local Code/L.asmdef.meta": "guid: " + guid,
            "Local Code/L.cs": "",
            "Local Code/Extra/E.asmref": {"reference": "Embedded"},
            "Local Code/Extra/More.cs": "",
        })
        for target in ("editor", "player"):
            proj = out / target / "proj"
            self.assertEqual((proj / "Tools/Tools.csproj").exists(), target == "editor")
            self.assertFalse((proj / "Assembly-CSharp").exists())
            for name, ref in (("Game", "Embedded"), ("Embedded", "Local")):
                tree = ET.parse(proj / name / (name + ".csproj"))
                self.assertIn(ref, [Path(x.get("Include")).stem for x in tree.findall(".//ProjectReference")])
            for name, expected in (("Embedded", {"E.cs", "More.cs"}), ("Local", {"L.cs"})):
                tree = ET.parse(proj / name / (name + ".csproj"))
                self.assertEqual({Path(x.get("Include")).name for x in tree.findall(".//Compile")},
                                 expected)

    def test_embedded_package_overrides_manifest_and_stub(self):
        out = self.generate({
            "Assets/Game.asmdef": {"name": "Game", "versionDefines": [
                {"name": "com.unity.burst", "expression": "1.0.0", "define": "HAS_BURST"}]},
            "Assets/Game.cs": "",
            "Packages/manifest.json": {"dependencies": {"com.unity.burst": "file:../Other"}},
            "Packages/Burst/package.json": {"name": "com.unity.burst", "version": "1.2.0"},
            "Packages/Burst/B.asmdef": {"name": "Unity.Burst"},
            "Packages/Burst/B.cs": "",
            "Other/package.json": {"name": "com.unity.burst"},
            "Other/B.asmdef": "ignored",
        })
        for target in ("editor", "player"):
            proj = out / target / "proj"
            burst = ET.parse(proj / "Unity.Burst/Unity.Burst.csproj")
            self.assertEqual(Path(burst.find(".//Compile").get("Include")).name, "B.cs")
            game = ET.parse(proj / "Game/Game.csproj")
            self.assertIn("HAS_BURST", game.findtext(".//DefineConstants").split(";"))

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = "a" * 32
PACKAGE = "b" * 32
UNKNOWN = "c" * 32
HEADER = "%YAML 1.1\n--- !u!114 &1\nMonoBehaviour:\n"


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "My Game"
        self.assets = self.project / "Assets"
        self.assets.mkdir(parents=True)

    def check_refs(self, *args, status=0, wrapper=False):
        cmd = (["bash", str(ROOT / "unity-offline-check"), "refs"] if wrapper else
               [sys.executable, str(ROOT / "scripts/unity_refs.py")])
        result = subprocess.run([*cmd, "--project", str(self.project), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        return result.stdout

    def test_script_and_asset_diagnostics(self):
        (self.assets / "A.prefab").write_text(
            HEADER + f"  m_Script: {{fileID: 11500000, guid: {UNKNOWN}, type: 3}}\n")
        (self.assets / "B.unity").write_text(HEADER + f"  guid: {LOCAL}\n")
        (self.assets / "C.asset").write_text(HEADER + "  m_Script: {fileID: 0}\n")
        rows = json.loads(self.check_refs("--json", status=1))["broken"]
        self.assertEqual([(r["path"], r["line"], r["guid"]) for r in rows], [
            ("Assets/A.prefab", 4, UNKNOWN), ("Assets/B.unity", 4, LOCAL),
            ("Assets/C.asset", 4, None),
        ])
        text = self.check_refs("--quiet", wrapper=True, status=1)
        self.assertIn("Assets/A.prefab:4", text)
        self.assertIn("missing script", text)
        self.assertIn("Assets/B.unity:4", text)

    def test_local_package_builtin_and_explicit_exceptions(self):
        package = self.project / "Packages" / "embedded"
        package.mkdir(parents=True)
        for directory, guid in [(self.assets, LOCAL), (package, PACKAGE)]:
            (directory / "Example.cs").touch()
            (directory / "Example.cs.meta").write_text(f"fileFormatVersion: 2\nguid: {guid}\n")
        guids = [LOCAL.upper(), PACKAGE, "0000000000000000f000000000000000", UNKNOWN]
        (self.assets / "List.asset").write_text(
            HEADER + "".join(f"  - {{fileID: 1, guid: {g}, type: 3}}\n" for g in guids))
        rows = json.loads(self.check_refs("--json", status=1))["broken"]
        self.assertEqual([r["guid"] for r in rows], [UNKNOWN])
        result = self.check_refs("--allow-guid", UNKNOWN.upper(), "--json", wrapper=True)
        self.assertEqual(json.loads(result), {"broken": []})

    def test_orphan_metadata_does_not_hide_missing_target(self):
        (self.assets / "Lost.cs.meta").write_text(f"guid: {UNKNOWN}\n")
        (self.assets / "A.asset").write_text(HEADER + f"  guid: {UNKNOWN}\n")
        self.assertIn(UNKNOWN, self.check_refs(status=1))

    def test_skip_non_yaml_comments_quoted_text_and_ignored_files(self):
        (self.assets / "Binary.asset").write_bytes(b"\x00\xffguid: " + UNKNOWN.encode())
        (self.assets / "Notes.asset").write_text(
            HEADER + f'  # guid: {UNKNOWN}\n  text: "look, guid: {UNKNOWN}"\n')
        (self.assets / "Ignored.prefab").write_text(HEADER + f"  guid: {UNKNOWN}\n")
        self.assertEqual(json.loads(self.check_refs("--json", "--ignore", "Ignored.prefab"))["broken"], [])

    def test_invalid_arguments(self):
        self.check_refs("--allow-guid", "abc", status=2)
        self.assets.rmdir()
        self.check_refs(status=2)

    def test_nested_project_and_multiple_references(self):
        nested = self.project / "unity"
        nested.mkdir()
        self.assets.rename(nested / "Assets")
        scene = nested / "Assets" / "Scene.unity"
        scene.write_text(HEADER + f"  items: [{{guid: {LOCAL}}}, {{guid: {UNKNOWN}}}]\n",
                         encoding="utf-8-sig")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/unity_refs.py"), "--json"],
                                cwd=self.project, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        rows = json.loads(result.stdout)["broken"]
        self.assertEqual([(r["line"], r["guid"]) for r in rows], [(4, LOCAL), (4, UNKNOWN)])

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/unity_meta.py"


def test_malformed_meta_reported(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    good = "fileFormatVersion: 2\nguid: " + "a" * 32 + "\n"
    cases = {"Good": good, "NoVersion": "guid: " + "b" * 32 + "\n",
             "BadGuid": "fileFormatVersion: 2\nguid: XYZ\n", "Upper": "fileFormatVersion: 2\nguid: " + "C" * 32 + "\n",
             "NoGuid": "fileFormatVersion: 2\n"}
    for name, text in cases.items():
        (assets / name).touch()
        (assets / f"{name}.meta").write_text(text)
    command = [sys.executable, SCRIPT, "--assets", assets]
    result = subprocess.run([*command, "--json"], capture_output=True, text=True)
    assert result.returncode == 1
    bad = {item["path"]: item["reason"] for item in json.loads(result.stdout)["malformed"]}
    assert sorted(bad) == ["Assets/BadGuid.meta", "Assets/NoGuid.meta", "Assets/NoVersion.meta", "Assets/Upper.meta"]
    assert bad["Assets/NoVersion.meta"] == "missing fileFormatVersion"
    text = subprocess.run(command, capture_output=True, text=True).stdout
    assert "malformed .meta (missing or invalid guid): Assets/BadGuid.meta" in text
    for index, name in enumerate(cases):
        (assets / f"{name}.meta").write_text(f"fileFormatVersion: 2\nguid: {index:032x}\n")
    assert subprocess.run([*command, "--json"], capture_output=True, text=True).returncode == 0

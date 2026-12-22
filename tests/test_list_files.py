import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "offline_shader_compile.py"


def test_list_files_prints_discovered_shaders_without_compiler(tmp_path):
    assets = tmp_path / "Assets" / "Shaders"
    assets.mkdir(parents=True)
    (assets / "Water.shader").write_text("Shader \"Test/Water\" {}", encoding="utf-8")
    (assets / "Helper.hlsl").write_text("float f() { return 1.0; }", encoding="utf-8")
    (assets / "Notes.txt").write_text("ignore me", encoding="utf-8")

    env = dict(os.environ, UNITY_SHADER_COMPILER="none")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--project", str(tmp_path), "--list-files"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    assert any(line.endswith("Assets/Shaders/Helper.hlsl") for line in lines)
    assert any(line.endswith("Assets/Shaders/Water.shader") for line in lines)
    assert not any("Notes.txt" in line for line in lines)
    assert "skipped" not in proc.stdout.lower()


def test_list_files_respects_assets_subdir_and_json(tmp_path):
    custom = tmp_path / "CustomAssets"
    custom.mkdir(parents=True)
    (custom / "Lit.shader").write_text("Shader \"Test/Lit\" {}", encoding="utf-8")
    (tmp_path / "Assets").mkdir()
    (tmp_path / "Assets" / "Ignored.shader").write_text("Shader \"Test/Ignored\" {}", encoding="utf-8")

    env = dict(os.environ, UNITY_SHADER_COMPILER="none")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--project",
            str(tmp_path),
            "--assets-subdir",
            "CustomAssets",
            "--list-files",
            "--json",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert len(payload["files"]) == 1
    assert payload["files"][0].endswith("CustomAssets/Lit.shader")

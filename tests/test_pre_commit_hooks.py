import os
import re
import shlex
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
HOOKS_FILE = ROOT / ".pre-commit-hooks.yaml"
REQUIRED_KEYS = {"id", "name", "entry", "language"}


def load_hooks():
    data = yaml.safe_load(HOOKS_FILE.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data
    return {hook["id"]: hook for hook in data}


def test_pre_commit_hooks_schema():
    hooks = load_hooks()
    assert set(hooks) == {"unity-meta-check", "unity-meta-fix", "unity-shader-check"}

    for hook_id, hook in hooks.items():
        assert REQUIRED_KEYS.issubset(hook), f"{hook_id} missing required keys"
        assert hook["language"] == "script"
        cmd = shlex.split(hook["entry"])
        exe = ROOT / cmd[0]
        assert exe.is_file() and os.access(exe, os.X_OK), f"{exe} must be executable"
        re.compile(hook["files"])


def test_hook_file_patterns():
    hooks = load_hooks()
    meta_re = re.compile(hooks["unity-meta-check"]["files"])
    shader_re = re.compile(hooks["unity-shader-check"]["files"])

    assert meta_re.search("Assets/Scripts/Player.cs")
    assert meta_re.search("unity/Assets/Prefabs/Door.prefab")
    assert not meta_re.search("README.md")

    assert shader_re.search("Assets/Shaders/Toon.shader")
    assert shader_re.search("unity/Assets/Shaders/Lighting.hlsl")
    assert not shader_re.search("Assets/Scripts/Player.cs")


def test_meta_hooks_run_against_temp_project(tmp_path):
    hooks = load_hooks()
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Player.cs").write_text("public class Player {}", encoding="utf-8")

    check_cmd = shlex.split(hooks["unity-meta-check"]["entry"])
    fix_cmd = shlex.split(hooks["unity-meta-fix"]["entry"])

    check_res = subprocess.run(
        [str(ROOT / check_cmd[0]), *check_cmd[1:]],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert check_res.returncode == 1
    assert "missing .meta: Assets/Player.cs" in check_res.stdout

    fix_res = subprocess.run(
        [str(ROOT / fix_cmd[0]), *fix_cmd[1:]],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert fix_res.returncode == 0
    assert (assets / "Player.cs.meta").is_file()

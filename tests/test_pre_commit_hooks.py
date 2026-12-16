import os
import re
import shlex
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
HOOKS_FILE = ROOT / ".pre-commit-hooks.yaml"
EXAMPLE_SHADER = ROOT / "examples" / "minimal-unity-project" / "Assets" / "MinimalUnlit.shader"
REQUIRED_KEYS = {"id", "name", "entry", "language"}
ALLOWED_KEYS = {
    "id",
    "name",
    "entry",
    "language",
    "description",
    "files",
    "exclude",
    "types",
    "types_or",
    "exclude_types",
    "pass_filenames",
    "require_serial",
    "always_run",
    "fail_fast",
    "verbose",
    "args",
    "stages",
    "minimum_pre_commit_version",
    "additional_dependencies",
    "alias",
    "language_version",
}


def load_hooks():
    data = yaml.safe_load(HOOKS_FILE.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data
    hooks = {}
    for item in data:
        assert isinstance(item, dict)
        assert REQUIRED_KEYS.issubset(item), f"{item!r} missing required keys"
        hook_id = item["id"]
        assert isinstance(hook_id, str) and hook_id
        assert hook_id not in hooks, f"duplicate hook id: {hook_id}"
        hooks[hook_id] = item
    return hooks


def test_pre_commit_hooks_schema():
    hooks = load_hooks()
    assert set(hooks) == {"unity-meta-check", "unity-meta-fix", "unity-shader-check"}

    for hook_id, hook in hooks.items():
        unknown = set(hook) - ALLOWED_KEYS
        assert not unknown, f"{hook_id} has unknown pre-commit keys: {sorted(unknown)}"
        for key in ("id", "name", "entry", "language", "description", "files"):
            assert isinstance(hook[key], str) and hook[key].strip(), f"{hook_id}.{key} must be a non-empty string"
        assert isinstance(hook["pass_filenames"], bool), f"{hook_id}.pass_filenames must be a bool"
        assert hook["language"] == "script"
        cmd = shlex.split(hook["entry"])
        exe = ROOT / cmd[0]
        assert exe.is_file() and os.access(exe, os.X_OK), f"{exe} must be executable"
        re.compile(hook["files"])

    assert hooks["unity-meta-check"]["pass_filenames"] is False
    assert hooks["unity-meta-fix"]["pass_filenames"] is False
    assert hooks["unity-shader-check"]["pass_filenames"] is True


def test_hook_file_patterns():
    hooks = load_hooks()
    meta_re = re.compile(hooks["unity-meta-check"]["files"])
    meta_fix_re = re.compile(hooks["unity-meta-fix"]["files"])
    shader_re = re.compile(hooks["unity-shader-check"]["files"])

    for pattern in (meta_re, meta_fix_re):
        assert pattern.search("Assets/Scripts/Player.cs")
        assert pattern.search("unity/Assets/Prefabs/Door.prefab")
        assert not pattern.search("README.md")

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

    recheck_res = subprocess.run(
        [str(ROOT / check_cmd[0]), *check_cmd[1:]],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert recheck_res.returncode == 0


def test_shader_hook_checks_passed_files(tmp_path):
    hooks = load_hooks()
    assets = tmp_path / "Assets"
    assets.mkdir()
    shutil.copy(EXAMPLE_SHADER, assets / "Good.shader")
    (assets / "Broken.shader").write_text('Shader "Broken" { SubShader { Pass { HLSLPROGRAM\n', encoding="utf-8")

    compiler = tmp_path / "dxc"
    compiler.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    compiler.chmod(compiler.stat().st_mode | stat.S_IEXEC)

    shader_cmd = shlex.split(hooks["unity-shader-check"]["entry"])
    env = dict(os.environ, UNITY_SHADER_COMPILER=str(compiler))

    good_res = subprocess.run(
        [str(ROOT / shader_cmd[0]), *shader_cmd[1:], "Assets/Good.shader"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert good_res.returncode == 0, good_res.stderr
    assert "1 files (1 .shader, 0 .hlsl)" in good_res.stdout

    broken_res = subprocess.run(
        [str(ROOT / shader_cmd[0]), *shader_cmd[1:], "Assets/Broken.shader"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert broken_res.returncode == 1

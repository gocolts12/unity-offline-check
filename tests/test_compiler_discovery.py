"""Offline regression tests for macOS compiler discovery."""
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader


def test_vulkan_sdk_discovery(tmp_path, monkeypatch):
    monkeypatch.delenv("UNITY_SHADER_COMPILER", raising=False)
    monkeypatch.delenv("VULKAN_SDK", raising=False)
    for version in ("1.3.9", "1.3.10"):
        compiler = tmp_path / "VulkanSDK" / version / "macOS/bin/dxc"
        compiler.parent.mkdir(parents=True)
        compiler.write_text("#!/bin/sh\nexit 0\n")
        compiler.chmod(0o755)
    with (
        patch.object(shader.sys, "platform", "darwin"),
        patch.object(shader.shutil, "which", return_value=None),
        patch.object(shader.Path, "home", return_value=tmp_path),
        patch.object(shader.Path, "is_file", autospec=True,
                     side_effect=lambda path: str(path).startswith(str(tmp_path)) and path.exists()),
    ):
        found, source = shader.find_compiler()
    assert found == tmp_path / "VulkanSDK/1.3.10/macOS/bin/dxc"
    assert source == "Vulkan SDK"


def test_explicit_skip_has_priority():
    assert shader.find_compiler("none") == (None, "--compiler=none")


@pytest.mark.parametrize("prefix", ["/opt/homebrew", "/usr/local"])
def test_homebrew_discovery(prefix, monkeypatch):
    monkeypatch.delenv("UNITY_SHADER_COMPILER", raising=False)
    candidate = Path(prefix) / "bin/dxc"
    with (
        patch.object(shader.sys, "platform", "darwin"),
        patch.object(shader.shutil, "which", return_value=None),
        patch.object(shader.Path, "is_file", autospec=True, side_effect=lambda path: path == candidate),
        patch.object(shader.os, "access", side_effect=lambda path, mode: path == candidate),
    ):
        assert shader.find_compiler() == (candidate, "Homebrew")

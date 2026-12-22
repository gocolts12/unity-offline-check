"""--list-files prints what the shader check would discover, without a compiler."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import offline_shader_compile as shader  # noqa: E402


@pytest.fixture
def project(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("--list-files must not look for or run a compiler")

    monkeypatch.setattr(shader, "find_compiler", fail)
    monkeypatch.setattr(shader, "run_compiler", fail)
    for name in ("Assets/Toon.shader", "Assets/Lib/Noise.hlsl", "Assets/Player.cs", "Other/Extra.shader"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    return tmp_path


@pytest.mark.parametrize("flags, expected", [
    ([], ["Assets/Lib/Noise.hlsl", "Assets/Toon.shader"]),
    (["--require-compiler"], ["Assets/Lib/Noise.hlsl", "Assets/Toon.shader"]),
    (["--assets-subdir", "Other"], ["Other/Extra.shader"]),
    (["--assets-subdir", "Missing"], []),
])
def test_list_files_prints_discovered_shaders(project, capsys, flags, expected):
    assert shader.main(["--project", str(project), "--list-files", *flags]) == 0
    assert capsys.readouterr().out.splitlines() == expected


@pytest.mark.parametrize("extra", ["--json", "Assets/Toon.shader"])
def test_list_files_rejects_json_and_paths(project, extra):
    with pytest.raises(SystemExit) as exc:
        shader.main(["--project", str(project), "--list-files", extra])
    assert exc.value.code == 2

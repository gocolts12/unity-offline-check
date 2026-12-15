import json
import subprocess
from pathlib import Path

import pytest

CLI = Path(__file__).resolve().parents[1] / "unity-offline-check"


def report(project, compiler, *args, status=0):
    result = subprocess.run(
        [str(CLI), "shaders", "--project", str(project), "--compiler", str(compiler), "--json", *args],
        capture_output=True, text=True,
    )
    assert result.returncode == status, result.stderr
    assert result.stderr == ""
    return json.loads(result.stdout)


@pytest.fixture
def assets(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Main.shader").write_text(
        'HLSLPROGRAM\n#pragma vertex vert\n#pragma fragment frag\n#include "Shared.hlsl"\nENDHLSL\n'
    )
    (assets / "Shared.hlsl").touch()
    (assets / "Other.hlsl").touch()
    return assets


def compiler(project, name, body):
    path = project / name
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)
    return path


def test_json_lists_covered_files_once_even_with_verbose(tmp_path, assets):
    dxc = compiler(tmp_path, "dxc", "exit 0")
    assert report(tmp_path, dxc, "-v") == {
        "status": "passed", "compiler": "dxc", "errors": [],
        "files": ["Assets/Main.shader", "Assets/Other.hlsl", "Assets/Shared.hlsl"],
    }


@pytest.mark.parametrize("name, diagnostic", [
    ("dxc", ":7:3: fatal error: unknown name"),
    ("fxc", "(7,3-5): error X3004: unknown name"),
])
def test_json_maps_errors_to_sources_and_deduplicates_stages(tmp_path, assets, name, diagnostic):
    shared = assets / "Shared.hlsl"
    tool = compiler(tmp_path, name, f"echo '{shared}{diagnostic}' >&2\n"
                                    "echo 'Assets/Main.shader:4:1: error: bad include' >&2\nexit 1")
    assert report(tmp_path, tool, "-q", str(shared), status=1) == {
        "status": "failed", "compiler": name,
        "files": ["Assets/Main.shader", "Assets/Shared.hlsl"],
        "errors": [
            {"file": "Assets/Shared.hlsl", "line": 7, "column": 3, "message": diagnostic.split(": ", 1)[1]},
            {"file": "Assets/Main.shader", "line": 4, "column": 1, "message": "error: bad include"},
        ],
    }


def test_json_retains_failure_without_location(tmp_path, assets):
    tool = compiler(tmp_path, "dxc", "echo 'compiler failed' >&2\nexit 1")
    result = report(tmp_path, tool, str(assets / "Other.hlsl"), status=1)
    assert result["errors"] == [
        {"file": "Assets/Other.hlsl", "line": None, "column": None, "message": "compiler failed"},
    ]


def test_json_distinguishes_skipped_from_required_compiler(tmp_path):
    skipped = report(tmp_path, "none")
    assert skipped["status"] == "skipped"
    assert skipped["compiler"] is None
    assert skipped["files"] == skipped["errors"] == []
    required = report(tmp_path, "none", "--require-compiler", status=2)
    assert required["status"] == "failed"
    assert required["compiler"] is None
    assert "no shader compiler" in required["errors"][0]["message"]


def test_json_reports_invalid_path_and_shader_before_compiling(tmp_path, assets):
    tool = compiler(tmp_path, "dxc", "exit 0")
    invalid = report(tmp_path, tool, "missing.shader", status=2)
    assert invalid["status"] == "failed"
    assert invalid["errors"][0]["file"] == "missing.shader"
    (assets / "Main.shader").write_text("\nHLSLPROGRAM\n")
    failed = report(tmp_path, tool, status=1)
    assert failed["status"] == "failed"
    assert failed["files"] == []
    assert failed["errors"][0]["file"] == "Assets/Main.shader"
    assert failed["errors"][0]["line"] == 2
    assert "no ENDHLSL" in failed["errors"][0]["message"]

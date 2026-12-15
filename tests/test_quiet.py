"""--quiet keeps only errors and each check's final PASS/FAIL line."""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
EXAMPLE = ROOT / "examples" / "minimal-unity-project"
sys.path.insert(0, str(SCRIPTS))

import offline_shader_compile as shader  # noqa: E402
import unity_meta  # noqa: E402


def executable(path, body):
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


# ---------------------------------------------------------------- unity_meta.py

MISSING = "missing .meta: Assets/Player.cs"
ORPHAN = "orphaned .meta (its asset is gone): Assets/Deleted.cs.meta"
HINT = "Correct case-only .meta renames, delete true orphans, then re-run with --fix"
META_FAILED = "unity_meta: FAILED: 1 missing, 1 orphaned .meta file(s)"
META_PASSED = "unity_meta: all passed: no missing or orphaned .meta files"


@pytest.fixture
def assets(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Player.cs").touch()
    return assets


@pytest.mark.parametrize("flags, expected", [
    ([], [MISSING, ORPHAN, HINT, META_FAILED]),
    (["--quiet"], [MISSING, ORPHAN, META_FAILED]),
])
def test_meta_quiet_keeps_problems_and_result_but_drops_the_hint(assets, capsys, flags, expected):
    (assets / "Deleted.cs.meta").touch()
    assert unity_meta.main(["--assets", str(assets), *flags]) == 1
    assert capsys.readouterr().out.splitlines() == expected


@pytest.mark.parametrize("flags, expected", [
    ([], ["wrote Assets/Player.cs.meta", META_PASSED + "; wrote 1 with --fix"]),
    (["-q"], [META_PASSED + "; wrote 1 with --fix"]),
])
def test_meta_quiet_fix_prints_only_the_result(assets, capsys, flags, expected):
    assert unity_meta.main(["--assets", str(assets), "--fix", *flags]) == 0
    assert capsys.readouterr().out.splitlines() == expected
    assert (assets / "Player.cs.meta").is_file()

    assert unity_meta.main(["--assets", str(assets), *flags]) == 0
    assert capsys.readouterr().out.splitlines() == [META_PASSED]


def test_meta_quiet_leaves_json_unchanged(assets, capsys):
    assert unity_meta.main(["--assets", str(assets), "--json", "--fix", "--quiet"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "missing": [], "orphans": [], "fixed": ["Assets/Player.cs.meta"],
    }


# ---------------------------------------------------------------- offline_shader_compile.py

SHADER_ERROR = "Assets/MinimalUnlit.shader:21:5: error: use of undeclared identifier oops"


def run_shader_check(tmp_path, capsys, *flags):
    """Compiles the example project with a fake dxc that fails every compile with SHADER_ERROR."""
    compiler = executable(tmp_path / "dxc", f"echo '{SHADER_ERROR}' >&2\nexit 1\n")
    code = shader.main(["--project", str(EXAMPLE), "--compiler", str(compiler), *flags])
    out, err = capsys.readouterr()
    return code, out.splitlines(), err.splitlines()


def test_shader_quiet_failure_prints_errors_and_ends_with_the_failed_line(tmp_path, capsys):
    code, out, err = run_shader_check(tmp_path, capsys, "--quiet")
    assert code == 1
    assert out == []
    header, error, result = err
    assert header.startswith("== examples/minimal-unity-project/Assets/MinimalUnlit.shader:18 ")
    assert error == SHADER_ERROR
    assert result.startswith("offline_shader_compile: FAILED: 2 of 2 compiles; ")


def test_shader_default_failure_still_lists_error_locations(tmp_path, capsys):
    code, out, err = run_shader_check(tmp_path, capsys)
    assert code == 1
    assert "" in err
    assert err[-1] == "  error at Assets/MinimalUnlit.shader:21"


def test_shader_quiet_skip_notice_drops_the_install_hint(capsys):
    args = ["--project", str(EXAMPLE), "--compiler", "none"]
    assert shader.main(args) == 0
    assert "Install the Windows SDK" in capsys.readouterr().out
    assert shader.main([*args, "-q"]) == 0
    assert capsys.readouterr().out == "offline_shader_compile: skipped, no shader compiler (--compiler=none).\n"


def test_shader_rejects_quiet_with_verbose(capsys):
    with pytest.raises(SystemExit) as exit_info:
        shader.main(["--quiet", "--verbose"])
    assert exit_info.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


# ---------------------------------------------------------------- offline_unity_compile.sh

CS_ERROR = "Assets/MinimalRotator.cs(9,13): error CS0103: The name 'oops' does not exist in the current context"
BUILD_ERRORS = "build-errors.txt"


@pytest.fixture
def toolchain(tmp_path):
    """A filled C# cache, and an environment whose `dotnet` fails with the lines in BUILD_ERRORS if it exists."""
    cache = tmp_path / "cache"
    for folder in ("Managed/UnityEngine", "test-framework/UnityEngine.TestRunner"):
        (cache / folder).mkdir(parents=True)
    for name in ("Managed/Newtonsoft.Json.dll", "nunit.framework.dll", ".complete"):
        (cache / name).touch()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    errors = tmp_path / BUILD_ERRORS
    executable(bin_dir / "dotnet", f'[ -f "{errors}" ] || exit 0\ncat "{errors}"\nexit 1\n')
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", TMPDIR=str(tmp_path))
    return cache, env


def run_csharp_check(toolchain, *flags, project=EXAMPLE):
    cache, env = toolchain
    return subprocess.run(
        [str(SCRIPTS / "offline_unity_compile.sh"), "--project", str(project), "--cache", str(cache), *flags],
        capture_output=True, text=True, env=env,
    )


def test_csharp_quiet_pass_prints_only_the_result_line(toolchain):
    default = run_csharp_check(toolchain)
    assert default.returncode == 0, default.stderr
    assert "Using the Unity files cached in" in default.stdout
    assert "== Summary ==" in default.stdout

    proc = run_csharp_check(toolchain, "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    [result] = proc.stdout.splitlines()
    assert result.startswith("RESULT: PASS. Unity C# compiles against ")


def test_csharp_quiet_failure_prints_errors_then_the_result_line(toolchain, tmp_path):
    (tmp_path / BUILD_ERRORS).write_text(CS_ERROR + " [/work/all.csproj]\n", encoding="utf-8")
    proc = run_csharp_check(toolchain, "-q")
    assert proc.returncode == 1, proc.stderr
    *errors, result = proc.stdout.splitlines()
    assert errors == [CS_ERROR, CS_ERROR]  # the editor pass, then the player pass
    assert result.startswith("RESULT: FAIL, 2 compile error(s) in Unity C# ")


def test_csharp_quiet_hides_project_generator_notes(toolchain, tmp_path):
    project = tmp_path / "project"
    (project / "Assets").mkdir(parents=True)
    (project / "Assets" / "Game.asmdef").write_text(
        json.dumps({"name": "Game", "references": ["Unknown.Package"]}), encoding="utf-8")
    (project / "Assets" / "Hello.cs").write_text("public class Hello {}", encoding="utf-8")
    note = "Game references Unknown.Package, which this script does not know"

    assert note in run_csharp_check(toolchain, project=project).stdout
    proc = run_csharp_check(toolchain, "--quiet", project=project)
    assert proc.returncode == 0, proc.stderr
    assert note not in proc.stdout + proc.stderr


def test_csharp_quiet_still_prints_the_kept_folder(toolchain, tmp_path):
    proc = run_csharp_check(toolchain, "--quiet", "--keep")
    assert proc.returncode == 0, proc.stderr
    result, kept = proc.stdout.splitlines()
    assert result.startswith("RESULT: PASS. ")
    assert kept.startswith(f"Generated projects kept in {tmp_path}")


def test_csharp_rejects_quiet_with_verbose(toolchain):
    proc = run_csharp_check(toolchain, "--quiet", "--verbose")
    assert proc.returncode == 2
    assert "--quiet and --verbose cannot be used together" in proc.stderr


# ---------------------------------------------------------------- unity-offline-check all

def test_all_quiet_prints_one_result_line_per_check(toolchain):
    cache, env = toolchain
    proc = subprocess.run(
        [str(ROOT / "unity-offline-check"), "all", "--project", str(EXAMPLE), "--cache", str(cache), "--quiet"],
        capture_output=True, text=True, env=dict(env, UNITY_SHADER_COMPILER="none"),
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    meta, shaders, csharp = proc.stdout.splitlines()
    assert meta == META_PASSED
    assert shaders == "offline_shader_compile: skipped, no shader compiler (UNITY_SHADER_COMPILER=none)."
    assert csharp.startswith("RESULT: PASS. ")

import subprocess
import sys
from pathlib import Path

STUBS = Path(__file__).resolve().parents[1] / "scripts" / "offline_unity_compile"


def test_unity_burst_references(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Jobs.asmdef").write_text('{"name":"Jobs","references":["Unity.Burst"]}')
    (assets / "Jobs.cs").write_text(
        "using Unity.Burst;\n"
        "[BurstCompile(FloatPrecision.Standard, FloatMode.Fast, CompileSynchronously = true)]\n"
        "struct Jobs { int Hash() => BurstRuntime.GetHashCode32<Jobs>(); }\n"
    )
    cache = tmp_path / "cache"
    core = cache / "Managed" / "UnityEngine" / "UnityEngine.CoreModule.dll"
    core.parent.mkdir(parents=True)
    core.touch()
    out = tmp_path / "out"

    subprocess.run([
        sys.executable, STUBS / "generate_projects.py", "--project", tmp_path,
        "--cache", cache, "--out", out, "--stubs", STUBS,
    ], check=True)

    for target in ("editor", "player"):
        projects = out / target / "proj"
        stub = projects / "Unity.Burst" / "Unity.Burst.csproj"
        xml = stub.read_text(encoding="utf-8")
        assert str(STUBS / "UnityBurstStub.cs") in xml
        assert str(core) in xml
        assert str(stub) in (projects / "Jobs" / "Jobs.csproj").read_text(encoding="utf-8")


def test_unity_burst_stub_api_surface():
    src = (STUBS / "UnityBurstStub.cs").read_text(encoding="utf-8")
    assert "namespace Unity.Burst" in src
    for name in ("class BurstCompileAttribute", "static class BurstRuntime",
                 "enum FloatMode", "enum FloatPrecision"):
        assert name in src
    for member in ("Default", "Strict", "Deterministic", "Fast",
                   "Standard", "High", "Medium", "Low",
                   "GetHashCode32<T>", "GetHashCode64<T>"):
        assert member in src

import subprocess
import sys
from pathlib import Path

STUBS = Path(__file__).resolve().parents[1] / "scripts" / "offline_unity_compile"


def test_unity_collections_references(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Jobs.asmdef").write_text('{"name":"Jobs","references":["Unity.Collections"]}')
    (assets / "Jobs.cs").write_text("using Unity.Collections; class Jobs { NativeList<int> items; }")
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
        stub = projects / "Unity.Collections" / "Unity.Collections.csproj"
        xml = stub.read_text(encoding="utf-8")
        assert str(STUBS / "UnityCollectionsStub.cs") in xml
        assert str(core) in xml
        assert str(stub) in (projects / "Jobs" / "Jobs.csproj").read_text(encoding="utf-8")

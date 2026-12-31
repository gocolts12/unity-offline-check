import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

STUBS = Path(__file__).resolve().parents[1] / "scripts" / "offline_unity_compile"


@pytest.mark.parametrize("assembly,source,types", [
    ("Unity.AI.Navigation", "UnityNavigationStub.cs", ["NavMeshSurface", "NavMeshModifier", "NavMeshLink"]),
    ("Unity.Addressables", "UnityAddressablesStub.cs", ["Addressables", "AssetReference"]),
    ("Unity.Cinemachine", "UnityCinemachineStub.cs", ["CinemachineCamera", "CinemachineBrain"]),
    ("Unity.ResourceManager", "UnityResourceManagerStub.cs", ["AsyncOperationHandle<T>"]),
    ("Unity.TextMeshPro", "UnityTextMeshProStub.cs", ["TMP_Text", "TextMeshPro", "TextMeshProUGUI"]),
    ("Unity.Localization", "UnityLocalizationStub.cs", ["LocalizedString", "LocalizationSettings", "TableReference"]),
    ("Unity.Timeline", "UnityTimelineStub.cs", ["TimelineAsset", "TrackAsset", "TimelineClip"]),
    ("Unity.Netcode.Runtime", "UnityNetcodeStub.cs", [
        "NetworkBehaviour", "NetworkManager", "NetworkVariable<T>",
        "RpcAttribute", "ServerRpcAttribute", "ClientRpcAttribute",
    ]),
    ("Unity.Splines", "UnitySplinesStub.cs", ["SplineContainer", "Spline", "BezierKnot", "SplineUtility"]),
    ("Unity.Postprocessing.Runtime", "UnityPostProcessingStub.cs", ["PostProcessVolume", "PostProcessLayer", "PostProcessProfile"]),
])
def test_runtime_package_references(tmp_path, assembly, source, types):
    assets = tmp_path / "Assets"
    assets.mkdir()
    (assets / "Game.asmdef").write_text(json.dumps({"name": "Game", "references": [assembly]}))
    (assets / "Game.cs").write_text("class Game {}")
    out = tmp_path / "out"
    subprocess.run([
        sys.executable, STUBS / "generate_projects.py", "--project", tmp_path,
        "--cache", tmp_path / "cache", "--out", out, "--stubs", STUBS,
    ], check=True)

    for target in ("editor", "player"):
        projects = out / target / "proj"
        game = ElementTree.parse(projects / "Game" / "Game.csproj")
        stub = projects / assembly / f"{assembly}.csproj"
        assert str(stub) in [ref.get("Include") for ref in game.iter("ProjectReference")]
        project = ElementTree.parse(stub)
        assert str(STUBS / source) in [item.get("Include") for item in project.iter("Compile")]
        if assembly == "Unity.Addressables":
            manager = projects / "Unity.ResourceManager" / "Unity.ResourceManager.csproj"
            assert str(manager) in [ref.get("Include") for ref in project.iter("ProjectReference")]
        if assembly == "Unity.Splines":
            math = projects / "Unity.Mathematics" / "Unity.Mathematics.csproj"
            assert str(math) in [ref.get("Include") for ref in project.iter("ProjectReference")]

    text = (STUBS / source).read_text(encoding="utf-8")
    for name in types:
        assert f"class {name}" in text or f"struct {name}" in text

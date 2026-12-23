"""Check URP's depth-only and shadow-caster includes in separate ShaderLab passes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader

URP = "Packages/com.unity.render-pipelines.universal"


@pytest.fixture
def shader_path(tmp_path):
    path = tmp_path / "Assets" / "DepthAndShadows.shader"
    path.parent.mkdir()
    path.write_text(f"""Shader "Tests/DepthAndShadows"
{{
    SubShader
    {{
        Pass
        {{
            Tags {{ "LightMode" = "DepthOnly" }}
            HLSLPROGRAM
            #pragma vertex DepthOnlyVertex
            #pragma fragment DepthOnlyFragment
            #pragma multi_compile_instancing
            #pragma shader_feature_local _ALPHATEST_ON
            #include "{URP}/Shaders/DepthOnlyPass.hlsl"
            ENDHLSL
        }}
        Pass
        {{
            Tags {{ "LightMode" = "ShadowCaster" }}
            HLSLPROGRAM
            #pragma vertex ShadowPassVertex
            #pragma fragment ShadowPassFragment
            #pragma multi_compile_instancing
            #pragma shader_feature_local _ALPHATEST_ON
            #include "{URP}/Shaders/ShadowCasterPass.hlsl"
            ENDHLSL
        }}
    }}
}}
""")
    return path


def test_pass_includes_resolve(tmp_path, shader_path):
    roots = shader.include_roots(tmp_path)
    includes = shader.transitive_includes(shader_path, [shader_path.parent, *roots])
    for name in ("Shaders/DepthOnlyPass.hlsl", "Shaders/ShadowCasterPass.hlsl",
                 "ShaderLibrary/Core.hlsl", "ShaderLibrary/Shadows.hlsl"):
        assert (shader.STUBS / URP / name).resolve() in includes

    units = {job.entry: job.unit_text for job in shader.shader_jobs(shader_path, roots)}
    assert "Varyings DepthOnlyVertex(Attributes" in units["DepthOnlyVertex"]
    assert "half DepthOnlyFragment(Varyings" in units["DepthOnlyFragment"]
    assert "Varyings ShadowPassVertex(Attributes" in units["ShadowPassVertex"]
    assert "half4 ShadowPassFragment(Varyings" in units["ShadowPassFragment"]
    assert "float4 GetShadowPositionHClip(Attributes" in units["ShadowPassVertex"]


def test_passes_compile(tmp_path, shader_path):
    if shader.find_compiler()[0] is None:
        pytest.skip("requires dxc or fxc")
    assert shader.main(["--project", str(tmp_path), "--require-compiler", str(shader_path)]) == 0

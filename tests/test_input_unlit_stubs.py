import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader

URP = "Packages/com.unity.render-pipelines.universal"
SHADER = f"""Shader "Tests/Unlit"
{{
    SubShader
    {{
        Pass
        {{
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "{URP}/ShaderLibrary/Input.hlsl"
            #include "{URP}/ShaderLibrary/UnlitInput.hlsl"

            struct Attributes {{ float4 positionOS : POSITION; float2 uv : TEXCOORD0; }};
            struct Varyings {{ float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; }};

            Varyings vert(Attributes input)
            {{
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = TRANSFORM_TEX(input.uv, _BaseMap);
                return output;
            }}

            half4 frag(Varyings input) : SV_Target
            {{
                SurfaceData surface;
                InitializeUnlitSurfaceData(input.uv, surface);
                return half4(surface.albedo, surface.alpha) * _MainLightColor;
            }}
            ENDHLSL
        }}
    }}
}}
"""


@pytest.fixture
def project(tmp_path):
    path = tmp_path / "Assets" / "Unlit.shader"
    path.parent.mkdir()
    path.write_text(SHADER)
    return tmp_path, path


def test_includes_resolve(project):
    root, path = project
    roots = shader.include_roots(root)
    includes = shader.transitive_includes(path, [path.parent, *roots])
    for name in ("ShaderLibrary/Input.hlsl", "ShaderLibrary/UnlitInput.hlsl", "Shaders/UnlitInput.hlsl",
                 "ShaderLibrary/SurfaceInput.hlsl"):
        assert (shader.STUBS / URP / name).resolve() in includes
    assert "InitializeUnlitSurfaceData" in shader.shader_jobs(path, roots)[0].unit_text


def test_unlit_compiles(project):
    compiler, _ = shader.find_compiler()
    if compiler is None:
        pytest.skip("no dxc or fxc available")
    assert shader.main(["--project", str(project[0])]) == 0

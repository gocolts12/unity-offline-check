"""The URP MetaInput.hlsl stand-in resolves from a meta pass and declares what a meta pass uses."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader

META_INPUT = "Packages/com.unity.render-pipelines.universal/ShaderLibrary/MetaInput.hlsl"

SHADER = f"""Shader "Tests/MetaPass"
{{
    SubShader
    {{
        Pass
        {{
            Tags {{ "LightMode" = "Meta" }}
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "{META_INPUT}"

            half3 _EmissionColor;

            struct Attributes
            {{
                float4 positionOS : POSITION;
                float2 uv1 : TEXCOORD1;
                float2 uv2 : TEXCOORD2;
            }};

            struct Varyings
            {{
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            }};

            Varyings vert(Attributes input)
            {{
                Varyings output;
                output.positionCS = MetaVertexPosition(input.positionOS, input.uv1, input.uv2,
                                                       unity_LightmapST, unity_DynamicLightmapST);
                output.uv = input.uv1;
                return output;
            }}

            half4 frag(Varyings input) : SV_Target
            {{
                MetaInput metaInput;
                metaInput.Albedo = half3(input.uv, 0.0);
                metaInput.Emission = _EmissionColor;
                return MetaFragment(metaInput);
            }}
            ENDHLSL
        }}
    }}
}}
"""


def write_project(root: Path) -> Path:
    path = root / "Assets" / "MetaPass.shader"
    path.parent.mkdir(parents=True)
    path.write_text(SHADER)
    return path


def test_meta_input_include_resolves(tmp_path):
    path = write_project(tmp_path)
    roots = shader.include_roots(tmp_path)
    found = shader.resolve_include(META_INPUT, path, roots)
    assert found == (shader.STUBS / META_INPUT).resolve()

    assert found in shader.transitive_includes(path, [path.parent, *roots])

    jobs = shader.shader_jobs(path, roots)
    assert jobs
    for name in ("struct MetaInput", "half3 Albedo", "half3 Emission",
                 "half4 MetaFragment(MetaInput IN)",
                 "float4 MetaVertexPosition(float4 positionOS, float2 uv1, float2 uv2, "
                 "float4 uv1ST, float4 uv2ST)"):
        assert name in jobs[0].unit_text


def test_meta_input_compiles(tmp_path):
    compiler, _ = shader.find_compiler()
    if compiler is None:
        pytest.skip("no dxc or fxc available")
    write_project(tmp_path)
    assert shader.main(["--project", str(tmp_path)]) == 0
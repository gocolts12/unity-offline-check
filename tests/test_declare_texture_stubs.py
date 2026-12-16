"""The URP DeclareOpaqueTexture.hlsl and DeclareNormalsTexture.hlsl stand-ins resolve and compile from a shader."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader

LIBRARY = "Packages/com.unity.render-pipelines.universal/ShaderLibrary/"
OPAQUE = LIBRARY + "DeclareOpaqueTexture.hlsl"
NORMALS = LIBRARY + "DeclareNormalsTexture.hlsl"

OPAQUE_BODY = """
                float2 offset = _CameraOpaqueTexture_TexelSize.xy;
                float3 color = SampleSceneColor(uv + offset) + LoadSceneColor(pixel);
                color += SAMPLE_TEXTURE2D_X(_CameraOpaqueTexture, sampler_CameraOpaqueTexture, uv).rgb;
                return half4(color, 1);"""
NORMALS_BODY = """
                float2 offset = _CameraNormalsTexture_TexelSize.xy;
                float3 normal = SampleSceneNormals(uv + offset) + LoadSceneNormals(pixel);
                normal += SampleSceneNormals(uv, sampler_LinearClamp);
                normal += SampleSceneNormals(uv, sampler_CameraNormalsTexture);
                return half4(normal, 1);"""
BOTH_BODY = """
                return half4(SampleSceneColor(uv + SampleSceneNormals(uv).xy), 1);"""

CASES = [
    pytest.param([OPAQUE], OPAQUE_BODY, id="opaque"),
    pytest.param([NORMALS], NORMALS_BODY, id="normals"),
    pytest.param([OPAQUE, NORMALS], BOTH_BODY, id="both"),
]


def write_shader(root: Path, includes: list[str], body: str) -> Path:
    lines = "\n".join(f'            #include "{name}"' for name in includes)
    path = root / "Assets" / "ScreenEffect.shader"
    path.parent.mkdir(parents=True)
    path.write_text(f"""Shader "Tests/ScreenEffect"
{{
    SubShader
    {{
        Pass
        {{
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
{lines}

            float4 vert(float4 positionOS : POSITION) : SV_POSITION
            {{
                return TransformObjectToHClip(positionOS.xyz);
            }}

            half4 frag(float4 positionCS : SV_POSITION) : SV_Target
            {{
                float2 uv = GetNormalizedScreenSpaceUV(positionCS);
                uint2 pixel = uint2(positionCS.xy);{body}
            }}
            ENDHLSL
        }}
    }}
}}
""")
    return path


@pytest.mark.parametrize("include, names", [
    (OPAQUE, ["TEXTURE2D_X(_CameraOpaqueTexture)", "float3 SampleSceneColor(float2 uv)",
              "float3 LoadSceneColor(uint2 uv)"]),
    (NORMALS, ["TEXTURE2D_X_FLOAT(_CameraNormalsTexture)", "float3 SampleSceneNormals(float2 uv)",
               "float3 SampleSceneNormals(float2 uv, SAMPLER(samplerParam))",
               "float3 LoadSceneNormals(uint2 pixelCoords)"]),
])
def test_include_resolves(tmp_path, include, names):
    path = write_shader(tmp_path, [include], "return 0;")
    roots = shader.include_roots(tmp_path)
    found = shader.resolve_include(include, path, roots)
    assert found == (shader.STUBS / include).resolve()
    assert found in shader.transitive_includes(path, [path.parent, *roots])

    jobs = shader.shader_jobs(path, roots)
    assert jobs
    for name in names:
        assert name in jobs[0].unit_text


@pytest.mark.parametrize("includes, body", CASES)
def test_shader_compiles(tmp_path, includes, body):
    compiler, _ = shader.find_compiler()
    if compiler is None:
        pytest.skip("no dxc or fxc available")
    write_shader(tmp_path, includes, body)
    assert shader.main(["--project", str(tmp_path)]) == 0

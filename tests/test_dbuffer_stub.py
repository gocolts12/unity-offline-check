"""The URP DBuffer.hlsl stand-in resolves and declares URP's decal fetch and surface helpers."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader

LIBRARY = "Packages/com.unity.render-pipelines.universal/ShaderLibrary/"
DBUFFER = LIBRARY + "DBuffer.hlsl"
SURFACE_INPUT = LIBRARY + "SurfaceInput.hlsl"
LIGHTING = LIBRARY + "Lighting.hlsl"

DECAL_RECEIVER_SHADER = f"""Shader "Tests/DecalReceiver"
{{
    SubShader
    {{
        Pass
        {{
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fragment _ _DBUFFER_MRT1 _DBUFFER_MRT2 _DBUFFER_MRT3
            #include "{SURFACE_INPUT}"
            #include "{LIGHTING}"
            #include "{DBUFFER}"

            struct Attributes
            {{
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
            }};

            struct Varyings
            {{
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
                float2 uv : TEXCOORD1;
            }};

            Varyings vert(Attributes input)
            {{
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv;
                return output;
            }}

            half4 frag(Varyings input) : SV_Target
            {{
                SurfaceData surfaceData = (SurfaceData)0;
                surfaceData.albedo = half3(0.5, 0.5, 0.5);
                surfaceData.alpha = 1.0;

                InputData inputData = (InputData)0;
                inputData.positionCS = input.positionCS;
                inputData.normalWS = normalize(input.normalWS);

                #ifdef _DBUFFER
                    ApplyDecalToSurfaceData(input.positionCS, surfaceData, inputData);
                    ApplyDecalToSurfaceData(input.positionCS, surfaceData, inputData, false);
                    ApplyDecalToBaseColor(input.positionCS, surfaceData.albedo);

                    FETCH_DBUFFER(rawDecal, _DBufferTexture, int2(input.positionCS.xy));
                    DecalSurfaceData decalSurfaceData;
                    DECODE_FROM_DBUFFER(rawDecal, decalSurfaceData);
                    surfaceData.albedo += decalSurfaceData.baseColor.rgb * 0.0;
                #endif

                return half4(surfaceData.albedo, surfaceData.alpha);
            }}
            ENDHLSL
        }}
    }}
}}
"""


def write_shader(root: Path, text: str, name: str = "DecalReceiver.shader") -> Path:
    path = root / "Assets" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_dbuffer_include_resolves(tmp_path):
    path = write_shader(tmp_path, DECAL_RECEIVER_SHADER)
    roots = shader.include_roots(tmp_path)
    found = shader.resolve_include(DBUFFER, path, roots)
    assert found == (shader.STUBS / DBUFFER).resolve()

    includes = shader.transitive_includes(path, [path.parent, *roots])
    assert found in includes
    assert (shader.STUBS / (LIBRARY + "Core.hlsl")).resolve() in includes

    jobs = shader.shader_jobs(path, roots)
    assert jobs
    assert any("_DBUFFER_MRT3" in job.keywords for job in jobs)

    unit = jobs[0].unit_text
    for expected in (
        "struct DecalSurfaceData",
        "#define FETCH_DBUFFER(",
        "#define DECODE_FROM_DBUFFER(",
        "#define ENCODE_INTO_DBUFFER(",
        "#define DECLARE_DBUFFER_TEXTURE(",
        "#define OUTPUT_DBUFFER(",
        "void ApplyDecalToSurfaceData(float4 positionCS, inout SurfaceData surfaceData, inout InputData inputData, bool isSpecularSetup)",
        "void ApplyDecalToSurfaceData(float4 positionCS, inout SurfaceData surfaceData, inout InputData inputData)",
        "void ApplyDecalToBaseColor(float4 positionCS, inout half3 baseColor)",
        "void ApplyDecalToBaseColorAndNormal(float4 positionCS, inout half3 baseColor, inout half3 normalWS)",
    ):
        assert expected in unit


@pytest.mark.parametrize(
    "includes",
    [
        pytest.param([DBUFFER], id="dbuffer-only"),
        pytest.param([DBUFFER, SURFACE_INPUT, LIGHTING], id="dbuffer-first"),
        pytest.param([SURFACE_INPUT, LIGHTING, DBUFFER], id="dbuffer-last"),
    ],
)
def test_dbuffer_include_orders_guard_shared_structs(tmp_path, includes):
    include_lines = "\n".join(f'            #include "{inc}"' for inc in includes)
    source = f"""Shader "Tests/DecalOrder"
{{
    SubShader
    {{
        Pass
        {{
            HLSLPROGRAM
            #pragma fragment frag
            #pragma multi_compile_fragment _ _DBUFFER_MRT1 _DBUFFER_MRT2 _DBUFFER_MRT3
{include_lines}

            half4 frag(float4 positionCS : SV_POSITION) : SV_Target
            {{
                SurfaceData surfaceData = (SurfaceData)0;
                InputData inputData = (InputData)0;
                #ifdef _DBUFFER
                    ApplyDecalToSurfaceData(positionCS, surfaceData, inputData);
                #endif
                return half4(surfaceData.albedo, 1.0);
            }}
            ENDHLSL
        }}
    }}
}}
"""
    path = write_shader(tmp_path, source, "DecalOrder.shader")
    roots = shader.include_roots(tmp_path)
    jobs = shader.shader_jobs(path, roots)
    assert jobs
    unit = jobs[0].unit_text
    assert "#ifndef UNIVERSAL_SURFACE_DATA_INCLUDED" in unit
    assert "#ifndef UNIVERSAL_INPUT_DATA_INCLUDED" in unit


def test_dbuffer_compiles(tmp_path):
    compiler, _ = shader.find_compiler()
    if compiler is None:
        pytest.skip("no dxc or fxc available")
    write_shader(tmp_path, DECAL_RECEIVER_SHADER)
    assert shader.main(["--project", str(tmp_path)]) == 0

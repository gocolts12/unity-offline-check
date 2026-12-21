"""Exercise Built-in Render Pipeline includes in legacy CGPROGRAM passes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader


@pytest.fixture
def builtin_shader(tmp_path):
    path = tmp_path / "Assets" / "Builtin.shader"
    path.parent.mkdir()
    path.write_text("""Shader "Tests/Builtin"
{
    SubShader
    {
        CGINCLUDE
        #include "UnityCG.cginc"
        float4 _MainTex_ST;
        ENDCG

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = TRANSFORM_TEX(v.texcoord, _MainTex);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target { return fixed4(i.uv, 0, 1); }
            ENDCG
        }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            struct v2f { float4 pos : SV_POSITION; fixed4 color : COLOR0; };

            v2f vert(appdata_full v)
            {
                UNITY_SETUP_INSTANCE_ID(v);
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex.xyz);
                o.color = v.color * fixed4(UnityObjectToWorldNormal(v.normal), v.tangent.w);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target { return i.color; }
            ENDCG
        }
    }
}
""")
    return path


def test_unitycg_expands_in_cg_programs(tmp_path, builtin_shader):
    roots = shader.include_roots(tmp_path)
    stub = shader.STUBS / "UnityCG.cginc"
    assert stub in shader.transitive_includes(builtin_shader, roots)
    jobs = shader.shader_jobs(builtin_shader, roots)
    assert {job.keywords for job in jobs} == {(), ("INSTANCING_ON",)}
    for job in jobs:
        assert '#include "UnityCG.cginc"' not in job.unit_text
        for declaration in ("struct appdata_base", "struct appdata_full", "float4 texcoord3 : TEXCOORD3",
                            "float4 UnityObjectToClipPos(float3", "float4 UnityObjectToClipPos(float4",
                            "float3 UnityObjectToWorldNormal(", "#define TRANSFORM_TEX("):
            assert declaration in job.unit_text


def test_unitycg_compiles(tmp_path, builtin_shader):
    if shader.find_compiler()[0] is None:
        pytest.skip("no dxc or fxc available")
    assert shader.main(["--project", str(tmp_path), "--require-compiler"]) == 0

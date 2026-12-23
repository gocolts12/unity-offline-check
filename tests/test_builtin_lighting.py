"""Built-in forward lighting includes in offline CGPROGRAM checks."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import offline_shader_compile as shader


class BuiltinLightingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.path = self.root / "Assets" / "Forward.shader"
        self.path.parent.mkdir()
        self.path.write_text("""Shader "Tests/Forward"
{
    SubShader
    {
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ USE_LEGACY
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            #include "AutoLight.cginc"

            struct v2f {
                float4 pos : SV_POSITION;
                float3 worldPos : TEXCOORD0;
                #ifdef USE_LEGACY
                    LIGHTING_COORDS(1, 2)
                #else
                    UNITY_LIGHTING_COORDS(1, 2)
                #endif
            };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz;
                #ifdef USE_LEGACY
                    TRANSFER_VERTEX_TO_FRAGMENT(o);
                #else
                    UNITY_TRANSFER_LIGHTING(o, v.texcoord.xy);
                #endif
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                SurfaceOutput s = (SurfaceOutput)0;
                s.Albedo = _LightColor0.rgb;
                s.Alpha = 1;
                half3 lightDir = _WorldSpaceLightPos0.xyz;
                #ifdef USE_LEGACY
                    return LightingLambert(s, lightDir, LIGHT_ATTENUATION(i));
                #else
                    UNITY_LIGHT_ATTENUATION(atten, i, i.worldPos);
                    return LightingBlinnPhong(s, lightDir, normalize(_WorldSpaceCameraPos - i.worldPos), atten);
                #endif
            }
            ENDCG
        }
    }
}
""", encoding="utf-8")

    def test_forward_includes_and_variants(self):
        roots = shader.include_roots(self.root)
        includes = shader.transitive_includes(self.path, roots)
        for header in ("UnityCG.cginc", "Lighting.cginc", "AutoLight.cginc"):
            self.assertIn(shader.STUBS / header, includes)
        jobs = shader.shader_jobs(self.path, roots)
        self.assertEqual({job.stage for job in jobs}, {"vertex", "fragment"})
        self.assertEqual({job.keywords for job in jobs}, {(), ("USE_LEGACY",)})
        for job in jobs:
            for declaration in ("struct SurfaceOutput", "half4 LightingLambert(",
                                "half4 LightingBlinnPhong(", "#define SHADOW_COORDS(",
                                "#define UNITY_LIGHT_ATTENUATION(", "#define LIGHT_ATTENUATION("):
                self.assertIn(declaration, job.unit_text)

    def test_forward_compiles(self):
        if shader.find_compiler()[0] is None:
            self.skipTest("no dxc or fxc available")
        self.assertEqual(shader.main(["--project", str(self.root), "--require-compiler"]), 0)

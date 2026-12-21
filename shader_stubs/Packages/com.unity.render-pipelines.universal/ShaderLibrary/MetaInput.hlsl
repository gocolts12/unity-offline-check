// Offline stand-in for URP 17.3's ShaderLibrary/MetaInput.hlsl (see Core.hlsl beside it). URP 17's header is
// an alias shim over core's MetaPass.hlsl: MetaInput is UnityMetaInput, MetaFragment is UnityMetaFragment, and
// MetaVertexPosition wraps UnityMetaVertexPosition. Those core declarations are reproduced here so a meta pass
// type-checks without dragging in the whole core library.
//
// URP 12-14 also provided UniversalFragmentMeta(Varyings input), a wrapper that filled MetaInput from the
// surface. URP 17 removed it, and a header cannot restore it: the parameter is the includer's own Varyings
// struct, which does not exist at include time. Meta passes now fill MetaInput themselves, as below.
#ifndef UNIVERSAL_META_INPUT_INCLUDED
#define UNIVERSAL_META_INPUT_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

// ---- Core's MetaPass.hlsl globals. Unity's lightmapper writes them per render; only the types matter here. ----
float4 unity_MetaVertexControl;   // x = rasterise with uv1's lightmap ST, y = with uv2's
float4 unity_MetaFragmentControl; // x = output albedo, y = output emission
float unity_OneOverOutputBoost;
float unity_MaxOutputValue;
float unity_UseLinearSpace;

// unity_LightmapST and unity_DynamicLightmapST belong to core's UnityInput.hlsl, which Core.hlsl's stand-in
// stops short of; a real meta pass passes both straight into MetaVertexPosition.
float4 unity_LightmapST;
float4 unity_DynamicLightmapST;

struct MetaInput
{
    half3 Albedo;
    half3 Emission;
};

// The EDITOR_VISUALIZATION branch (Unity's shader preview) is left out: it changes output values, not types.
half4 MetaFragment(MetaInput IN)
{
    half4 res = 0;
    if (unity_MetaFragmentControl.x)
    {
        res = half4(IN.Albedo, 1);
        res.rgb = clamp(pow(abs(res.rgb), saturate(unity_OneOverOutputBoost)), 0, unity_MaxOutputValue);
    }
    if (unity_MetaFragmentControl.y)
    {
        res = half4(IN.Emission, 1.0);
    }
    return res;
}

float4 MetaVertexPosition(float4 positionOS, float2 uv1, float2 uv2, float4 uv1ST, float4 uv2ST)
{
    // uv2ST is unused upstream as well; URP keeps it so existing call sites keep their arity.
    float3 vertex = positionOS.xyz;
    if (unity_MetaVertexControl.x)
    {
        vertex.xy = uv1 * uv1ST.xy + uv1ST.zw;
        // The world-space path below makes Unity's GL backend drop the vertex, so keep it referenced.
        vertex.z = vertex.z > 0 ? REAL_MIN : 0.0;
    }
    return TransformWorldToHClip(vertex);
}

#endif // UNIVERSAL_META_INPUT_INCLUDED
// Offline stand-in for URP 17.3's ShaderLibrary/DeclareNormalsTexture.hlsl (see Core.hlsl beside it). It declares
// the camera normals texture and the helpers that read it, with URP's signatures. The real header also decodes
// octahedral normals under _GBUFFER_NORMALS_OCT; that changes values, not types, so it is left out here.
#ifndef UNITY_DECLARE_NORMALS_TEXTURE_INCLUDED
#define UNITY_DECLARE_NORMALS_TEXTURE_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

// ---- GlobalSamplers.hlsl, which URP 17's Core.hlsl includes. It is here and not in the Core stand-in because
// URP 14's Core.hlsl leaves it out, so Unity 2022.3 shaders may declare these samplers themselves. ----
#ifndef UNITY_CORE_SAMPLERS_INCLUDED
#define UNITY_CORE_SAMPLERS_INCLUDED
SAMPLER(sampler_PointClamp);
SAMPLER(sampler_LinearClamp);
#endif

TEXTURE2D_X_FLOAT(_CameraNormalsTexture);
float4 _CameraNormalsTexture_TexelSize;

// URP keeps the old per-texture sampler name as an alias.
#define sampler_CameraNormalsTexture sampler_PointClamp

float3 SampleSceneNormals(float2 uv, SAMPLER(samplerParam)) { return SAMPLE_TEXTURE2D_X(_CameraNormalsTexture, samplerParam, uv).xyz; }
float3 SampleSceneNormals(float2 uv) { return SampleSceneNormals(uv, sampler_PointClamp); }
float3 LoadSceneNormals(uint2 pixelCoords) { return LOAD_TEXTURE2D_X(_CameraNormalsTexture, pixelCoords).xyz; }

#endif // UNITY_DECLARE_NORMALS_TEXTURE_INCLUDED

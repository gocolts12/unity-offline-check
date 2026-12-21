// Offline stand-in for URP 17.3's ShaderLibrary/DBuffer.hlsl (see Core.hlsl beside it). It declares URP's
// DBuffer macros, DecalSurfaceData struct, and ApplyDecal* helpers so decal-receiving and decal-projecting
// shaders type-check without Unity. SurfaceData and InputData guards are shared with SurfaceInput.hlsl and
// Lighting.hlsl so headers can be included in any order.
#ifndef UNIVERSAL_DBUFFER_INCLUDED
#define UNIVERSAL_DBUFFER_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

#ifndef MERGE_NAME
#define _URP_MERGE_NAME(X, Y) X##Y
#define MERGE_NAME(X, Y) _URP_MERGE_NAME(X, Y)
#endif

#ifndef TEXTURE2D_X_HALF
#define TEXTURE2D_X_HALF(textureName) TEXTURE2D_HALF(textureName)
#endif

// ---- URP's SurfaceData.hlsl, shared with SurfaceInput.hlsl ----
#ifndef UNIVERSAL_SURFACE_DATA_INCLUDED
#define UNIVERSAL_SURFACE_DATA_INCLUDED
struct SurfaceData
{
    half3 albedo;
    half3 specular;
    half  metallic;
    half  smoothness;
    half3 normalTS;
    half3 emission;
    half  occlusion;
    half  alpha;
    half  clearCoatMask;
    half  clearCoatSmoothness;
};
#endif

// ---- URP's Input.hlsl, shared with Lighting.hlsl ----
#ifndef UNIVERSAL_INPUT_DATA_INCLUDED
#define UNIVERSAL_INPUT_DATA_INCLUDED
struct InputData
{
    float3 positionWS;
    float4 positionCS;
    float3 normalWS;
    half3 viewDirectionWS;
    float4 shadowCoord;
    half fogCoord;
    half3 vertexLighting;
    half3 bakedGI;
    float2 normalizedScreenSpaceUV;
    half4 shadowMask;
    half3x3 tangentToWorld;
};
#endif

// ---- URP's DecalInput.hlsl ----
#ifndef UNIVERSAL_DECAL_INPUT_INCLUDED
#define UNIVERSAL_DECAL_INPUT_INCLUDED
struct DecalSurfaceData
{
    half4 baseColor;
    half4 normalWS;
    half3 emissive;
    half  metallic;
    half  occlusion;
    half  smoothness;
    half  MAOSAlpha;
};
#endif

#if (defined(_DBUFFER_MRT1) || defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3))
#define _DBUFFER 1
#endif

#define DBufferType0 half4
#define DBufferType1 half4
#define DBufferType2 half4

#if defined(_DBUFFER_MRT3)

#define OUTPUT_DBUFFER(NAME)                            \
    out DBufferType0 MERGE_NAME(NAME, 0) : SV_Target0,  \
    out DBufferType1 MERGE_NAME(NAME, 1) : SV_Target1,  \
    out DBufferType2 MERGE_NAME(NAME, 2) : SV_Target2

#define DECLARE_DBUFFER_TEXTURE(NAME)            \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 0));       \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 1));       \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 2));

#define FETCH_DBUFFER(NAME, TEX, unCoord2)                                              \
    DBufferType0 MERGE_NAME(NAME, 0) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 0), unCoord2);  \
    DBufferType1 MERGE_NAME(NAME, 1) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 1), unCoord2);  \
    DBufferType2 MERGE_NAME(NAME, 2) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 2), unCoord2);

#define ENCODE_INTO_DBUFFER(DECAL_SURFACE_DATA, NAME) EncodeIntoDBuffer(DECAL_SURFACE_DATA, MERGE_NAME(NAME, 0), MERGE_NAME(NAME, 1), MERGE_NAME(NAME, 2))
#define DECODE_FROM_DBUFFER(NAME, DECAL_SURFACE_DATA) DecodeFromDBuffer(MERGE_NAME(NAME, 0), MERGE_NAME(NAME, 1), MERGE_NAME(NAME, 2), DECAL_SURFACE_DATA)

#elif defined(_DBUFFER_MRT2)

#define OUTPUT_DBUFFER(NAME)                            \
    out DBufferType0 MERGE_NAME(NAME, 0) : SV_Target0,  \
    out DBufferType1 MERGE_NAME(NAME, 1) : SV_Target1

#define DECLARE_DBUFFER_TEXTURE(NAME)       \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 0));  \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 1));

#define FETCH_DBUFFER(NAME, TEX, unCoord2)                                              \
    DBufferType0 MERGE_NAME(NAME, 0) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 0), unCoord2);  \
    DBufferType1 MERGE_NAME(NAME, 1) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 1), unCoord2);

#define ENCODE_INTO_DBUFFER(DECAL_SURFACE_DATA, NAME) EncodeIntoDBuffer(DECAL_SURFACE_DATA, MERGE_NAME(NAME, 0), MERGE_NAME(NAME, 1))
#define DECODE_FROM_DBUFFER(NAME, DECAL_SURFACE_DATA) DecodeFromDBuffer(MERGE_NAME(NAME, 0), MERGE_NAME(NAME, 1), DECAL_SURFACE_DATA)

#else

#define OUTPUT_DBUFFER(NAME)                            \
    out DBufferType0 MERGE_NAME(NAME, 0) : SV_Target0

#define DECLARE_DBUFFER_TEXTURE(NAME)       \
    TEXTURE2D_X_HALF(MERGE_NAME(NAME, 0));

#define FETCH_DBUFFER(NAME, TEX, unCoord2)                                              \
    DBufferType0 MERGE_NAME(NAME, 0) = LOAD_TEXTURE2D_X(MERGE_NAME(TEX, 0), unCoord2);

#define ENCODE_INTO_DBUFFER(DECAL_SURFACE_DATA, NAME) EncodeIntoDBuffer(DECAL_SURFACE_DATA, MERGE_NAME(NAME, 0))
#define DECODE_FROM_DBUFFER(NAME, DECAL_SURFACE_DATA) DecodeFromDBuffer(MERGE_NAME(NAME, 0), DECAL_SURFACE_DATA)

#endif

void EncodeIntoDBuffer(DecalSurfaceData surfaceData
    , out DBufferType0 outDBuffer0
#if defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3)
    , out DBufferType1 outDBuffer1
#endif
#if defined(_DBUFFER_MRT3)
    , out DBufferType2 outDBuffer2
#endif
)
{
    outDBuffer0 = surfaceData.baseColor;
#if defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3)
    outDBuffer1 = half4(surfaceData.normalWS.xyz * 0.5 + 0.5, surfaceData.normalWS.w);
#endif
#if defined(_DBUFFER_MRT3)
    outDBuffer2 = half4(surfaceData.metallic, surfaceData.occlusion, surfaceData.smoothness, surfaceData.MAOSAlpha);
#endif
}

void DecodeFromDBuffer(
    DBufferType0 inDBuffer0
#if defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3)
    , DBufferType1 inDBuffer1
#endif
#if defined(_DBUFFER_MRT3)
    , DBufferType2 inDBuffer2
#endif
    , out DecalSurfaceData surfaceData
)
{
    ZERO_INITIALIZE(DecalSurfaceData, surfaceData)
    surfaceData.baseColor = inDBuffer0;
#if defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3)
    surfaceData.normalWS.xyz = inDBuffer1.xyz * 2.0 - (254.0 / 255.0);
    surfaceData.normalWS.w = inDBuffer1.w;
#endif
#if defined(_DBUFFER_MRT3)
    surfaceData.metallic = inDBuffer2.x;
    surfaceData.occlusion = inDBuffer2.y;
    surfaceData.smoothness = inDBuffer2.z;
    surfaceData.MAOSAlpha = inDBuffer2.w;
#endif
}

DECLARE_DBUFFER_TEXTURE(_DBufferTexture)

void ApplyDecalToBaseColorAndNormal(float4 positionCS, inout half3 baseColor, inout half3 normalWS, out DecalSurfaceData decalSurfaceData)
{
    FETCH_DBUFFER(DBuffer, _DBufferTexture, int2(positionCS.xy))
    DECODE_FROM_DBUFFER(DBuffer, decalSurfaceData);

    baseColor.xyz = baseColor.xyz * decalSurfaceData.baseColor.w + decalSurfaceData.baseColor.xyz;

#if defined(_DBUFFER_MRT2) || defined(_DBUFFER_MRT3)
    if (decalSurfaceData.normalWS.w < 1.0)
    {
        normalWS.xyz = SafeNormalize(normalWS.xyz * decalSurfaceData.normalWS.w + decalSurfaceData.normalWS.xyz);
    }
#endif
}

void ApplyDecalSpecular(float4 positionCS,
    inout half3 baseColor,
    inout half3 specularColor,
    inout half3 normalWS,
    inout half occlusion,
    inout half smoothness)
{
    DecalSurfaceData decalSurfaceData;
    ApplyDecalToBaseColorAndNormal(positionCS, baseColor, normalWS, decalSurfaceData);

#if defined(_DBUFFER_MRT3)
    if (decalSurfaceData.MAOSAlpha < 1.0)
    {
        half3 decalAlbedo = (decalSurfaceData.baseColor.w < 1.0) ? decalSurfaceData.baseColor.xyz : half3(1.0, 1.0, 1.0);
        half3 decalSpecularColor = lerp(half3(0.04, 0.04, 0.04), decalAlbedo, decalSurfaceData.metallic);
        specularColor = specularColor * decalSurfaceData.MAOSAlpha + decalSpecularColor * (1.0 - decalSurfaceData.MAOSAlpha);
    }

    occlusion = occlusion * decalSurfaceData.MAOSAlpha + decalSurfaceData.occlusion;
    smoothness = smoothness * decalSurfaceData.MAOSAlpha + decalSurfaceData.smoothness;
#endif
}

void ApplyDecalMetallic(float4 positionCS,
    inout half3 baseColor,
    inout half3 normalWS,
    inout half metallic,
    inout half occlusion,
    inout half smoothness)
{
    DecalSurfaceData decalSurfaceData;
    ApplyDecalToBaseColorAndNormal(positionCS, baseColor, normalWS, decalSurfaceData);

#if defined(_DBUFFER_MRT3)
    metallic = metallic * decalSurfaceData.MAOSAlpha + decalSurfaceData.metallic;
    occlusion = occlusion * decalSurfaceData.MAOSAlpha + decalSurfaceData.occlusion;
    smoothness = smoothness * decalSurfaceData.MAOSAlpha + decalSurfaceData.smoothness;
#endif
}

void ApplyDecalToBaseColor(float4 positionCS, inout half3 baseColor)
{
    FETCH_DBUFFER(DBuffer, _DBufferTexture, int2(positionCS.xy))

    DecalSurfaceData decalSurfaceData;
    DECODE_FROM_DBUFFER(DBuffer, decalSurfaceData);

    baseColor.xyz = baseColor.xyz * decalSurfaceData.baseColor.w + decalSurfaceData.baseColor.xyz;
}

void ApplyDecalToBaseColorAndNormal(float4 positionCS, inout half3 baseColor, inout half3 normalWS)
{
    DecalSurfaceData decalSurfaceData;
    ApplyDecalToBaseColorAndNormal(positionCS, baseColor, normalWS, decalSurfaceData);
}

void ApplyDecalToSurfaceData(float4 positionCS, inout SurfaceData surfaceData, inout InputData inputData, bool isSpecularSetup)
{
    half3 normalWS = half3(inputData.normalWS);
    if (isSpecularSetup)
    {
        ApplyDecalSpecular(positionCS,
            surfaceData.albedo,
            surfaceData.specular,
            normalWS,
            surfaceData.occlusion,
            surfaceData.smoothness);
    }
    else
    {
        ApplyDecalMetallic(positionCS,
            surfaceData.albedo,
            normalWS,
            surfaceData.metallic,
            surfaceData.occlusion,
            surfaceData.smoothness);
    }
    inputData.normalWS = normalWS;
}

// Back-compat overloads from URP's DBuffer.deprecated.hlsl (included by URP's DBuffer.hlsl).
void ApplyDecal(float4 positionCS,
    inout half3 baseColor,
    inout half3 specularColor,
    inout half3 normalWS,
    inout half metallic,
    inout half occlusion,
    inout half smoothness)
{
#if !defined(_SURFACE_TYPE_TRANSPARENT)
    #if defined(_SPECULAR_SETUP)
    ApplyDecalSpecular(positionCS, baseColor, specularColor, normalWS, occlusion, smoothness);
    #else
    ApplyDecalMetallic(positionCS, baseColor, normalWS, metallic, occlusion, smoothness);
    #endif
#endif
}

void ApplyDecalToSurfaceData(float4 positionCS, inout SurfaceData surfaceData, inout InputData inputData)
{
#if !defined(_SURFACE_TYPE_TRANSPARENT)
    #if defined(_SPECULAR_SETUP)
    ApplyDecalToSurfaceData(positionCS, surfaceData, inputData, true);
    #else
    ApplyDecalToSurfaceData(positionCS, surfaceData, inputData, false);
    #endif
#endif
}

#endif // UNIVERSAL_DBUFFER_INCLUDED

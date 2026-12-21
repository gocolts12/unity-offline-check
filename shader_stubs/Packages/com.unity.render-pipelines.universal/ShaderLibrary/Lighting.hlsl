// Offline stand-in for URP 17.3's ShaderLibrary/Lighting.hlsl (see Core.hlsl beside it). It declares the light
// API with URP's signatures, including the Forward+ cluster loop that reads `inputData`, so a shader that
// uses these names is type-checked as Unity would check it.
#ifndef UNIVERSAL_LIGHTING_INCLUDED
#define UNIVERSAL_LIGHTING_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

#define MAX_VISIBLE_LIGHTS 256

#if defined(_CLUSTER_LIGHT_LOOP)
    #define USE_CLUSTER_LIGHT_LOOP 1
#else
    #define USE_CLUSTER_LIGHT_LOOP 0
#endif

float4 _MainLightPosition;
half4 _MainLightColor;
uint _MainLightLayerMask;
half4 _AdditionalLightsCount;
float4 _AdditionalLightsPosition[MAX_VISIBLE_LIGHTS];
half4 _AdditionalLightsColor[MAX_VISIBLE_LIGHTS];
half4 _AdditionalLightsAttenuation[MAX_VISIBLE_LIGHTS];
half4 _AdditionalLightsSpotDir[MAX_VISIBLE_LIGHTS];
float4 _FPParams0;
#define URP_FP_DIRECTIONAL_LIGHTS_COUNT ((uint)_FPParams0.w)

struct Light
{
    half3 direction;
    half3 color;
    float distanceAttenuation;
    half shadowAttenuation;
    uint layerMask;
};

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

Light GetMainLight()
{
    Light light;
    light.direction = half3(_MainLightPosition.xyz);
    light.distanceAttenuation = unity_LightData.z;
    light.shadowAttenuation = 1.0;
    light.color = _MainLightColor.rgb;
    light.layerMask = _MainLightLayerMask;
    return light;
}
Light GetMainLight(float4 shadowCoord) { return GetMainLight(); }
Light GetMainLight(float4 shadowCoord, float3 positionWS, half4 shadowMask) { return GetMainLight(); }
Light GetMainLight(InputData inputData, half4 shadowMask, half4 aoFactor) { return GetMainLight(); }

int GetAdditionalLightsCount() { return int(min(_AdditionalLightsCount.x, unity_LightData.y)); }

Light GetAdditionalPerObjectLight(int perObjectLightIndex, float3 positionWS)
{
    float4 lightPositionWS = _AdditionalLightsPosition[perObjectLightIndex];
    float3 lightVector = lightPositionWS.xyz - positionWS * lightPositionWS.w;
    float distanceSqr = max(dot(lightVector, lightVector), HALF_MIN);
    Light light;
    light.direction = half3(lightVector * rsqrt(distanceSqr));
    light.distanceAttenuation = rcp(distanceSqr) * _AdditionalLightsAttenuation[perObjectLightIndex].x;
    light.shadowAttenuation = 1.0;
    light.color = _AdditionalLightsColor[perObjectLightIndex].rgb;
    light.layerMask = 0;
    return light;
}
Light GetAdditionalLight(uint i, float3 positionWS) { return GetAdditionalPerObjectLight(int(i), positionWS); }
Light GetAdditionalLight(uint i, float3 positionWS, half4 shadowMask) { return GetAdditionalPerObjectLight(int(i), positionWS); }
Light GetAdditionalLight(uint i, InputData inputData, half4 shadowMask, half4 aoFactor)
{
    return GetAdditionalPerObjectLight(int(i), inputData.positionWS);
}

#if USE_CLUSTER_LIGHT_LOOP
    struct ClusterIterator { uint tileOffset; uint zBinOffset; uint tileMask; uint entityIndexNextMax; };
    ClusterIterator ClusterInit(float2 normalizedScreenSpaceUV, float3 positionWS, int headerIndex)
    {
        ClusterIterator state = (ClusterIterator)0;
        state.tileOffset = uint(normalizedScreenSpaceUV.x * 16.0) + uint(positionWS.z) + uint(headerIndex);
        return state;
    }
    bool ClusterNext(inout ClusterIterator it, out uint entityIndex)
    {
        entityIndex = it.tileOffset;
        it.tileOffset++;
        return it.tileOffset < it.entityIndexNextMax;
    }
    #define LIGHT_LOOP_BEGIN(lightCount) { \
        uint lightIndex; \
        ClusterIterator _urp_internal_clusterIterator = ClusterInit(inputData.normalizedScreenSpaceUV, inputData.positionWS, 0); \
        [loop] while (ClusterNext(_urp_internal_clusterIterator, lightIndex)) { \
            lightIndex += URP_FP_DIRECTIONAL_LIGHTS_COUNT;
    #define LIGHT_LOOP_END } }
#else
    #define LIGHT_LOOP_BEGIN(lightCount) for (uint lightIndex = 0u; lightIndex < lightCount; ++lightIndex) {
    #define LIGHT_LOOP_END }
#endif

#endif // UNIVERSAL_LIGHTING_INCLUDED

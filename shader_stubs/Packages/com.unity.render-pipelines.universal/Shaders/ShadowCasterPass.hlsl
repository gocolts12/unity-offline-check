// Offline URP 17.3 shadow caster. Omit light-dependent bias and material sampling.
#ifndef UNIVERSAL_SHADOW_CASTER_PASS_INCLUDED
#define UNIVERSAL_SHADOW_CASTER_PASS_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

float3 _LightDirection;
float3 _LightPosition;

struct Attributes
{
    float4 positionOS : POSITION;
    float3 normalOS : NORMAL;
    float2 texcoord : TEXCOORD0;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

struct Varyings
{
#if defined(_ALPHATEST_ON)
    float2 uv : TEXCOORD0;
#endif
    float4 positionCS : SV_POSITION;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

float4 GetShadowPositionHClip(Attributes input)
{
    return ApplyShadowClamping(TransformObjectToHClip(input.positionOS.xyz));
}

Varyings ShadowPassVertex(Attributes input)
{
    Varyings output = (Varyings)0;
    output.positionCS = GetShadowPositionHClip(input);
#if defined(_ALPHATEST_ON)
    output.uv = input.texcoord;
#endif
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    return output;
}

half4 ShadowPassFragment(Varyings input) : SV_Target
{
    return 0;
}

#endif // UNIVERSAL_SHADOW_CASTER_PASS_INCLUDED

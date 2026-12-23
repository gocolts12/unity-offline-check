// Offline URP 17.3 depth pass. Expose the alpha-test UV without requiring material properties.
#ifndef UNIVERSAL_DEPTH_ONLY_PASS_INCLUDED
#define UNIVERSAL_DEPTH_ONLY_PASS_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

struct Attributes
{
    float4 position : POSITION;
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
    UNITY_VERTEX_OUTPUT_STEREO
};

Varyings DepthOnlyVertex(Attributes input)
{
    Varyings output = (Varyings)0;
    output.positionCS = TransformObjectToHClip(input.position.xyz);
#if defined(_ALPHATEST_ON)
    output.uv = input.texcoord;
#endif
    UNITY_TRANSFER_INSTANCE_ID(input, output);
    return output;
}

half DepthOnlyFragment(Varyings input) : SV_Target
{
    return half(input.positionCS.z);
}

#endif // UNIVERSAL_DEPTH_ONLY_PASS_INCLUDED

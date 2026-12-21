// Built-in Render Pipeline helpers for offline CGPROGRAM checks.
#ifndef UNITY_CG_INCLUDED
#define UNITY_CG_INCLUDED

// Share the transforms and instancing macros the checker injects into CG blocks.
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

#define fixed half
#define fixed2 half2
#define fixed3 half3
#define fixed4 half4

struct appdata_base
{
    float4 vertex : POSITION;
    float3 normal : NORMAL;
    float4 texcoord : TEXCOORD0;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

struct appdata_full
{
    float4 vertex : POSITION;
    float4 tangent : TANGENT;
    float3 normal : NORMAL;
    float4 texcoord : TEXCOORD0;
    float4 texcoord1 : TEXCOORD1;
    float4 texcoord2 : TEXCOORD2;
    float4 texcoord3 : TEXCOORD3;
    fixed4 color : COLOR;
    UNITY_VERTEX_INPUT_INSTANCE_ID
};

float4 UnityObjectToClipPos(float3 pos) { return TransformObjectToHClip(pos); }
float4 UnityObjectToClipPos(float4 pos) { return UnityObjectToClipPos(pos.xyz); }
float3 UnityObjectToWorldNormal(float3 normal) { return TransformObjectToWorldNormal(normal); }

#define TRANSFORM_TEX(tex, name) ((tex).xy * name##_ST.xy + name##_ST.zw)

#endif // UNITY_CG_INCLUDED

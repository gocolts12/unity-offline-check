// Offline stand-in for URP 17.3's ShaderLibrary/Core.hlsl, used by scripts/offline_shader_compile.py.
// It declares common URP names and signatures so dxc or fxc can type-check shader blocks without Unity.
// It is not the real library: bodies are simple and nothing here is drawn.
// When a shader uses a URP name that is missing here, add it with URP's own signature.
#ifndef UNIVERSAL_PIPELINE_CORE_INCLUDED
#define UNIVERSAL_PIPELINE_CORE_INCLUDED

// ---- Platform and precision (D3D11, as on the Windows player) ----
#define UNITY_REVERSED_Z 1
#define UNITY_UV_STARTS_AT_TOP 1
#define UNITY_NEAR_CLIP_VALUE (1.0)
#define real half
#define real2 half2
#define real3 half3
#define real4 half4
#define real3x3 half3x3
#define real4x4 half4x4

#define UNITY_BRANCH [branch]
#define UNITY_FLATTEN [flatten]
#define UNITY_UNROLL [unroll]
#define UNITY_UNROLLX(n) [unroll(n)]
#define UNITY_LOOP [loop]

#define PI 3.14159265359
#define TWO_PI 6.28318530718
#define FOUR_PI 12.56637061436
#define INV_PI 0.31830988618
#define INV_TWO_PI 0.15915494309
#define HALF_PI 1.57079632679
#define FLT_EPS 5.960464478e-8
#define FLT_MIN 1.175494351e-38
#define FLT_MAX 3.402823466e+38
#define HALF_EPS 4.8828125e-4
#define HALF_MIN 6.103515625e-5
#define HALF_MAX 65504.0
#define REAL_EPS HALF_EPS
#define REAL_MIN HALF_MIN
#define REAL_MAX HALF_MAX

#define ZERO_INITIALIZE(type, name) name = (type)0;

// ---- Buffers, textures and samplers ----
#ifndef TRANSFORM_TEX
#define TRANSFORM_TEX(tex, name) ((tex.xy) * name##_ST.xy + name##_ST.zw)
#endif
#define CBUFFER_START(name) cbuffer name {
#define CBUFFER_END };

#define TEXTURE2D(textureName) Texture2D textureName
#define TEXTURE2D_FLOAT(textureName) TEXTURE2D(textureName)
#define TEXTURE2D_HALF(textureName) TEXTURE2D(textureName)
#define TEXTURE2D_ARRAY(textureName) Texture2DArray textureName
#define TEXTURE3D(textureName) Texture3D textureName
#define TEXTURECUBE(textureName) TextureCube textureName
#define SAMPLER(samplerName) SamplerState samplerName
#define SAMPLER_CMP(samplerName) SamplerComparisonState samplerName

#define TEXTURE2D_PARAM(textureName, samplerName) TEXTURE2D(textureName), SAMPLER(samplerName)
#define TEXTURE2D_ARRAY_PARAM(textureName, samplerName) TEXTURE2D_ARRAY(textureName), SAMPLER(samplerName)
#define TEXTURE2D_ARGS(textureName, samplerName) textureName, samplerName
#define TEXTURE2D_ARRAY_ARGS(textureName, samplerName) textureName, samplerName

#define SAMPLE_TEXTURE2D(textureName, samplerName, coord2) textureName.Sample(samplerName, coord2)
#define SAMPLE_TEXTURE2D_LOD(textureName, samplerName, coord2, lod) textureName.SampleLevel(samplerName, coord2, lod)
#define SAMPLE_TEXTURE2D_BIAS(textureName, samplerName, coord2, bias) textureName.SampleBias(samplerName, coord2, bias)
#define SAMPLE_TEXTURE2D_GRAD(textureName, samplerName, coord2, dpdx, dpdy) textureName.SampleGrad(samplerName, coord2, dpdx, dpdy)
#define SAMPLE_TEXTURE2D_ARRAY(textureName, samplerName, coord2, index) textureName.Sample(samplerName, float3(coord2, index))
#define SAMPLE_TEXTURE2D_ARRAY_LOD(textureName, samplerName, coord2, index, lod) textureName.SampleLevel(samplerName, float3(coord2, index), lod)
#define SAMPLE_TEXTURE3D(textureName, samplerName, coord3) textureName.Sample(samplerName, coord3)
#define SAMPLE_TEXTURECUBE(textureName, samplerName, coord3) textureName.Sample(samplerName, coord3)
#define SAMPLE_TEXTURECUBE_LOD(textureName, samplerName, coord3, lod) textureName.SampleLevel(samplerName, coord3, lod)
#define SAMPLE_DEPTH_TEXTURE(textureName, samplerName, coord2) SAMPLE_TEXTURE2D(textureName, samplerName, coord2).r
#define SAMPLE_DEPTH_TEXTURE_LOD(textureName, samplerName, coord2, lod) SAMPLE_TEXTURE2D_LOD(textureName, samplerName, coord2, lod).r

#define LOAD_TEXTURE2D(textureName, unCoord2) textureName.Load(int3(unCoord2, 0))
#define LOAD_TEXTURE2D_LOD(textureName, unCoord2, lod) textureName.Load(int3(unCoord2, lod))
#define LOAD_TEXTURE2D_ARRAY(textureName, unCoord2, index) textureName.Load(int4(unCoord2, index, 0))
#define LOAD_TEXTURE2D_ARRAY_LOD(textureName, unCoord2, index, lod) textureName.Load(int4(unCoord2, index, lod))

// Screen textures: the _X macros are per-eye arrays in stereo; this is URP's mono form.
#define TEXTURE2D_X(textureName) TEXTURE2D(textureName)
#define TEXTURE2D_X_FLOAT(textureName) TEXTURE2D_FLOAT(textureName)
#define SAMPLE_TEXTURE2D_X(textureName, samplerName, coord2) SAMPLE_TEXTURE2D(textureName, samplerName, coord2)
#define LOAD_TEXTURE2D_X(textureName, unCoord2) LOAD_TEXTURE2D(textureName, unCoord2)

// ---- Instancing and stereo (multi_compile_instancing adds INSTANCING_ON) ----
#if defined(INSTANCING_ON)
    #define UNITY_ANY_INSTANCING_ENABLED 1
    static uint unity_InstanceID;
    void UnitySetupInstanceID(uint inputInstanceID) { unity_InstanceID = inputInstanceID; }
    #define UNITY_VERTEX_INPUT_INSTANCE_ID uint instanceID : SV_InstanceID;
    #define UNITY_SETUP_INSTANCE_ID(input) UnitySetupInstanceID(input.instanceID);
    #define UNITY_TRANSFER_INSTANCE_ID(input, output) output.instanceID = input.instanceID;
    #define UNITY_GET_INSTANCE_ID(input) input.instanceID
#else
    #define UNITY_VERTEX_INPUT_INSTANCE_ID
    #define UNITY_SETUP_INSTANCE_ID(input)
    #define UNITY_TRANSFER_INSTANCE_ID(input, output)
#endif
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output)
#define UNITY_TRANSFER_VERTEX_OUTPUT_STEREO(input, output)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input)
#define UNITY_INSTANCING_BUFFER_START(name) cbuffer UnityInstancing_##name {
#define UNITY_INSTANCING_BUFFER_END(name) };
#define UNITY_DEFINE_INSTANCED_PROP(type, var) type var;
#define UNITY_ACCESS_INSTANCED_PROP(name, var) var

// ---- Built-in globals ----
CBUFFER_START(UnityPerDraw)
    float4x4 unity_ObjectToWorld;
    float4x4 unity_WorldToObject;
    float4 unity_LODFade;
    real4 unity_WorldTransformParams;
    real4 unity_LightData;
    real4 unity_LightIndices[2];
    float4 unity_RenderingLayer;
CBUFFER_END

float4x4 unity_MatrixV;
float4x4 unity_MatrixInvV;
float4x4 unity_MatrixP;
float4x4 unity_MatrixInvP;
float4x4 unity_MatrixVP;
float4x4 unity_MatrixInvVP;
float4x4 glstate_matrix_projection;
float4x4 unity_CameraProjection;
float4x4 unity_CameraInvProjection;

float4 _Time;
float4 _SinTime;
float4 _CosTime;
float4 unity_DeltaTime;
float4 _TimeParameters;
float3 _WorldSpaceCameraPos;
float4 _ProjectionParams;
float4 _ScreenParams;
float4 _ScaledScreenParams;
float4 _ZBufferParams;
float4 unity_OrthoParams;
float4 unity_FogParams;
real4 unity_FogColor;
float4 _GlobalMipBias;

#define UNITY_MATRIX_M unity_ObjectToWorld
#define UNITY_MATRIX_I_M unity_WorldToObject
#define UNITY_MATRIX_V unity_MatrixV
#define UNITY_MATRIX_I_V unity_MatrixInvV
#define UNITY_MATRIX_P OptimizeProjectionMatrix(glstate_matrix_projection)
#define UNITY_MATRIX_I_P unity_MatrixInvP
#define UNITY_MATRIX_VP unity_MatrixVP
#define UNITY_MATRIX_I_VP unity_MatrixInvVP
#define UNITY_MATRIX_MV mul(UNITY_MATRIX_V, UNITY_MATRIX_M)
#define UNITY_MATRIX_MVP mul(UNITY_MATRIX_VP, UNITY_MATRIX_M)

float4x4 OptimizeProjectionMatrix(float4x4 M) { M._21_41 = 0; M._12_42 = 0; return M; }

// ---- Space transforms (com.unity.render-pipelines.core SpaceTransforms.hlsl) ----
float4x4 GetObjectToWorldMatrix() { return UNITY_MATRIX_M; }
float4x4 GetWorldToObjectMatrix() { return UNITY_MATRIX_I_M; }
float4x4 GetWorldToViewMatrix() { return UNITY_MATRIX_V; }
float4x4 GetViewToWorldMatrix() { return UNITY_MATRIX_I_V; }
float4x4 GetWorldToHClipMatrix() { return UNITY_MATRIX_VP; }
float4x4 GetViewToHClipMatrix() { return UNITY_MATRIX_P; }

float3 TransformObjectToWorld(float3 positionOS) { return mul(GetObjectToWorldMatrix(), float4(positionOS, 1.0)).xyz; }
float3 TransformWorldToObject(float3 positionWS) { return mul(GetWorldToObjectMatrix(), float4(positionWS, 1.0)).xyz; }
float3 TransformWorldToView(float3 positionWS) { return mul(GetWorldToViewMatrix(), float4(positionWS, 1.0)).xyz; }
float3 TransformViewToWorld(float3 positionVS) { return mul(GetViewToWorldMatrix(), float4(positionVS, 1.0)).xyz; }
float4 TransformObjectToHClip(float3 positionOS) { return mul(GetWorldToHClipMatrix(), mul(GetObjectToWorldMatrix(), float4(positionOS, 1.0))); }
float4 TransformWorldToHClip(float3 positionWS) { return mul(GetWorldToHClipMatrix(), float4(positionWS, 1.0)); }
float4 TransformWViewToHClip(float3 positionVS) { return mul(GetViewToHClipMatrix(), float4(positionVS, 1.0)); }

real3 SafeNormalize(float3 inVec) { return inVec * rsqrt(max(FLT_MIN, dot(inVec, inVec))); }

float3 TransformObjectToWorldDir(float3 dirOS, bool doNormalize = true)
{
    float3 dirWS = mul((float3x3)GetObjectToWorldMatrix(), dirOS);
    return doNormalize ? SafeNormalize(dirWS) : dirWS;
}
float3 TransformWorldToObjectDir(float3 dirWS, bool doNormalize = true)
{
    float3 dirOS = mul((float3x3)GetWorldToObjectMatrix(), dirWS);
    return doNormalize ? normalize(dirOS) : dirOS;
}
real3 TransformWorldToViewDir(real3 dirWS, bool doNormalize = false)
{
    float3 dirVS = mul((real3x3)GetWorldToViewMatrix(), dirWS).xyz;
    return doNormalize ? normalize(dirVS) : dirVS;
}
real3 TransformViewToWorldDir(real3 dirVS, bool doNormalize = false)
{
    float3 dirWS = mul((real3x3)GetViewToWorldMatrix(), dirVS).xyz;
    return doNormalize ? normalize(dirWS) : dirWS;
}
float3 TransformWorldToHClipDir(float3 dirWS, bool doNormalize = false)
{
    float3 dirHCS = mul((float3x3)GetWorldToHClipMatrix(), dirWS).xyz;
    return doNormalize ? normalize(dirHCS) : dirHCS;
}
float3 TransformObjectToWorldNormal(float3 normalOS, bool doNormalize = true)
{
    float3 normalWS = mul(normalOS, (float3x3)GetWorldToObjectMatrix());
    return doNormalize ? SafeNormalize(normalWS) : normalWS;
}
float3 TransformWorldToObjectNormal(float3 normalWS, bool doNormalize = true)
{
    float3 normalOS = mul(normalWS, (float3x3)GetObjectToWorldMatrix());
    return doNormalize ? SafeNormalize(normalOS) : normalOS;
}

// ---- URP's ShaderVariablesFunctions.hlsl ----
struct VertexPositionInputs
{
    float3 positionWS;
    float3 positionVS;
    float4 positionCS;
    float4 positionNDC;
};

struct VertexNormalInputs
{
    real3 tangentWS;
    real3 bitangentWS;
    float3 normalWS;
};

VertexPositionInputs GetVertexPositionInputs(float3 positionOS)
{
    VertexPositionInputs input;
    input.positionWS = TransformObjectToWorld(positionOS);
    input.positionVS = TransformWorldToView(input.positionWS);
    input.positionCS = TransformWorldToHClip(input.positionWS);
    float4 ndc = input.positionCS * 0.5f;
    input.positionNDC.xy = float2(ndc.x, ndc.y * _ProjectionParams.x) + ndc.w;
    input.positionNDC.zw = input.positionCS.zw;
    return input;
}

VertexNormalInputs GetVertexNormalInputs(float3 normalOS)
{
    VertexNormalInputs tbn;
    tbn.tangentWS = real3(1.0, 0.0, 0.0);
    tbn.bitangentWS = real3(0.0, 1.0, 0.0);
    tbn.normalWS = TransformObjectToWorldNormal(normalOS);
    return tbn;
}

VertexNormalInputs GetVertexNormalInputs(float3 normalOS, float4 tangentOS)
{
    VertexNormalInputs tbn;
    real sign = real(tangentOS.w) * unity_WorldTransformParams.w;
    tbn.normalWS = TransformObjectToWorldNormal(normalOS);
    tbn.tangentWS = real3(TransformObjectToWorldDir(tangentOS.xyz));
    tbn.bitangentWS = real3(cross(tbn.normalWS, float3(tbn.tangentWS))) * sign;
    return tbn;
}

float3 GetCameraPositionWS() { return _WorldSpaceCameraPos; }
float4 GetScaledScreenParams() { return _ScaledScreenParams; }
bool IsPerspectiveProjection() { return unity_OrthoParams.w == 0; }

float3 GetWorldSpaceViewDir(float3 positionWS)
{
    if (IsPerspectiveProjection())
        return GetCameraPositionWS() - positionWS;
    return -UNITY_MATRIX_V[2].xyz;
}
half3 GetWorldSpaceNormalizeViewDir(float3 positionWS)
{
    return half3(normalize(GetWorldSpaceViewDir(positionWS)));
}

float2 GetNormalizedScreenSpaceUV(float2 positionCS)
{
    return positionCS * rcp(GetScaledScreenParams().xy);
}
float2 GetNormalizedScreenSpaceUV(float4 positionCS)
{
    return GetNormalizedScreenSpaceUV(positionCS.xy);
}

float4 ComputeScreenPos(float4 positionCS)
{
    float4 o = positionCS * 0.5f;
    o.xy = float2(o.x, o.y * _ProjectionParams.x) + o.w;
    o.zw = positionCS.zw;
    return o;
}

float Linear01Depth(float depth, float4 zBufferParam) { return 1.0 / (zBufferParam.x * depth + zBufferParam.y); }
float LinearEyeDepth(float depth, float4 zBufferParam) { return 1.0 / (zBufferParam.z * depth + zBufferParam.w); }

real ComputeFogFactor(float zPositionCS) { return real(zPositionCS * unity_FogParams.z + unity_FogParams.w); }
half3 MixFog(half3 fragColor, half fogFactor) { return lerp(unity_FogColor.rgb, fragColor, saturate(fogFactor)); }

// ---- Color.hlsl ----
real SRGBToLinear(real c) { return (c <= 0.04045) ? c / 12.92 : pow(abs(c + 0.055) / 1.055, 2.4); }
real2 SRGBToLinear(real2 c) { return real2(SRGBToLinear(c.r), SRGBToLinear(c.g)); }
real3 SRGBToLinear(real3 c) { return real3(SRGBToLinear(c.r), SRGBToLinear(c.g), SRGBToLinear(c.b)); }
real4 SRGBToLinear(real4 c) { return real4(SRGBToLinear(c.rgb), c.a); }
real LinearToSRGB(real c) { return (c <= 0.0031308) ? c * 12.92 : 1.055 * pow(abs(c), 1.0 / 2.4) - 0.055; }
real2 LinearToSRGB(real2 c) { return real2(LinearToSRGB(c.r), LinearToSRGB(c.g)); }
real3 LinearToSRGB(real3 c) { return real3(LinearToSRGB(c.r), LinearToSRGB(c.g), LinearToSRGB(c.b)); }
real4 LinearToSRGB(real4 c) { return real4(LinearToSRGB(c.rgb), c.a); }
real3 FastSRGBToLinear(real3 c) { return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878); }
real3 FastLinearToSRGB(real3 c) { return saturate(1.055 * pow(abs(c), 0.416666667) - 0.055); }
real Luminance(real3 linearRgb) { return dot(linearRgb, real3(0.2126729, 0.7151522, 0.0721750)); }

// ---- Common.hlsl helpers ----
float PositivePow(float base, float power) { return pow(abs(base), power); }
float2 PositivePow(float2 base, float2 power) { return pow(abs(base), power); }
float3 PositivePow(float3 base, float3 power) { return pow(abs(base), power); }
float4 PositivePow(float4 base, float4 power) { return pow(abs(base), power); }
real LerpWhiteTo(real b, real t) { real oneMinusT = 1.0 - t; return oneMinusT + b * t; }

// ---- Alpha clipping (URP's ShaderVariablesFunctions.hlsl) ----
half AlphaDiscard(half alpha, half cutoff, half offset = half(0.0))
{
    #if defined(_ALPHATEST_ON)
    clip(alpha - (cutoff + offset));
    #endif
    return alpha;
}

// ---- Packing.hlsl normal unpacking (DXT5nm/BC5 layout, as on the Windows player) ----
real3 UnpackNormalAG(real4 packedNormal, real scale = 1.0)
{
    real3 normal;
    normal.xy = packedNormal.ag * 2.0 - 1.0;
    normal.xy *= scale;
    normal.z = max(1.0e-16, sqrt(1.0 - saturate(dot(normal.xy, normal.xy))));
    return normal;
}
real3 UnpackNormalmapRGorAG(real4 packedNormal, real scale = 1.0)
{
    packedNormal.a *= packedNormal.r;
    return UnpackNormalAG(packedNormal, scale);
}
real3 UnpackNormal(real4 packedNormal) { return UnpackNormalmapRGorAG(packedNormal, 1.0); }
real3 UnpackNormalScale(real4 packedNormal, real bumpScale) { return UnpackNormalmapRGorAG(packedNormal, bumpScale); }

#endif // UNIVERSAL_PIPELINE_CORE_INCLUDED

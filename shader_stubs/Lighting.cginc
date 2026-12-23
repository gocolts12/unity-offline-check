// Built-in surface lighting signatures for offline type checking only.
#ifndef UNITY_LIGHTING_INCLUDED
#define UNITY_LIGHTING_INCLUDED

#include "UnityCG.cginc"

fixed4 _LightColor0;
half4 _WorldSpaceLightPos0;

struct SurfaceOutput
{
    fixed3 Albedo;
    fixed3 Normal;
    fixed3 Emission;
    half Specular;
    fixed Gloss;
    fixed Alpha;
};

half4 LightingLambert(SurfaceOutput s, half3 lightDir, half atten)
{
    return half4(s.Albedo * _LightColor0.rgb * atten, s.Alpha);
}

half4 LightingBlinnPhong(SurfaceOutput s, half3 lightDir, half3 viewDir, half atten)
{
    return LightingLambert(s, lightDir, atten);
}

#endif // UNITY_LIGHTING_INCLUDED

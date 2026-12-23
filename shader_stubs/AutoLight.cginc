// Offline forward-pass stand-ins. No shadow map or light texture is sampled.
#ifndef UNITY_AUTOLIGHT_INCLUDED
#define UNITY_AUTOLIGHT_INCLUDED

#include "UnityCG.cginc"

#define SHADOW_COORDS(idx) float4 _ShadowCoord : TEXCOORD##idx;
#define TRANSFER_SHADOW(o) o._ShadowCoord = o.pos;
#define SHADOW_ATTENUATION(i) (1.0h)

#define UNITY_SHADOW_COORDS(idx) SHADOW_COORDS(idx)
#define UNITY_TRANSFER_SHADOW(o, uv) TRANSFER_SHADOW(o)
#define UNITY_SHADOW_ATTENUATION(i, worldPos) SHADOW_ATTENUATION(i)

#define LIGHTING_COORDS(lightIdx, shadowIdx) SHADOW_COORDS(shadowIdx)
#define TRANSFER_VERTEX_TO_FRAGMENT(o) TRANSFER_SHADOW(o)
#define LIGHT_ATTENUATION(i) SHADOW_ATTENUATION(i)

#define UNITY_LIGHTING_COORDS(lightIdx, shadowIdx) LIGHTING_COORDS(lightIdx, shadowIdx)
#define UNITY_TRANSFER_LIGHTING(o, uv) UNITY_TRANSFER_SHADOW(o, uv)
#define UNITY_LIGHT_ATTENUATION(dest, i, worldPos) fixed dest = UNITY_SHADOW_ATTENUATION(i, worldPos);

#endif // UNITY_AUTOLIGHT_INCLUDED

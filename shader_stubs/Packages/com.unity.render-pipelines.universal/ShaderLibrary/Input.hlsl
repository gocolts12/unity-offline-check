// Offline stand-in for URP 17.3's ShaderLibrary/Input.hlsl. The real file declares the per-frame, camera, light
// and shadow inputs; here Core.hlsl and Lighting.hlsl already carry those declarations, so this just pulls them in.
#ifndef UNIVERSAL_INPUT_INCLUDED
#define UNIVERSAL_INPUT_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

#endif

using System;
using System.Collections.Generic;

namespace UnityEngine.Rendering.PostProcessing
{
    [Serializable]
    public class ParameterOverride
    {
        public bool overrideState;
    }

    [Serializable]
    public class ParameterOverride<T> : ParameterOverride
    {
        public T value;
        public ParameterOverride() { }
        public ParameterOverride(T value) { }
        public ParameterOverride(T value, bool overrideState) { }
        public void Override(T x) { }
        public static implicit operator T(ParameterOverride<T> prop) { return prop.value; }
    }

    [Serializable] public sealed class FloatParameter : ParameterOverride<float> { }
    [Serializable] public sealed class IntParameter : ParameterOverride<int> { }
    [Serializable] public sealed class BoolParameter : ParameterOverride<bool> { }
    [Serializable] public sealed class ColorParameter : ParameterOverride<Color> { }
    [Serializable] public sealed class Vector4Parameter : ParameterOverride<Vector4> { }

    public class PostProcessEffectSettings : ScriptableObject
    {
        public bool active = true;
        public BoolParameter enabled = new BoolParameter();
    }

    public class PostProcessProfile : ScriptableObject
    {
        public List<PostProcessEffectSettings> settings = new List<PostProcessEffectSettings>();
        public T AddSettings<T>() where T : PostProcessEffectSettings { return null; }
        public void RemoveSettings<T>() where T : PostProcessEffectSettings { }
        public bool HasSettings<T>() where T : PostProcessEffectSettings { return false; }
        public bool TryGetSettings<T>(out T outSetting) where T : PostProcessEffectSettings { outSetting = null; return false; }
    }

    public sealed class PostProcessVolume : MonoBehaviour
    {
        public PostProcessProfile sharedProfile;
        public PostProcessProfile profile { get; set; }
        public bool isGlobal;
        public float blendDistance;
        [Range(0f, 1f)] public float weight = 1f;
        public float priority;
        public bool HasInstantiatedProfile() { return false; }
        public PostProcessProfile GetBlendedProfile() { return null; }
    }

    public sealed class PostProcessLayer : MonoBehaviour
    {
        public Transform volumeTrigger;
        public LayerMask volumeLayer;
        public bool stopNaNPropagation = true;
        public void UpdateVolumeSystem(Transform cameraTransform, LayerMask layerMask) { }
    }

    public static class RuntimeUtilities
    {
        public static void SetEffectEnabled<T>(PostProcessProfile profile, bool enabled) where T : PostProcessEffectSettings { }
    }
}

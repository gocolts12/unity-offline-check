using System;
using UnityEngine;

namespace Unity.Mathematics
{
    public struct float2 : IEquatable<float2>
    {
        public float x;
        public float y;

        public float2(float x, float y) { this.x = x; this.y = y; }
        public float2(float v) { x = v; y = v; }

        public static readonly float2 zero = new float2(0f, 0f);
        public static readonly float2 one = new float2(1f, 1f);

        public static implicit operator float2(Vector2 v) => new float2(v.x, v.y);
        public static implicit operator Vector2(float2 v) => new Vector2(v.x, v.y);

        public static float2 operator +(float2 a, float2 b) => new float2(a.x + b.x, a.y + b.y);
        public static float2 operator -(float2 a, float2 b) => new float2(a.x - b.x, a.y - b.y);
        public static float2 operator *(float2 a, float2 b) => new float2(a.x * b.x, a.y * b.y);
        public static float2 operator *(float2 a, float s) => new float2(a.x * s, a.y * s);
        public static float2 operator *(float s, float2 a) => new float2(s * a.x, s * a.y);
        public static float2 operator /(float2 a, float2 b) => new float2(a.x / b.x, a.y / b.y);
        public static float2 operator /(float2 a, float s) => new float2(a.x / s, a.y / s);
        public static float2 operator -(float2 a) => new float2(-a.x, -a.y);

        public bool Equals(float2 other) => x.Equals(other.x) && y.Equals(other.y);
        public override bool Equals(object obj) => obj is float2 other && Equals(other);
        public override int GetHashCode() => HashCode.Combine(x, y);
        public override string ToString() => $"float2({x}, {y})";
    }

    public struct float3 : IEquatable<float3>
    {
        public float x;
        public float y;
        public float z;

        public float3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
        public float3(float2 xy, float z) { x = xy.x; y = xy.y; this.z = z; }
        public float3(float v) { x = v; y = v; z = v; }

        public float2 xy
        {
            get => new float2(x, y);
            set { x = value.x; y = value.y; }
        }

        public static readonly float3 zero = new float3(0f, 0f, 0f);
        public static readonly float3 one = new float3(1f, 1f, 1f);
        public static readonly float3 up = new float3(0f, 1f, 0f);
        public static readonly float3 down = new float3(0f, -1f, 0f);
        public static readonly float3 forward = new float3(0f, 0f, 1f);
        public static readonly float3 back = new float3(0f, 0f, -1f);
        public static readonly float3 left = new float3(-1f, 0f, 0f);
        public static readonly float3 right = new float3(1f, 0f, 0f);

        public static implicit operator float3(Vector3 v) => new float3(v.x, v.y, v.z);
        public static implicit operator Vector3(float3 v) => new Vector3(v.x, v.y, v.z);

        public static float3 operator +(float3 a, float3 b) => new float3(a.x + b.x, a.y + b.y, a.z + b.z);
        public static float3 operator -(float3 a, float3 b) => new float3(a.x - b.x, a.y - b.y, a.z - b.z);
        public static float3 operator *(float3 a, float3 b) => new float3(a.x * b.x, a.y * b.y, a.z * b.z);
        public static float3 operator *(float3 a, float s) => new float3(a.x * s, a.y * s, a.z * s);
        public static float3 operator *(float s, float3 a) => new float3(s * a.x, s * a.y, s * a.z);
        public static float3 operator /(float3 a, float3 b) => new float3(a.x / b.x, a.y / b.y, a.z / b.z);
        public static float3 operator /(float3 a, float s) => new float3(a.x / s, a.y / s, a.z / s);
        public static float3 operator -(float3 a) => new float3(-a.x, -a.y, -a.z);

        public bool Equals(float3 other) => x.Equals(other.x) && y.Equals(other.y) && z.Equals(other.z);
        public override bool Equals(object obj) => obj is float3 other && Equals(other);
        public override int GetHashCode() => HashCode.Combine(x, y, z);
        public override string ToString() => $"float3({x}, {y}, {z})";
    }

    public struct float4 : IEquatable<float4>
    {
        public float x;
        public float y;
        public float z;
        public float w;

        public float4(float x, float y, float z, float w) { this.x = x; this.y = y; this.z = z; this.w = w; }
        public float4(float3 xyz, float w) { x = xyz.x; y = xyz.y; z = xyz.z; this.w = w; }
        public float4(float2 xy, float z, float w) { x = xy.x; y = xy.y; this.z = z; this.w = w; }
        public float4(float v) { x = v; y = v; z = v; w = v; }

        public float3 xyz
        {
            get => new float3(x, y, z);
            set { x = value.x; y = value.y; z = value.z; }
        }

        public float2 xy
        {
            get => new float2(x, y);
            set { x = value.x; y = value.y; }
        }

        public static readonly float4 zero = new float4(0f, 0f, 0f, 0f);
        public static readonly float4 one = new float4(1f, 1f, 1f, 1f);

        public static implicit operator float4(Vector4 v) => new float4(v.x, v.y, v.z, v.w);
        public static implicit operator Vector4(float4 v) => new Vector4(v.x, v.y, v.z, v.w);

        public static float4 operator +(float4 a, float4 b) => new float4(a.x + b.x, a.y + b.y, a.z + b.z, a.w + b.w);
        public static float4 operator -(float4 a, float4 b) => new float4(a.x - b.x, a.y - b.y, a.z - b.z, a.w - b.w);
        public static float4 operator *(float4 a, float4 b) => new float4(a.x * b.x, a.y * b.y, a.z * b.z, a.w * b.w);
        public static float4 operator *(float4 a, float s) => new float4(a.x * s, a.y * s, a.z * s, a.w * s);
        public static float4 operator *(float s, float4 a) => new float4(s * a.x, s * a.y, s * a.z, s * a.w);
        public static float4 operator /(float4 a, float4 b) => new float4(a.x / b.x, a.y / b.y, a.z / b.z, a.w / b.w);
        public static float4 operator /(float4 a, float s) => new float4(a.x / s, a.y / s, a.z / s, a.w / s);
        public static float4 operator -(float4 a) => new float4(-a.x, -a.y, -a.z, -a.w);

        public bool Equals(float4 other) => x.Equals(other.x) && y.Equals(other.y) && z.Equals(other.z) && w.Equals(other.w);
        public override bool Equals(object obj) => obj is float4 other && Equals(other);
        public override int GetHashCode() => HashCode.Combine(x, y, z, w);
        public override string ToString() => $"float4({x}, {y}, {z}, {w})";
    }

    public struct quaternion : IEquatable<quaternion>
    {
        public float4 value;

        public quaternion(float x, float y, float z, float w) { value = new float4(x, y, z, w); }
        public quaternion(float4 value) { this.value = value; }

        public static readonly quaternion identity = new quaternion(0f, 0f, 0f, 1f);

        public static implicit operator quaternion(Quaternion q) => new quaternion(q.x, q.y, q.z, q.w);
        public static implicit operator Quaternion(quaternion q) => new Quaternion(q.value.x, q.value.y, q.value.z, q.value.w);

        public static quaternion operator *(quaternion a, quaternion b) => (quaternion)((Quaternion)a * (Quaternion)b);
        public static float3 operator *(quaternion q, float3 v) => (float3)((Quaternion)q * (Vector3)v);

        public static quaternion Euler(float x, float y, float z) => (quaternion)Quaternion.Euler(x, y, z);
        public static quaternion Euler(float3 xyz) => (quaternion)Quaternion.Euler(xyz.x, xyz.y, xyz.z);
        public static quaternion RotateY(float angle) => (quaternion)Quaternion.AngleAxis(angle * math.TODEGREES, Vector3.up);
        public static quaternion RotateX(float angle) => (quaternion)Quaternion.AngleAxis(angle * math.TODEGREES, Vector3.right);
        public static quaternion RotateZ(float angle) => (quaternion)Quaternion.AngleAxis(angle * math.TODEGREES, Vector3.forward);

        public bool Equals(quaternion other) => value.Equals(other.value);
        public override bool Equals(object obj) => obj is quaternion other && Equals(other);
        public override int GetHashCode() => value.GetHashCode();
    }

    public static class math
    {
        public const float PI = 3.1415927f;
        public const float TODEGREES = 57.29578f;
        public const float TORADIANS = 0.017453292f;

        public static float2 float2(float x, float y) => new float2(x, y);
        public static float3 float3(float x, float y, float z) => new float3(x, y, z);
        public static float3 float3(float2 xy, float z) => new float3(xy, z);
        public static float4 float4(float x, float y, float z, float w) => new float4(x, y, z, w);
        public static float4 float4(float3 xyz, float w) => new float4(xyz, w);

        public static float abs(float x) => MathF.Abs(x);
        public static float2 abs(float2 v) => new float2(MathF.Abs(v.x), MathF.Abs(v.y));
        public static float3 abs(float3 v) => new float3(MathF.Abs(v.x), MathF.Abs(v.y), MathF.Abs(v.z));
        public static float4 abs(float4 v) => new float4(MathF.Abs(v.x), MathF.Abs(v.y), MathF.Abs(v.z), MathF.Abs(v.w));

        public static float min(float x, float y) => MathF.Min(x, y);
        public static float max(float x, float y) => MathF.Max(x, y);
        public static float3 min(float3 a, float3 b) => new float3(MathF.Min(a.x, b.x), MathF.Min(a.y, b.y), MathF.Min(a.z, b.z));
        public static float3 max(float3 a, float3 b) => new float3(MathF.Max(a.x, b.x), MathF.Max(a.y, b.y), MathF.Max(a.z, b.z));

        public static float clamp(float x, float minVal, float maxVal) => MathF.Min(MathF.Max(x, minVal), maxVal);
        public static float3 clamp(float3 x, float3 minVal, float3 maxVal) => min(max(x, minVal), maxVal);

        public static float lerp(float a, float b, float t) => a + (b - a) * t;
        public static float2 lerp(float2 a, float2 b, float t) => a + (b - a) * t;
        public static float3 lerp(float3 a, float3 b, float t) => a + (b - a) * t;
        public static float4 lerp(float4 a, float4 b, float t) => a + (b - a) * t;

        public static float dot(float2 a, float2 b) => a.x * b.x + a.y * b.y;
        public static float dot(float3 a, float3 b) => a.x * b.x + a.y * b.y + a.z * b.z;
        public static float dot(float4 a, float4 b) => a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;

        public static float3 cross(float3 a, float3 b) =>
            new float3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);

        public static float length(float2 v) => MathF.Sqrt(dot(v, v));
        public static float length(float3 v) => MathF.Sqrt(dot(v, v));
        public static float length(float4 v) => MathF.Sqrt(dot(v, v));

        public static float distance(float2 a, float2 b) => length(a - b);
        public static float distance(float3 a, float3 b) => length(a - b);

        public static float2 normalize(float2 v) { float len = length(v); return len > 0f ? v / len : float2.zero; }
        public static float3 normalize(float3 v) { float len = length(v); return len > 0f ? v / len : float3.zero; }
        public static float4 normalize(float4 v) { float len = length(v); return len > 0f ? v / len : float4.zero; }

        public static float radians(float deg) => deg * TORADIANS;
        public static float degrees(float rad) => rad * TODEGREES;
        public static float sin(float x) => MathF.Sin(x);
        public static float cos(float x) => MathF.Cos(x);
        public static float sqrt(float x) => MathF.Sqrt(x);
    }
}

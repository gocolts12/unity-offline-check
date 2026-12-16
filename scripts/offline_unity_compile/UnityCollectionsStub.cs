using System;

namespace Unity.Collections
{
    // UnityEngine.CoreModule already provides NativeArray<T> and Allocator.
    public struct NativeList<T> : IDisposable where T : unmanaged
    {
        public NativeList(Allocator allocator) { }
        public NativeList(int initialCapacity, Allocator allocator) { }

        public bool IsCreated => default;
        public bool IsEmpty => default;
        public int Length { get => default; set { } }
        public int Capacity { get => default; set { } }
        public T this[int index] { get => default; set { } }

        public void Add(in T value) { }
        public void AddNoResize(T value) { }
        public void Clear() { }
        public void RemoveAt(int index) { }
        public void RemoveAtSwapBack(int index) { }
        public NativeArray<T> AsArray() => default;
        public void Dispose() { }
    }
}

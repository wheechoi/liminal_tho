using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>살덩이 방의 움직이는 것 (목업의 SPACE_FX): 벽의 눈알이 소희를 따라 구르고, 혹들이 숨 쉬듯 부풀었다 줄어든다.</summary>
    public class DemoFleshRoom : MonoBehaviour
    {
        public Transform target;
        public Transform[] eyes, pulses;

        Vector3[] baseScale;

        void Awake()
        {
            baseScale = new Vector3[pulses.Length];
            for (int i = 0; i < pulses.Length; i++) baseScale[i] = pulses[i].localScale;
        }

        void Update()
        {
            if (target) foreach (var e in eyes) e.LookAt(target.position + Vector3.up * 1.2f);
            for (int i = 0; i < pulses.Length; i++) pulses[i].localScale = baseScale[i] * (1 + Mathf.Sin(Time.time * 1.6f + i * 1.7f) * 0.06f);
        }
    }
}

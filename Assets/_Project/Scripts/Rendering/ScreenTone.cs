using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Liminal.Rendering
{
    /// <summary>화면 효과(Liminal/IllustratedScreen) 값 한 벌. 기본값 = 목업의 기본 톤(TONE_DEF). 이름은 목업·방 json(meta.tone)과 같다.</summary>
    [System.Serializable]
    public class ToneValues
    {
        public float levels = 15, dither = 0.56f, sat = 1.05f, ink = 0.52f, inkTh = 0.43f, grain = 0.15f, vig = 0.52f;
        [Tooltip("공포 톤(3색 그라데이션) 세기")] public float grad = 0;
        public string g0 = "#1f0f0d", g1 = "#9e5242", g2 = "#f2dbb8";
        [Tooltip("1이면 아주 진한 색(장기)만 색이 남음 — 흑백 방")] public float keep = 0;
    }

    [System.Serializable]
    public class ToneArea
    {
        public string name;
        [Tooltip("이 범위(위에서 본 x·z) 안에 있으면 이 톤을 쓴다")] public Bounds bounds;
        public ToneValues tone = new ToneValues();
    }

    /// <summary>
    /// 방마다 다른 화면 톤. target(소희, 없으면 카메라)이 들어가 있는 방의 톤을 게임 화면(RawImage)의 재질에 넣는다.
    /// 목업의 applyTone과 같은 일. 이야기 연출은 warp(두통 일렁임)·tintAmount(색 덧씌우기)·gradAdd(공포 톤 더하기)를 바꾼다.
    /// </summary>
    public class ScreenTone : MonoBehaviour
    {
        public RawImage view;
        [Tooltip("어느 방에 있는지 볼 대상 (소희). 비우면 메인 게임 카메라")] public Transform target;
        public ToneValues defaultTone = new ToneValues();
        public List<ToneArea> areas = new List<ToneArea>();

        [Header("이야기 연출 (실행 중에 바꿈)")]
        [Range(0, 2)] public float warp;
        [Range(0, 1)] public float tintAmount;
        public Color tintColor = new Color(0.55f, 0.05f, 0.05f);
        [Range(0, 1)] public float gradAdd;
        [Tooltip("지지직 (괴물이 가까울수록)")] [Range(0, 1)] public float stat;
        [Tooltip("화면 안에서 어두워짐 (암전 속에서도 잡음이 보이게)")] [Range(0, 1)] public float dark;

        Material mat;
        ToneValues current;

        public ToneArea CurrentArea { get; private set; }

        void Awake()
        {
            if (!view) return;
            mat = new Material(view.material);   // 재질 파일은 건드리지 않게 복사본을 쓴다
            view.material = mat;
            Refresh();
        }

        void OnDestroy() { if (mat) Destroy(mat); }

        void LateUpdate()
        {
            if (!mat) return;
            var area = target ? AreaAt(target.position) : CurrentArea;
            if (area != CurrentArea || current == null) { CurrentArea = area; Refresh(); }
            mat.SetFloat("_GradientAmount", Mathf.Clamp01(current.grad + gradAdd));
            mat.SetFloat("_Warp", warp);
            mat.SetFloat("_TintAmount", tintAmount);
            mat.SetColor("_TintColor", tintColor);
            mat.SetFloat("_Stat", stat); mat.SetFloat("_Dark", dark);
        }

        void Refresh()
        {
            current = CurrentArea != null ? CurrentArea.tone : defaultTone;
            Apply(mat, current);
        }

        public ToneArea AreaAt(Vector3 p)
        {
            foreach (var a in areas)
            {
                Vector3 min = a.bounds.min, max = a.bounds.max;
                if (p.x >= min.x && p.x <= max.x && p.z >= min.z && p.z <= max.z) return a;
            }
            return null;
        }

        public static void Apply(Material m, ToneValues t)
        {
            m.SetFloat("_Levels", t.levels); m.SetFloat("_Dither", t.dither); m.SetFloat("_Saturation", t.sat);
            m.SetFloat("_Ink", t.ink); m.SetFloat("_InkThreshold", t.inkTh); m.SetFloat("_Grain", t.grain); m.SetFloat("_Vignette", t.vig);
            m.SetFloat("_GradientAmount", t.grad); m.SetFloat("_Keep", t.keep);
            m.SetColor("_GradShadow", Hex(t.g0)); m.SetColor("_GradMid", Hex(t.g1)); m.SetColor("_GradLight", Hex(t.g2));
        }

        static Color Hex(string s) => ColorUtility.TryParseHtmlString(s, out var c) ? c : Color.black;
    }
}

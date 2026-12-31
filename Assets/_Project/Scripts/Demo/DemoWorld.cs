using System;
using System.Collections.Generic;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>걸을 수 있는 바닥 한 칸 (위에서 본 네모). ramp가 있으면 z에 따라 높이가 바뀐다 (계단 = 경사로).</summary>
    [Serializable]
    public class WalkArea
    {
        public float x0, z0, x1, z1;
        [Tooltip("(z, 높이) 점들 — z가 작은 것부터. 비우면 높이 0")] public Vector2[] ramp;
        [Tooltip("x 방향으로 기운 바닥이면 여기에 (x, 높이) 점들")] public Vector2[] rampX;

        public bool Contains(float x, float z) => x >= x0 && x <= x1 && z >= z0 && z <= z1;

        public float Height(float x, float z) => rampX != null && rampX.Length > 0 ? Along(rampX, x) : Along(ramp, z);

        static float Along(Vector2[] ramp, float z)
        {
            if (ramp == null || ramp.Length == 0) return 0;
            if (z <= ramp[0].x) return ramp[0].y;
            for (int i = 1; i < ramp.Length; i++)
                if (z <= ramp[i].x)
                {
                    Vector2 a = ramp[i - 1], b = ramp[i];
                    return Mathf.Lerp(a.y, b.y, Mathf.InverseLerp(a.x, b.x, z));
                }
            return ramp[ramp.Length - 1].y;
        }
    }

    /// <summary>못 지나가는 것 (가구). 위에서 본 네모 + 높이 범위.</summary>
    [Serializable]
    public class SolidBox { public float x0, z0, x1, z1, y0 = -0.6f, y1 = 1.6f; [Tooltip("평소의 집에만 있는 것 (가구) — 텅 빈 집에서는 안 막힘")] public bool furniture; }

    /// <summary>문 밑 걷기 구역 (2026-12-31): 이 네모 안에서는 달리기가 안 되고 걷기만 된다. 문마다 문턱 밑에 깔린다.</summary>
    [Serializable]
    public class WalkOnlyBox { public float x0, z0, x1, z1, y; }

    /// <summary>집 안의 여닫는 문. 닫혀 있으면 block 네모를 못 지나간다.</summary>
    [Serializable]
    public class HouseDoor
    {
        public string name;
        [Tooltip("문짝 (평소의 집·텅 빈 집 둘 다)")] public Transform[] leaves = new Transform[0];
        [Tooltip("두 짝 문의 반대쪽 문짝")] public Transform[] leaves2 = new Transform[0];
        [Tooltip("다 열렸을 때 돌아가는 각 (도)")] public float swing;
        public float y;
        public float x0, z0, x1, z1;
        public bool locked;
        public string[] lockedLines;
        [HideInInspector] public float open, target;
        [HideInInspector] public Quaternion[] rot, rot2;
    }

    /// <summary>카메라 구역: 소희가 이 네모(꼭짓점이 있으면 그 다각형) 안에 있으면 이 고정 카메라로 바뀐다.</summary>
    [Serializable]
    public class CamZone
    {
        public string name, label;
        public float x0, z0, x1, z1;
        public Vector3 pos, look;
        public float fov = 62;

        [Tooltip("이 높이 범위에 있을 때만 (2층 집: 위층·아래층 구역이 겹침)")] public float y0 = -100, y1 = 100;

        [Tooltip("꼭짓점 (x, z) 셋 이상이면 네모 대신 이 다각형. 이때 x0~z1은 다각형을 감싸는 네모 (목업 구역 도구의 '꼭짓점으로 다듬기')")] public Vector2[] pts;

        public bool Contains(Vector3 p)
        {
            if (p.x < x0 || p.x > x1 || p.z < z0 || p.z > z1 || p.y < y0 || p.y > y1) return false;
            if (pts == null || pts.Length < 3) return true;
            bool c = false;
            for (int i = 0, j = pts.Length - 1; i < pts.Length; j = i++)
            {
                Vector2 a = pts[i], b = pts[j];
                if ((a.y > p.z) != (b.y > p.z) && p.x < (b.x - a.x) * (p.z - a.y) / (b.y - a.y) + a.x) c = !c;
            }
            return c;
        }

        /// <summary>넓이 (구역이 겹치면 좁은 쪽이 이긴다).</summary>
        public float Area
        {
            get
            {
                if (pts == null || pts.Length < 3) return (x1 - x0) * (z1 - z0);
                float s = 0;
                for (int i = 0, j = pts.Length - 1; i < pts.Length; j = i++) s += pts[j].x * pts[i].y - pts[i].x * pts[j].y;
                return Mathf.Abs(s) / 2;
            }
        }
    }

    public enum SpotKind { Door, Organ, Hide, Inspect, HouseDoor, Tray, Talk }

    /// <summary>[E]로 조사하는 자리.</summary>
    [Serializable]
    public class Spot
    {
        public string id;
        public SpotKind kind;
        public Vector3 pos;
        public float radius = 1.3f;
        public string prompt = "[E] 조사";
        [Tooltip("장기 이름 (심장·눈·간)")] public string label;
        [Tooltip("장기: 들고 옮길 물건")] public GameObject obj;
        [Tooltip("장기: 처음 놓인 자리 (밑바닥 가운데, 세계 좌표)")] public Vector3 itemBase;
        [Tooltip("숨는 곳: 숨었을 때 소희가 들어가 있는 자리")] public Vector3 inside;
        [Tooltip("조사하면 나오는 글 (이름|대사)")] public string[] lines;
        [Tooltip("집 문: DemoWorld.doors의 번호")] public int door = -1;
        public bool on = true;
    }

    /// <summary>
    /// 데모 방들의 "걸을 수 있는 곳·막힌 곳·카메라 구역·조사 자리" 모음. 목업(SP_1-1_mockup.html)의 WALK·SOL·ZONES·spots와 같은 방식 —
    /// 콜라이더 대신 위에서 본 네모들로 판정한다. 값은 SPDemoRoomsBuilder가 방 json(meta)에서 읽어 채운다.
    /// </summary>
    public class DemoWorld : MonoBehaviour
    {
        public List<WalkArea> walks = new List<WalkArea>();
        public List<SolidBox> solids = new List<SolidBox>();
        public List<CamZone> zones = new List<CamZone>();
        public List<Spot> spots = new List<Spot>();
        public List<HouseDoor> doors = new List<HouseDoor>();
        [Tooltip("문 밑 걷기 구역 — 이 안에서는 달리기가 안 됨")] public List<WalkOnlyBox> walkOnly = new List<WalkOnlyBox>();
        [Tooltip("흑백 호텔: 나가는 문 옆 접시 셋 (장기를 올려놓는 자리)")] public Vector3[] plates = new Vector3[0];

        [Header("집")]
        public Vector3 houseStart;
        public float houseYaw;
        public Color houseSky = Color.black;
        [Tooltip("텅 빈 집 상태 (가구가 없어 안 막힘)")] public bool emptyHouse;

        [Header("끝 장면: 연구소 인큐베이터에 누워 올려다보는 시점")]
        public Vector3 wakePos;
        public Vector3 wakeLook;
        public float wakeFov = 72;
        [Tooltip("연구소 가운데 (화면 톤을 연구소 것으로 바꾸려고 소희를 여기로 옮김)")] public Vector3 wakeRoom;

        const float Body = 0.22f;   // 소희 몸 둘레

        /// <summary>이 위치의 바닥 높이: 지금 높이 y에서 한 계단(0.45) 위 ~ 0.7 아래 사이의 바닥 중 가장 높은 것. 없으면 null.</summary>
        public float? FloorAt(float x, float z, float y)
        {
            float? best = null;
            foreach (var w in walks)
            {
                if (!w.Contains(x, z)) continue;
                float h = w.Height(x, z);
                if (h - y <= 0.45f && y - h <= 0.7f && (best == null || h > best)) best = h;
            }
            return best;
        }

        /// <summary>갈 수 있으면 그 자리 바닥 높이, 못 가면 null. 몸 둘레 8곳이 모두 바닥 위여야 하고 가구에 막히지 않아야 한다.</summary>
        public float? Free(float x, float z, float y)
        {
            float? c = FloorAt(x, z, y);
            if (c == null) return null;
            for (int i = 0; i < 8; i++)
            {
                float a = i * Mathf.PI / 4;
                if (FloorAt(x + Mathf.Cos(a) * Body, z + Mathf.Sin(a) * Body, c.Value) == null) return null;
            }
            foreach (var d in doors)   // 닫힌 문
                if (d.target <= 0 && Mathf.Abs(c.Value - d.y) <= 1 && x > d.x0 - Body && x < d.x1 + Body && z > d.z0 - Body && z < d.z1 + Body) return null;
            foreach (var b in solids)
            {
                if (c < b.y0 || c > b.y1 || (emptyHouse && b.furniture)) continue;
                if (x > b.x0 - Body && x < b.x1 + Body && z > b.z0 - Body && z < b.z1 + Body) return null;
            }
            return c;
        }

        void Awake()
        {
            foreach (var d in doors) { d.rot = System.Array.ConvertAll(d.leaves, t => t.localRotation); d.rot2 = System.Array.ConvertAll(d.leaves2, t => t.localRotation); }
        }

        void Update()
        {
            foreach (var d in doors)
            {
                d.open += (d.target - d.open) * Mathf.Min(1, Time.deltaTime * 5);
                for (int i = 0; i < d.leaves.Length; i++) d.leaves[i].localRotation = d.rot[i] * Quaternion.Euler(0, d.swing * d.open, 0);
                for (int i = 0; i < d.leaves2.Length; i++) d.leaves2[i].localRotation = d.rot2[i] * Quaternion.Euler(0, -d.swing * d.open, 0);
            }
        }

        public void ResetDoors() { foreach (var d in doors) d.open = d.target = 0; }
        public bool WalkOnly(Vector3 p) { foreach (var b in walkOnly) if (p.x > b.x0 && p.x < b.x1 && p.z > b.z0 && p.z < b.z1 && Mathf.Abs(p.y - b.y) < 1) return true; return false; }
        public HouseDoor Door(string name) => doors.Find(d => d.name == name);

        public CamZone ZoneAt(Vector3 p)
        {
            CamZone hit = null; float best = float.MaxValue;   // 겹치면 좁은 구역이 이긴다 (목업의 zoneAt과 같게 — 거실 안의 계단 구역 등)
            foreach (var z in zones) if (z.Contains(p)) { float a = z.Area; if (a < best) { best = a; hit = z; } }
            return hit;
        }

        /// <summary>반경 안의 켜진 조사 자리 중 가장 가까운 것.</summary>
        public Spot NearestSpot(Vector3 p)
        {
            Spot best = null; float bd = float.MaxValue;
            foreach (var s in spots)
            {
                if (!s.on) continue;
                float d = new Vector2(s.pos.x - p.x, s.pos.z - p.z).magnitude;
                if (d < s.radius && d < bd && Mathf.Abs(s.pos.y - p.y) < 1.5f) { bd = d; best = s; }
            }
            return best;
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.3f, 0.9f, 0.4f);
            foreach (var w in walks)
            {
                float ya = w.Height(w.x0, w.z0), yb = w.Height(w.x1, w.z1);
                Vector3 a = new Vector3(w.x0, ya, w.z0), b = new Vector3(w.x1, ya, w.z0), c = new Vector3(w.x1, yb, w.z1), d = new Vector3(w.x0, yb, w.z1);
                Gizmos.DrawLine(a, b); Gizmos.DrawLine(b, c); Gizmos.DrawLine(c, d); Gizmos.DrawLine(d, a);
            }
            Gizmos.color = new Color(0.9f, 0.3f, 0.3f);
            foreach (var s in solids) Gizmos.DrawWireCube(new Vector3((s.x0 + s.x1) / 2, 0.5f, (s.z0 + s.z1) / 2), new Vector3(s.x1 - s.x0, 1, s.z1 - s.z0));
            Gizmos.color = new Color(0.79f, 0.55f, 0.17f);
            foreach (var s in spots) Gizmos.DrawWireSphere(s.pos, s.radius);
        }
    }
}

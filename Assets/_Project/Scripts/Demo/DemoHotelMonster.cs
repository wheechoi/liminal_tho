using System.Collections.Generic;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 흑백 호텔의 괴물 「연구원」 (목업의 HM): 문에 겨우 들어갈 만큼 키가 크고, 가운 속의 팔다리·허리·목이 비틀리고 꺾인 사람.
    /// 모델 = Tools/Blender/sp_hotel_monster.py → SP_HotelMonster.fbx (관절로 나눈 조각) + .json (뼈대·기본 자세). 마디는 SPDemoRoomsBuilder가 만들어 연결한다.
    /// 걸음: 골반이 뒤로 돌아가 있어 다리가 뒤로 걷고, 자세가 뚝뚝 끊기며 넘어가고, 팔·목이 가끔 홱 꺾인다.
    /// 움직임: 복도를 끝에서 끝으로 왕복하다가 소희가 보이면 쫓아온다. 객실에는 안 들어오고 문 앞에서 기다리다 돌아간다.
    ///         되찾은 장기가 많을수록 빨라진다 (걷는 속도의 .55 → .75 → .95 → 1.1배). 보는 앞에서 숨으면 끌려 나온다.
    /// </summary>
    public class DemoHotelMonster : MonoBehaviour
    {
        [Header("복도 (유니티 좌표: 입구 z가 작고 출구 z가 크다)")]
        public float centerX = 120;
        public float zEntrance = 1, zExit = 51, halfWidth = 2.25f;

        [Header("몸 (SPDemoRoomsBuilder가 연결)")]
        public Transform[] joints = new Transform[0];
        public string[] names = new string[0];
        [Tooltip("기본 자세 — 목업의 회전값 (라디안, XYZ)")] public Vector3[] basePose = new Vector3[0];
        public Transform body;
        [Tooltip("발바닥이 바닥에 닿게 몸을 내리는 높이")] public float drop;

        enum Mode { Patrol, Chase, Look }
        Mode mode; int dir = -1; float wait, lastZ, phase, walk, speed, bodyY; bool posed;
        readonly Dictionary<string, int> idx = new Dictionary<string, int>();

        static readonly float[] SpeedByOrgans = { 0.55f, 0.75f, 0.95f, 1.1f };

        void Awake() { for (int i = 0; i < names.Length; i++) idx[names[i]] = i; }

        /// <summary>처음 자리로 (출구 쪽에서 입구를 향해 걸어옴).</summary>
        public void Home()
        {
            gameObject.SetActive(true);
            transform.position = new Vector3(centerX, 0, zEntrance + (zExit - zEntrance) * 0.76f); transform.rotation = Quaternion.Euler(0, 180, 0);
            mode = Mode.Patrol; dir = -1; wait = 0; walk = 0; speed = 0;
        }
        public void Off() => gameObject.SetActive(false);

        [Tooltip("복도 카메라 구역 하나의 길이 — 괴물은 소희가 있는 구역 안에서만 오간다 (2026-12-31)")] public float zoneLength = 10;
        /// <summary>소희가 있는 복도 구역에서 괴물이 오가는 두 끝 (lo = 입구 쪽).</summary>
        void Seg(float pz, out float lo, out float hi)
        {
            int k = Mathf.Clamp(Mathf.FloorToInt((pz - zEntrance) / zoneLength), 0, Mathf.Max(0, Mathf.CeilToInt((zExit - zEntrance) / zoneLength - 0.05f) - 1));
            lo = Mathf.Max(zEntrance + k * zoneLength + 1, zEntrance + 2); hi = Mathf.Min(zEntrance + (k + 1) * zoneLength - 1, zExit - 2);
        }
        /// <summary>첫 장기를 집었을 때: 소희가 있는 구역의 먼 쪽 끝에 나타나 이쪽으로 오기 시작.</summary>
        public void Spawn(Vector3 p)
        {
            Home(); Seg(p.z, out float lo, out float hi); bool nearLo = Mathf.Abs(p.z - lo) < Mathf.Abs(p.z - hi);
            transform.position = new Vector3(centerX, 0, nearLo ? hi : lo); dir = nearLo ? -1 : 1; transform.rotation = Quaternion.Euler(0, nearLo ? 180 : 0, 0);
        }

        /// <summary>소희와의 가까움 0~1 (10m 안쪽부터, 가까울수록 1) — 화면 지지직에 쓴다.</summary>
        public float Near(Vector3 p) => isActiveAndEnabled ? Mathf.Clamp01(1 - (Vector3.Distance(new Vector3(p.x, 0, p.z), new Vector3(transform.position.x, 0, transform.position.z)) - 1.5f) / 9) : 0;

        /// <summary>한 프레임 움직인다. 소희를 붙잡았으면 참.</summary>
        public bool Step(float dt, int organs, Vector3 p, bool hidden, Vector3 hidePos)
        {
            float v = 1.5f * SpeedByOrgans[Mathf.Clamp(organs, 0, 3)], go = 0; bool caught = false;
            Vector3 m = transform.position; float dz = p.z - m.z, dist = new Vector2(p.x - m.x, dz).magnitude;
            bool inCor = Mathf.Abs(p.x - centerX) < halfWidth + 0.05f;
            bool sees = inCor && !hidden && ((Mathf.Abs(dz) < 13 && (dz > 0 ? 1 : -1) == dir) || dist < 3.2f);
            float tx = m.x, tz = m.z;
            if (mode != Mode.Chase && sees) mode = Mode.Chase;
            if (mode == Mode.Chase)
            {
                if (inCor && !hidden && dist < 16) { tx = p.x; tz = p.z; go = v; lastZ = p.z; if (dist < 1.0f) caught = true; }   // 잡히는 건 복도에서만. 객실 안은 안전지대 (2026-12-31)
                else { mode = Mode.Look; wait = 3.5f + organs * 1.2f; }                                                                                                // 놓침: 마지막으로 본 자리에서 기다림
            }
            else if (mode == Mode.Look)
            {
                tz = lastZ; tx = inCor ? centerX : centerX + Mathf.Sign(p.x - centerX) * (halfWidth - 0.75f);   // 객실로 들어갔으면 그 방 문 앞까지 와서 기다림
                if (new Vector2(tx - m.x, tz - m.z).magnitude > 0.4f) go = v * 0.8f;
                else
                {
                    var look = p - m; look.y = 0; if (look.sqrMagnitude > 0.01f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(look), 126 * dt);   // 문 앞에 서서 소희 쪽을 봄
                    wait -= dt; if (wait <= 0) { Seg(p.z, out float lo, out float hi); mode = Mode.Patrol; wait = 0; dir = Mathf.Abs(m.z - lo) > Mathf.Abs(m.z - hi) ? -1 : 1; }   // 그 구역의 먼 쪽 끝으로 떠남 → 멀어지면서 지지직이 줄어듦
                }
            }
            else
            {
                Seg(p.z, out float lo, out float hi); if (m.z < lo - 0.5f) dir = 1; else if (m.z > hi + 0.5f) dir = -1;   // 순찰: 소희가 있는 구역의 끝에서 끝으로 (살짝 갈지자). 구역 밖이면 그 구역으로 걸어옴
                tz = dir < 0 ? lo : hi; tx = centerX + 0.6f * Mathf.Sin(m.z * 0.21f);
                if (Mathf.Abs(tz - m.z) < 0.5f) { wait += dt; if (wait > 1.6f) { wait = 0; dir = -dir; } } else go = v * 0.7f;
            }
            speed = 0;
            if (go > 0 && !caught)
            {
                var want = Quaternion.LookRotation(new Vector3(tx - m.x, 0, tz - m.z).normalized);
                transform.rotation = Quaternion.RotateTowards(transform.rotation, want, 3.2f * Mathf.Rad2Deg * dt);
                if (Quaternion.Angle(transform.rotation, want) < 69)
                {
                    speed = go; m += transform.forward * (go * dt);
                    m.x = Mathf.Clamp(m.x, centerX - halfWidth + 0.5f, centerX + halfWidth - 0.5f); m.z = Mathf.Clamp(m.z, zEntrance + 1, zExit - 1);
                    transform.position = m;
                }
                if (mode != Mode.Patrol) dir = transform.forward.z >= 0 ? 1 : -1;
            }
            return caught;
        }

        // ---------------- 몸의 움직임 (목업의 hmAnim. 회전값은 목업 것 그대로, 모델이 좌우로 뒤집혀 들어와서 y·z 회전만 반대로) ----------------

        static Quaternion Rot(float x, float y, float z) => Quaternion.AngleAxis(x * Mathf.Rad2Deg, Vector3.right) * Quaternion.AngleAxis(-y * Mathf.Rad2Deg, Vector3.up) * Quaternion.AngleAxis(-z * Mathf.Rad2Deg, Vector3.forward);
        void R(string n, float x, float y, float z) { if (idx.TryGetValue(n, out int i) && joints[i]) { var b = basePose[i]; joints[i].localRotation = Rot(b.x + x, b.y + y, b.z + z); } }

        // 가끔 홱 꺾이는 경련 (0~1)
        static float Tw(float sd, float rate)
        {
            float t = Time.time * rate + sd * 17.3f, i = Mathf.Floor(t), r = Mathf.Abs(Mathf.Sin(i * 127.1f + sd * 311.7f) * 43758.5453f) % 1;
            return r > 0.7f ? Mathf.Sin((t - i) * Mathf.PI) * (r - 0.7f) / 0.3f : 0;
        }

        void LateUpdate()
        {
            if (!body || joints.Length == 0) return;
            if (!posed) { posed = true; bodyY = body.localPosition.y; }
            float dt = Time.deltaTime, T = Time.time;
            walk += ((speed > 0 ? 1 : 0) - walk) * Mathf.Min(1, dt * 5); float w = walk;
            phase += dt * (w > 0.05f ? 3.3f * Mathf.Max(speed, 0.35f) : 0.8f);
            const float st = 2 * Mathf.PI / 11;                                   // 한 걸음을 11자세로 끊어, 자세마다 잠깐 멈췄다가 홱 넘어감
            float k = phase / st, e = Mathf.Min(1, (k - Mathf.Floor(k)) / 0.42f), p = (Mathf.Floor(k) + e * e * (3 - 2 * e)) * st;
            float s = Mathf.Sin(p), c = Mathf.Cos(p), s2 = Mathf.Sin(2 * p), br = Mathf.Sin(T * 1.3f), id = 1 - w;

            var bp = body.localPosition; bp.y = bodyY + drop - 0.02f - (0.07f * Mathf.Abs(s) + 0.03f * Mathf.Max(0, s2)) * w + 0.006f * br * id; body.localPosition = bp;   // 걸음마다 몸이 푹 꺼지고 좌우로 쏠림
            body.localRotation = Rot(0.05f * s2 * w, 0, 0.11f * s * w + 0.02f * br * id);
            R("hips", 0.04f * s2 * w, 0.22f * s * w, 0.1f * s * w);
            R("chest", 0.07f * s2 * w + 0.03f * br * id + 0.22f * Tw(1, 0.9f), -0.26f * s * w + 0.3f * Tw(2, 0.6f), 0.1f * s * w);
            R("neck", 0.12f * s2 * w, 0.2f * Mathf.Sin(p * 0.5f + 1), 0.1f * s * w + 0.5f * Tw(3, 1.1f));
            R("head", 0.1f * Mathf.Sin(p * 0.5f), 0.3f * Mathf.Sin(T * 0.6f) + 0.9f * Tw(4, 0.8f), 0.2f * Mathf.Sin(p * 0.5f + 0.7f) + 0.8f * Tw(5, 1.3f));
            R("thighL", 0.5f * s * w, 0, 0.06f * c * w); R("thighR", -0.5f * s * w, 0, 0.06f * c * w);   // 골반이 뒤로 돌아가 있어, 골반 기준으로는 뒤로 걷는다
            R("shinL", (0.75f * Mathf.Max(0, -c) + 0.15f * Mathf.Max(0, s)) * w, 0, 0); R("shinR", (0.75f * Mathf.Max(0, c) + 0.15f * Mathf.Max(0, -s)) * w, 0, 0.1f * s * w);
            R("footL", 0.35f * c * w, 0, 0); R("footR", -0.35f * c * w, 0.15f * s * w, 0);
            R("upperArmL", 0.4f * c * w + 0.06f * br, 0, 0.12f * s * w + 0.25f * Tw(6, 0.7f)); R("fore1L", 0.45f * s * w + 0.5f * Tw(7, 0.9f), 0, 0.15f * c * w);
            R("fore2L", 0.5f * Mathf.Sin(p + 1.2f) * w + 1.1f * Tw(8, 1.2f), 0.3f * Tw(8, 1.2f), 0.2f * s * w); R("handL", 0.5f * Mathf.Sin(2 * p + 0.5f) * w + 0.6f * Tw(9, 1.6f), 0, 0.3f * Tw(9, 1.6f));
            R("upperArmR", -0.3f * c * w - 0.05f * br, 0, -0.1f * s * w - 0.3f * Tw(10, 0.8f)); R("fore1R", -0.35f * s * w - 0.6f * Tw(11, 0.7f), 0, 0.1f * c * w);
            R("fore2R", 0.6f * Mathf.Sin(p + 2.6f) * w - 1.2f * Tw(12, 1.0f), 0, -0.2f * s * w); R("handR", 0.5f * Mathf.Sin(2 * p + 2) * w + 0.7f * Tw(13, 1.5f), 0, -0.3f * Tw(13, 1.5f));
            R("tailB", 0.4f * Mathf.Abs(s) * w, 0, 0); R("tailR", -0.4f * Mathf.Max(0, s) * w, 0, 0); R("tailL", -0.4f * Mathf.Max(0, -s) * w, 0, 0);   // 가운 자락은 다리를 따라 들림
        }
    }
}

using System.Collections.Generic;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 벽돌 복도 (목업의 brickFrame): 창밖 촉수에 박힌 붉은 눈이 소희를 따라보고, 가끔 촉수가 창(또는 천장 구멍)으로 불쑥 들어와 바닥을 내리친다.
    /// 예고: 벽 밑(천장 구멍 밑)에서 내리칠 자리까지 바닥에 붉은 테의 검은 그림자가 쏜살같이 뻗는다 → 0.7초쯤 뒤 그 자리로 내리꽂힘 → 잠깐 머물다 빠져나감.
    /// 겨냥: 소희가 가는 방향으로 0.6초 앞 (곧장 걷기만 하면 맞는다 — 멈추거나 방향을 틀어 피함). 입구 6m는 안 건드린다. 닿으면 DemoGame이 복도 입구로 되돌린다.
    /// 값(창·천장 구멍·걷는 범위)은 SPDemoRoomsBuilder가 방 json(meta)에서 읽어 채운다. 좌표는 유니티 것 (목업 z → -z).
    /// </summary>
    public class DemoBrick : MonoBehaviour
    {
        public DemoGame game;
        public DemoPlayer player;
        public Transform[] eyes = new Transform[0];
        [Tooltip("아래 줄 창: (벽 안쪽 면 x, 어느 쪽 벽 ±1, 창 가운데 z)")] public Vector3[] windows = new Vector3[0];
        [Tooltip("천장 구멍: (가운데 x, 가운데 z, z 반 길이)")] public Vector3[] holes = new Vector3[0];
        public float x0, x1, zEntrance, zExit;   // 걷는 범위
        public Material tubeMaterial, shadowMaterial;

        class Strike
        {
            public float t, warn, len; public Vector3[] pts; public Vector3 from, to;
            public GameObject tube, streak, dot; public Mesh mesh; public int[] tris; public Material ms, md; public bool hit, snd;
        }
        readonly List<Strike> list = new List<Strike>();
        float next = 3; bool first = true;

        void OnDisable() => Clear();

        public void Clear()
        {
            foreach (var k in list) Kill(k);
            list.Clear(); next = 3.5f;
        }
        void Kill(Strike k) { Destroy(k.tube); Destroy(k.streak); Destroy(k.dot); Destroy(k.mesh); Destroy(k.ms); Destroy(k.md); }

        void Update()
        {
            if (!player) return;
            Vector3 p = player.transform.position;
            foreach (var e in eyes) if (e) e.LookAt(p + Vector3.up * 1.2f);
            bool active = game && game.Stage == DemoStage.Brick && game.Free;
            float dt = Time.deltaTime;
            if (active && p.z > zEntrance + 6)
            {
                next -= dt;
                if (next <= 0 && list.Count < 2) { Begin(p); next = 1.5f + Random.value * 2.1f; }
            }
            for (int i = list.Count - 1; i >= 0; i--)
            {
                var k = list[i]; k.t += dt; float a = k.t / k.warn;
                if (k.t < k.warn)   // 예고: 그림자가 0.2초 만에 쏜살같이 뻗고, 내리칠 때까지 짙어지며 떨림
                {
                    float g = Mathf.Min(1, k.t / 0.2f), e = 1 - (1 - g) * (1 - g), L = Mathf.Max(0.4f, k.len * e), pul = 0.5f + 0.5f * Mathf.Sin(k.t * 26);
                    k.streak.transform.position = Vector3.Lerp(k.from, k.to, e * 0.5f) + Vector3.up * 0.03f;
                    k.streak.transform.localScale = new Vector3(0.75f + 0.5f * a, L + 0.6f, 1);
                    k.ms.SetColor("_BaseColor", new Color(1, 1, 1, (0.3f + 0.5f * a) * (0.8f + 0.2f * pul)));
                    k.dot.transform.localScale = Vector3.one * (0.5f + 1.1f * Mathf.Min(1, a * 1.6f));
                    k.md.SetColor("_BaseColor", new Color(1, 1, 1, (0.25f + 0.65f * a) * (0.75f + 0.25f * pul)));
                }
                else   // 내리침 0.1초 → 머묾 → 빠져나감
                {
                    const float ext = 0.1f, hold = 0.32f, back = 0.45f; float u = k.t - k.warn;
                    if (!k.snd) { k.snd = true; if (game) game.BrickSlam(); }
                    float grow = u < ext ? u / ext : u < ext + hold ? 1 : Mathf.Max(0, 1 - (u - ext - hold) / back);
                    k.mesh.SetTriangles(k.tris, 0, Mathf.FloorToInt(k.tris.Length * grow / 6) * 6, 0, false);
                    float fade = u < ext + hold ? 1 : Mathf.Max(0, 1 - (u - ext - hold) / back);
                    k.ms.SetColor("_BaseColor", new Color(1, 1, 1, 0.55f * fade)); k.md.SetColor("_BaseColor", new Color(1, 1, 1, 0.8f * fade));
                    if (u < ext + hold && !k.hit && active)
                    {
                        int lim = Mathf.FloorToInt(k.pts.Length * grow);
                        for (int j = 0; j < lim; j++)
                            if (k.pts[j].y < 1.45f && new Vector2(k.pts[j].x - p.x, k.pts[j].z - p.z).magnitude < 0.52f) { k.hit = true; game.BrickCaught(); break; }
                    }
                    if (u > ext + hold + back) { Kill(k); list.RemoveAt(i); }
                }
            }
        }

        /// <summary>자리를 정해 한 번 내리친다 (들어올 때 규칙을 보여 주는 용): dx = 복도 가운데에서 옆으로, ahead = 걷는 범위의 입구 쪽 끝에서 안쪽으로 몇 m, warn = 예고 시간</summary>
        public void Show(float dx, float ahead, float warn) { if (player) Begin(player.transform.position, new Vector2((x0 + x1) / 2 + dx, zEntrance + ahead), warn); }

        void Begin(Vector3 p, Vector2? fix = null, float fwarn = 0)
        {
            Vector3 v = player.transform.forward * player.CurrentSpeed;
            float tx = fix.HasValue ? fix.Value.x : Mathf.Clamp(p.x + v.x * 0.62f + (Random.value - 0.5f) * 0.5f, x0 + 0.2f, x1 - 0.2f), tz = fix.HasValue ? fix.Value.y : Mathf.Clamp(p.z + v.z * 0.62f + (Random.value - 0.5f) * 0.5f, zEntrance + 0.5f, zExit - 0.5f);
            Vector3 B = new Vector3(tx, 0.05f, tz), A, C, from;
            int hole = -1; for (int i = 0; i < holes.Length; i++) if (Mathf.Abs(tz - holes[i].y) < holes[i].z + 0.6f) hole = i;
            if (hole >= 0 && Random.value < 0.3f)   // 천장 구멍에서 곧장
            {
                A = new Vector3(holes[hole].x, 9.5f, holes[hole].y); C = new Vector3((A.x + tx) / 2 + 0.6f, 5, (A.z + tz) / 2); from = new Vector3(tx, 0, tz);
            }
            else                                   // 창으로 들어와 휘어져 내리꽂힘
            {
                var near = new List<Vector3>(); foreach (var q in windows) if (Mathf.Abs(q.z - tz) < 4.2f) near.Add(q);
                Vector3 w = near.Count > 0 ? near[Random.Range(0, near.Count)] : new Vector3(p.x > (x0 + x1) / 2 ? x1 + 0.25f : x0 - 0.25f, p.x > (x0 + x1) / 2 ? 1 : -1, tz);
                A = new Vector3(w.x + w.y * 1.6f, 1.9f, w.z); C = new Vector3(w.x - w.y * 0.9f, 2.5f, w.z * 0.6f + tz * 0.4f); from = new Vector3(w.x - w.y * 0.15f, 0, w.z);
            }
            const int n = 23, sg = 8;
            var k = new Strike { warn = fwarn > 0 ? fwarn : first ? 1.15f : 0.72f, pts = new Vector3[n], from = from, to = new Vector3(tx, 0, tz) }; if (fwarn <= 0) first = false;
            for (int i = 0; i < n; i++) { float u = i / (float)(n - 1); k.pts[i] = (1 - u) * (1 - u) * A + 2 * u * (1 - u) * C + u * u * B; }
            k.len = Vector3.Distance(k.from, k.to);

            // 끝으로 갈수록 가늘어지는 살 대롱
            var vs = new Vector3[n * sg]; var cs = new Color[n * sg]; k.tris = new int[(n - 1) * sg * 6];
            for (int i = 0; i < n; i++)
            {
                Vector3 t = (k.pts[Mathf.Min(i + 1, n - 1)] - k.pts[Mathf.Max(i - 1, 0)]).normalized, a = Vector3.Cross(t, Mathf.Abs(t.y) > 0.95f ? Vector3.right : Vector3.up).normalized, b = Vector3.Cross(t, a);
                float u = i / (float)(n - 1), r = Mathf.Lerp(0.4f, 0.13f, u) * (1 + 0.12f * Mathf.Sin(u * 40)) * (i == n - 1 ? 0.3f : 1), sh = 0.55f + 0.45f * u;
                for (int j = 0; j < sg; j++)
                {
                    float an = j / (float)sg * Mathf.PI * 2, cx = Mathf.Cos(an), sy = Mathf.Sin(an);
                    vs[i * sg + j] = k.pts[i] + (a * cx + b * sy) * r; cs[i * sg + j] = new Color(0.42f * sh * (0.75f + 0.25f * sy), 0.04f * sh, 0.06f * sh);
                }
            }
            int q0 = 0;
            for (int i = 0; i < n - 1; i++) for (int j = 0; j < sg; j++)
            {
                int p0 = i * sg + j, p1 = i * sg + (j + 1) % sg;
                k.tris[q0++] = p0; k.tris[q0++] = p1; k.tris[q0++] = p1 + sg; k.tris[q0++] = p0; k.tris[q0++] = p1 + sg; k.tris[q0++] = p0 + sg;
            }
            k.mesh = new Mesh { name = "Strike" }; k.mesh.vertices = vs; k.mesh.colors = cs; k.mesh.SetTriangles(k.tris, 0, 0, 0, false); k.mesh.bounds = new Bounds(new Vector3((x0 + x1) / 2, 4, tz), new Vector3(30, 20, 30));
            k.tube = new GameObject("StrikeTentacle", typeof(MeshFilter), typeof(MeshRenderer)); k.tube.transform.SetParent(transform, true);
            k.tube.GetComponent<MeshFilter>().sharedMesh = k.mesh; k.tube.GetComponent<MeshRenderer>().sharedMaterial = tubeMaterial;

            // 그림자: 뻗어 오는 줄기 + 내리칠 자리
            k.ms = new Material(shadowMaterial); k.md = new Material(shadowMaterial);
            k.streak = Quad(k.ms); k.dot = Quad(k.md);
            Vector3 d = k.to - k.from; float yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            k.streak.transform.rotation = Quaternion.Euler(90, yaw, 0); k.streak.transform.position = k.from + Vector3.up * 0.03f;
            k.dot.transform.rotation = Quaternion.Euler(90, 0, 0); k.dot.transform.position = k.to + Vector3.up * 0.035f;
            list.Add(k);
            if (game) game.BrickWarn();
        }

        GameObject Quad(Material m)
        {
            var g = GameObject.CreatePrimitive(PrimitiveType.Quad); Destroy(g.GetComponent<Collider>());
            g.name = "StrikeShadow"; g.transform.SetParent(transform, true);
            var r = g.GetComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            return g;
        }
    }
}

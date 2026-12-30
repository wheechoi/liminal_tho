using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 집의 괴물 (목업의 mon): 소희를 곧장 쫓아온다. 다른 층에 있으면 계단을 거쳐 따라옴. 닿으면 잡힘 → DemoGame이 돌아갈 자리로 되돌린다.
    /// lose > 0이면 잠깐만 풀어 둔 괴물: 시간이 지나거나 멀어지면 사라진다.
    /// 움직임 (목업의 monPose): 네 팔다리로 기어가되 박자가 불규칙하게 휘청, 머리는 갑자기 꺾이고, 가끔 관절 하나가 반대로 꺾인다.
    /// </summary>
    public class DemoMonster : MonoBehaviour
    {
        public DemoWorld world;
        public Transform target;
        public float speed = 1.85f, catchRange = 0.75f;
        [HideInInspector] public Vector3 checkpoint; [HideInInspector] public float checkpointYaw;
        [HideInInspector] public bool persist; [HideInInspector] public float lose;

        [Header("몸 (SPDemoRoomsBuilder가 연결)")]
        public Transform body;
        public Transform neck, head, mouth;
        public Transform[] up = new Transform[0], lo = new Transform[0], joint = new Transform[0], hand = new Transform[0];
        [Tooltip("목업의 MON.scale (걸음 박자에 씀)")] public float scale = 1;

        bool chasing; float grace; Vector3 home;
        bool moved;

        public void Appear(Vector3 pos, Vector3 lookAt)
        {
            gameObject.SetActive(true); transform.position = home = pos; chasing = false; lose = 0;
            var d = lookAt - pos; d.y = 0; if (d.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(d);
        }
        public void Chase(float graceSec) { chasing = true; grace = graceSec; }
        public void Home() { transform.position = home; }
        public void Off() { chasing = false; gameObject.SetActive(false); }

        public bool Caught(Vector3 p) => isActiveAndEnabled && chasing && grace <= 0 && Mathf.Abs(p.y - transform.position.y) < 1.2f
                                         && new Vector2(p.x - transform.position.x, p.z - transform.position.z).magnitude < catchRange;

        const float Y1 = -3.6f;
        static int Region(float y) => y < Y1 + 0.25f ? 0 : y < -0.1f ? 1 : 2;   // 0 거실 · 1 계단 · 2 2층

        Vector3 PathTarget()
        {
            Vector3 p = target.position; int rm = Region(transform.position.y), rp = Region(p.y);
            if (rm == rp) return p;
            const float sx = 19;   // 계단 가운데 x (2026-12-31: 계단을 동쪽 벽으로 옮김)
            if (rp > rm) return rm == 0 ? new Vector3(sx, 0, 5.8f) : new Vector3(sx, 0, 0.7f);   // 올라감: 계단 첫 단 → 꼭대기(로비)
            return rm == 2 ? new Vector3(sx, 0, 1.6f) : new Vector3(sx, 0, 6.8f);                // 내려감
        }

        /// <summary>DemoGame이 소희를 조작할 수 있는 동안에만 부른다.</summary>
        public void Step(float dt)
        {
            if (!chasing) return;
            if (grace > 0) { grace -= dt; return; }
            Vector3 p = transform.position, tg = PathTarget(); float dx = tg.x - p.x, dz = tg.z - p.z, d = Mathf.Max(Mathf.Sqrt(dx * dx + dz * dz), 1e-4f);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(new Vector3(dx, 0, dz)), 5 * Mathf.Rad2Deg * dt);
            float st = speed * dt;
            float? y = world.Free(p.x + dx / d * st, p.z, p.y); if (y != null) { p.x += dx / d * st; p.y = y.Value; moved = true; }
            y = world.Free(p.x, p.z + dz / d * st, p.y); if (y != null) { p.z += dz / d * st; p.y = y.Value; moved = true; }
            transform.position = p;
            if (lose > 0) { lose -= dt; if (lose <= 0 || Vector3.Distance(target.position, p) > 9) Off(); }
        }

        // ---------------- 몸의 움직임 (목업 좌표로 계산한 뒤 좌우를 뒤집어 넣는다 — 모델이 좌우로 뒤집혀 들어와서) ----------------

        // 팔다리: 어깨(s)에서 바닥의 손발 자리(r)까지 두 마디 (a, b = 마디 길이). 관절은 pole 쪽(바깥·위)으로 튀어나옴 → 거미 같은 실루엣
        class Limb { public Vector3 s, r, pole; public float a, b, off, fid, spasm; }
        readonly Limb[] limbs =
        {
            new Limb { s = new Vector3(.25f, .95f, .1f), r = new Vector3(.6f, 0, .78f), a = .62f, b = .78f, pole = new Vector3(1, 1.1f, .1f).normalized, off = 0 },
            new Limb { s = new Vector3(-.25f, .95f, .1f), r = new Vector3(-.6f, 0, .78f), a = .62f, b = .78f, pole = new Vector3(-1, 1.1f, .1f).normalized, off = Mathf.PI },
            new Limb { s = new Vector3(.22f, .4f, -.62f), r = new Vector3(.74f, 0, -.95f), a = .52f, b = .56f, pole = new Vector3(1, 1.2f, -.3f).normalized, off = Mathf.PI + .35f },
            new Limb { s = new Vector3(-.22f, .4f, -.62f), r = new Vector3(-.74f, 0, -.95f), a = .52f, b = .56f, pole = new Vector3(-1, 1.2f, -.3f).normalized, off = .35f },
        };
        float phase, k, twitchAt, spasmIn = 2;
        Vector3 twitch = new Vector3(-.5f, 0, 0), headRot, bodyPos0, mouth0;
        bool posed;

        static Vector3 Mx(Vector3 v) => new Vector3(-v.x, v.y, v.z);
        static Quaternion Rot(float x, float y, float z) => Quaternion.AngleAxis(x * Mathf.Rad2Deg, Vector3.right) * Quaternion.AngleAxis(-y * Mathf.Rad2Deg, Vector3.up) * Quaternion.AngleAxis(-z * Mathf.Rad2Deg, Vector3.forward);

        void LateUpdate()
        {
            if (!body) return;
            if (!posed) { posed = true; bodyPos0 = body.localPosition; if (mouth) mouth0 = mouth.localScale; }
            float dt = Time.deltaTime, T = Time.time, v = moved ? speed : 0; moved = false;
            const float stride = .42f, lift = .16f;
            k += ((v > 0 ? 1 : 0) - k) * Mathf.Min(1, dt * 6);
            if (v > 0) phase += dt * 2 * Mathf.PI * .62f * v / (stride * Mathf.Max(scale, .1f)) * (1 + .35f * Mathf.Sin(T * 2.3f) + .2f * Mathf.Sin(T * 5.7f));

            float by = .035f * Mathf.Sin(phase * 2) * k + .012f * Mathf.Sin(T * 1.9f), bz = .1f * Mathf.Sin(phase) * k + .03f * Mathf.Sin(T * .7f), bx = .05f * Mathf.Sin(phase * 2 + 1) * k;
            body.localPosition = bodyPos0 + Vector3.up * by; body.localRotation = Rot(bx, 0, bz);
            var bodyM = Quaternion.AngleAxis(bx * Mathf.Rad2Deg, Vector3.right) * Quaternion.AngleAxis(bz * Mathf.Rad2Deg, Vector3.forward);   // 목업 좌표에서의 몸 회전

            if (T > twitchAt) { twitchAt = T + .2f + Random.value * (v > 0 ? .6f : 1.6f); twitch = new Vector3(-.55f + (Random.value - .5f) * .7f, (Random.value - .5f) * 1.4f, Random.value - .5f); }   // 머리 경련
            headRot += (twitch - headRot) * Mathf.Min(1, dt * 22); headRot.z += Mathf.Sin(T * 47) * .02f;
            if (head) head.localRotation = Rot(headRot.x, headRot.y, headRot.z);
            if (neck) neck.localRotation = Rot(0, 0, Mathf.Sin(T * 1.3f) * .15f);
            if (mouth) mouth.localScale = new Vector3(mouth0.x * (1 + .08f * Mathf.Sin(T * 2.1f)), mouth0.y * (1 + .05f * Mathf.Sin(T * 1.7f)), mouth0.z);   // 입 안이 꿈틀 (크기는 모델의 입 구멍에 맞춘 값)
            spasmIn -= dt; if (spasmIn <= 0) { spasmIn = 1.2f + Random.value * 3; limbs[Random.Range(0, 4)].spasm = .28f; }   // 관절 하나가 반대로 꺾이는 경련

            for (int i = 0; i < limbs.Length && i < up.Length; i++)
            {
                var L = limbs[i];
                float u = Mathf.Repeat(phase + L.off, 2 * Mathf.PI) / (2 * Mathf.PI), fz, fy = 0;
                if (u < .62f) fz = Mathf.Lerp(.5f, -.5f, u / .62f) * stride;
                else { float t = (u - .62f) / .38f; fz = Mathf.Lerp(-.5f, .5f, t) * stride; fy = Mathf.Sin(Mathf.PI * t) * lift; }
                fz *= k; fy *= k;
                if (L.fid > 0) { L.fid -= dt; fy += Mathf.Sin((1 - L.fid / .45f) * Mathf.PI) * .14f * (1 - k); }
                else if (Random.value < dt * .35f * (1 - k)) L.fid = .45f;   // 가만히 있을 때 손발 하나씩 들썩
                Vector3 S = bodyM * L.s + Vector3.up * by, F = new Vector3(L.r.x + Mathf.Sin(T * 31 + i) * .006f, fy, L.r.z + fz), pole = L.pole;
                if (L.spasm > 0) { L.spasm -= dt; pole = new Vector3(-L.pole.x * .3f, -1, .2f).normalized; }

                // 두 마디 관절 계산: 어깨 S에서 손발 F까지, 팔꿈치 E는 pole 쪽으로
                Vector3 d = F - S; float len = Mathf.Max(d.magnitude, 1e-4f); d /= len;
                if (len > L.a + L.b - .002f) { len = L.a + L.b - .002f; F = S + d * len; }
                float ca = Mathf.Clamp((L.a * L.a + len * len - L.b * L.b) / (2 * L.a * len), -1, 1), sa = Mathf.Sqrt(1 - ca * ca);
                Vector3 pp = pole - d * Vector3.Dot(pole, d); if (pp.sqrMagnitude < 1e-6f) pp = Vector3.up; pp.Normalize();
                Vector3 E = S + d * (ca * L.a) + pp * (sa * L.a);

                Vector3 o = Mx(E - (S + F) / 2), sf = Mx(F - S);   // 관절이 튀어나오는 바깥쪽 — 근육·팔꿈치 뼈가 늘 이쪽을 보게 마디를 돌린다
                Seg(up[i], S, E, o); Seg(lo[i], E, F, o);
                if (i < joint.Length && joint[i])
                {
                    joint[i].localPosition = Mx(E);
                    Vector3 z = sf - o * (Vector3.Dot(sf, o) / Mathf.Max(o.sqrMagnitude, 1e-8f));
                    if (o.sqrMagnitude > 1e-8f && z.sqrMagnitude > 1e-8f) joint[i].localRotation = Quaternion.LookRotation(z, o);
                }
                if (i < hand.Length && hand[i]) hand[i].localPosition = Mx(F);
            }
        }

        // 토막 하나를 A에서 B까지 (길이 1짜리 마디). +y = 뻗는 쪽, +z = 바깥쪽 o (블렌더 sp_actors.mon_pose와 같은 규칙)
        static void Seg(Transform t, Vector3 a, Vector3 b, Vector3 o)
        {
            if (!t) return;
            Vector3 A = Mx(a), B = Mx(b), d = B - A; float len = Mathf.Max(d.magnitude, .001f); d /= len;
            Vector3 z = o - d * Vector3.Dot(o, d);
            t.localPosition = (A + B) / 2; t.localScale = new Vector3(1, len, 1);
            t.localRotation = z.sqrMagnitude > 1e-8f ? Quaternion.LookRotation(z, d) : Quaternion.FromToRotation(Vector3.up, d);
        }
    }
}

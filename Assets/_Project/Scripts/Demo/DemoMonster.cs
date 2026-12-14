using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 집의 괴물 (목업의 mon): 소희를 곧장 쫓아온다. 다른 층에 있으면 계단을 거쳐 따라옴. 닿으면 잡힘 → DemoGame이 돌아갈 자리로 되돌린다.
    /// lose > 0이면 잠깐만 풀어 둔 괴물: 시간이 지나거나 멀어지면 사라진다.
    /// </summary>
    public class DemoMonster : MonoBehaviour
    {
        public DemoWorld world;
        public Transform target;
        public float speed = 1.85f, catchRange = 0.75f;
        [HideInInspector] public Vector3 checkpoint; [HideInInspector] public float checkpointYaw;
        [HideInInspector] public bool persist; [HideInInspector] public float lose;

        bool chasing; float grace; Vector3 home;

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
            if (rp > rm) return rm == 0 ? new Vector3(14.5f, 0, 5.8f) : new Vector3(14.5f, 0, 0.7f);   // 올라감: 계단 첫 단 → 꼭대기(로비)
            return rm == 2 ? new Vector3(14.5f, 0, 1.6f) : new Vector3(14.5f, 0, 6.8f);                // 내려감
        }

        /// <summary>DemoGame이 소희를 조작할 수 있는 동안에만 부른다.</summary>
        public void Step(float dt)
        {
            if (!chasing) return;
            if (grace > 0) { grace -= dt; return; }
            Vector3 p = transform.position, tg = PathTarget(); float dx = tg.x - p.x, dz = tg.z - p.z, d = Mathf.Max(Mathf.Sqrt(dx * dx + dz * dz), 1e-4f);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(new Vector3(dx, 0, dz)), 5 * Mathf.Rad2Deg * dt);
            float st = speed * dt;
            float? y = world.Free(p.x + dx / d * st, p.z, p.y); if (y != null) { p.x += dx / d * st; p.y = y.Value; }
            y = world.Free(p.x, p.z + dz / d * st, p.y); if (y != null) { p.z += dz / d * st; p.y = y.Value; }
            transform.position = p;
            if (lose > 0) { lose -= dt; if (lose <= 0 || Vector3.Distance(target.position, p) > 9) Off(); }
        }
    }
}

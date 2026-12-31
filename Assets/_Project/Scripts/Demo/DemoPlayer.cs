using Liminal.Player;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Liminal.Demo
{
    /// <summary>
    /// 데모의 소희 조작 — 목업과 같은 "화면 기준 이동": 누른 방향이 지금 구역 카메라 화면의 방향 그대로.
    /// 구역이 바뀌어 카메라가 컷되면 키를 누른 채여도 바로 새 카메라 기준으로 바꾼다 (2026-12-31 사용자 요청).
    /// 단, 새 카메라 기준으로 가면 방금 나온 구역으로 되돌아가게 될 때만 컷 직전 방향을 유지한다 (문턱에서 왔다 갔다 하지 않게).
    /// 벽·가구 판정은 콜라이더 대신 DemoWorld의 네모들로 한다.
    /// </summary>
    public class DemoPlayer : MonoBehaviour
    {
        public InputActionReference move, run;
        public DemoWorld world;
        public DemoCamera rig;
        public GirlAnimator anim;
        [Tooltip("숨었을 때 끄는 겉모습")] public GameObject visual;

        public float walkSpeed = 1.5f, runSpeed = 3.0f, turnSpeed = 12f;

        /// <summary>false면 못 움직임 (연출·대사·숨는 중).</summary>
        public bool control = true;
        public float CurrentSpeed { get; private set; }

        Vector3 basisF = Vector3.forward, basisR = Vector3.right;
        bool frozen; Vector2Int combo; int cut;
        [System.NonSerialized] CamZone zone;   // 직전 프레임의 카메라 구역

        void OnEnable()
        {
            if (move != null) move.action.Enable();
            if (run != null) run.action.Enable();
        }

        void Update()
        {
            CurrentSpeed = control ? Move(Time.deltaTime) : scripted;
            scripted = 0;
            if (!control) { frozen = false; combo = Vector2Int.zero; }
            if (anim) anim.overrideSpeed = CurrentSpeed;
        }

        float Move(float dt)
        {
            Vector2 m = move != null ? move.action.ReadValue<Vector2>() : Vector2.zero;
            var c = new Vector2Int(m.x > 0.3f ? 1 : m.x < -0.3f ? -1 : 0, m.y > 0.3f ? 1 : m.y < -0.3f ? -1 : 0);
            int camCut = rig ? rig.Cut : 0;
            CamZone zoneNow = rig ? rig.Zone : null;
            if (c == Vector2Int.zero) { frozen = false; combo = c; cut = camCut; zone = zoneNow; return 0; }
            if (c != combo) { frozen = false; combo = c; }                  // 키 조합이 바뀌면 지금 카메라 기준
            else if (cut != camCut) frozen = BackInto(zone, zoneNow, c);   // 같은 키를 누른 채 컷이 바뀜: 새 카메라 기준으로 (되돌아가게 될 때만 직전 방향 유지)
            cut = camCut; zone = zoneNow;
            if (!frozen && rig)
            {
                var t = rig.transform;
                basisF = Vector3.ProjectOnPlane(t.forward, Vector3.up).normalized;
                basisR = Vector3.ProjectOnPlane(t.right, Vector3.up).normalized;
            }
            Vector3 dir = (basisF * c.y + basisR * c.x).normalized;
            if (dir.sqrMagnitude < 0.01f) return 0;

            // 몸을 이동 방향으로 부드럽게 돌림
            float want = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            float yaw = Mathf.MoveTowardsAngle(transform.eulerAngles.y, want, turnSpeed * Mathf.Rad2Deg * dt);
            transform.rotation = Quaternion.Euler(0, yaw, 0);

            float sp = run != null && run.action.IsPressed() ? runSpeed : walkSpeed;
            Vector3 p = transform.position;
            float nx = p.x + dir.x * sp * dt, nz = p.z + dir.z * sp * dt;
            bool moved = false;
            float? y = world.Free(nx, p.z, p.y);
            if (y != null) { p.x = nx; p.y = y.Value; moved = true; }
            y = world.Free(p.x, nz, p.y);
            if (y != null) { p.z = nz; p.y = y.Value; moved = true; }
            transform.position = p;
            return moved ? sp : 0;
        }

        // 새 카메라 기준으로 이 키를 누르면 1.5m 안에 직전 구역으로 되돌아가나. 구역은 그대로인데 구도만 바뀐 경우(연출 등)는 전처럼 직전 방향 유지
        bool BackInto(CamZone prev, CamZone now, Vector2Int c)
        {
            if (prev == null || prev == now || !rig || !world) return true;
            var t = rig.transform;
            Vector3 d = (Vector3.ProjectOnPlane(t.forward, Vector3.up).normalized * c.y + Vector3.ProjectOnPlane(t.right, Vector3.up).normalized * c.x).normalized;
            for (float s = 0.3f; s <= 1.51f; s += 0.3f) if (world.ZoneAt(transform.position + d * s) == prev) return true;
            return false;
        }

        /// <summary>순간 이동. yaw = 바라보는 방향(도, 0 = +z).</summary>
        public void Warp(Vector3 pos, float yaw)
        {
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
            frozen = false; combo = Vector2Int.zero;
        }

        float scripted;

        /// <summary>연출 중 스스로 걷기: 이 프레임만큼 target 쪽으로 간다 (벽 판정 없이, 바닥 높이만 따라감). 다 왔으면 true.</summary>
        public bool ScriptStep(Vector3 target, float speed)
        {
            Vector3 p = transform.position, d = new Vector3(target.x - p.x, 0, target.z - p.z);
            float st = speed * Time.deltaTime; bool done = d.magnitude <= st;
            if (done) { p.x = target.x; p.z = target.z; }
            else { p += d.normalized * st; transform.rotation = Quaternion.LookRotation(d); }
            float? y = world.FloorAt(p.x, p.z, p.y); if (y != null) p.y = y.Value;
            transform.position = p; scripted = speed;
            return done;
        }

        public void Face(Vector3 point) { var d = point - transform.position; d.y = 0; if (d.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(d); }

        public void Show(bool on) { if (visual) visual.SetActive(on); }
    }
}

using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 엄마·미희 (목업의 NPC): 점들을 차례로 지나며 걷는다. 걷는 동작은 목업과 같은 방식 — 엉덩이·무릎·어깨·팔꿈치를 사인파로 흔들고 몸이 살짝 출렁인다.
    /// 관절은 SPDemoRoomsBuilder가 목업에서 뽑은 자리(SP_House.json의 rigs)대로 만들어 연결한다.
    /// </summary>
    public class DemoActor : MonoBehaviour
    {
        public Transform body;
        public Transform[] hips = new Transform[0], knees = new Transform[0], shoulders = new Transform[0], elbows = new Transform[0];
        [Tooltip("쉬는 자세 (목업의 P: 엉덩이·무릎 굽힘, 팔이 옆으로 벌어진 각 — 라디안)")] public float restHip, restKnee, armL, armR;

        public bool Walking { get; private set; }
        Vector3[] path; int at; float speed, phase;
        Vector3 bodyPos;

        void Awake() { if (body) bodyPos = body.localPosition; Apply(0, 0); }

        public void Place(Vector3 pos, Vector3 lookAt) { gameObject.SetActive(true); transform.position = pos; Face(lookAt); Walking = false; Apply(0, 0); }
        public void Hide() { Walking = false; gameObject.SetActive(false); }
        public void Face(Vector3 point) { var d = point - transform.position; d.y = 0; if (d.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(d); }
        public void Walk(float sp, params Vector3[] pts) { path = pts; at = 0; speed = sp; Walking = true; }

        void Update()
        {
            if (!Walking) return;
            Vector3 p = transform.position, t = path[at], d = new Vector3(t.x - p.x, 0, t.z - p.z);
            float st = speed * Time.deltaTime;
            if (d.magnitude <= st) { p.x = t.x; p.z = t.z; if (++at >= path.Length) Walking = false; }
            else { p += d.normalized * st; transform.rotation = Quaternion.LookRotation(d); }
            transform.position = p;
            phase += Time.deltaTime * speed * 5.2f;
            if (Walking) Apply(Mathf.Sin(phase) * Mathf.Min(speed / 2.4f, 1), Mathf.Abs(Mathf.Cos(phase)) * 0.025f);
            else Apply(0, 0);
        }

        // 목업의 회전(x축, z축 — 라디안)을 유니티로: 모델이 좌우로 뒤집혀 들어와서 z축 회전은 방향이 반대
        static Quaternion R(float x, float z) => Quaternion.AngleAxis(x * Mathf.Rad2Deg, Vector3.right) * Quaternion.AngleAxis(-z * Mathf.Rad2Deg, Vector3.forward);

        /// <summary>자세 적용 (목업의 c.apply). w = 걸음 흔들림(-1~1), bob = 위아래 출렁임.</summary>
        public void Apply(float w, float bob)
        {
            if (body) { body.localRotation = R(Mathf.Abs(w) * 0.04f, w * 0.035f); body.localPosition = bodyPos + Vector3.up * bob; }
            for (int k = 0; k < 2; k++)
            {
                float s = k == 0 ? 1 : -1, lg = s * w * 0.6f, ar = -s * w * 0.45f;
                if (k < hips.Length && hips[k]) hips[k].localRotation = R(restHip + lg, 0);
                if (k < knees.Length && knees[k]) knees[k].localRotation = R(restKnee + 0.04f + Mathf.Max(0, lg) * 1.1f, 0);
                if (k < shoulders.Length && shoulders[k]) shoulders[k].localRotation = R(ar, k == 0 ? armL : armR);
                if (k < elbows.Length && elbows[k]) elbows[k].localRotation = R(-0.12f - Mathf.Max(0, -ar) * 0.6f, 0);
            }
        }
    }
}

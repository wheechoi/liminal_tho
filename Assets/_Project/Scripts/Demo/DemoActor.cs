using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>엄마·미희: 서 있는 모습 그대로 미끄러지듯 걷는다 (걷는 동작은 나중에 — 지금은 살짝 위아래로만 흔들림).</summary>
    public class DemoActor : MonoBehaviour
    {
        public Transform body;
        public bool Walking { get; private set; }
        Vector3[] path; int at; float speed, phase;

        public void Place(Vector3 pos, Vector3 lookAt) { gameObject.SetActive(true); transform.position = pos; Face(lookAt); Walking = false; }
        public void Hide() { Walking = false; gameObject.SetActive(false); }
        public void Face(Vector3 point) { var d = point - transform.position; d.y = 0; if (d.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(d); }
        public void Walk(float sp, params Vector3[] pts) { path = pts; at = 0; speed = sp; Walking = true; }

        void Update()
        {
            if (!Walking) { if (body) body.localPosition = Vector3.zero; return; }
            Vector3 p = transform.position, t = path[at], d = new Vector3(t.x - p.x, 0, t.z - p.z);
            float st = speed * Time.deltaTime;
            if (d.magnitude <= st) { p.x = t.x; p.z = t.z; if (++at >= path.Length) Walking = false; }
            else { p += d.normalized * st; transform.rotation = Quaternion.LookRotation(d); }
            transform.position = p;
            phase += Time.deltaTime * speed * 5.2f;
            if (body) body.localPosition = Vector3.up * Mathf.Abs(Mathf.Cos(phase)) * 0.025f;
        }
    }
}

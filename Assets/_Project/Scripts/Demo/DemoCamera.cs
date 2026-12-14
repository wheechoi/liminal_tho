using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 데모의 게임 카메라: 소희가 들어가 있는 카메라 구역(DemoWorld.zones)의 고정 구도로 컷한다 (목업의 구역 카메라).
    /// 구역 밖으로 나가면 마지막 구도를 유지한다.
    /// </summary>
    [RequireComponent(typeof(UnityEngine.Camera))]
    public class DemoCamera : MonoBehaviour
    {
        public DemoWorld world;
        public Transform target;

        /// <summary>구도가 바뀔 때마다 1씩 늘어난다 (DemoPlayer가 이동 방향 잠금에 씀).</summary>
        public int Cut { get; private set; }
        public CamZone Zone { get; private set; }

        UnityEngine.Camera cam;

        void Awake() => cam = GetComponent<UnityEngine.Camera>();

        void LateUpdate() => Refresh();

        /// <summary>순간 이동 직후 같은 프레임에 구도를 맞출 때도 부른다.</summary>
        public void Refresh()
        {
            if (!world || !target) return;
            var z = world.ZoneAt(target.position);
            if (z == null || z == Zone) return;
            Zone = z; Cut++;
            transform.position = z.pos;
            transform.LookAt(z.look);
            cam.fieldOfView = z.fov;
        }
    }
}

using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>
    /// 블렌더에서 구운 그늘 지도(Tools/Blender/sp_bake.py → T_…_Shade.png)를 이 아래 모델 전부에 넣어 준다.
    /// 구석·가구 밑의 그늘과 전등 그림자가 모델에 곱해진다 (셰이더의 _LightMap). 재질은 그대로 두고 조각마다 따로 넣는 방식이라 집 두 벌이 재질을 같이 써도 됨.
    /// </summary>
    [ExecuteAlways]
    public class DemoBakedShade : MonoBehaviour
    {
        public Texture2D map;
        static readonly int Id = Shader.PropertyToID("_LightMap");

        void OnEnable() { Apply(); }

        public void Apply()
        {
            if (!map) return;
            var block = new MaterialPropertyBlock();
            foreach (var r in GetComponentsInChildren<MeshRenderer>(true))
            {
                r.GetPropertyBlock(block); block.SetTexture(Id, map); r.SetPropertyBlock(block);
            }
        }
    }
}

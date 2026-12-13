using System.Collections.Generic;
using System.IO;
using UnityEditor;
using System.Text.RegularExpressions;
using Liminal.Rendering;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace Liminal.Editor
{
    /// <summary>
    /// 데모의 방 모듈(블렌더에서 뽑은 FBX)을 씬에 배치한다. 메뉴: Surplus Person > Build Demo Rooms.
    /// 다시 실행하면 씬을 새로 만든다 (씬에서 손으로 고친 건 사라짐).
    ///
    /// 모델: Assets/_Project/Meshes/SP/Environment/SP_Room_*.fbx (+ 같은 이름 .json: 재질·안개·meta) — Tools/Blender/sp_room_*.py로 다시 뽑음
    /// 좌표: 목업(three.js)의 (x, y, z)를 유니티에서는 (x, y, -z)로 놓는다. 방마다 목업과 같은 자리 (예: 살덩이 방 = 목업 (67, 0, -1) → 유니티 (67, 0, 1)).
    /// 화면: 게임 카메라 → 480×360 그림(SP_GameView) → 화면 효과(Liminal/IllustratedScreen)를 씌운 4:3 화면. 방마다 톤이 다름(json의 meta.tone → ScreenTone).
    /// 재질: 조각마다 FBX의 재질 이름(wall, floor, item_heart …)을 보고 Liminal/RoomUnlit 재질을 만들어 붙인다.
    /// </summary>
    public static class SPDemoRoomsBuilder
    {
        public const string ScenePath = "Assets/_Project/Scenes/SP_Demo_Rooms.unity";
        const string MeshFolder = "Assets/_Project/Meshes/SP/Environment";
        const string TexFolder = "Assets/_Project/Textures/SP/Rooms";
        const string MatFolder = "Assets/_Project/Materials/SP/Rooms";
        const string ScreenMatPath = "Assets/_Project/Materials/SP/M_SP_DemoScreen.mat";
        const string RenderTexPath = "Assets/_Project/Rendering/SP_GameView.renderTexture";

        [System.Serializable] class MatInfo { public string name, tex, kind; }
        [System.Serializable] class RoomInfo { public string key, title, fogColor, metaJson; public float fogNear, fogFar; public List<MatInfo> mats; }

        // (파일 이름, 목업에서의 자리 x·z) — 목업 SP_1-1_mockup.html의 배치와 같음
        static readonly (string file, float x, float z)[] Rooms =
        {
            ("SP_Room_Flesh", 67, -1), ("SP_Room_MonoHotel", 120, -1), ("SP_Room_BrickCorridor", 140, -1), ("SP_Room_DarkStairs", 160, -1),
        };

        [MenuItem("Surplus Person/Build Demo Rooms")]
        public static void Build()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            if (!AssetDatabase.IsValidFolder(MatFolder)) AssetDatabase.CreateFolder("Assets/_Project/Materials/SP", "Rooms");
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { TexFolder })) PixelTexture(AssetDatabase.GUIDToAssetPath(guid));

            var root = new GameObject("DemoRooms").transform;
            var areas = new List<ToneArea>();
            foreach (var (file, x, z) in Rooms) { var a = PlaceRoom(file, x, z, root); if (a != null) areas.Add(a); }

            // 게임 카메라: 지금은 벽돌 복도 입구에서 안쪽을 봄 (소희·카메라 구역은 다음 단계에서). 480×360 그림에 찍는다
            var rt = GameViewTexture();
            var cam = new GameObject("GameCamera", typeof(UnityEngine.Camera)).GetComponent<UnityEngine.Camera>();
            cam.transform.position = new Vector3(140, 1.7f, 2.2f); cam.transform.LookAt(new Vector3(140, 1.6f, 41)); cam.fieldOfView = 62;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.farClipPlane = 300;
            cam.targetTexture = rt; cam.allowMSAA = false; cam.allowHDR = false;
            var camData = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            camData.renderPostProcessing = false; camData.antialiasing = AntialiasingMode.None;
            BuildScreen(rt, cam.transform, areas);

            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = Color.white; RenderSettings.fog = false;
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log($"[SP] 데모 방 {Rooms.Length}개 배치 → {ScenePath}");
        }

        static ToneArea PlaceRoom(string file, float mx, float mz, Transform root)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{MeshFolder}/{file}.fbx");
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{MeshFolder}/{file}.json");
            if (prefab == null || json == null) { Debug.LogError($"[SP] {file} 모델 또는 json이 없음 — Tools/Blender 스크립트로 다시 뽑을 것"); return null; }
            var info = JsonUtility.FromJson<RoomInfo>(json.text);

            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = file; go.transform.SetParent(root, false);
            go.transform.SetPositionAndRotation(new Vector3(mx, 0, -mz), Quaternion.Euler(0, 180, 0));   // FBX(-x, y, z) → Y축 180° → (x, y, -z)

            ColorUtility.TryParseHtmlString(info.fogColor, out var fog);
            var byName = new Dictionary<string, MatInfo>();
            foreach (var m in info.mats) byName[m.name] = m;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    var key = mats[i] != null ? mats[i].name : r.name;
                    byName.TryGetValue(key, out var mi);
                    mats[i] = RoomMaterial(file, key, mi != null ? mi.tex : "", fog, info.fogNear, info.fogFar);
                }
                r.sharedMaterials = mats;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            }

            // 화면 톤: 기본 톤 위에 이 방이 정한 값(meta.tone)만 덮어쓴다. 범위 = 방 모델이 차지하는 자리
            var area = new ToneArea { name = file, bounds = new Bounds(go.transform.position, Vector3.zero) };
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>()) area.bounds.Encapsulate(r.bounds);
            var tone = Regex.Match(info.metaJson ?? "", @"""tone""\s*:\s*(\{[^}]*\})");
            if (tone.Success) JsonUtility.FromJsonOverwrite(tone.Groups[1].Value, area.tone);
            return area;
        }

        // ---------------- 화면 (저해상도 그림 + 화면 효과) ----------------

        static RenderTexture GameViewTexture()
        {
            var rt = AssetDatabase.LoadAssetAtPath<RenderTexture>(RenderTexPath);
            if (!rt) { rt = new RenderTexture(480, 360, 24, RenderTextureFormat.ARGB32) { name = "SP_GameView" }; AssetDatabase.CreateAsset(rt, RenderTexPath); }
            rt.filterMode = FilterMode.Point; rt.antiAliasing = 1; rt.useMipMap = false;
            EditorUtility.SetDirty(rt);
            return rt;
        }

        static void BuildScreen(RenderTexture rt, Transform toneTarget, List<ToneArea> areas)
        {
            // 화면 출력용 카메라 (아무것도 안 찍고 UI만)
            var dc = new GameObject("DisplayCamera", typeof(UnityEngine.Camera), typeof(AudioListener)).GetComponent<UnityEngine.Camera>();
            dc.transform.position = new Vector3(0, -50, 0);
            dc.cullingMask = 0; dc.clearFlags = CameraClearFlags.SolidColor; dc.backgroundColor = Color.black; dc.depth = 10;
            dc.gameObject.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = false;

            var canvas = new GameObject("UI", typeof(Canvas), typeof(CanvasScaler));
            canvas.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvas.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; scaler.referenceResolution = new Vector2(960, 720); scaler.matchWidthOrHeight = 1f;

            // 4:3 화면
            var screen = UiNode("Screen", canvas.transform, typeof(AspectRatioFitter));
            var fit = screen.GetComponent<AspectRatioFitter>();
            fit.aspectMode = AspectRatioFitter.AspectMode.FitInParent; fit.aspectRatio = 4f / 3f;
            var view = UiNode("GameView_480x360", screen.transform, typeof(RawImage)).GetComponent<RawImage>();
            view.texture = rt; view.raycastTarget = false;

            var tone = canvas.AddComponent<ScreenTone>();
            tone.view = view; tone.target = toneTarget; tone.areas = areas;

            // 재질 파일에는 기본 톤을 넣어 둔다 (실행 중에는 ScreenTone이 복사본에 방별 톤을 넣음)
            var m = AssetDatabase.LoadAssetAtPath<Material>(ScreenMatPath);
            if (!m) { m = new Material(Shader.Find("Liminal/IllustratedScreen")); AssetDatabase.CreateAsset(m, ScreenMatPath); }
            ScreenTone.Apply(m, tone.defaultTone);
            m.SetFloat("_GammaMath", 1);   // 목업과 같은 색 계산
            EditorUtility.SetDirty(m);
            view.material = m;
        }

        static GameObject UiNode(string name, Transform parent, params System.Type[] comps)
        {
            var g = new GameObject(name, typeof(RectTransform));
            foreach (var c in comps) g.AddComponent(c);
            g.transform.SetParent(parent, false);
            var r = (RectTransform)g.transform;
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = r.offsetMax = Vector2.zero;
            return g;
        }

        static Material RoomMaterial(string file, string key, string tex, Color fog, float near, float far)
        {
            var path = $"{MatFolder}/M_{file}_{key}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Liminal/RoomUnlit")); AssetDatabase.CreateAsset(m, path); }
            m.shader = Shader.Find("Liminal/RoomUnlit");
            m.SetTexture("_BaseMap", string.IsNullOrEmpty(tex) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>($"{TexFolder}/T_{file}_{tex}.png"));
            m.SetColor("_FogColor", fog); m.SetFloat("_FogNear", near); m.SetFloat("_FogFar", far);
            EditorUtility.SetDirty(m);
            return m;
        }

        // 질감은 작은 픽셀 그림: 뭉개지지 않게 Point 필터, 반복, 밉맵 없음 (살덩이 방의 고기 질감만 부드럽게)
        static void PixelTexture(string path)
        {
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            bool meat = path.Contains("_meat");
            var filter = meat ? FilterMode.Bilinear : FilterMode.Point;
            if (imp.filterMode == filter && imp.wrapMode == TextureWrapMode.Repeat && imp.mipmapEnabled == meat) return;
            imp.filterMode = filter; imp.wrapMode = TextureWrapMode.Repeat; imp.mipmapEnabled = meat;
            imp.textureCompression = TextureImporterCompression.Uncompressed; imp.npotScale = TextureImporterNPOTScale.None;
            imp.SaveAndReimport();
        }
    }
}

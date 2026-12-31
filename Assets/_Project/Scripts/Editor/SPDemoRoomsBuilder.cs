using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using System.Text.RegularExpressions;
using Liminal.Demo;
using Liminal.Player;
using Liminal.Rendering;
using Liminal.UI;
using Newtonsoft.Json.Linq;
using TMPro;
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

        // (파일 이름, 목업에서의 자리 x·z) — 목업 SP_1-1_mockup.html의 배치와 같음. 벽돌 복도는 창밖을 감싼 껍질(반지름 26m)이 커서 다른 방과 멀리 둔다 (x 230)
        static readonly (string file, float x, float z)[] Rooms =
        {
            ("SP_Room_Flesh", 67, -1), ("SP_Room_MonoHotel", 120, -1), ("SP_Room_BrickCorridor", 230, -1), ("SP_Room_DarkStairs", 160, -1), ("SP_Room_Lab", 88, 2),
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

            // 걷는 범위·막힌 곳·카메라 구역·조사 자리 (방 json의 meta + 목업의 구역 배치)
            var world = new GameObject("DemoWorld").AddComponent<DemoWorld>();
            foreach (var (file, x, z) in Rooms) AddRoomData(world, file, x, z, root.Find(file));
            SoheeLights();
            var house = PlaceHouse(world, root);

            // 소희 (예전 씬 1-1의 도형 모델 그대로, 조작만 데모용으로)
            SPScene11Builder.BuildSohee(out _);
            var girl = GameObject.Find("Sohee");
            Object.DestroyImmediate(girl.GetComponent<TankController>()); Object.DestroyImmediate(girl.GetComponent<Rigidbody>()); Object.DestroyImmediate(girl.GetComponent<CharacterController>());
            var player = girl.AddComponent<DemoPlayer>();
            player.world = world; player.anim = girl.GetComponent<GirlAnimator>(); player.anim.enabled = true; player.visual = girl.transform.Find("Pose").gameObject;
            player.move = SPScene11Builder.Action("Move"); player.run = SPScene11Builder.Action("Run");
            girl.transform.SetPositionAndRotation(new Vector3(67, 0, 15.3f), Quaternion.Euler(0, 180, 0));

            // 살덩이 방: 소희를 따라 구르는 눈알, 숨 쉬는 혹
            var fleshT = root.Find("SP_Room_Flesh");
            if (fleshT)
            {
                var flesh = fleshT.gameObject.AddComponent<DemoFleshRoom>(); flesh.target = girl.transform;
                flesh.eyes = fleshT.Cast<Transform>().Where(c => c.name.StartsWith("eye")).ToArray();
                flesh.pulses = fleshT.Cast<Transform>().Where(c => c.name.StartsWith("pulse")).ToArray();
            }

            // 게임 카메라: 소희가 있는 구역의 고정 구도. 480×360 그림에 찍는다
            var rt = GameViewTexture();
            var cam = new GameObject("GameCamera", typeof(UnityEngine.Camera)).GetComponent<UnityEngine.Camera>();
            cam.transform.position = new Vector3(65.6f, 2.7f, 25.5f); cam.transform.LookAt(new Vector3(67.3f, 1.1f, 36)); cam.fieldOfView = 62;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.farClipPlane = 300; cam.nearClipPlane = 0.1f;
            cam.targetTexture = rt; cam.allowMSAA = false; cam.allowHDR = false;
            var camData = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            camData.renderPostProcessing = false; camData.antialiasing = AntialiasingMode.None;
            var rig = cam.gameObject.AddComponent<DemoCamera>();
            rig.world = world; rig.target = girl.transform; player.rig = rig;

            var tone = BuildScreen(rt, girl.transform, areas, out var screen);
            var game = BuildHud(screen, world, player, rig, tone);
            game.hotelMonster = BuildHotelMonster(root.Find("SP_Room_MonoHotel"));
            game.brick = BuildBrick(root.Find("SP_Room_BrickCorridor"), game, player);
            WireFront(game, house, screen, girl.transform);
            game.rooms = new[] { "House", "SP_Room_Flesh", "SP_Room_BrickCorridor", "SP_Room_MonoHotel", "SP_Room_DarkStairs", "SP_Room_Lab" }.Select(n => root.Find(n).gameObject).ToArray();
            girl.transform.SetPositionAndRotation(world.houseStart, Quaternion.Euler(0, world.houseYaw, 0));

            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = Color.white;
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Linear; RenderSettings.fogColor = new Color32(0x1a, 0x14, 0x14, 255);   // 집·소희(조명 받는 재질)용 안개 — 목업과 같은 38~65m
            RenderSettings.fogStartDistance = 38; RenderSettings.fogEndDistance = 65;
            new GameObject("PS1Settings").AddComponent<PS1Settings>().ambient = house.ambient;   // 조명 받는 재질(집·소희)의 기본 밝기
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log($"[SP] 데모 방 {Rooms.Length}개 배치 → {ScenePath}");
        }

        // ---------------- 집 (목업에서 뽑아낸 2층 저택: Tools/MockupExport → Tools/Blender/sp_house.py → SP_House.fbx + json) ----------------

        const string HouseMatFolder = "Assets/_Project/Materials/SP/House";
        const string HouseTexFolder = "Assets/_Project/Textures/SP/House";
        const float LightScale = 1.55f;   // 목업(three.js) 조명 세기 → 유니티 (예전 씬 1-1 빌더와 같은 비율)

        class HouseInfo { public GameObject root, normal, empty; public Color ambient, ambientEmpty, skyEmpty; public DemoActor mom, mihee, dad; public DemoMonster monster; public GameObject grid; public Transform eye; public Renderer eyeWindow; }

        static HouseInfo PlaceHouse(DemoWorld w, Transform root)
        {
            var info = new HouseInfo { ambient = new Color(0.45f, 0.41f, 0.37f) };
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{MeshFolder}/SP_House.json");
            if (json == null) { Debug.LogError("[SP] SP_House.json이 없음 — Tools/Blender/sp_house.py로 다시 뽑을 것"); return info; }
            var d = JObject.Parse(json.text);
            float F(JToken t) => (float)t;
            Color Hex(JToken t) { ColorUtility.TryParseHtmlString((string)t, out var c); return c; }
            string[] Lines(JToken t) => t == null ? new string[0] : t.Select(l => ((string)l["w"] ?? "") + "|" + (string)l["t"]).ToArray();

            if (!AssetDatabase.IsValidFolder(HouseMatFolder)) AssetDatabase.CreateFolder("Assets/_Project/Materials/SP", "House");
            info.root = new GameObject("House"); info.root.transform.SetParent(root, false);
            var mats = d["mats"].ToDictionary(m => "h" + (int)m["id"], m => m);
            var made = new Dictionary<string, Material>();
            var lit = Shader.Find("Liminal/PS1Lit");

            // 재질: FBX의 재질 이름 h<번호> → Liminal/PS1Lit (색 × 질감, basic = 스스로 빛남)
            void Materials(GameObject go)
            {
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>())
                {
                    var ms = r.sharedMaterials;
                    for (int i = 0; i < ms.Length; i++)
                    {
                        string key = ms[i] != null ? ms[i].name : "";
                        if (!mats.TryGetValue(key, out var mi)) continue;
                        if (!made.TryGetValue(key, out var m))
                        {
                            string path = $"{HouseMatFolder}/M_SP_House_{key.Substring(1)}.mat";
                            m = AssetDatabase.LoadAssetAtPath<Material>(path);
                            if (m == null) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
                            m.shader = lit;
                            int tex = (int)mi["tex"];
                            if (tex >= 0)
                            {
                                string tp = $"{HouseTexFolder}/T_SP_House_{tex}.png";
                                HouseTexture(tp, (bool)mi["nearest"], F(mi["alphaTest"]) <= 0);
                                m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(tp));
                            }
                            else m.SetTexture("_BaseMap", null);
                            m.SetColor("_BaseColor", Hex(mi["color"]));
                            m.SetFloat("_Unlit", (string)mi["kind"] == "basic" ? 1 : 0);
                            m.SetFloat("_Cutoff", F(mi["alphaTest"]));
                            string side = (string)mi["side"];   // 목업처럼 벽은 안쪽 면만 그린다 — 카메라가 벽 밖에 있어도 안이 들여다보임
                            m.SetFloat("_Cull", side == "both" ? 0 : side == "back" ? 1 : 2);
                            m.SetVector("_SnapRes", new Vector4(480, 360, 0, 0));
                            EditorUtility.SetDirty(m);
                            made[key] = m;
                        }
                        ms[i] = m;
                    }
                    r.sharedMaterials = ms;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
                }
            }

            // 집 한 벌 놓기. 조각 이름 뒤에 한글 이름을 붙여 둔다 (o12 → "o12 소희방·침대")
            var objs = (JArray)d["objs"];
            GameObject Model(string file, Dictionary<string, Transform> part)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{MeshFolder}/{file}.fbx");
                if (prefab == null) { Debug.LogError($"[SP] {file}.fbx가 없음"); return null; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                go.name = file; go.transform.SetParent(info.root.transform, false);
                go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.Euler(0, 180, 0));   // 목업 (x, y, z) → (x, y, -z)
                Materials(go);
                Shade(go, $"{HouseTexFolder}/T_{file}_Shade.png");
                foreach (Transform c in go.transform)
                {
                    part[c.name] = c;
                    var mm = Regex.Match(c.name, @"^o(\d+)");
                    if (mm.Success) c.name += " " + ((string)objs[int.Parse(mm.Groups[1].Value)]["name"]).Replace('/', '·');
                }
                return go;
            }
            // 조명 (집을 끄면 같이 꺼지게 그 집 아래에)
            Color Lights(GameObject house, JToken list)
            {
                Color amb = Color.gray;
                var lights = new GameObject("Lights").transform; lights.SetParent(house.transform, true);
                foreach (var l in list)
                {
                    var c = Hex(l["color"]); float k = F(l["intensity"]); var p = l["p"];
                    switch ((string)l["type"])
                    {
                        case "AmbientLight": amb = c * k; break;
                        case "DirectionalLight":
                        {
                            var sun = new GameObject("Sun").AddComponent<Light>(); sun.transform.SetParent(lights, true);
                            sun.type = LightType.Directional; sun.color = c; sun.intensity = k * LightScale; sun.shadows = LightShadows.None;
                            sun.transform.rotation = Quaternion.LookRotation(-new Vector3(F(p[0]), F(p[1]), -F(p[2])));   // 빛이 그 자리에서 원점 쪽으로
                            break;
                        }
                        case "PointLight":
                        {
                            var pl = new GameObject("Point").AddComponent<Light>(); pl.transform.SetParent(lights, true);
                            pl.transform.position = new Vector3(F(p[0]), F(p[1]), -F(p[2]));
                            pl.type = LightType.Point; pl.color = c; pl.intensity = k * LightScale; pl.range = F(l["range"]); pl.shadows = LightShadows.None;
                            break;
                        }
                    }
                }
                return amb;
            }

            var partN = new Dictionary<string, Transform>(); var partE = new Dictionary<string, Transform>();
            info.normal = Model("SP_House", partN); info.empty = Model("SP_HouseEmpty", partE);
            if (info.normal == null || info.empty == null) return info;
            info.ambient = Lights(info.normal, d["lights"]); info.ambientEmpty = Lights(info.empty, d["empty"]["lights"]);
            info.skyEmpty = Hex(d["empty"]["background"]);
            info.grid = GridWorld(info.root.transform);   // 텅 빈 집과 따로 켜고 끈다 (깨진 집에서는 평소의 집 창 너머로도 보임)
            info.empty.SetActive(false);

            // 거실 동쪽 큰 창 (눈이 나타나는 창): 첫 번째 재질 = 유리
            int win = objs.Select((o, i) => (string)o["name"] == "거실/큰 창1" ? i : -1).Max();
            if (win >= 0 && partN.TryGetValue("o" + win, out var wt)) info.eyeWindow = wt.GetComponent<Renderer>();

            // 걷는 범위 (계단은 z나 x 방향 경사로)
            foreach (var k in d["walks"])
            {
                var a = new WalkArea { x0 = F(k["x0"]), x1 = F(k["x1"]), z0 = -F(k["z1"]), z1 = -F(k["z0"]) };
                var hz = k["hz"].Select(F).ToArray(); var hx = k["hx"].Select(F).ToArray();
                float mz0 = F(k["z0"]), mz1 = F(k["z1"]);
                if (hx.Max() - hx.Min() > 0.01f) a.rampX = hx.Select((h, i) => new Vector2(Mathf.Lerp(a.x0, a.x1, i / 16f), h)).ToArray();
                else if (hz.Max() - hz.Min() > 0.01f) a.ramp = hz.Select((h, i) => new Vector2(-Mathf.Lerp(mz0, mz1, i / 16f), h)).OrderBy(v => v.x).ToArray();
                else a.ramp = new[] { new Vector2(0, hz[0]) };
                w.walks.Add(a);
            }
            // 막힌 곳: 텅 빈 집에 없는 것 = 가구 (텅 빈 집에서는 안 막힘)
            string Key(JToken b) => string.Join(",", b.Take(4).Select(v => F(v).ToString("0.00")));
            var kept = new HashSet<string>(d["empty"]["solids"].Select(Key));
            foreach (var b in d["solids"])
            {
                var s = new SolidBox { x0 = F(b[0]), x1 = F(b[2]), z0 = -F(b[3]), z1 = -F(b[1]) };
                if (b.Count() > 4) { s.y0 = F(b[4]); s.y1 = F(b[5]); }
                s.furniture = !kept.Contains(Key(b));
                w.solids.Add(s);
            }
            foreach (var z in d["zones"])
            {
                var c = z["cam"]; var zp = z["pts"];   // pts: 꼭짓점 도형 (없으면 네모). z 부호만 반대
                w.zones.Add(new CamZone { pts = zp != null && zp.Type == JTokenType.Array ? zp.Select(q => new Vector2(F(q[0]), -F(q[1]))).ToArray() : null, name = (string)z["name"], label = (string)z["label"], x0 = F(z["x0"]), x1 = F(z["x1"]), z0 = -F(z["z1"]), z1 = -F(z["z0"]), y0 = F(z["ymin"]), y1 = F(z["ymax"]),
                                          pos = new Vector3(F(c["p"][0]), F(c["p"][1]), -F(c["p"][2])), look = new Vector3(F(c["t"][0]), F(c["t"][1]), -F(c["t"][2])), fov = F(c["fov"]) });
            }

            // 문: 문짝 조각(o<물건>_d<문>_<1|2>)을 두 집에서 찾아 연결. 닫혀 있으면 block 네모를 못 지나감
            int n = 0;
            foreach (var k in d["doors"])
            {
                var b = k["block"];
                var door = new HouseDoor { name = (string)k["name"], swing = -F(k["swing"]) * Mathf.Rad2Deg, y = F(k["y"]), locked = (bool)k["locked"], lockedLines = Lines(k["lines"]),
                                           x0 = F(b[0]), x1 = F(b[2]), z0 = -F(b[3]), z1 = -F(b[1]) };
                door.leaves = partN.Concat(partE).Where(kv => kv.Key.EndsWith($"_d{n}_1")).Select(kv => kv.Value).ToArray();
                door.leaves2 = partN.Concat(partE).Where(kv => kv.Key.EndsWith($"_d{n}_2")).Select(kv => kv.Value).ToArray();
                w.doors.Add(door); n++;
                // 문 밑 걷기 구역: 문구멍 폭 × 문 앞뒤로 0.6m씩 (목업의 slowList와 같게)
                bool thinX = door.x1 - door.x0 < door.z1 - door.z0; float dcx = (door.x0 + door.x1) / 2, dcz = (door.z0 + door.z1) / 2;
                w.walkOnly.Add(thinX ? new WalkOnlyBox { x0 = dcx - 0.6f, x1 = dcx + 0.6f, z0 = door.z0, z1 = door.z1, y = door.y }
                                     : new WalkOnlyBox { x0 = door.x0, x1 = door.x1, z0 = dcz - 0.6f, z1 = dcz + 0.6f, y = door.y });
            }
            foreach (var s in d["spots"])
            {
                var sp = new Spot { id = (string)s["id"], pos = new Vector3(F(s["x"]), F(s["y"]), -F(s["z"])), radius = F(s["r"]), lines = Lines(s["lines"]) };
                if ((string)s["kind"] == "door")
                {
                    sp.kind = SpotKind.HouseDoor; sp.prompt = "[E] 문 열기";
                    sp.door = w.doors.FindIndex(x => "door_" + x.name == sp.id);
                    if (sp.door < 0) continue;
                }
                else if ((string)s["kind"] == "inspect") { sp.kind = SpotKind.Inspect; sp.prompt = "[E] 조사"; }
                else continue;
                w.spots.Add(sp);
            }

            // 따로 움직이는 것들: 엄마·미희·괴물·창밖의 눈. 감싸는 빈 물체를 움직인다 (앞 = +z, 모델은 좌우가 뒤집혀 들어옴).
            // 엄마·미희·괴물은 관절마다 조각이 따로(<이름>__<마디>) — json의 rigs대로 마디를 만들어 그 아래에 조각을 단다 → 목업처럼 팔다리가 움직임
            var actors = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Meshes/SP/Characters/SP_DemoActors.fbx");
            if (actors != null)
            {
                var a = (GameObject)PrefabUtility.InstantiatePrefab(actors);
                PrefabUtility.UnpackPrefabInstance(a, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                Materials(a);
                Transform Wrap(string name) { var wrap = new GameObject(name).transform; wrap.SetParent(info.root.transform, false); return wrap; }
                Dictionary<string, Transform> Rig(string actor, Transform wrap)
                {
                    var node = new Dictionary<string, Transform>();
                    foreach (var nd in d["rigs"][actor]["nodes"])
                    {
                        string nm = (string)nd["name"], par = (string)nd["parent"];
                        var t = new GameObject(nm).transform; t.SetParent(par != "" && node.ContainsKey(par) ? node[par] : wrap, false);
                        var p = nd["pos"]; var q = nd["quat"]; var s = nd["scale"];
                        t.localPosition = new Vector3(-F(p[0]), F(p[1]), F(p[2]));                       // 좌우 뒤집기
                        t.localRotation = new Quaternion(F(q[0]), -F(q[1]), -F(q[2]), F(q[3]));
                        t.localScale = new Vector3(F(s[0]), F(s[1]), F(s[2]));
                        var mesh = a.transform.Find($"{actor}__{nm}");
                        if (mesh) { mesh.SetParent(t, false); mesh.localPosition = Vector3.zero; mesh.localScale = Vector3.one; mesh.name = "Mesh"; }
                        node[nm] = t;
                    }
                    return node;
                }
                DemoActor Person(string actor, string name)
                {
                    if (d["rigs"]?[actor] == null) return null;
                    var wrap = Wrap(name); var nodes = Rig(actor, wrap); var P = d["rigs"][actor]["P"];
                    var c = wrap.gameObject.AddComponent<DemoActor>();
                    Transform N(string k) => nodes.TryGetValue(k, out var t) ? t : null;
                    c.body = N("Body"); c.hips = new[] { N("Hip_0"), N("Hip_1") }; c.knees = new[] { N("Knee_0"), N("Knee_1") };
                    c.shoulders = new[] { N("Shoulder_0"), N("Shoulder_1") }; c.elbows = new[] { N("Elbow_0"), N("Elbow_1") };
                    c.restHip = F(P["hip"]); c.restKnee = F(P["knee"]); c.armL = F(P["armL"]); c.armR = F(P["armR"]);
                    return c;
                }
                info.mom = Person("mom", "Mom"); info.mihee = Person("mihee", "Mihee"); info.dad = Person("dad", "Dad");
                if (d["rigs"]?["mon"] != null)
                {
                    var wrap = Wrap("Monster"); var nodes = Rig("mon", wrap);
                    var m = info.monster = wrap.gameObject.AddComponent<DemoMonster>();
                    m.world = w; m.speed = F(d["mon"]["speed"]); m.scale = F(d["mon"]["scale"]);
                    m.body = nodes["Body"]; m.neck = nodes["Neck"]; m.head = nodes["Head"]; m.mouth = nodes["Mouth"];
                    m.up = Enumerable.Range(0, 4).Select(i => nodes["Up_" + i]).ToArray(); m.lo = Enumerable.Range(0, 4).Select(i => nodes["Lo_" + i]).ToArray();
                    m.joint = Enumerable.Range(0, 4).Select(i => nodes["J_" + i]).ToArray(); m.hand = Enumerable.Range(0, 4).Select(i => nodes["Hd_" + i]).ToArray();
                    wrap.gameObject.SetActive(false);
                }
                var eyeMesh = a.transform.Find("eye");
                if (eyeMesh)
                {
                    info.eye = Wrap("WindowEye"); eyeMesh.SetParent(info.eye, false);
                    var e = d["eyePos"]; info.eye.position = new Vector3(F(e[0]), F(e[1]), -F(e[2])); info.eye.localScale = Vector3.one * F(d["eyeScale"]); info.eye.gameObject.SetActive(false);
                }
                Object.DestroyImmediate(a);
            }

            // 시작 자리: 침대 옆에 서 있는 자리 (목업의 기상 연출이 끝난 자리. 침대에서 일어나는 연출은 아직 없음)
            var st = d["start"];
            w.houseStart = new Vector3(F(st["x"]), 0, -F(st["z"])); w.houseYaw = 180 - F(st["a"]) * Mathf.Rad2Deg;
            w.houseSky = Hex(d["background"]);
            return info;
        }

        // 집 이야기에 쓰는 것들을 DemoGame에 연결 + 액자 그림(평소·바뀐 뒤)·깨진 재질·밧줄과 의자·"잡혔다" 글자
        static void WireFront(DemoGame game, HouseInfo h, Transform screen, Transform girl)
        {
            game.houseNormal = h.normal; game.houseEmpty = h.empty; game.gridWorld = h.grid; game.mom = h.mom; game.mihee = h.mihee; game.dad = h.dad; game.monster = h.monster; game.eye = h.eye; game.eyeWindow = h.eyeWindow;
            game.ambientNormal = h.ambient; game.ambientEmpty = h.ambientEmpty; game.skyEmpty = h.skyEmpty;
            if (h.monster) h.monster.target = girl;

            string clearPath = $"{HouseMatFolder}/M_SP_House_Clear.mat";   // 투명해진 유리 (눈·격자 세상이 보이게): 알파 0 + 오려내기
            var clear = AssetDatabase.LoadAssetAtPath<Material>(clearPath);
            if (clear == null) { clear = new Material(Shader.Find("Liminal/PS1Lit")); AssetDatabase.CreateAsset(clear, clearPath); }
            clear.SetColor("_BaseColor", new Color(1, 1, 1, 0)); clear.SetFloat("_Cutoff", 0.5f); EditorUtility.SetDirty(clear);
            game.clearMaterial = clear;
            game.glitchMaterial = FxMaterial("Glitch", 2, Color.black, 38, 65);   // 깨진 리소스 (새 결말)

            // 거실 액자 넷의 그림 (Tools/MockupExport/extract_story.py가 목업에서 꺼낸 것): 평소 / 바뀐 뒤
            Texture2D Pic(string k) { string tp = $"{HouseTexFolder}/T_SP_Pic_{k}.png"; HouseTexture(tp, true, false); return AssetDatabase.LoadAssetAtPath<Texture2D>(tp); }
            game.picNormal = new[] { Pic("famRich"), Pic("land1"), Pic("land2"), Pic("land3") }; game.picReal = new[] { Pic("famPoor"), Pic("real1"), Pic("real2"), Pic("real3") };

            // 언니 방의 밧줄과 의자 (마지막 장면에서만 보임) — 목업의 ROPE와 같은 자리 (8.3, 5.0)
            Material ropeM = SPScene11Builder.Col(0x6b5a3c), wood = SPScene11Builder.Col(0x4a2f25);
            var rope = new GameObject("Rope").transform; rope.SetParent(h.root.transform, false); rope.localPosition = new Vector3(2, 0, 3.3f);   // 아래 숫자는 언니 방의 처음 자리 기준 — 방을 옮긴 만큼(목업 +2, -3.3) 묶음째 옮김
            SPScene11Builder.Cyl("Line", ropeM, new Vector3(8.3f, 2.72f, -5.0f), .012f, .96f, rope);
            for (int i = 0; i < 12; i++) { float a = i / 12f * Mathf.PI * 2; SPScene11Builder.Cyl("Loop", ropeM, new Vector3(8.3f + Mathf.Cos(a) * .08f, 2.13f + Mathf.Sin(a) * .11f, -5.0f + Mathf.Cos(a) * .075f), .013f, .06f, rope); }
            SPScene11Builder.Box("Seat", wood, new Vector3(8.08f, .4f, -5.22f), new Vector3(8.52f, .45f, -4.78f), rope);
            foreach (var (lx, lz) in new[] { (8.1f, -4.82f), (8.46f, -4.82f), (8.1f, -5.18f), (8.46f, -5.18f) }) SPScene11Builder.Box("Leg", wood, new Vector3(lx, 0, lz), new Vector3(lx + .04f, .4f, lz + .04f), rope);
            rope.gameObject.SetActive(false); game.rope = rope.gameObject;

            var over = UiNode("Over", screen, typeof(TextMeshProUGUI), typeof(UseRuntimeFont)).GetComponent<TextMeshProUGUI>();
            over.fontSize = 56; over.color = new Color(.75f, .1f, .1f); over.alignment = TextAlignmentOptions.Center; over.raycastTarget = false;
            over.GetComponent<UseRuntimeFont>().kind = UseRuntimeFont.Kind.Serif; over.gameObject.SetActive(false);
            game.overText = over;
        }

        // 현관 밖의 선으로 그린 세계 (텅 빈 집일 때만 보임): 바닥과 6m 위 천장에 1m 격자 선. 목업은 셰이더로 그렸던 것 — 여기서는 선 메시 + 가까운 검은 안개(멀수록 어둠에 묻힘)
        static GameObject GridWorld(Transform parent)
        {
            const float x0 = 20.3f, x1 = 58.3f, zc = 10.7f, half = 60, y0 = -3.6f, h = 6;   // zc = 현관문 앞 (목업의 FDZ)
            var v = new List<Vector3>(); var col = new List<Color>();
            foreach (float y in new[] { y0 + 0.005f, y0 + h })
            {
                for (float x = x0; x <= x1 + 0.01f; x += 1) { v.Add(new Vector3(x, y, zc - half)); v.Add(new Vector3(x, y, zc + half)); }
                for (float z = zc - half; z <= zc + half + 0.01f; z += 1) { v.Add(new Vector3(x0, y, z)); v.Add(new Vector3(x1, y, z)); }
            }
            for (int i = 0; i < v.Count; i++) col.Add(new Color(0.95f, 0.95f, 0.95f));
            var mesh = new Mesh { name = "GridWorldLines" };
            mesh.SetVertices(v); mesh.SetColors(col); mesh.SetIndices(Enumerable.Range(0, v.Count).ToArray(), MeshTopology.Lines, 0);
            mesh.bounds = new Bounds(new Vector3((x0 + x1) / 2, y0 + h / 2, zc), new Vector3(x1 - x0, h, half * 2));
            var go = new GameObject("GridWorld", typeof(MeshFilter), typeof(MeshRenderer)); go.transform.SetParent(parent, true);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            string path = $"{HouseMatFolder}/M_SP_House_GridLines.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Liminal/RoomUnlit")); AssetDatabase.CreateAsset(m, path); }
            m.SetColor("_FogColor", Color.black); m.SetFloat("_FogNear", 2); m.SetFloat("_FogFar", 26); EditorUtility.SetDirty(m);
            go.GetComponent<MeshRenderer>().sharedMaterial = m; go.SetActive(false);
            return go;
        }

        // 블렌더에서 구운 그늘 지도 (구석·가구 밑·전등 그림자)를 모델에 넣는다. 그림이 없으면 그냥 넘어감
        static void Shade(GameObject go, string path)
        {
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            if (imp == null) return;
            var ps = imp.GetDefaultPlatformTextureSettings();
            if (imp.sRGBTexture || imp.wrapMode != TextureWrapMode.Clamp || !imp.mipmapEnabled || ps.format != TextureImporterFormat.R8 || imp.maxTextureSize < 4096)
            {
                imp.sRGBTexture = false; imp.wrapMode = TextureWrapMode.Clamp; imp.filterMode = FilterMode.Bilinear; imp.mipmapEnabled = true; imp.maxTextureSize = 4096;
                imp.npotScale = TextureImporterNPOTScale.None; ps.format = TextureImporterFormat.R8; ps.maxTextureSize = 4096; imp.SetPlatformTextureSettings(ps);
                imp.SaveAndReimport();
            }
            var shade = go.AddComponent<DemoBakedShade>(); shade.map = AssetDatabase.LoadAssetAtPath<Texture2D>(path); shade.Apply();
        }

        // mips: 멀리서 줄무늬 벽지가 지글거리지(물결무늬) 않게 작은 그림도 같이 만든다. 모양을 오려내는 그림(러그)은 가장자리가 뭉개지니까 뺀다
        static void HouseTexture(string path, bool nearest, bool mips)
        {
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            if (imp == null) return;
            var filter = nearest ? FilterMode.Point : FilterMode.Bilinear;
            if (imp.filterMode == filter && imp.wrapMode == TextureWrapMode.Repeat && imp.mipmapEnabled == mips && imp.alphaIsTransparency) return;
            imp.filterMode = filter; imp.wrapMode = TextureWrapMode.Repeat; imp.mipmapEnabled = mips; imp.alphaIsTransparency = true;
            imp.textureCompression = TextureImporterCompression.Uncompressed; imp.npotScale = TextureImporterNPOTScale.None;
            imp.SaveAndReimport();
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
            Shade(go, $"{TexFolder}/T_{file}_Shade.png");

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

        // ---------------- 걷는 범위·카메라 구역·조사 자리 ----------------
        // 목업 좌표 (x, z) → 유니티 (x, -z). 방 안 좌표(json)는 방 자리(ox, oz)를 더한 뒤 바꾼다.

        static void AddRoomData(DemoWorld w, string file, float ox, float oz, Transform room)
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{MeshFolder}/{file}.json");
            if (json == null) return;
            var meta = JObject.Parse(JsonUtility.FromJson<RoomInfo>(json.text).metaJson);
            float F(JToken t) => (float)t;
            Vector3 P(JToken t) => new Vector3(ox + F(t[0]), F(t[1]), -(oz + F(t[2])));

            if (file == "SP_Room_Lab")   // 걸어 다니지 않는 방 (눈뜨는 장면만) — 인큐베이터에 누워 올려다보는 시점만 넘긴다
            {
                var wk = meta["wake"];
                w.wakePos = P(wk["p"]); w.wakeLook = P(wk["t"]); w.wakeFov = F(wk["fov"]); w.wakeRoom = new Vector3(ox, 0, -(oz - 8));
                return;
            }

            // 걷는 범위 (+ 계단 높이)
            Vector2[] ramp = null;
            if (meta["height"] is JArray hp) { ramp = hp.Select(q => new Vector2(-(oz + F(q[0])), F(q[1]))).OrderBy(v => v.x).ToArray(); }
            foreach (var r in (JArray)(meta["walks"] ?? new JArray(meta["walk"])))
                w.walks.Add(new WalkArea { x0 = ox + F(r[0]), x1 = ox + F(r[2]), z0 = -(oz + F(r[3])), z1 = -(oz + F(r[1])), ramp = ramp });
            foreach (var r in (JArray)(meta["solids"] ?? new JArray()))
                w.solids.Add(new SolidBox { x0 = ox + F(r[0]), x1 = ox + F(r[2]), z0 = -(oz + F(r[3])), z1 = -(oz + F(r[1])) });

            // 카메라 구역: (방 안 좌표) x0~x1, z0(앞)~z1(안쪽), 카메라 자리 p, 보는 곳 t
            void Zone(string name, string label, float x0, float x1, float z0, float z1, float[] p, float[] t, float fov) =>
                w.zones.Add(new CamZone { name = name, label = label, x0 = ox + x0, x1 = ox + x1, z0 = -(oz + z0), z1 = -(oz + z1), fov = fov,
                                          pos = new Vector3(ox + p[0], p[1], -(oz + p[2])), look = new Vector3(ox + t[0], t[1], -(oz + t[2])) });
            switch (file)
            {
                case "SP_Room_Flesh":   // 목업과 같은 세 구도 (입구 문을 돌아봄 / 가운데 / 얼굴)
                    Zone("살덩이 방 · 입구", "살덩이 방", -3.6f, 3.6f, -12.5f, -17.6f, new[] { -1.4f, 2.7f, -9.5f }, new[] { .3f, 1.1f, -17.5f }, 62);   // 2026-12-31: 방 길이 35m → 17.5m
                    Zone("살덩이 방 · 가운데", "살덩이 방", -3.6f, 3.6f, -7.5f, -12.5f, new[] { -1.8f, 3.2f, -15.5f }, new[] { .8f, .9f, -6 }, 68);
                    Zone("살덩이 방 · 얼굴", "살덩이 방", -3.6f, 3.6f, .1f, -7.5f, new[] { 1.6f, 2.2f, -9.5f }, new[] { 0, 2.6f, 0 }, 62);
                    w.spots.Add(new Spot { id = "mouth", kind = SpotKind.Door, pos = new Vector3(67, 0, 2.6f), radius = 1.5f, prompt = "[E] 입 안으로" });
                    break;
                case "SP_Room_MonoHotel":   // 복도는 10m씩 구역 5개 (뒤에서 앞을 내려다봄) + 열린 객실 3개는 방마다 고정 카메라
                    float hw = F(meta["size"][0]), hx = hw / 2 + .47f, hcx = hw * .3f, hL = F(meta["size"][2]);   // 복도 폭 → 반 폭 + 문 벽감 · 카메라가 서는 옆자리
                    for (int i = 0; i * 10 < hL - .5f; i++)
                    {
                        float za = -i * 10;
                        var cc = meta["corCams"] is JArray ca && i < ca.Count ? ca[i] : null;   // 2026-12-31: 사용자가 목업에서 잡은 복도 카메라 (모델 json에 적혀 있음). 없으면 전처럼 계산
                        if (cc != null) Zone($"흑백 호텔 · 복도 {i + 1}", "흑백 호텔 복도", -hx, hx, za, Mathf.Max(za - 10, -hL), new[] { F(cc["p"][0]), F(cc["p"][1]), F(cc["p"][2]) }, new[] { F(cc["t"][0]), F(cc["t"][1]), F(cc["t"][2]) }, F(cc["fov"]));
                        else Zone($"흑백 호텔 · 복도 {i + 1}", "흑백 호텔 복도", -hx, hx, za, Mathf.Max(za - 10, -hL), new[] { hcx, 2.3f, Mathf.Min(za + 2.4f, -.3f) }, new[] { -.3f, 1.1f, za - 6 }, 68);
                        RoomLight(ox, 2.3f, oz + za - 5, 9, .8f);
                    }
                    string[] organ = { "심장", "눈", "간" };
                    int n = 0;
                    foreach (var q in meta["zones"])
                    {
                        var r = q["rect"]; var c = q["cam"];
                        w.zones.Add(new CamZone { name = "흑백 호텔 · " + ((string)q["name"] ?? $"객실 {n + 1}"), label = (string)q["name"] ?? "객실", x0 = ox + F(r[0]), x1 = ox + F(r[2]), z0 = -(oz + F(r[3])), z1 = -(oz + F(r[1])),
                                                  pos = P(c["p"]), look = P(c["t"]), fov = F(c["fov"]) });
                        RoomLight(ox + (F(r[0]) + F(r[2])) / 2, 2.1f, oz + (F(r[1]) + F(r[3])) / 2, 7, .7f);
                    }
                    n = 0;
                    foreach (var it in meta["items"])
                    {
                        var obj = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == (string)it["obj"]);
                        w.spots.Add(new Spot { id = "organ_" + (string)it["id"], kind = SpotKind.Organ, label = organ[n], prompt = $"[E] {organ[n++]} 되찾기", radius = F(it["r"]),
                                               pos = new Vector3(ox + F(it["x"]), 0, -(oz + F(it["z"]))), obj = obj ? obj.gameObject : null,
                                               itemBase = new Vector3(ox + F(it["x"]), F(it["y"]), -(oz + F(it["z"]))) });
                    }
                    n = 0;
                    foreach (var h in meta["hides"])
                        w.spots.Add(new Spot { id = "hide_" + n++, kind = SpotKind.Hide, prompt = "[E] 숨기", radius = F(h["r"]),
                                               pos = new Vector3(ox + F(h["x"]), 0, -(oz + F(h["z"]))), inside = new Vector3(ox + F(h["ix"]), 0, -(oz + F(h["iz"]))) });
                    foreach (var q in (JArray)(meta["doors"] ?? new JArray()))   // 들어갈 수 있는 객실 문 밑의 걷기 구역
                    {
                        var b = q["block"]; if (b == null || b.Type != JTokenType.Array) continue;
                        w.walkOnly.Add(new WalkOnlyBox { x0 = ox + F(b[0]) - 0.25f, x1 = ox + F(b[2]) + 0.25f, z0 = -(oz + F(b[3])), z1 = -(oz + F(b[1])) });
                    }
                    w.spots.Add(new Spot { id = "hotel_exit", kind = SpotKind.Door, pos = new Vector3(ox, 0, hL), radius = 1.4f, prompt = "[E] 문 열기" });
                    // 나가는 문 옆 탁자의 접시 셋: 장기를 하나씩 올려놓는 자리
                    w.plates = meta["plates"].Select(q => new Vector3(ox + F(q["x"]), F(q["y"]), -(oz + F(q["z"])))).ToArray();
                    var tray = meta["tray"];
                    w.spots.Add(new Spot { id = "hotel_tray", kind = SpotKind.Tray, pos = new Vector3(ox + F(tray["x"]), 0, -(oz + F(tray["z"]))), radius = F(tray["r"]), prompt = "[E] 접시에 올려놓기" });
                    break;
                case "SP_Room_BrickCorridor":   // 9m씩 구역 (길이는 모델에서 읽음 — 60m)
                    float bL = F(meta["size"][2]); int bi = 0;
                    for (float z0 = 0; z0 > -bL + .5f; z0 -= 9)
                        Zone($"벽돌 복도 {++bi}", "벽돌 복도", -2.3f, 2.3f, z0, Mathf.Max(z0 - 9, -bL), new[] { 1.2f, 3.2f, Mathf.Min(z0 + 2.2f, -.3f) }, new[] { -.3f, 1.2f, z0 - 6 }, 66);
                    for (float lz = -8; lz > -bL; lz -= 12) RoomLight(ox, 3, oz + lz, 26, .8f);   // 12m마다 (목업과 같음)
                    w.spots.Add(new Spot { id = "brick_exit", kind = SpotKind.Door, pos = new Vector3(ox, 0, bL - .6f), radius = 1.4f, prompt = "[E] 문 열기" });
                    break;
                case "SP_Room_DarkStairs":   // 층계참 + 층마다 구역 (계단 밖 허공에서 봄)
                    Zone("어둠 속 계단 1", "어둠 속 계단", -1.2f, 1.2f, 0, -3, new[] { 2.9f, 1.3f, 1.6f }, new[] { -.3f, 4.2f, -9 }, 62);
                    for (int k = 0; k < 8; k++)
                    {
                        float z0 = -3 - k * 5.98f, y = k * 2.88f;
                        Zone($"어둠 속 계단 {k + 2}", "어둠 속 계단", -1.2f, 1.2f, z0, z0 - 5.98f - (k == 7 ? 1.5f : 0), new[] { 3.6f, y + 3.4f, z0 + 2.6f }, new[] { 0, y + 2.2f, z0 - 3.6f }, 62);
                    }
                    break;
            }
        }

        // 소희를 비추는 빛 (방 자체는 조명 없이 칠해진 밝기 그대로) — 목업의 pLight 자리 (x, y, 목업 z, 범위, 색, 세기)
        static Transform LightRoot() { var g = GameObject.Find("SoheeLights"); return g ? g.transform : new GameObject("SoheeLights").transform; }
        // 방 값에서 만드는 빛 (x, y, 목업 z)
        static void RoomLight(float x, float y, float mz, float range, float intensity)
        {
            var l = new GameObject("Light").AddComponent<Light>();
            l.transform.SetParent(LightRoot(), false); l.transform.position = new Vector3(x, y, -mz);
            l.type = LightType.Point; l.range = range; l.intensity = intensity; l.shadows = LightShadows.None; l.color = Color.white;
        }

        static void SoheeLights()
        {
            var g = LightRoot();
            void L(float x, float y, float mz, float range, int hex, float intensity)
            {
                var l = new GameObject("Light").AddComponent<Light>();
                l.transform.SetParent(g, false); l.transform.position = new Vector3(x, y, -mz);
                l.type = LightType.Point; l.range = range; l.intensity = intensity; l.shadows = LightShadows.None;
                l.color = new Color32((byte)(hex >> 16), (byte)(hex >> 8), (byte)hex, 255);
            }
            L(67, 3.4f, -15.5f, 11, 0xff9a8a, .7f); L(67, 3.6f, -10.5f, 10, 0xff9a86, .8f); L(67, 1.9f, -6, 9, 0xffc0a8, 1f);   // 살덩이 방
            for (int k = 0; k < 8; k += 2) L(161.5f, k * 2.88f + 3, -1 - 3 - k * 5.98f, 15, 0xffffff, .8f);                                                // 계단
            L(161.5f, 8 * 2.88f + 2, -1 - 3 - 8 * 5.98f, 15, 0xffffff, .8f);
        }

        // ---------------- 흑백 호텔의 괴물 「연구원」 (Tools/Blender/sp_hotel_monster.py → SP_HotelMonster.fbx + json) ----------------
        // 조각(관절마다 따로)을 json의 뼈대대로 마디 아래에 단다. 앞 = +z, 모델은 좌우가 뒤집혀 들어온다 (다른 인물과 같음). 걸음은 DemoHotelMonster가 마디를 돌려 만든다.
        static Material FxMaterial(string name, float mode, Color fog, float near, float far)
        {
            var path = $"{MatFolder}/M_SP_Fx_{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Liminal/RoomFx")); AssetDatabase.CreateAsset(m, path); }
            m.shader = Shader.Find("Liminal/RoomFx");
            m.SetFloat("_Mode", mode); m.SetColor("_BaseColor", Color.white); m.SetColor("_FogColor", fog); m.SetFloat("_FogNear", near); m.SetFloat("_FogFar", far);
            m.SetFloat("_Src", (float)UnityEngine.Rendering.BlendMode.One); m.SetFloat("_Dst", (float)UnityEngine.Rendering.BlendMode.Zero); m.SetFloat("_ZW", 1); m.renderQueue = 2000;
            EditorUtility.SetDirty(m);
            return m;
        }

        static DemoHotelMonster BuildHotelMonster(Transform room)
        {
            const string dir = "Assets/_Project/Meshes/SP/Characters";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{dir}/SP_HotelMonster.fbx"); var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{dir}/SP_HotelMonster.json");
            var roomJson = AssetDatabase.LoadAssetAtPath<TextAsset>($"{MeshFolder}/SP_Room_MonoHotel.json");
            if (prefab == null || json == null || room == null || roomJson == null) { Debug.LogError("[SP] SP_HotelMonster.fbx/json이 없음 — Tools/Blender/sp_hotel_monster.py -- --fbx 로 뽑을 것"); return null; }
            var d = JObject.Parse(json.text); var ri = JsonUtility.FromJson<RoomInfo>(roomJson.text); var size = JObject.Parse(ri.metaJson)["size"];
            float F(JToken t) => (float)t;

            var wrap = new GameObject("HotelMonster").transform; wrap.SetParent(room, false); wrap.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var a = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            PrefabUtility.UnpackPrefabInstance(a, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            a.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            ColorUtility.TryParseHtmlString(ri.fogColor, out var fog);
            var mat = RoomMaterial("SP_Room_MonoHotel", "monster", "", fog, ri.fogNear, ri.fogFar);
            foreach (var r in a.GetComponentsInChildren<MeshRenderer>()) { r.sharedMaterial = mat; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; }

            var m = wrap.gameObject.AddComponent<DemoHotelMonster>();
            wrap.localScale = Vector3.one * (2.64f / F(d["height"]));   // 2026-12-31: 머리가 복도 천장(2.7m)에 닿을 만큼 키움
            var node = new Dictionary<string, Transform>(); var piv = new Dictionary<string, Vector3>();
            var names = new List<string>(); var joints = new List<Transform>(); var pose = new List<Vector3>();
            var baseOf = d["base"].ToDictionary(b => (string)b["n"], b => new Vector3(F(b["r"][0]), F(b["r"][1]), F(b["r"][2])));
            foreach (var q in d["parts"])
            {
                string nm = (string)q["n"], par = (string)q["parent"]; var p = new Vector3(-F(q["pivot"][0]), F(q["pivot"][1]), F(q["pivot"][2]));   // 좌우 뒤집기
                var t = new GameObject(nm).transform; t.SetParent(par != null && node.ContainsKey(par) ? node[par] : wrap, false);
                t.position = p;                                                                                                                  // 감싼 물체가 원점에 있는 동안 = 모델 자리 그대로
                var mesh = a.transform.Find(nm); if (mesh) { mesh.SetParent(t, true); mesh.name = "Mesh"; }
                node[nm] = t; piv[nm] = p; names.Add(nm); joints.Add(t); pose.Add(baseOf.TryGetValue(nm, out var bp) ? bp : Vector3.zero);
            }
            Object.DestroyImmediate(a);
            m.names = names.ToArray(); m.joints = joints.ToArray(); m.basePose = pose.ToArray(); m.body = node["body"]; m.drop = F(d["drop"]);
            m.centerX = 120; m.zEntrance = 1; m.zExit = 1 + F(size[2]); m.halfWidth = F(size[0]) / 2;
            wrap.position = new Vector3(120, 0, 39); wrap.rotation = Quaternion.Euler(0, 180, 0);
            return m;
        }

        // ---------------- 벽돌 복도: 창밖의 촉수(꿈틀)·붉은 눈·빠르게 흐르는 검붉은 구름 + 촉수 공격 (DemoBrick) ----------------
        static DemoBrick BuildBrick(Transform room, DemoGame game, DemoPlayer player)
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{MeshFolder}/SP_Room_BrickCorridor.json");
            if (room == null || json == null) return null;
            var ri = JsonUtility.FromJson<RoomInfo>(json.text); var meta = JObject.Parse(ri.metaJson);
            float F(JToken t) => (float)t;
            float ox = room.position.x, oz = -room.position.z;   // 목업에서의 방 자리
            ColorUtility.TryParseHtmlString(ri.fogColor, out var fog);

            // 촉수: 부풂이 가닥을 따라 흘러감 / 바깥 껍질: 흐르는 구름 (안개 없음)
            var waves = (meta["tentacles"] ?? new JArray()).ToDictionary(t => (string)t["n"], t => new Vector4(F(t["speed"]), F(t["amp"]), F(t["wave"]), 0));
            foreach (var v in meta["vines"] ?? new JArray()) waves[(string)v["n"]] = new Vector4(F(v["speed"]), 0.012f, F(v["wave"]), 0);   // 안쪽 벽의 덩굴 촉수 (2026-12-31): 유니티에서는 아직 부풂만 — 벽을 타고 뻗었다 움츠리는 움직임은 목업의 vineMat을 RoomFx 셰이더로 옮겨야 함
            foreach (var r in room.GetComponentsInChildren<MeshRenderer>())
            {
                string nm = r.sharedMaterial != null ? r.sharedMaterial.name.Replace("M_SP_Room_BrickCorridor_", "") : r.name;
                if (waves.TryGetValue(nm, out var wv)) { var fm = FxMaterial("Brick_" + nm, 0, fog, ri.fogNear, ri.fogFar); fm.SetVector("_Wave", wv); r.sharedMaterial = fm; }
                else if (nm == "outside" && meta["outside"] != null)
                {
                    var c = meta["outside"]["c"]; var fm = FxMaterial("Brick_outside", 1, fog, ri.fogNear, ri.fogFar);
                    fm.SetVector("_Center", new Vector4(ox + F(c[0]), F(c[1]), -(oz + F(c[2])), 0)); r.sharedMaterial = fm;
                }
            }

            var b = room.gameObject.AddComponent<DemoBrick>(); b.game = game; b.player = player;
            var wk = meta["walk"]; b.x0 = ox + F(wk[0]); b.x1 = ox + F(wk[2]); b.zEntrance = -(oz + F(wk[3])); b.zExit = -(oz + F(wk[1]));
            b.windows = (meta["windows"] ?? new JArray()).Where(q => F(q["y0"]) < 1).Select(q => new Vector3(ox + F(q["x"]), F(q["s"]), -(oz + F(q["z"])))).ToArray();
            b.holes = (meta["holes"] ?? new JArray()).Select(q => new Vector3(ox + (F(q["x0"]) + F(q["x1"])) / 2, -(oz + (F(q["z0"]) + F(q["z1"])) / 2), Mathf.Abs(F(q["z1"]) - F(q["z0"])) / 2)).ToArray();

            if (PrefabUtility.IsPartOfPrefabInstance(room.gameObject)) PrefabUtility.UnpackPrefabInstance(room.gameObject, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);   // 조각을 옮겨 달 수 있게
            // 눈알: 모델에서는 복도 안을 보고 놓여 있다 → 눈알 중심에 빈 물체를 두고(그 +z = 눈동자 방향) 그 아래로 옮겨, 소희 쪽으로 돌릴 수 있게
            var eyes = new List<Transform>();
            foreach (var e in meta["eyes"] ?? new JArray())
            {
                var mesh = room.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == (string)e["n"]);
                if (!mesh) continue;
                var pv = new GameObject("EyePivot_" + (string)e["n"]).transform; pv.SetParent(room, true);
                pv.position = new Vector3(ox + F(e["x"]), F(e["y"]), -(oz + F(e["z"])));
                pv.rotation = Quaternion.LookRotation(F(e["y"]) > 6 ? Vector3.down : new Vector3(-Mathf.Sign(F(e["x"])), 0, 0));
                mesh.SetParent(pv, true); eyes.Add(pv);
            }
            b.eyes = eyes.ToArray();

            b.tubeMaterial = FxMaterial("StrikeTube", 0, fog, ri.fogNear, ri.fogFar); b.tubeMaterial.SetVector("_Wave", new Vector4(0, 0, 1, 0));
            var sh = FxMaterial("StrikeShadow", 3, fog, ri.fogNear, ri.fogFar);
            sh.SetFloat("_Src", (float)UnityEngine.Rendering.BlendMode.SrcAlpha); sh.SetFloat("_Dst", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha); sh.SetFloat("_ZW", 0); sh.renderQueue = 3000;
            b.shadowMaterial = sh;
            return b;
        }

        // ---------------- 화면 글자 (조사 안내·목표·대사·암전) ----------------

        static DemoGame BuildHud(Transform screen, DemoWorld world, DemoPlayer player, DemoCamera rig, ScreenTone tone)
        {
            var game = screen.root.gameObject.AddComponent<DemoGame>();
            game.sfx = new GameObject("DemoAudio").AddComponent<DemoAudio>();
            game.world = world; game.player = player; game.rig = rig; game.tone = tone; game.interact = SPScene11Builder.Action("Interact");

            game.fade = UiNode("Fade", screen, typeof(Image)).GetComponent<Image>();
            game.fade.color = new Color(0, 0, 0, 1); game.fade.raycastTarget = false;   // 검은 화면에서 시작해 밝아짐

            TMP_Text Text(string name, Transform parent, float size, Color color, TextAlignmentOptions align, Vector2 aMin, Vector2 aMax, UseRuntimeFont.Kind font = UseRuntimeFont.Kind.Korean)
            {
                var g = UiNode(name, parent, typeof(TextMeshProUGUI), typeof(UseRuntimeFont));
                var r = (RectTransform)g.transform; r.anchorMin = aMin; r.anchorMax = aMax;
                var t = g.GetComponent<TextMeshProUGUI>();
                t.text = ""; t.fontSize = size; t.color = color; t.alignment = align; t.raycastTarget = false; t.textWrappingMode = TextWrappingModes.Normal;
                g.GetComponent<UseRuntimeFont>().kind = font;
                return t;
            }
            Color paper = new Color(.93f, .9f, .84f), amber = new Color(.95f, .78f, .45f);
            game.place = Text("Place", screen, 22, new Color(1, 1, 1, .55f), TextAlignmentOptions.TopLeft, new Vector2(.03f, .9f), new Vector2(.6f, .97f));
            game.goal = Text("Goal", screen, 24, amber, TextAlignmentOptions.TopRight, new Vector2(.4f, .9f), new Vector2(.97f, .97f));
            game.toast = Text("Toast", screen, 28, paper, TextAlignmentOptions.Center, new Vector2(.1f, .72f), new Vector2(.9f, .8f));
            game.prompt = Text("Prompt", screen, 26, amber, TextAlignmentOptions.Center, new Vector2(.1f, .3f), new Vector2(.9f, .36f));
            game.endCard = Text("EndCard", screen, 40, paper, TextAlignmentOptions.Center, new Vector2(.05f, .3f), new Vector2(.95f, .7f), UseRuntimeFont.Kind.Serif);

            var panel = UiNode("Lines", screen, typeof(Image));
            var pr = (RectTransform)panel.transform; pr.anchorMin = new Vector2(.04f, .04f); pr.anchorMax = new Vector2(.96f, .26f);
            panel.GetComponent<Image>().color = new Color(.04f, .03f, .03f, .86f); panel.GetComponent<Image>().raycastTarget = false;
            game.linePanel = panel;
            game.lineName = Text("Name", panel.transform, 24, amber, TextAlignmentOptions.TopLeft, new Vector2(.03f, .7f), new Vector2(.97f, .94f));
            game.lineText = Text("Text", panel.transform, 30, paper, TextAlignmentOptions.TopLeft, new Vector2(.03f, .08f), new Vector2(.97f, .7f), UseRuntimeFont.Kind.Serif);
            // 대사 글자: 타자 치듯 한 글자씩 + <shake>·<wiggle> 같은 글자 효과 (Febucci Text Animator)
            game.lineText.gameObject.AddComponent<Febucci.TextAnimatorForUnity.TextMeshPro.TextAnimator_TMP>();
            game.typer = game.lineText.gameObject.AddComponent<Febucci.TextAnimatorForUnity.TypewriterComponent>();
            return game;
        }

        static ScreenTone BuildScreen(RenderTexture rt, Transform toneTarget, List<ToneArea> areas, out Transform screenNode)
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
            screenNode = screen.transform;
            return tone;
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

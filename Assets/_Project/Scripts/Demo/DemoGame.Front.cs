using System.Collections;
using System.Collections.Generic;
using System.Linq;
using TMPro;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>집에서 벌어지는 단계 (목업의 ST와 같은 순서). Again·Glitch·Rope = 호텔을 빠져나온 뒤의 새 결말.</summary>
    public enum FrontStage { Wake, Breakfast, Greet, Fruit, Frames, Odd, Dizzy, Eye, Walls, Avoid, Chase, Backrooms, Grid, Search, Again, Glitch, Rope }

    /// <summary>
    /// 집의 이야기 (목업 SP_1-1_mockup.html의 지금 흐름을 그대로 옮김 — 2026-12-31):
    ///   기상 → 엄마(밥 먹으렴) → 다이닝룸의 진수성찬 → 가족 인사(아빠·언니) → 과일 심부름 → 바뀐 액자 → 2층이 잠깐 텅 빈 집으로 → 언니의 옷장 → 복도 혼잣말(창밖이 검어짐)
    ///   → 내 방에서 어지러움·경고음 → 창밖의 눈 → 창밖을 보는 가족 → 거실 창의 눈 → 잠긴 현관과 괴물 → 방문을 여는 순간 텅 빈 집 → 현관 밖 격자 세계 → 혼자 문을 열며 헤매기 → 식당 문 = 살덩이 방
    ///   (뒷부분: 벽돌 복도 → 흑백 호텔 = DemoGame.cs) → 다시 소희 방 → 깨진 음식·집·엄마 → 깨달음 → 가족이 기억을 되찾음 → 언니 방의 미희 → 데모 끝
    /// 좌표는 목업 숫자를 그대로 쓰려고 M(x, y, z)·Yaw(a)로 바꿔 넣는다 (목업 z → 유니티 -z, 목업 각 a → 180° - a). 글은 DemoGame.Lines.cs (목업에서 자동으로 옮긴 것).
    /// 목업과 다르게 한 것: 먹는 동작·옷장 열린 모습·아빠의 타자 동작은 없음 (글과 암전으로 넘어감), 마우스로 이동 없음.
    /// </summary>
    public partial class DemoGame
    {
        [Header("집")]
        public GameObject houseNormal;
        public GameObject houseEmpty;
        public GameObject gridWorld;
        public DemoActor mom, mihee, dad;
        public DemoMonster monster;
        public Transform eye;
        [Tooltip("거실 동쪽 큰 창 — 눈이 나타나면 유리(첫 번째 재질)를 투명하게")] public Renderer eyeWindow;
        public Material clearMaterial, glitchMaterial;
        public TMP_Text overText;
        public Color ambientNormal, ambientEmpty, skyEmpty;
        [Tooltip("거실 액자 넷의 그림: 가족사진·풍경화 1~3 (평소 / 바뀐 뒤)")] public Texture2D[] picNormal = new Texture2D[0], picReal = new Texture2D[0];
        [Tooltip("언니 방의 밧줄과 의자 (마지막 장면)")] public GameObject rope;

        public FrontStage Front { get; private set; }

        // 목업의 STORY 값들
        int bf, hiDad, hiMihee, fruit, pic, ward, glMom;
        bool sawFeast, ate, sawEmpty, flick, dz, wall, wM, wMom, wDad, wWin, brDoor, doneB, seenStudy, seenGuest, agMom, glFood, glLiv, voidOn, picsRealOn, phoneOpen, gridOut, gridBack;
        int loopCount;
        float gaze;
        Material glass0;
        // NonSerialized: 스크립트를 다시 읽은 뒤 유니티가 이 칸들을 빈 값으로 채워 넣어, '아직 안 만들었다(null)'는 판정이 어긋나는 것을 막는다
        [System.NonSerialized] Spot spMom, spDad, spMihee, spTable, spFridge, spWard, spLwin; [System.NonSerialized] Spot[] spPics;

        const float Y1 = -3.6f;                              // 1층 바닥 높이
        const float FDZ = -10.7f, STXC = 19, EYEZ = -8.1f;    // 현관문 가운데 z · 계단 가운데 x · 거실 창밖의 눈 z (목업 값)
        static Vector3 M(float x, float y, float z) => new Vector3(x, y, -z);
        static float Yaw(float a) => 180 - a * Mathf.Rad2Deg;
        // 방 안 좌표 (목업의 sr…/hw…와 같음, 2026-12-31): 2층 방들은 처음 지은 자리의 숫자로 적고 여기서 지금 자리로 옮긴다 — 방을 또 옮기면 이 셋만 고치면 됨
        static Vector3 SR(float x, float y, float z) => M(-z + 12.05f, y, x - 7.45f);   // 소희 방: 90° 돌려 서재·벽난로 자리 위로
        static float SRYaw(float a) => Yaw(a - Mathf.PI / 2);
        static Vector3 HW(float x, float y, float z) => M(x + 2, y, z - 3.3f);           // 복도·언니 방: (+2, -3.3)
        static readonly int AmbientId = Shader.PropertyToID("_LiminalAmbient"), BaseColorId = Shader.PropertyToID("_BaseColor"), BaseMapId = Shader.PropertyToID("_BaseMap");
        static readonly string[] PicNames = { "거실/가족사진", "거실/풍경화1", "거실/풍경화2", "거실/풍경화3" }, PicKeys = { "fam", "p1", "p2", "p3" };

        // ---------------- 집의 물건 찾기 (모델의 조각 이름 = "o<번호> 방·이름") ----------------

        Dictionary<string, List<Transform>> parts;
        IEnumerable<Transform> Parts(System.Func<string, bool> test)
        {
            if (parts == null)
            {
                parts = new Dictionary<string, List<Transform>>();
                if (houseNormal) foreach (Transform c in houseNormal.transform)
                {
                    int sp = c.name.IndexOf(' '); if (sp < 0) continue;
                    string n = c.name.Substring(sp + 1).Replace('·', '/');
                    if (!parts.TryGetValue(n, out var l)) parts[n] = l = new List<Transform>();
                    l.Add(c);
                }
            }
            return parts.Where(kv => test(kv.Key)).SelectMany(kv => kv.Value);
        }
        void ShowParts(System.Func<string, bool> test, bool on) { foreach (var t in Parts(test)) t.gameObject.SetActive(on); }

        static bool GlFood(string n) => n == "다이닝룸/진수성찬" || n == "주방/과일 그릇";
        static bool GlLiving(string n) => n.StartsWith("응접실/") || n.StartsWith("거실/벽난로") || n.StartsWith("거실/가족사진") || n.StartsWith("거실/풍경화") || n.StartsWith("거실/촛대");
        static bool GlStudy(string n) => n.StartsWith("서재/") && n != "서재/문";
        static bool GlMihee(string n) => n.StartsWith("미희방/");

        // 글리치: 물건의 재질을 깨진 재질로 바꿔 끼웠다가 되돌린다
        readonly Dictionary<Renderer, Material[]> glitched = new Dictionary<Renderer, Material[]>();
        void Glitch(IEnumerable<Renderer> rs, bool on)
        {
            if (!glitchMaterial) return;
            foreach (var r in rs)
            {
                if (on) { if (!glitched.ContainsKey(r)) { glitched[r] = r.sharedMaterials; r.sharedMaterials = Enumerable.Repeat(glitchMaterial, r.sharedMaterials.Length).ToArray(); } }
                else if (glitched.TryGetValue(r, out var m0)) { r.sharedMaterials = m0; glitched.Remove(r); }
            }
        }
        void GlitchParts(System.Func<string, bool> test, bool on) => Glitch(Parts(test).SelectMany(t => t.GetComponentsInChildren<Renderer>(true)), on);
        void GlitchActor(DemoActor a, bool on) { if (a) Glitch(a.GetComponentsInChildren<Renderer>(true), on); }
        void GlitchAll(bool on) { if (on) return; Glitch(glitched.Keys.ToArray(), false); }

        // 창밖이 검어짐 (목업의 voidSet): 집의 모든 창·현관 채광창의 하늘빛 유리를 검게
        List<(Renderer r, int i)> glassAll;
        void VoidSet(bool on)
        {
            voidOn = on;
            if (glassAll == null)
            {
                glassAll = new List<(Renderer, int)>();
                foreach (var t in Parts(n => n.Contains("창") || n.Contains("현관문")))
                    foreach (var r in t.GetComponentsInChildren<Renderer>(true))
                    {
                        var ms = r.sharedMaterials;
                        for (int i = 0; i < ms.Length; i++)
                            if (ms[i] && ms[i].HasProperty("_Unlit") && ms[i].GetFloat("_Unlit") > 0.5f) { var c = ms[i].GetColor(BaseColorId); if (c.b > 0.9f && c.r > 0.7f && c.r < 0.9f) glassAll.Add((r, i)); }
                    }
            }
            var pb = new MaterialPropertyBlock();
            foreach (var (r, i) in glassAll) { if (on) { pb.SetColor(BaseColorId, new Color(0.004f, 0.004f, 0.006f)); r.SetPropertyBlock(pb, i); } else r.SetPropertyBlock(null, i); }
            if (eyeClear && eyeWindow) eyeWindow.SetPropertyBlock(null, 0);
            if (Stage == DemoStage.House && !world.emptyHouse) rig.GetComponent<UnityEngine.Camera>().backgroundColor = on ? Color.black : world.houseSky;
        }

        // 거실 액자 넷이 '실제' 그림으로 바뀜 (목업의 picsReal)
        void PicsReal(bool on)
        {
            picsRealOn = on; var pb = new MaterialPropertyBlock();
            for (int k = 0; k < PicNames.Length && k < picReal.Length; k++)
                foreach (var t in Parts(n => n == PicNames[k]))
                    foreach (var r in t.GetComponentsInChildren<Renderer>(true))
                    {
                        var ms = r.sharedMaterials;
                        for (int i = 0; i < ms.Length; i++)
                            if (ms[i] && ms[i].HasProperty("_BaseMap") && ms[i].GetTexture(BaseMapId)) { if (on && picReal[k]) { pb.SetTexture(BaseMapId, picReal[k]); r.SetPropertyBlock(pb, i); } else r.SetPropertyBlock(null, i); }
                    }
        }

        // ---------------- 조사 자리 (목업의 storySpot) ----------------

        Spot Story(string id, float x, float y, float z, float r, string prompt)
        {
            var s = world.spots.Find(q => q.id == id);
            if (s == null) { s = new Spot { id = id, kind = SpotKind.Talk }; world.spots.Add(s); }
            s.pos = M(x, y, z); s.radius = r; s.prompt = prompt; s.on = false;
            return s;
        }

        void FrontInit()
        {
            spMom = Story("mom", 15, Y1, -9.4f, 1.3f, "[E] 말 걸기"); spDad = Story("dad", 9.2f, Y1, -9.6f, 1.6f, "[E] 말 걸기");
            spMihee = Story("mihee", 9.35f, 0, 1.4f, 1.5f, "[E] 말 걸기"); spTable = Story("table", 17.9f, Y1, 0.8f, 1.3f, "[E] 앉아서 먹기");
            spFridge = Story("fridge", 15.78f, Y1, 3.3f, 1.3f, "[E] 과일 꺼내기"); spWard = Story("ward", 7.45f, 0, 0.9f, 1.1f, "[E] 옷장 열기");
            spLwin = Story("lwin", 19.0f, Y1, -7.3f, 1.3f, "[E] 창밖 보기");
            // 액자: 그림 가운데에서 그림이 보는 쪽으로 한 걸음 앞
            spPics = new Spot[PicNames.Length];
            for (int k = 0; k < PicNames.Length; k++)
            {
                var t = Parts(n => n == PicNames[k]).FirstOrDefault(); var s = spPics[k] = Story("pic_" + PicKeys[k], 0, Y1, 0, k == 0 ? 1.3f : 1.0f, "[E] 액자 보기");
                if (!t) continue;
                var b = new Bounds(t.position, Vector3.zero); foreach (var r in t.GetComponentsInChildren<Renderer>(true)) b.Encapsulate(r.bounds);
                Vector3 nrm = b.size.x < b.size.z ? Vector3.right : Vector3.forward, c = b.center;           // 벽에 붙은 얇은 쪽이 그림의 앞뒤
                Vector3 front = c + nrm * (k == 0 ? 1.7f : 0.95f); if (world.FloorAt(front.x, front.z, Y1) == null) { nrm = -nrm; front = c + nrm * (k == 0 ? 1.7f : 0.95f); }
                s.pos = new Vector3(front.x, Y1, front.z); s.inside = c; s.itemBase = nrm * (k == 0 ? 4.0f : 2.1f) + Vector3.up * b.size.y;   // inside = 그림 가운데, itemBase = (카메라 쪽 방향 × 거리, 높이)
            }
        }

        // ---------------- 처음 상태 ----------------

        /// <summary>어느 방에서 시작하든 집의 것들을 처음 상태로.</summary>
        void FrontReset()
        {
            if (spMom == null) FrontInit();
            bf = hiDad = hiMihee = fruit = pic = ward = glMom = loopCount = 0; gaze = 0; statBase = 0;
            sawFeast = ate = sawEmpty = flick = dz = wall = wM = wMom = wDad = wWin = brDoor = doneB = seenStudy = seenGuest = agMom = glFood = glLiv = phoneOpen = gridOut = gridBack = false;
            if (overText) overText.gameObject.SetActive(false);
            GlitchAll(false); SetEmpty(false); VoidSet(false); PicsReal(false);
            if (gridWorld) gridWorld.SetActive(false);
            if (rope) rope.SetActive(false);
            ShowParts(n => n == "소희방/커튼", true); FeastShow(true);
            if (mom) mom.Hide(); if (mihee) mihee.Hide(); if (dad) dad.Hide();
            if (monster) monster.Off();
            ShowEye(false);
            if (tone) { tone.warp = 0; tone.tintAmount = 0; tone.dark = 0; }
            if (sfx) { sfx.Beep(0); sfx.Birds(0); }
            foreach (var s in new[] { spMom, spDad, spMihee, spTable, spFridge, spWard, spLwin }) s.on = false;
            foreach (var s in spPics) s.on = true;
            Lock("front", "|현관문. 지금은 나갈 일이 없다."); Lock("hallA", "|언니 방이다."); Lock("hallB", "|잠겨 있다."); Unlock("bedroom");
        }

        void MomPlace() { if (!mom) return; mom.Place(M(15, Y1, -9.4f), M(STXC, Y1, -6.8f)); spMom.pos = M(15, Y1, -9.4f); spMom.radius = 1.3f; spMom.on = true; }
        void MiheePlace() { if (mihee) mihee.Place(HW(7.5f, 0, 5.0f), HW(6.5f, 0, 2.2f)); }
        // 아빠: 서재 책상 뒤 의자에 앉아 있음 (쉬는 자세가 앉은 자세로 뽑혀 있다). stand = 서 있는 자세로
        float dadHip, dadKnee; bool dadPoseRead;
        void DadPose(bool sit) { if (!dad) return; if (!dadPoseRead) { dadPoseRead = true; dadHip = dad.restHip; dadKnee = dad.restKnee; } dad.restHip = sit ? dadHip : 0; dad.restKnee = sit ? dadKnee : 0; dad.Apply(0, 0); }
        void DadPlace()
        {
            if (!dad) return;
            DadPose(true); dad.Place(M(9.2f, Y1, -10.88f), M(9.2f, Y1, -9));
            if (dad.hips.Length > 0 && dad.hips[0]) dad.transform.position += Vector3.up * (Y1 + 0.5f - dad.hips[0].position.y);   // 엉덩이를 의자 높이에
            spDad.pos = M(9.2f, Y1, -9.58f); spDad.radius = 1.6f; spDad.on = true;
        }
        void FamilyHide() { if (mom) mom.Hide(); if (mihee) mihee.Hide(); if (dad) dad.Hide(); spMom.on = spDad.on = spMihee.on = spTable.on = spFridge.on = false; FeastShow(false); Lock("hallA", "|잠겨 있다."); DoorSet("hallA", 0); }
        void FeastShow(bool on) => ShowParts(n => n == "다이닝룸/진수성찬", on);

        void BeginHouse()
        {
            Front = FrontStage.Wake; if (sfx) sfx.Birds(0.45f);
            MomPlace(); DadPlace(); MiheePlace();
            StartCoroutine(Room(DemoStage.House, world.houseStart, world.houseYaw, null, null, "방을 둘러보고 1층으로 내려가자"));
        }

        void Lock(string door, string line) { var d = world.Door(door); if (d != null) { d.locked = true; d.lockedLines = line == null ? new string[0] : new[] { line }; } }
        void Unlock(string door) { var d = world.Door(door); if (d != null) { d.locked = false; d.lockedLines = new string[0]; } }
        void DoorSet(string door, float target, bool snap = false) { var d = world.Door(door); if (d != null) { d.target = target; if (snap) d.open = target; } }

        /// <summary>평소의 집 ↔ 텅 빈 집 (누런 벽지, 가구 없음, 현관 밖은 선으로 그린 세계).</summary>
        void SetEmpty(bool on)
        {
            if (houseNormal) houseNormal.SetActive(!on);
            if (houseEmpty) houseEmpty.SetActive(on);
            if (gridWorld) gridWorld.SetActive(on);
            world.emptyHouse = on;
            Shader.SetGlobalColor(AmbientId, on ? ambientEmpty : ambientNormal);
            if (Stage == DemoStage.House) rig.GetComponent<UnityEngine.Camera>().backgroundColor = on ? skyEmpty : voidOn ? Color.black : world.houseSky;
        }

        // 창밖의 눈. glass = 거실 큰 창의 유리를 투명하게 (소희 방 창은 뚫린 구멍이라 그대로 보임)
        void ShowEye(bool on, bool glass = true) => ShowEye(on, glass, eye ? eye.position : Vector3.zero, eye ? eye.localScale.x : 1);
        void ShowEye(bool on, bool glass, Vector3 at, float scale)
        {
            if (eye) { eye.gameObject.SetActive(on); if (on) { eye.position = at; eye.localScale = Vector3.one * scale; } }
            EyeGlass(on && glass);
        }
        // 거실 큰 창의 유리를 투명하게 (창밖의 눈·격자 세상이 보이게). 창밖이 검어져 있을 때(VoidSet)는 검게 칠한 것을 이 창에서만 걷어 낸다
        bool eyeClear;
        void EyeGlass(bool clear)
        {
            if (!eyeWindow || !clearMaterial) return;
            var ms = eyeWindow.sharedMaterials; if (glass0 == null) glass0 = ms[0];
            ms[0] = clear ? clearMaterial : glass0; eyeWindow.sharedMaterials = ms; eyeClear = clear;
            if (clear) eyeWindow.SetPropertyBlock(null, 0);
            else if (voidOn) { var pb = new MaterialPropertyBlock(); pb.SetColor(BaseColorId, new Color(0.004f, 0.004f, 0.006f)); eyeWindow.SetPropertyBlock(pb, 0); }
        }
        void LivingEye(bool on) => ShowEye(on, true, M(29.5f, Y1 + 2.7f, EYEZ), 1.5f);

        bool InLiving(Vector3 p) => p.y < -3 && -p.z >= -12 && -p.z <= -0.9f && (p.x >= 12.2f ? p.x <= 20.2f : p.x >= 6 && -p.z >= -5.85f);   // 거실 = 큰 칸 + 벽난로 자리 (남서쪽은 서재)
        string ZoneName => rig.Zone != null ? rig.Zone.name : "";

        string FamGoal()
        {
            int n = hiDad + hiMihee; string d = hiDad > 0 ? "" : " · 아빠에게도 인사하자";
            if (fruit == 1) return "언니에게 줄 과일을 가져오자 — 다이닝룸 냉장고" + d;
            if (fruit == 2) return hiDad > 0 ? "과일을 언니에게 갖다주자" : "아빠에게 아침 인사를 하자 — 서재";
            return $"가족들에게 아침 인사를 하자 ({n}/2)";
        }
        void FamUpdate()
        {
            spFridge.on = fruit == 1;
            if (pic > 0) { Front = FrontStage.Frames; SetGoal("과일을 언니에게 갖다주자"); return; }   // 과일을 챙겨 거실로 나온 뒤 (액자가 바뀌어 있음)
            Front = fruit >= 1 ? FrontStage.Fruit : FrontStage.Greet; SetGoal(FamGoal());
        }
        void WallsGoal()
        {
            if (!wM) { SetGoal("가족을 부르자 — 언니 방부터"); return; }
            int n = (wMom ? 1 : 0) + (wDad ? 1 : 0) + (wWin ? 1 : 0); spLwin.on = !wWin;
            if (n < 3) { SetGoal($"1층을 살펴보자 — 엄마 · 아빠 · 거실 창 ({n}/3)"); return; }
            StartCoroutine(WallsEnd());
        }
        IEnumerator WallsEnd()
        {
            Busy = true; SetGoal("");
            yield return Wait(0.3f); yield return SayAndWait(Lines.wallsEnd);
            Front = FrontStage.Avoid; LivingEye(true); SetGoal("눈을 피해 밖으로 나가자 — 현관문");
            Busy = false;
        }

        // ---------------- 매 프레임: 단계가 넘어가는 조건 (목업의 storyFrame) ----------------

        void FrontUpdate(bool free)
        {
            if (Stage != DemoStage.House) return;
            Vector3 p = player.transform.position; float mz = -p.z;   // mz = 목업의 z
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && free) { if (kb.digit6Key.wasPressedThisFrame) { StartCoroutine(StAgain(false)); return; } if (kb.digit7Key.wasPressedThisFrame) { StartCoroutine(HallCutTest()); return; } }

            // 창밖의 눈이 보고 있는 동안 (거실 동쪽): 두통이 심해짐
            bool gazed = eye && eye.gameObject.activeSelf && p.y < -3 && p.x > 12.2f && p.x < 20.2f && mz > -12 && mz < -1;
            gaze += ((gazed ? 1 : 0) - gaze) * Mathf.Min(1, Time.deltaTime * 1.5f);
            if (eye && eye.gameObject.activeSelf) eye.LookAt(p + Vector3.up * 1.2f);
            if (tone && (Front == FrontStage.Avoid || Front == FrontStage.Chase))
            {
                tone.warp = 0.3f + 0.35f * gaze;
                tone.tintAmount = Mathf.Clamp01(0.1f + gaze * (0.5f + 0.5f * Mathf.Sin(Time.time * 5)) * 0.35f);
                if (sfx) sfx.Beep(0.2f + 0.35f * gaze);
            }
            if (!free || hiding != null) return;
            if (monster && monster.gameObject.activeSelf) monster.Step(Time.deltaTime);
            string zone = ZoneName; bool din = zone == "다이닝룸";

            if (ate && din == false && zone != "" && Parts(n => n == "다이닝룸/진수성찬").Any(t => t.gameObject.activeSelf) && Front < FrontStage.Again) FeastShow(false);   // 먹고 나서 다른 구역에 다녀오면 음식이 사라져 있다
            switch (Front)
            {
                case FrontStage.Wake:
                    if (InLiving(p)) { Front = FrontStage.Breakfast; bf = 0; SetGoal("엄마에게 말을 걸자"); }
                    break;
                case FrontStage.Breakfast:
                    if (bf == 1 && din && !sawFeast) { sawFeast = true; Say(Lines.feast); }
                    break;
                case FrontStage.Greet: case FrontStage.Fruit:
                    if (fruit == 1 && din && !sawEmpty) { sawEmpty = true; Say(Lines.cleared); }
                    else if (Front == FrontStage.Fruit && fruit == 2 && hiDad > 0 && pic == 0 && InLiving(p)) { pic = 1; PicsReal(true); FamUpdate(); }   // 과일을 챙겨 거실을 밟는 순간 액자 넷이 바뀐다 (알림 없이)
                    break;
                case FrontStage.Frames:
                    if (!flick && p.y > -0.05f && mz > -0.7f && p.x > 11.5f) StartCoroutine(StFlicker());   // 2층에 올라서면 잠깐 텅 빈 집으로 깜빡
                    break;
                case FrontStage.Odd:
                    if (ward == 2 && p.y > -0.5f && zone == "2층 복도" && mz < -1.45f) StartCoroutine(StHall());
                    break;
                case FrontStage.Dizzy:
                    if (!dz && p.y > -0.5f && zone.StartsWith("소희의 방") && mz < -4.15f) StartCoroutine(StDizzy());
                    break;
                case FrontStage.Walls:
                    if (!wM && p.y < -0.3f && p.y > Y1 + 0.1f) { Put(STXC, 0, -0.5f, 0); rig.Refresh(); Say(Lines.sisFirst); }   // 언니부터 보고 내려감
                    break;
                case FrontStage.Chase:
                    if (monster && monster.Caught(p)) StartCoroutine(CaughtAndBack());
                    break;
                case FrontStage.Backrooms:
                    if (p.x > 20.3f) StartCoroutine(StGrid());   // 현관문 밖으로 한 걸음 → 암전 → 선으로 그린 세계
                    break;
                case FrontStage.Grid:
                    if (p.x < 21.0f) StartCoroutine(StAlone());  // 문 쪽으로 돌아오면 → 암전 → 거실 안
                    break;
                case FrontStage.Search:
                    if (monster && monster.Caught(p)) { StartCoroutine(CaughtAndBack()); break; }
                    if (Front == FrontStage.Search && p.x > 20.3f) { StartCoroutine(StGrid()); break; }   // 헤매는 중에도 현관 밖으로 나가면 다시 그리드 세계
                    if (p.y > -0.5f && p.x > 7.9f && p.x < 9.1f && mz > -1.0f && mz < -0.4f) StartCoroutine(EvLoopA());
                    else if (zone.StartsWith("서재")) StartCoroutine(StFlesh());   // 문이 이미 열려 있어 그냥 들어온 경우 (2026-12-31: 살덩이 방으로 가는 문 = 서재 문. 식당·손님방은 없앰)
                    break;
                case FrontStage.Again:
                    if (!glFood && din && p.x > 13.9f) StartCoroutine(StGlitchFood());   // 밥을 먹으러 가 보니 음식이 깨져 있다 (다이닝룸 안으로 들어와 카메라가 깨진 음식을 비출 때)
                    break;
                case FrontStage.Glitch:
                    if (!glLiv && InLiving(p)) { glLiv = true; StartCoroutine(SayThen(Lines.glLiving, () => SetGoal("엄마에게 말을 걸자"))); }
                    break;
            }
        }

        IEnumerator SayThen(string[] l, System.Action then) { Busy = true; yield return SayAndWait(l); then?.Invoke(); Busy = false; }

        /// <summary>조사 자리를 이야기가 가로채는 경우 (참이면 기본 동작 안 함). 목업의 storyInspect.</summary>
        bool FrontInteract(Spot s)
        {
            if (Front >= FrontStage.Again && AgainInteract(s)) return true;
            if (s.id.StartsWith("pic_")) { StartCoroutine(StPicLook(s)); return true; }
            switch (s.id)
            {
                case "ward": StartCoroutine(StWardrobe()); return true;
                case "lwin": StartCoroutine(StLivingEye()); return true;
                case "window": if (Front == FrontStage.Eye) { StartCoroutine(StRoomEye()); return true; } return false;
                case "table": StartCoroutine(StMeal()); return true;
                case "fridge": StartCoroutine(SayThen(Lines.fridge, () => { fruit = 2; FamUpdate(); })); return true;
                case "dad":
                    if (wall) { StartCoroutine(SayThen(Lines.wallDad, () => { if (Front == FrontStage.Walls && !wDad) { wDad = true; WallsGoal(); } })); return true; }
                    if ((Front == FrontStage.Greet || Front == FrontStage.Fruit) && hiDad == 0) StartCoroutine(SayThen(Lines.hiDad, () => { hiDad = 1; FamUpdate(); })); else Say(Lines.dad);
                    return true;
                case "mom":
                    if (wall) { StartCoroutine(SayThen(Lines.wallMom, () => { if (Front == FrontStage.Walls && !wMom) { wMom = true; WallsGoal(); } })); return true; }
                    mom.Face(player.transform.position);
                    if (Front == FrontStage.Breakfast && bf == 0) StartCoroutine(SayThen(Lines.mom, () => { bf = 1; spTable.on = true; SetGoal("다이닝룸에서 아침을 먹자"); }));
                    else if (pic == 2) StartCoroutine(SayThen(Lines.picMom, () => pic = 3));   // 바뀐 액자를 본 뒤 말을 걸면: 엄마 눈에는 그대로
                    else Say(pic == 3 ? Lines.momPic : bf < 2 ? (Front == FrontStage.Wake ? Lines.mom : Lines.momWait) : Lines.momAfter);
                    return true;
                case "mihee":
                    if (wall) { StartCoroutine(SayThen(Lines.wallMihee, () => { if (Front == FrontStage.Walls && !wM) { wM = true; WallsGoal(); } })); return true; }
                    mihee.Face(player.transform.position);
                    if (hiMihee == 0) StartCoroutine(SayThen(Lines.hiMihee, () => { hiMihee = 1; fruit = 1; FeastShow(false); FamUpdate(); }));
                    else if (fruit == 2 && pic > 0) StartCoroutine(SayThen(Lines.fruitTalk, () => { fruit = 3; ward = 1; Front = FrontStage.Odd; spWard.on = true; SetGoal("언니 옷장을 열어 보자"); }));   // 과일을 건넴 → 옷을 골라 달라고 함
                    else if (fruit == 3) Say(ward == 1 ? Lines.miheePick : Lines.miheeAnnoyed);
                    else Say(Lines.miheeWait);
                    return true;
                case "door_front":
                    if (Front == FrontStage.Avoid) { StartCoroutine(StLocked()); return true; }
                    return false;
                case "door_hallB":
                    if (Front == FrontStage.Search && !doneB) { StartCoroutine(EvDoorB()); return true; }
                    return false;
                case "door_bedroom":
                    if (Front == FrontStage.Backrooms && !brDoor && world.Door("bedroom").target <= 0) { brDoor = true; StartCoroutine(SayThen(Lines.brDoor, () => { DoorSet("bedroom", 1); if (sfx) sfx.Door(); })); return true; }   // 텅 빈 방에서 나가기 전: 망설이는 혼잣말
                    if (Front == FrontStage.Chase) { StartCoroutine(StBackrooms()); return true; }   // 쫓기다 방문을 여는 순간 암전 → 텅 빈 방
                    return false;
                case "door_study":
                    if (Front == FrontStage.Search) { StartCoroutine(StFlesh()); return true; }       // (텅 빈 집에서) 서재 문을 여는 순간 암전 → 살덩이 방
                    return false;
            }
            return false;
        }

        // ---------------- 연출에 쓰는 것들 ----------------

        IEnumerator SoheeWalk(float speed, params Vector3[] pts)
        {
            foreach (var t in pts) while (!player.ScriptStep(t, speed)) yield return null;
        }

        IEnumerator Wait(float sec) { yield return new WaitForSeconds(sec); }
        void Cam(float px, float py, float pz, float tx, float ty, float tz, float fov) => rig.SetOverride(M(px, py, pz), M(tx, ty, tz), fov);
        void CamBack() { rig.ClearOverride(); rig.Refresh(); }
        void Put(float x, float y, float z, float a) { player.Warp(M(x, y, z), Yaw(a)); }
        void PutSR(float x, float y, float z, float a) { player.Warp(SR(x, y, z), SRYaw(a)); }
        void PutHW(float x, float y, float z, float a) { player.Warp(HW(x, y, z), Yaw(a)); }
        void CamSR(float px, float py, float pz, float tx, float ty, float tz, float fov) => rig.SetOverride(SR(px, py, pz), SR(tx, ty, tz), fov);

        // ---------------- 아침 (목업 단계 1~5) ----------------

        // 식탁에 앉아 깨작깨작 먹음 (유니티에는 먹는 동작이 없어 암전으로 넘어감)
        IEnumerator StMeal()
        {
            Busy = true; SetGoal(""); spTable.on = false;
            yield return Fade(0, 1, 0.35f);
            Cam(16.2f, Y1 + 1.78f, -0.6f, 17.2f, Y1 + 0.98f, 0.78f, 44); Put(17.42f, Y1, 0.78f, -Mathf.PI / 2);
            yield return Wait(0.8f);
            yield return Fade(1, 0, 0.5f);
            yield return Wait(1.2f);
            yield return SayAndWait(Lines.meal);
            yield return Fade(0, 1, 0.35f);
            Put(18.25f, Y1, 0.8f, -Mathf.PI / 2); CamBack();
            yield return Fade(1, 0, 0.5f);
            bf = 2; ate = true; Unlock("hallA"); spMihee.on = true; FamUpdate();   // 밥을 먹고 나면: 언니 방이 열리고 인사 퀘스트 시작
            Busy = false;
        }

        // 액자 가까이 보기: 그림 앞에 띄운 카메라로 크게
        IEnumerator StPicLook(Spot s)
        {
            Busy = true; int k = System.Array.IndexOf(spPics, s); bool first = picsRealOn && pic == 1;
            Vector3 c = s.inside, dir = new Vector3(s.itemBase.x, 0, s.itemBase.z); float h = s.itemBase.y * 0.15f;
            rig.SetOverride(c + dir - Vector3.up * h, c - Vector3.up * h, 38);
            yield return Wait(0.8f);
            string key = PicKeys[k];
            yield return SayAndWait(picsRealOn ? (key == "fam" ? Lines.picR_fam : key == "p1" ? Lines.picR_p1 : key == "p2" ? Lines.picR_p2 : Lines.picR_p3) : (key == "fam" ? Lines.picN_fam : key == "p1" ? Lines.picN_p1 : key == "p2" ? Lines.picN_p2 : Lines.picN_p3));
            if (first) { yield return SayAndWait(Lines.picOdd); pic = 2; }
            CamBack(); Busy = false;
        }

        // 2층이 잠깐 텅 빈 집으로: 몇 번 깜빡였다가 바로 돌아온다
        IEnumerator StFlicker()
        {
            Busy = true; flick = true; SetGoal("");
            foreach (var (on, t) in new[] { (true, 0.14f), (false, 0.1f), (true, 0.09f), (false, 0.22f) }) { SetEmpty(on); if (!on) FeastShow(false); if (sfx) sfx.Click(); yield return Wait(t); }
            SetEmpty(true); if (sfx) sfx.Click();
            for (float t = 0; t < 0.6f; t += Time.deltaTime) { tone.warp = 0.25f * Mathf.Sin(t / 0.6f * Mathf.PI); yield return null; }
            SetEmpty(false); FeastShow(false); tone.warp = 0;
            yield return Wait(0.6f);
            yield return SayAndWait(Lines.flick);
            FamUpdate(); Busy = false;
        }

        // 언니의 옷장: 열어 보면 텅 비어 있다 (유니티에는 열린 옷장 모양이 없어 글로만)
        IEnumerator StWardrobe()
        {
            Busy = true; SetGoal(""); spWard.on = false;
            if (sfx) sfx.Door();
            yield return Wait(0.8f);
            yield return SayAndWait(Lines.wardEmpty);
            ward = 2; Busy = false;
        }

        // 언니 방에서 나와 복도에서 혼잣말. 이 순간부터 집의 모든 창밖이 검다 (새소리도 끊김)
        IEnumerator StHall()
        {
            Busy = true; ward = 3; Front = FrontStage.Dizzy; VoidSet(true); if (sfx) sfx.Birds(0);
            yield return SayAndWait(pic >= 2 ? Lines.hall : Lines.hallNoPic);
            SetGoal("내 방에 가서 좀 쉬자"); Busy = false;
        }

        // 가족이 창밖을 보고 선다 (경고음이 울린 순간부터). 말을 걸어도 돌아보지 않는다
        void WallFamily()
        {
            wall = true;
            if (mom) { mom.Place(M(19.2f, Y1, -8.9f), M(26, Y1, -8.9f)); spMom.pos = M(18.5f, Y1, -8.9f); spMom.radius = 1.2f; spMom.on = true; }       // 엄마: 거실 큰 창 앞
            if (mihee) { mihee.Place(HW(7.95f, 0, 7.6f), HW(7.95f, 0, 12)); spMihee.pos = HW(7.9f, 0, 6.9f); spMihee.radius = 1.2f; spMihee.on = true; }     // 언니: 자기 방 북쪽 창 앞
            if (dad) { DadPose(false); dad.Place(M(10.45f, Y1, -11.15f), M(9.2f, Y1, -12.2f)); spDad.pos = M(10.6f, Y1, -10.6f); spDad.radius = 1.3f; spDad.on = true; }   // 아빠: 서재 남쪽 창 앞
        }

        // 내 방에 들어서면: 비틀거림 → 낯선 방 → 경고음 (창밖이 검어지고 가족이 창밖을 보고 선다)
        IEnumerator StDizzy()
        {
            Busy = true; dz = true; SetGoal(""); DoorSet("bedroom", 0);
            float t0 = Time.time;
            var walk = StartCoroutine(SoheeWalk(0.7f, SR(2.6f, 0, 1.5f), SR(2.1f, 0, 2.2f), SR(2.4f, 0, 2.9f)));
            while (Time.time - t0 < 2.4f) { tone.warp = 0.5f * Mathf.Sin((Time.time - t0) / 2.4f * Mathf.PI); yield return null; }
            yield return walk;
            tone.warp = 0.06f;
            yield return SayAndWait(Lines.dizzy);
            for (float t = 0; t < 2.4f; t += Time.deltaTime) { player.transform.rotation = Quaternion.Euler(0, SRYaw(-2.2f + Mathf.Sin(t / 2.4f * Mathf.PI * 2) * 1.3f), 0); yield return null; }   // 두리번
            yield return SayAndWait(Lines.strange);
            if (sfx) { sfx.Beep(0.35f); sfx.Birds(0); }
            VoidSet(true); ShowParts(n => n == "소희방/커튼", false); WallFamily();
            for (float t = 0; t < 1.6f; t += Time.deltaTime) { tone.warp = 0.06f + t / 1.6f * 0.16f; tone.tintAmount = t / 1.6f * 0.1f; yield return null; }
            yield return SayAndWait(Lines.beep);
            Lock("bedroom", "|…창밖이 이상하다. 먼저 확인하자.");
            Front = FrontStage.Eye; SetGoal("창밖을 살펴보자"); Busy = false;
        }

        // 소희 방 창: 검은 바깥에 붉은 눈알 하나 → 뒷걸음질 → 가족을 부르러
        IEnumerator StRoomEye()
        {
            Busy = true; SetGoal("");
            PutSR(-2.05f, 0, 5.35f, 0); CamSR(1.2f, 1.9f, 3.2f, -2.6f, 1.3f, 6.0f, 52);
            yield return Wait(0.6f);
            ShowEye(true, false, SR(-2.75f, 1.7f, 13), 1.1f); CamSR(-2.6f, 1.6f, 4.5f, -2.72f, 1.66f, 8, 50);
            yield return Wait(1.8f);
            yield return SayAndWait(Lines.roomEye);
            CamSR(1.2f, 1.9f, 3.2f, -2.6f, 1.3f, 6.0f, 52);
            yield return SoheeWalk(2.4f, SR(-1.3f, 0, 5.0f), SR(0.5f, 0, 3.6f));
            player.Face(SR(-2.7f, 0, 6));
            yield return Wait(0.5f);
            yield return SayAndWait(Lines.callFam);
            ShowEye(false); CamBack(); Unlock("bedroom");
            Front = FrontStage.Walls; WallsGoal(); Busy = false;
        }

        // 거실 창: 여기도 검은 바깥에 붉은 눈
        IEnumerator StLivingEye()
        {
            Busy = true; spLwin.on = false; SetGoal("");
            LivingEye(true); player.Face(M(20, Y1, EYEZ)); Cam(13.6f, Y1 + 1.4f, EYEZ + 0.5f, 20, Y1 + 2.2f, EYEZ, 42);   // 낮은 구도: 눈이 창 가운데
            yield return Wait(1.6f);
            yield return SayAndWait(Lines.livEye);
            CamBack(); ShowEye(false);
            wWin = true; Busy = false; WallsGoal();
        }

        // 현관문이 잠겨 있다 → 괴물이 나타남 → 추격 (2층 내 방으로)
        IEnumerator StLocked()
        {
            Busy = true;
            yield return SayAndWait(Lines.locked);
            Front = FrontStage.Chase;
            DoorSet("bedroom", 0);
            if (sfx) { sfx.Roar(); sfx.Birds(0); }
            monster.Appear(M(15.3f, Y1, -6.2f), player.transform.position);          // 거실 한가운데에서 나옴 (현관 → 계단으로 달아나는 길은 안 막게)
            monster.checkpoint = M(17, Y1, FDZ + 0.6f); monster.checkpointYaw = Yaw(-Mathf.PI / 2); monster.persist = true;
            Cam(19.6f, Y1 + 3.9f, -2.8f, 15.4f, Y1 + 0.6f, -9.6f, 60);            // 계단 위쪽에서 내려다봄
            player.Face(monster.transform.position);
            yield return Wait(1.4f);
            yield return SayAndWait(Lines.monster);
            CamBack();
            monster.Chase(0.6f);
            SetGoal("도망쳐! 2층 내 방으로!");
            Busy = false;
        }

        // 잡힘 → 잠깐 뒤 돌아갈 자리에서 다시
        IEnumerator CaughtAndBack()
        {
            Busy = true;
            if (overText) { overText.text = "잡혔다…"; overText.gameObject.SetActive(true); }
            yield return Fade(0, 0.85f, 0.3f);
            yield return Wait(1.5f);
            player.Warp(monster.checkpoint, monster.checkpointYaw); rig.Refresh();
            if (monster.persist) { monster.Home(); monster.Chase(1.6f); }   // 이야기의 추격: 돌아간 뒤에도 계속 쫓아옴
            else monster.Off();                                             // 잠깐만 풀어 둔 괴물(복도 문 B)은 한 번 잡고 나면 사라짐
            if (overText) overText.gameObject.SetActive(false);
            yield return Fade(0.85f, 0, 0.3f);
            Busy = false;
        }

        // 쫓기다 방문을 여는 순간: 암전 → 텅 빈 방 (창밖을 보던 가족도 이때 사라진다)
        IEnumerator StBackrooms()
        {
            Busy = true; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            if (sfx) { sfx.Slam(); sfx.Beep(0); }
            monster.Off(); ShowEye(false); tone.warp = 0; tone.tintAmount = 0;
            FamilyHide(); wall = false; VoidSet(false);
            Front = FrontStage.Backrooms;
            SetEmpty(true);
            DoorSet("bedroom", 0, true);
            DoorSet("study", 0, true);   // 2026-12-31: 텅 빈 집이 될 때 서재 문도 닫는다 (열어 둔 채면 "여는 순간 암전"이 안 나옴)
            PutSR(2.9f, 0, 1.1f, -Mathf.PI / 2); rig.Refresh();
            yield return Wait(0.5f);
            yield return Fade(1, 0, 1.0f);
            yield return Wait(0.4f);
            yield return SayAndWait(Lines.bedroom);
            Unlock("front");
            SetGoal("집을 둘러보고 현관으로 나가자");
            Busy = false;
        }

        // 현관 밖: 선으로만 그려진 세계
        IEnumerator StGrid()
        {
            Busy = true; Front = FrontStage.Grid; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            Put(24, Y1, FDZ, Mathf.PI / 2); rig.Refresh();
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = Color.black;   // 선으로 그린 세계의 바탕은 순수 검정
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.6f);
            if (!gridOut) { gridOut = true; yield return Wait(0.4f); yield return SayAndWait(Lines.grid); }   // 대사는 처음 나갔을 때만
            SetGoal("문 안으로 돌아가자");
            Busy = false;
        }

        // 돌아오면 거실, 문은 닫히고 아무도 없음
        IEnumerator StAlone()
        {
            Busy = true; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            Put(19.0f, Y1, FDZ, -Mathf.PI / 2); rig.Refresh();
            DoorSet("study", 0, true);   // 텅 빈 집을 둘러보다 열어 둔 서재 문도 닫힌 채로
            DoorSet("front", 0, true); Unlock("front");   // 2026-12-31: 돌아온 뒤에도 잠기지 않는다 — 헤매는 동안 몇 번이고 그리드로 나갔다 올 수 있음
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = skyEmpty;
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.6f);
            yield return Wait(0.3f);
            if (sfx) sfx.Slam();
            if (!gridBack) { gridBack = true; yield return SayAndWait(Lines.back); yield return Wait(0.4f); yield return SayAndWait(Lines.search); }
            Unlock("hallA");
            Front = FrontStage.Search; SetGoal("문을 열어 보자 — 엄마 아빠를 찾자");
            Busy = false;
        }

        // 복도 문 A: 들어가면 또 복도
        IEnumerator EvLoopA()
        {
            Busy = true;
            yield return Fade(0, 1, 0.3f);
            DoorSet("hallA", 0, true); if (sfx) sfx.Slam();
            PutHW(4.7f, 0, 1.0f, Mathf.PI / 2); rig.Refresh();
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.5f);
            if (loopCount++ == 0) yield return SayAndWait(Lines.loopA);
            Busy = false;
        }

        // 복도 문 B: 문 너머에서 괴물이 나타남
        IEnumerator EvDoorB()
        {
            Busy = true; doneB = true;
            DoorSet("hallB", 1); if (sfx) sfx.Door();
            PutHW(9.5f, 0, 0.8f, 0);
            yield return Wait(0.7f);
            monster.Appear(HW(9.5f, 0, 2.5f), player.transform.position);
            if (sfx) sfx.Roar();
            monster.checkpoint = HW(4.9f, 0, 1); monster.checkpointYaw = Yaw(Mathf.PI / 2); monster.persist = false; monster.lose = 9;
            yield return SayAndWait(Lines.doorB);
            DoorSet("hallB", 0); Lock("hallB", "|닫혀서 열리지 않는다.");
            monster.Chase(1.1f);
            Busy = false;
        }

        // 서재 문을 여는 순간 암전 → 벽돌 복도 (뒷부분으로 넘어감).
        //   2026-12-31 (밤): 살덩이 방은 흐름에서 뺌 (너무 갑작스럽다 — 이 자리는 나중에 다른 것으로 바꿀 예정). 방 모델·DemoStage.Flesh는 남겨 둠. 문이 열리는 모습 없이 바로 암전 (목업 stLeave)
        IEnumerator StFlesh()
        {
            Busy = true; SetGoal("");
            if (sfx) sfx.Door(); SetFade(1);
            yield return Wait(0.35f);
            DoorSet("study", 0, true);
            Begin(DemoStage.Brick);
        }

        // ---------------- 새 결말 (목업 단계 18~20): 다시 아침 → 깨진 집 → 가족 → 미희 ----------------

        // 평소와 똑같아 보이는 아침으로 되돌린다. 음식만 처음부터 깨져 있다
        void HomeAgain()
        {
            FrontReset();
            MomPlace(); DadPlace(); if (mihee) mihee.Hide();
            GlitchParts(GlFood, true);
            if (sfx) sfx.Birds(0.45f);
        }

        /// <summary>호텔을 빠져나오면: 암전 속 알람 소리 → 다시 소희 방. say = 문 여는 글부터 (호텔에서 넘어올 때).</summary>
        IEnumerator StAgain(bool say)
        {
            Busy = true; SetGoal("");
            if (say) yield return SayAndWait(LHotelOpen);
            yield return Fade(fade ? fade.color.a : 0, 1, 0.9f);
            Stage = DemoStage.House; ShowRoom(0); if (hotelMonster) hotelMonster.Off(); carry = null; if (tone) tone.stat = 0;
            HomeAgain(); Front = FrontStage.Again;
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = world.houseSky;
            player.Warp(world.houseStart, world.houseYaw); rig.Refresh();
            if (sfx) sfx.Alarm();   // 암전 속에서 알람 소리
            yield return Wait(1.5f);
            if (sfx) sfx.Alarm();
            yield return Wait(1.5f);
            yield return Fade(1, 0, 1.0f);
            yield return Wait(0.4f);
            yield return SayAndWait(Lines.again);
            SetGoal("1층으로 내려가자"); Busy = false;
        }

        // 깨진 집: 벽난로·액자·응접실 가구·엄마가 깨지고, 창밖은 검고, 거실 큰 창 너머로 격자 세상이 보인다
        void GlitchHouse()
        {
            GlitchParts(n => GlFood(n) || GlLiving(n), true); GlitchActor(mom, true);
            VoidSet(true); if (gridWorld) gridWorld.SetActive(true);
            EyeGlass(true);
            statBase = 0.16f; if (sfx) sfx.Birds(0);
        }

        IEnumerator StGlitchFood()
        {
            Busy = true; glFood = true; SetGoal("");
            yield return Wait(0.5f);
            yield return SayAndWait(Lines.glFood);
            Front = FrontStage.Glitch; GlitchHouse(); SetGoal("거실로 돌아가자");
            Busy = false;
        }

        // 두통 → 암전(그 속에서도 화면이 깨짐) → 깨달음
        IEnumerator StRealize()
        {
            Busy = true; SetGoal("");
            yield return SayAndWait(Lines.glMom0);
            for (float t = 0; t < 1.8f; t += Time.deltaTime) { float k = t / 1.8f; tone.warp = 0.3f + 0.6f * k; statBase = 0.16f + 0.5f * k; yield return null; }
            yield return SayAndWait(Lines.glHead);
            for (float t = 0; t < 1.2f; t += Time.deltaTime) { tone.dark = t / 1.2f; yield return null; }
            tone.dark = 1;
            yield return Wait(1.4f);
            yield return SayAndWait(Lines.glRealize);
            for (float t = 0; t < 1.3f; t += Time.deltaTime) { float k = t / 1.3f; tone.dark = 1 - k; tone.warp = 0.9f * (1 - k); statBase = 0.66f - 0.5f * k; yield return null; }
            tone.dark = 0; tone.warp = 0; statBase = 0.16f;
            glMom = 1; SetGoal("엄마에게 계속 말을 걸자"); Busy = false;
        }

        // 엄마가 돌아옴 → 아빠가 서재에서 나옴 → 셋이 2층으로 (암전으로 넘어감)
        IEnumerator StFamily()
        {
            Busy = true; SetGoal("");
            yield return SayAndWait(Lines.glMom3);
            GlitchActor(mom, false); mom.Face(player.transform.position);
            yield return Wait(0.6f);
            yield return SayAndWait(Lines.famMom);
            var sd = world.Door("study"); float dx = sd != null ? (sd.x0 + sd.x1) / 2 : 12.125f, dzm = sd != null ? -(sd.z0 + sd.z1) / 2 : -9;   // 서재 문 가운데 (목업 좌표)
            GlitchParts(GlStudy, true); spDad.on = false;
            if (dad) { DadPose(false); dad.Place(M(dx - 1.4f, Y1, dzm), M(dx + 2, Y1, dzm)); }
            DoorSet("study", 1); if (sfx) sfx.Door();
            Cam(17.8f, Y1 + 2.3f, -11.3f, 12.4f, Y1 + 0.9f, -8.8f, 56);
            yield return Wait(0.5f);
            if (dad) { dad.Walk(2.4f, M(dx + 1.2f, Y1, dzm + 0.2f), M(dx + 2.6f, Y1, dzm + 0.1f)); while (dad.Walking) yield return null; dad.Face(player.transform.position); mom.Face(dad.transform.position); }
            yield return SayAndWait(Lines.famDad);
            yield return Fade(0, 1, 0.6f);
            CamBack(); HallCut();
            yield return Wait(0.4f);
            yield return Fade(1, 0, 0.7f);
            yield return SayAndWait(Lines.ropeHall);
            SetGoal("언니 방 문을 열자"); Busy = false;
        }

        // 2층 복도, 언니 방 문 앞: 소희가 문 앞, 엄마 아빠는 그 뒤
        void HallCut()
        {
            Front = FrontStage.Rope; var d = world.Door("hallA");
            float x = d != null ? (d.x0 + d.x1) / 2 : 6.5f, z = (d != null ? -(d.z0 + d.z1) / 2 : 2.075f) - 0.62f;
            Put(x, 0, z, 0); rig.Refresh();
            if (mom) mom.Place(M(x + 1.1f, 0, z - 0.45f), M(x, 0, z)); if (dad) { DadPose(false); dad.Place(M(x + 1.9f, 0, z - 0.1f), M(x, 0, z)); }
            spMom.on = spDad.on = false; DoorSet("hallA", 0, true); Lock("hallA", null); statBase = 0.1f;
        }
        IEnumerator HallCutTest()   // 시험용 (숫자 키 7): 마지막 장면 앞에서 시작
        {
            Busy = true; yield return Fade(fade ? fade.color.a : 0, 1, 0.3f);
            HomeAgain(); GlitchHouse(); GlitchActor(mom, false); GlitchParts(GlStudy, true); HallCut();
            yield return Fade(1, 0, 0.5f); yield return SayAndWait(Lines.ropeHall); SetGoal("언니 방 문을 열자"); Busy = false;
        }

        // 언니 방: 밧줄을 쥐고 의자 위에 선 미희 → 긴 대화 → "…정했어." → 데모 끝
        IEnumerator StRope()
        {
            Busy = true; SetGoal("");
            var d = world.Door("hallA"); float x = d != null ? (d.x0 + d.x1) / 2 : 6.5f, z = (d != null ? -(d.z0 + d.z1) / 2 : 2.075f) + 1.3f;
            DoorSet("hallA", 1); if (sfx) sfx.Door();
            yield return Fade(0, 1, 0.45f);
            GlitchParts(GlMihee, true); if (rope) rope.SetActive(true);
            if (mihee) { mihee.Place(HW(8.3f, 0.45f, 5.0f), M(x, 0.45f, z)); }
            Put(x, 0, z, 0); player.Face(HW(8.3f, 0, 5.0f)); rig.Refresh();
            if (mom) mom.Place(M(x - 0.9f, 0, z - 0.2f), HW(8.3f, 0, 5.0f)); if (dad) dad.Place(M(x + 0.9f, 0, z - 0.3f), HW(8.3f, 0, 5.0f));
            statBase = 0.14f;
            yield return Wait(0.4f);
            yield return Fade(1, 0, 0.8f);
            yield return Wait(0.6f);
            yield return SayAndWait(Lines.rope);
            for (float t = 0; t < 1.6f; t += Time.deltaTime) { SetFade(t / 1.6f); statBase = 0.14f + 0.5f * t / 1.6f; yield return null; }
            SetFade(1); statBase = 0; if (sfx) sfx.Static(0);
            Stage = DemoStage.End;
            if (endCard) { endCard.text = "미희가 결단을 내린다. (데모 끝)\n<size=60%>[E] 처음부터</size>"; endCard.gameObject.SetActive(true); }
            Busy = false;
        }

        bool AgainInteract(Spot s)
        {
            switch (s.id)
            {
                case "mom":
                    mom.Face(player.transform.position);
                    if (Front == FrontStage.Again) { if (!agMom) StartCoroutine(SayThen(Lines.agMom, () => { agMom = true; SetGoal("다이닝룸에서 아침을 먹자"); })); else Say(Lines.agMom2); return true; }
                    if (Front == FrontStage.Glitch)   // 말을 걸수록 깨진 말이 돌아옴
                    {
                        if (glMom == 0) StartCoroutine(StRealize());
                        else if (glMom == 1) StartCoroutine(SayThen(Lines.glMom1, () => glMom = 2));
                        else if (glMom == 2) StartCoroutine(SayThen(Lines.glMom2, () => glMom = 3));
                        else if (glMom == 3) { glMom = 4; StartCoroutine(StFamily()); }
                        return true;
                    }
                    return false;
                case "dad": if (Front == FrontStage.Again) { Say(Lines.agDad); return true; } return false;
                case "door_hallA": if (Front == FrontStage.Rope) { StartCoroutine(StRope()); return true; } return false;
            }
            return false;
        }
    }
}

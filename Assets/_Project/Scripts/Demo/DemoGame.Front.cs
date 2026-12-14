using System.Collections;
using TMPro;
using UnityEngine;

namespace Liminal.Demo
{
    /// <summary>집에서 벌어지는 앞부분의 단계 (목업의 단계 1~11).</summary>
    public enum FrontStage { Wake, Greet, Order, Deliver, Eat, Eye, Avoid, Chase, Backrooms, Grid, Search }

    /// <summary>
    /// 데모 앞부분 (목업의 stGreet ~ stFlesh): 기상 → 가족 인사·외출 → 피자 주문·배달 → 두통과 삐 소리 → 창밖의 눈 → 잠긴 현관과 괴물 →
    /// 방문을 여는 순간 텅 빈 집 → 현관 밖 선으로 그린 세계 → 돌아오면 아무도 없음 → 문을 열며 헤매기 (복도 문 A = 또 복도, 문 B = 괴물, 식당 문 = 살덩이 방).
    /// 좌표는 목업 숫자를 그대로 쓰려고 M(x, y, z)·Yaw(a)로 바꿔 넣는다 (목업 z → 유니티 -z, 목업 각 a → 180° - a).
    /// </summary>
    public partial class DemoGame
    {
        [Header("집 (앞부분)")]
        public GameObject houseNormal;
        public GameObject houseEmpty;
        public DemoActor mom, mihee;
        public DemoMonster monster;
        public Transform eye;
        public GameObject pizzaClosed, pizzaOpen;
        [Tooltip("거실 동쪽 큰 창 — 눈이 나타나면 유리(첫 번째 재질)를 투명하게")] public Renderer eyeWindow;
        public Material clearMaterial;
        public GameObject phonePanel;
        public TMP_Text phoneText, overText;
        public Color ambientNormal, ambientEmpty, skyEmpty;

        public FrontStage Front { get; private set; }

        bool phoneOpen, phoneDone, doneB, seenStudy, seenGuest;
        int loopCount;
        float gaze;
        Material glass0;

        const float Y1 = -3.6f;   // 1층 바닥 높이
        static Vector3 M(float x, float y, float z) => new Vector3(x, y, -z);
        static float Yaw(float a) => 180 - a * Mathf.Rad2Deg;
        static readonly int AmbientId = Shader.PropertyToID("_LiminalAmbient");

        // 목업 LINES
        static readonly string[] LGreet = { "엄마|소희 일어났니? 잘 잤어?", "미희|늦잠꾸러기~ 좋은 아침.", "소희|…응. 좋은 아침.", "엄마|아빠는 벌써 출근하셨어. 엄마는 백화점 좀 다녀올게. 세일 마지막 날이거든.", "미희|나도 약속 있어서 나가. 점심은 알아서 챙겨 먹어, 소희야.", "소희|응. 잘 다녀와." };
        static readonly string[] LQuiet = { "소희|…조용하다.", "소희|아, 배고파. 아침도 못 먹었네.", "소희|…피자나 시킬까." };
        static readonly string[] LBell = { "소희|어? 벌써 왔나 봐. 빠르다~" };
        static readonly string[] LPizza = { "|문 앞에 피자 상자가 놓여 있다. 배달원은 보이지 않는다.", "소희|…잘 먹겠습니다~" };
        static readonly string[] LAte = { "|(소희는 피자를 맛있게 먹었다.)" };
        static readonly string[] LFull = { "소희|하아… 배부르다." };
        static readonly string[] LBeep = { "소희|…뭐야, 이 소리.", "|삐— 삐— 삐—", "소희|머리가… 아파…", "소희|뭐가… 뭐였지. 방금… 뭘 하고 있었더라." };
        static readonly string[] LEye = { "소희|……눈?", "|창밖. 거대한 눈이 소희를 보고 있다.", "소희|보지 마… 나를… 보지 마…", "소희|나가야 해. 여기서… 나가야 해." };
        static readonly string[] LLocked = { "소희|…잠겼어? 왜…", "|문이 열리지 않는다." };
        static readonly string[] LMonster = { "소희|……뭐야.", "|무언가가 소희를 따라온다.", "소희|뭐야, 저거… 뭐야…!" };
        static readonly string[] LBedroom = { "소희|하아… 하아…", "소희|……내 방… 맞는데.", "|침대도, 옷장도, 창문도 없다. 누런 벽지와 윙윙거리는 형광등뿐.", "소희|뭐야… 다 어디 갔어…" };
        static readonly string[] LGrid = { "소희|……", "|끝이 보이지 않는다. 바닥도 하늘도 선으로만 그려진 세계.", "소희|뭐야… 이게 뭐야…", "소희|…돌아가자. 안으로." };
        static readonly string[] LBack = { "|문이 닫힌다. 더는 열리지 않는다." };
        static readonly string[] LAlone = { "소희|…엄마? 아빠? 언니…?", "|대답이 없다. 집 안이 너무 조용하다.", "소희|…문을 다 열어 보자. 어딘가엔 있을 거야." };
        static readonly string[] LLoopA = { "소희|…또 복도야.", "소희|문을 열어도 또 여기야. 끝이 없어." };
        static readonly string[] LDoorB = { "소희|…!!" };
        static readonly string[] LStudy = { "소희|여기도… 아무도 없어." };
        static readonly string[] LGuest = { "소희|…빈방이야." };

        // ---------------- 처음 상태 ----------------

        /// <summary>어느 방에서 시작하든 집의 것들을 처음 상태로.</summary>
        void FrontReset()
        {
            phoneOpen = phoneDone = doneB = seenStudy = seenGuest = false; loopCount = 0; gaze = 0;
            if (phonePanel) phonePanel.SetActive(false);
            if (overText) overText.gameObject.SetActive(false);
            SetEmpty(false);
            if (mom) mom.Hide(); if (mihee) mihee.Hide();
            if (monster) monster.Off();
            ShowEye(false);
            if (pizzaClosed) pizzaClosed.SetActive(false); if (pizzaOpen) pizzaOpen.SetActive(false);
            if (tone) { tone.warp = 0; tone.tintAmount = 0; }
            if (sfx) { sfx.Beep(0); sfx.Birds(0); }
            Lock("front", "|현관문. 지금은 나갈 일이 없다."); Lock("hallA", "|잠겨 있다."); Lock("hallB", "|잠겨 있다.");
        }

        void BeginHouse()
        {
            Front = FrontStage.Wake; if (sfx) sfx.Birds(0.45f);
            if (mom) mom.Place(M(10.4f, Y1, -9.6f), M(14.5f, Y1, -6.8f));
            if (mihee) mihee.Place(M(8.7f, Y1, -4.7f), M(9.8f, Y1, -6.3f));
            StartCoroutine(Room(DemoStage.House, world.houseStart, world.houseYaw, null, null, "방을 둘러보고 거실로 내려가자"));
        }

        void Lock(string door, string line) { var d = world.Door(door); if (d != null) { d.locked = true; d.lockedLines = new[] { line }; } }
        void Unlock(string door) { var d = world.Door(door); if (d != null) { d.locked = false; d.lockedLines = new string[0]; } }
        void DoorSet(string door, float target, bool snap = false) { var d = world.Door(door); if (d != null) { d.target = target; if (snap) d.open = target; } }

        /// <summary>평소의 집 ↔ 텅 빈 집 (누런 벽지, 가구 없음, 현관 밖은 선으로 그린 세계).</summary>
        void SetEmpty(bool on)
        {
            if (houseNormal) houseNormal.SetActive(!on);
            if (houseEmpty) houseEmpty.SetActive(on);
            world.emptyHouse = on;
            Shader.SetGlobalColor(AmbientId, on ? ambientEmpty : ambientNormal);
            if (Stage == DemoStage.House) rig.GetComponent<UnityEngine.Camera>().backgroundColor = on ? skyEmpty : world.houseSky;
        }

        void ShowEye(bool on)
        {
            if (eye) eye.gameObject.SetActive(on);
            if (eyeWindow && clearMaterial)
            {
                var ms = eyeWindow.sharedMaterials;
                if (glass0 == null) glass0 = ms[0];
                ms[0] = on ? clearMaterial : glass0; eyeWindow.sharedMaterials = ms;
            }
        }

        // ---------------- 매 프레임: 단계가 넘어가는 조건 ----------------

        void FrontUpdate(bool free)
        {
            if (Stage != DemoStage.House) return;
            Vector3 p = player.transform.position; float mz = -p.z;   // mz = 목업의 z

            // 창밖의 눈이 보고 있는 동안 (거실 동쪽): 두통이 심해짐
            bool gazed = eye && eye.gameObject.activeSelf && p.y < -3 && p.x > 11 && p.x < 20.2f && mz > -12 && mz < -1;
            gaze += ((gazed ? 1 : 0) - gaze) * Mathf.Min(1, Time.deltaTime * 1.5f);
            if (eye && eye.gameObject.activeSelf) eye.LookAt(p + Vector3.up * 1.2f);
            if (tone && (Front == FrontStage.Avoid || Front == FrontStage.Chase))
            {
                tone.warp = 0.3f + 0.35f * gaze;
                tone.tintAmount = Mathf.Clamp01(0.22f + gaze * (0.5f + 0.5f * Mathf.Sin(Time.time * 5)) * 0.35f);
                if (sfx) sfx.Beep(0.2f + 0.35f * gaze);
            }
            if (!free || hiding != null) return;
            if (monster && monster.gameObject.activeSelf) monster.Step(Time.deltaTime);

            switch (Front)
            {
                case FrontStage.Wake:
                    if (p.y < -3 && p.x >= 6 && p.x <= 20.2f && mz >= -12 && mz <= -0.9f) StartCoroutine(StGreet());
                    break;
                case FrontStage.Chase:
                    if (monster && monster.Caught(player.transform.position)) StartCoroutine(CaughtAndBack());
                    break;
                case FrontStage.Backrooms:
                    if (p.x > 20.3f) StartCoroutine(StGrid());   // 현관문 밖으로 한 걸음 → 암전 → 선으로 그린 세계
                    break;
                case FrontStage.Grid:
                    if (p.x < 21.0f) StartCoroutine(StAlone());  // 문 쪽으로 돌아오면 → 암전 → 거실 안
                    break;
                case FrontStage.Search:
                    if (monster && monster.Caught(player.transform.position)) { StartCoroutine(CaughtAndBack()); break; }
                    string zone = rig.Zone != null ? rig.Zone.name : "";
                    if (p.y > -0.5f && p.x > 5.9f && p.x < 7.1f && mz > 2.3f) StartCoroutine(EvLoopA());
                    else if (zone.StartsWith("식당") && mz > -18.2f && mz < -12.3f) StartCoroutine(StFlesh());   // 문이 이미 열려 있어 그냥 들어온 경우
                    else if (zone.StartsWith("서재") && !seenStudy) { seenStudy = true; Say(LStudy); }
                    else if (zone.StartsWith("손님방") && !seenGuest) { seenGuest = true; Say(LGuest); }
                    break;
            }
        }

        /// <summary>조사 자리를 이야기가 가로채는 경우 (참이면 기본 동작 안 함).</summary>
        bool FrontInteract(Spot s)
        {
            switch (s.id)
            {
                case "door_front":
                    if (Front == FrontStage.Deliver) { StartCoroutine(StDeliver()); return true; }
                    if (Front == FrontStage.Avoid) { StartCoroutine(StLocked()); return true; }
                    return false;
                case "door_hallB":
                    if (Front == FrontStage.Search && !doneB) { StartCoroutine(EvDoorB()); return true; }
                    return false;
                case "door_bedroom":
                    if (Front == FrontStage.Chase) { StartCoroutine(StBackrooms()); return true; }   // 쫓기다 방문을 여는 순간 암전 → 텅 빈 방
                    return false;
                case "door_dining":
                    if (Front == FrontStage.Search) { StartCoroutine(StFlesh()); return true; }       // 식당 문을 여는 순간 암전 → 살덩이 방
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

        // ---------------- 단계별 연출 ----------------

        // 거실에 내려오면: 엄마·미희와 인사 → 둘이 현관으로 나감 → 혼자 남음 → 피자 주문
        IEnumerator StGreet()
        {
            Busy = true; Front = FrontStage.Greet; SetGoal("");
            Cam(7.2f, Y1 + 2.4f, -1.9f, 12.5f, Y1 + 0.7f, -7.6f, 56);   // 북서쪽 위에서 세 사람을 한 화면에
            mom.Face(player.transform.position); mihee.Face(player.transform.position);
            yield return SoheeWalk(1.5f, M(13.2f, Y1, -7));
            player.Face(M(10.4f, Y1, -8.2f)); mom.Face(player.transform.position); mihee.Face(player.transform.position);
            yield return SayAndWait(LGreet);
            Cam(12.8f, Y1 + 2.3f, -10.5f, 19.7f, Y1 + 1.1f, -6.4f, 52);  // 남서쪽에서 현관문을 봄
            mom.Walk(1.6f, M(17.4f, Y1, -6.9f), M(19.2f, Y1, -6.5f), M(22.8f, Y1, -6.5f));
            yield return Wait(0.8f);
            mihee.Walk(1.65f, M(16.6f, Y1, -6.2f), M(19.2f, Y1, -6.5f), M(22.8f, Y1, -6.5f));
            while (mom.Walking || mihee.Walking)
            {
                if (mom.transform.position.x > 17.7f && world.Door("front").target <= 0) { DoorSet("front", 1); if (sfx) sfx.Door(); }
                yield return null;
            }
            mom.Hide(); mihee.Hide();
            yield return Wait(0.5f);
            DoorSet("front", 0); if (sfx) sfx.Slam();
            yield return Wait(0.9f);
            CamBack();
            yield return SayAndWait(LQuiet);
            Front = FrontStage.Order; SetGoal("피자를 주문하자 (E)");
            phoneOpen = true; phoneDone = false;
            if (phonePanel) { phonePanel.SetActive(true); phoneText.text = "<size=70%>배달 앱</size>\n\n페퍼로니 피자 (L)\n<size=80%>19,900원</size>\n\n<color=#f2c773>[E] 주문하기</color>"; }
            Busy = false;
        }

        void PhoneOrder()
        {
            if (phoneDone) return;
            phoneDone = true; if (sfx) sfx.Click();
            if (phoneText) phoneText.text = "\n\n주문 완료!\n\n<size=80%>곧 도착합니다</size>";
            StartCoroutine(AfterOrder());
        }

        IEnumerator AfterOrder()
        {
            Busy = true;
            yield return Wait(1.3f);
            phoneOpen = false; if (phonePanel) phonePanel.SetActive(false); SetGoal("");
            yield return Wait(0.5f);
            if (sfx) sfx.Bell();   // 초인종
            yield return Wait(1.1f);
            yield return SayAndWait(LBell);
            Front = FrontStage.Deliver; SetGoal("현관문에서 피자를 받자");
            Busy = false;
        }

        // 현관문: 피자 상자만 놓여 있음 → 먹음 → 두통과 삐 소리 → 창밖의 눈
        IEnumerator StDeliver()
        {
            Busy = true; SetGoal("");
            Cam(15.2f, Y1 + 2.3f, -3.4f, 19.8f, Y1 + 0.9f, -6.6f, 50);
            DoorSet("front", 1); if (sfx) sfx.Door();
            pizzaClosed.transform.position = M(21.2f, Y1 + 0.02f, -6.5f); pizzaClosed.SetActive(true);
            player.transform.rotation = Quaternion.Euler(0, Yaw(Mathf.PI / 2), 0);
            yield return Wait(1.3f);
            yield return SayAndWait(LPizza);
            yield return Fade(0, 1, 0.6f);
            DoorSet("front", 0, true); pizzaClosed.SetActive(false);
            yield return SayAndWait(LAte);
            Put(10.6f, Y1, -6.5f, Mathf.PI / 2); CamBack();
            pizzaOpen.transform.position = M(9.8f, Y1 + 0.46f, -6.5f); pizzaOpen.SetActive(true);
            yield return Fade(1, 0, 0.8f);
            yield return SayAndWait(LFull);
            yield return Wait(1.2f);

            // 두통
            Front = FrontStage.Eat; if (sfx) sfx.Beep(0.35f);
            for (float t = 0; t < 2.6f; t += Time.deltaTime) { float k = t / 2.6f; tone.warp = k * 0.55f; tone.tintAmount = k * 0.22f; yield return null; }
            yield return SayAndWait(LBeep);
            yield return Wait(0.8f);

            // 창밖의 눈
            Front = FrontStage.Eye;
            ShowEye(true);
            yield return SoheeWalk(1.4f, M(10.6f, Y1, -9.0f), M(16.4f, Y1, -8.8f));   // 소파 남쪽으로 돌아서 창 앞으로
            player.transform.rotation = Quaternion.Euler(0, Yaw(Mathf.PI / 2), 0);
            Cam(13.6f, Y1 + 1.4f, -8.3f, 20, Y1 + 2.2f, -8.8f, 42);                   // 낮은 구도: 눈이 창 가운데
            yield return Wait(1.6f);
            yield return SayAndWait(LEye);
            CamBack();
            Put(16.8f, Y1, -7.8f, Mathf.Atan2(20 - 16.8f, -6.5f + 7.8f)); rig.Refresh();
            Front = FrontStage.Avoid; SetGoal("눈을 피해 밖으로 나가자 — 현관문");
            Busy = false;
        }

        // 현관문이 잠겨 있다 → 괴물이 나타남 → 추격 (2층 내 방으로)
        IEnumerator StLocked()
        {
            Busy = true;
            yield return SayAndWait(LLocked);
            Front = FrontStage.Chase;
            DoorSet("bedroom", 0);
            if (sfx) { sfx.Roar(); sfx.Birds(0); }   // 이때부터 새소리 끔
            monster.Appear(M(18.6f, Y1, -2.6f), player.transform.position);          // 현관 북쪽 구석에서 나옴 (동선을 안 막게)
            monster.checkpoint = M(16, Y1, -6.5f); monster.checkpointYaw = Yaw(-Mathf.PI / 2); monster.persist = true;
            Cam(15.2f, Y1 + 2.1f, -10.2f, 19.3f, Y1 + 0.7f, -4.6f, 60);
            player.Face(monster.transform.position);
            yield return Wait(1.4f);
            yield return SayAndWait(LMonster);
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

        // 쫓기다 방문을 여는 순간: 암전 → 텅 빈 방
        IEnumerator StBackrooms()
        {
            Busy = true; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            if (sfx) { sfx.Slam(); sfx.Beep(0); }
            monster.Off(); ShowEye(false); tone.warp = 0; tone.tintAmount = 0;
            Front = FrontStage.Backrooms;
            SetEmpty(true);
            DoorSet("bedroom", 0, true);
            Put(2.9f, 0, 1.1f, -Mathf.PI / 2); rig.Refresh();
            yield return Wait(0.5f);
            yield return Fade(1, 0, 1.0f);
            yield return Wait(0.4f);
            yield return SayAndWait(LBedroom);
            Unlock("front");
            SetGoal("집을 둘러보고 현관으로 나가자");
            Busy = false;
        }

        // 현관 밖: 선으로만 그려진 세계
        IEnumerator StGrid()
        {
            Busy = true; Front = FrontStage.Grid; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            Put(24, Y1, -6.5f, Mathf.PI / 2); rig.Refresh();
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = Color.black;   // 선으로 그린 세계의 바탕은 순수 검정
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.6f);
            yield return Wait(0.4f);
            yield return SayAndWait(LGrid);
            SetGoal("문 안으로 돌아가자");
            Busy = false;
        }

        // 돌아오면 거실, 문은 닫히고 아무도 없음
        IEnumerator StAlone()
        {
            Busy = true; SetGoal("");
            yield return Fade(0, 1, 0.35f);
            Put(19.0f, Y1, -6.5f, -Mathf.PI / 2); rig.Refresh();
            DoorSet("front", 0, true); Lock("front", "|더는 열리지 않는다.");
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = skyEmpty;
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.6f);
            yield return Wait(0.3f);
            if (sfx) sfx.Slam();
            yield return SayAndWait(LBack);
            yield return Wait(0.4f);
            yield return SayAndWait(LAlone);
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
            Put(4.7f, 0, 1.0f, Mathf.PI / 2); rig.Refresh();
            yield return Wait(0.3f);
            yield return Fade(1, 0, 0.5f);
            if (loopCount++ == 0) yield return SayAndWait(LLoopA);
            Busy = false;
        }

        // 복도 문 B: 문 너머에서 괴물이 나타남
        IEnumerator EvDoorB()
        {
            Busy = true; doneB = true;
            DoorSet("hallB", 1); if (sfx) sfx.Door();
            Put(9.5f, 0, 0.8f, 0);
            yield return Wait(0.7f);
            monster.Appear(M(9.5f, 0, 2.5f), player.transform.position);
            if (sfx) sfx.Roar();
            monster.checkpoint = M(4.9f, 0, 1); monster.checkpointYaw = Yaw(Mathf.PI / 2); monster.persist = false; monster.lose = 9;
            yield return SayAndWait(LDoorB);
            DoorSet("hallB", 0); Lock("hallB", "|닫혀서 열리지 않는다.");
            monster.Chase(1.1f);
            Busy = false;
        }

        // 식당 문을 여는 순간 암전 → 살덩이 방 (뒷부분으로 넘어감)
        IEnumerator StFlesh()
        {
            Busy = true; SetGoal("");
            DoorSet("dining", 1); if (sfx) sfx.Door();
            yield return Fade(0, 1, 0.5f);
            Begin(DemoStage.Flesh);
        }
    }
}

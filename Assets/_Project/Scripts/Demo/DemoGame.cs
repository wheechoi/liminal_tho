using System;
using System.Collections;
using Liminal.Rendering;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Liminal.Demo
{
    public enum DemoStage { House, Flesh, Brick, Hotel, Stairs, End }

    /// <summary>
    /// 데모 뒷부분의 진행 (목업의 단계 12~16): 살덩이 방 → (입) → 벽돌 복도 → 흑백 호텔(장기 3개 되찾기) → 어둠 속 계단 → 끊긴 끝에서 떨어짐 → 눈뜸.
    /// [E] 조사(문·장기·숨는 곳), 대사창, 목표 글자, 암전을 여기서 다룬다. 대사는 목업의 LINES와 같다.
    /// 집(House)은 아직 자유롭게 돌아다니기만 된다 (앞부분 이야기 단계 1~11은 다음 작업).
    /// 시험용: 숫자 키 1 = 집, 2 = 살덩이 방, 3 = 벽돌 복도, 4 = 흑백 호텔, 5 = 계단에서 바로 시작.
    /// </summary>
    public partial class DemoGame : MonoBehaviour
    {
        public DemoWorld world;
        public DemoPlayer player;
        public DemoCamera rig;
        public ScreenTone tone;
        public DemoAudio sfx;
        public InputActionReference interact;
        public DemoStage startStage = DemoStage.House;
        [Tooltip("단계 순서대로(집·살덩이 방·벽돌 복도·흑백 호텔·계단·연구소) — 지금 있는 방만 켠다 (어둠 속에서 옆방이 비쳐 보이지 않게)")] public GameObject[] rooms;

        [Header("화면 글자")]
        public TMP_Text prompt;
        public TMP_Text goal, toast, place, endCard;
        public GameObject linePanel;
        public TMP_Text lineName, lineText;
        public Image fade;

        public DemoStage Stage { get; private set; }
        public int Organs { get; private set; }
        public bool Busy { get; private set; }

        Spot hiding;
        string[] lines; int lineAt = -1;
        float toastLeft;

        // 목업 LINES (이름|대사, 이름이 없으면 지문)
        static readonly string[] LFlesh = { "소희|으…", "|벽이 숨을 쉰다. 천장에서 무언가가 뚝, 뚝 떨어진다. 벽의 눈이 소희를 따라 구른다.", "소희|…저 입. 저기밖에 길이 없어." };
        static readonly string[] LBrick = { "|벽돌. 창. 벽돌. 창. 똑같은 것이 끝없이 반복된다.", "소희|…누가 만들다 만 것 같아." };
        static readonly string[] LHotel = { "|색이 없다. 전부 흑백이다.", "소희|…배가 이상해. 텅 빈 것 같아.", "|무언가를 잃어버렸다. 되찾아야 한다." };
        static readonly string[] LHotelLocked = { "|잠겨 있다. 문에 구멍이 세 개 뚫려 있다. 무언가를 끼워야 할 것 같다." };
        static readonly string[] LHotelOpen = { "|되찾은 것들이 구멍에 꼭 맞는다. 문이 숨을 쉬듯 열린다." };
        static readonly string[] LStairs = { "|어둠. 계단뿐이다. 멀리서 삐— 삐— 소리가 들린다.", "소희|…올라가야 해." };
        static readonly string[] LWake1 = { "|삐— 삐— 삐—" };
        static readonly string[] LWake2 = { "|차갑다. 기계 소리. 유리 뚜껑 너머로 낯선 천장이 보인다.", "소희|……여긴…" };

        [Tooltip("계단이 끊기는 곳 (이 z를 넘으면 떨어짐)")] public float fallZ = 52.04f;

        void OnEnable() { if (interact != null) interact.action.Enable(); }

        void Start()
        {
            if (linePanel) linePanel.SetActive(false);
            if (endCard) endCard.gameObject.SetActive(false);
            SetText(prompt, ""); SetText(toast, ""); SetGoal("");
            Begin(startStage);
        }

        void Begin(DemoStage s)
        {
            StopAllCoroutines();
            CloseLines(); Organs = 0; hiding = null; player.Show(true);
            if (tone) tone.warp = 0;
            if (endCard) endCard.gameObject.SetActive(false);
            rig.ClearOverride(); world.ResetDoors(); FrontReset();
            foreach (var sp in world.spots)
            {
                sp.on = sp.kind != SpotKind.Door;
                if (sp.obj) sp.obj.SetActive(true);
                if (sp.kind == SpotKind.Hide) sp.prompt = "[E] 숨기";
            }
            switch (s)
            {
                case DemoStage.House: BeginHouse(); break;
                case DemoStage.Flesh: StartCoroutine(Room(s, new Vector3(67, 0, 32.8f), 180, LFlesh, "mouth", "저 입으로 가자")); break;
                case DemoStage.Brick: StartCoroutine(Room(s, new Vector3(140, 0, 3.2f), 0, LBrick, "brick_exit", "복도 끝까지 가자")); break;
                case DemoStage.Hotel: StartCoroutine(Room(s, new Vector3(120, 0, 3.5f), 0, LHotel, "hotel_exit", "떼인 것들을 되찾자 (0/3)")); break;
                case DemoStage.Stairs: StartCoroutine(Room(s, new Vector3(160, 0, 2.6f), 0, LStairs, null, "올라가자")); break;
            }
        }

        void Update()
        {
            var kb = Keyboard.current;
            if (kb != null)
            {
                if (kb.digit1Key.wasPressedThisFrame) Begin(DemoStage.House);
                else if (kb.digit2Key.wasPressedThisFrame) Begin(DemoStage.Flesh);
                else if (kb.digit3Key.wasPressedThisFrame) Begin(DemoStage.Brick);
                else if (kb.digit4Key.wasPressedThisFrame) Begin(DemoStage.Hotel);
                else if (kb.digit5Key.wasPressedThisFrame) Begin(DemoStage.Stairs);
            }

            if (toastLeft > 0 && (toastLeft -= Time.deltaTime) <= 0) SetText(toast, "");
            if (place && rig && rig.Zone != null) place.text = rig.Zone.label;

            bool e = interact != null && interact.action.WasPressedThisFrame();
            if (e) Interact();

            bool free = !Busy && lineAt < 0 && !phoneOpen;
            player.control = free && hiding == null;
            if (hiding != null) player.transform.position = hiding.inside;
            var near = free ? (hiding ?? world.NearestSpot(player.transform.position)) : null;
            SetText(prompt, near != null ? near.prompt : "");

            FrontUpdate(free);

            // 끊긴 계단 끝을 넘어가면 떨어짐 → 눈뜸
            if (Stage == DemoStage.Stairs && !Busy && player.transform.position.z > fallZ) StartCoroutine(Wake());
        }

        /// <summary>[E]: 대사 넘기기 → 숨은 곳에서 나오기 → 가까운 자리 조사.</summary>
        public void Interact()
        {
            if (Stage == DemoStage.End && !Busy) { Begin(startStage); return; }   // 끝 화면에서 [E] = 처음부터
            if (lineAt >= 0) { NextLine(); return; }
            if (phoneOpen) { PhoneOrder(); return; }
            if (Busy) return;
            if (hiding != null)
            {
                hiding.prompt = "[E] 숨기"; player.Show(true);
                player.Warp(hiding.pos, player.transform.eulerAngles.y); hiding = null;
                return;
            }
            var s = world.NearestSpot(player.transform.position);
            if (s == null) return;
            if (Stage == DemoStage.House && FrontInteract(s)) return;   // 이야기가 가로채는 문 (피자 받기·잠긴 현관·방문 → 텅 빈 방 …)
            switch (s.kind)
            {
                case SpotKind.Organ:   // 장기 줍기 (나중에: 주울 때마다 괴물이 빨라지고 똑똑해짐)
                    s.on = false; if (s.obj) s.obj.SetActive(false); Organs++; if (sfx) sfx.Click();
                    Toast($"{s.label} 되찾음 ({Organs}/3)");
                    if (Stage == DemoStage.Hotel) SetGoal(Organs < 3 ? $"떼인 것들을 되찾자 ({Organs}/3)" : "복도 끝의 문으로 가자");
                    break;
                case SpotKind.Inspect:
                    if (s.lines != null && s.lines.Length > 0) Say(s.lines);
                    break;
                case SpotKind.HouseDoor:
                    var hd = world.doors[s.door];
                    if (hd.locked) { if (hd.lockedLines != null && hd.lockedLines.Length > 0) Say(hd.lockedLines); }
                    else { if (sfx) sfx.Door(); hd.target = hd.target > 0 ? 0 : 1; s.prompt = hd.target > 0 ? "[E] 문 닫기" : "[E] 문 열기"; }
                    break;
                case SpotKind.Hide:
                    hiding = s; s.prompt = "[E] 나오기"; player.Show(false);
                    break;
                case SpotKind.Door:
                    if (s.id == "mouth") { s.on = false; Begin(DemoStage.Brick); }
                    else if (s.id == "brick_exit") { s.on = false; Begin(DemoStage.Hotel); }
                    else if (s.id == "hotel_exit")
                    {
                        if (Organs < 3) Say(LHotelLocked);   // 장기 3개를 다 되찾아야 열림
                        else { s.on = false; StartCoroutine(OpenHotelDoor()); }
                    }
                    break;
            }
        }

        IEnumerator OpenHotelDoor()
        {
            Busy = true; SetGoal("");
            yield return SayAndWait(LHotelOpen);
            StartCoroutine(Room(DemoStage.Stairs, new Vector3(160, 0, 2.6f), 0, LStairs, null, "올라가자"));
        }

        // 암전 → 다음 방 → 밝아짐 → 대사 → 목표
        IEnumerator Room(DemoStage s, Vector3 pos, float yaw, string[] say, string doorId, string goalText)
        {
            Busy = true; SetGoal("");
            yield return Fade(fade ? fade.color.a : 0, 1, 0.6f);
            Stage = s;
            ShowRoom((int)s);
            if (sfx) sfx.Beep(s == DemoStage.Stairs ? 0.12f : 0);   // 계단: 멀리서 삐— 소리
            rig.GetComponent<UnityEngine.Camera>().backgroundColor = s == DemoStage.House ? world.houseSky : Color.black;
            player.Warp(pos, yaw); rig.Refresh();
            yield return new WaitForSeconds(0.4f);
            yield return Fade(1, 0, 0.9f);
            yield return new WaitForSeconds(0.5f);
            yield return SayAndWait(say);
            if (doorId != null) { var d = world.spots.Find(x => x.id == doorId); if (d != null) d.on = true; }
            SetGoal(goalText);
            Busy = false;
        }

        void ShowRoom(int n) { for (int i = 0; i < rooms.Length; i++) if (rooms[i]) rooms[i].SetActive(i == n); }

        // 끊긴 계단에서 떨어짐: 암전, 화면이 일렁임 → 연구소 인큐베이터에서 눈을 뜸 → 끝 화면
        IEnumerator Wake()
        {
            Busy = true; Stage = DemoStage.End; SetGoal("");
            Vector3 p0 = player.transform.position;
            for (float t = 0; t < 1.2f; t += Time.deltaTime)
            {
                float k = t / 1.2f;
                player.transform.position = p0 + Vector3.down * 12 * k * k;
                SetFade(k); if (tone) tone.warp = k * 0.8f; if (sfx) sfx.Beep(0.12f + 0.55f * k);   // 삐 소리가 커짐
                yield return null;
            }
            SetFade(1); player.Show(false);

            // 연구소: 인큐베이터에 누워 올려다보는 시점 (소희는 안 보임)
            ShowRoom(rooms.Length - 1);
            player.Warp(world.wakeRoom, 0);
            rig.SetOverride(world.wakePos, world.wakeLook, world.wakeFov);
            SetText(place, "");
            if (tone) tone.warp = 0.6f;
            yield return new WaitForSeconds(1.2f);
            yield return SayAndWait(LWake1);
            for (float t = 0; t < 1.6f; t += Time.deltaTime) { float k = t / 1.6f; SetFade(1 - 0.55f * k); if (tone) tone.warp = 0.6f - 0.2f * k; yield return null; }   // 눈꺼풀이 열렸다가
            yield return Fade(0.45f, 1, 0.5f);                                                                                                                         // 다시 감김
            for (float t = 0; t < 2.2f; t += Time.deltaTime) { float k = t / 2.2f; SetFade(1 - k); if (tone) tone.warp = 0.4f * (1 - k); if (sfx) sfx.Beep(0.67f - 0.45f * k); yield return null; }           // 눈을 뜸
            SetFade(0); if (tone) tone.warp = 0;
            yield return SayAndWait(LWake2);
            yield return new WaitForSeconds(1f);
            yield return Fade(0, 1, 1.4f);
            if (sfx) sfx.Beep(0);
            if (endCard) { endCard.text = "…눈을 떴다. (데모 끝)\n<size=60%>[E] 처음부터</size>"; endCard.gameObject.SetActive(true); }
            Busy = false;
        }

        // ---------------- 대사·글자 ----------------

        public void Say(string[] l) { lines = l; lineAt = -1; NextLine(); }

        IEnumerator SayAndWait(string[] l) { Say(l); while (lineAt >= 0) yield return null; }

        void NextLine()
        {
            if (lines == null || ++lineAt >= lines.Length) { CloseLines(); return; }
            int bar = lines[lineAt].IndexOf('|');
            string who = lines[lineAt].Substring(0, bar), text = lines[lineAt].Substring(bar + 1);
            if (linePanel) linePanel.SetActive(true);
            SetText(lineName, who);
            if (lineText) { lineText.text = text; lineText.fontStyle = who == "" ? FontStyles.Italic : FontStyles.Normal; }
        }

        void CloseLines() { lines = null; lineAt = -1; if (linePanel) linePanel.SetActive(false); }

        void Toast(string s) { SetText(toast, s); toastLeft = 1.8f; }
        void SetGoal(string s) => SetText(goal, s == "" ? "" : "» " + s);
        static void SetText(TMP_Text t, string s) { if (t && t.text != s) t.text = s; }

        void SetFade(float a) { if (fade) { var c = fade.color; c.a = a; fade.color = c; } }

        IEnumerator Fade(float from, float to, float sec)
        {
            for (float t = 0; t < sec; t += Time.deltaTime) { SetFade(Mathf.Lerp(from, to, t / sec)); yield return null; }
            SetFade(to);
        }
    }
}

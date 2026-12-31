using System;
using System.Collections;
using System.Collections.Generic;
using Febucci.TextAnimatorForUnity;
using Liminal.Rendering;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Liminal.Demo
{
    public enum DemoStage { House, Flesh, Brick, Hotel, Stairs, End }

    /// <summary>
    /// 데모 뒷부분의 진행: 살덩이 방 → (입) → 벽돌 복도(촉수 공격 피하기) → 흑백 호텔(괴물을 피해 장기 3개를 하나씩 접시에) → 다시 소희 방 (DemoGame.Front.cs의 새 결말).
    /// 예전 결말(어둠 속 계단 → 떨어짐 → 인큐베이터에서 눈뜸)은 코드에 남아 있고 숫자 키 5로만 볼 수 있다.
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
        [Tooltip("대사 글자를 타자 치듯 띄우고 흔드는 효과 (Text Animator)")] public TypewriterComponent typer;

        [Header("흑백 호텔·벽돌 복도")]
        public DemoHotelMonster hotelMonster;
        public DemoBrick brick;

        public DemoStage Stage { get; private set; }
        /// <summary>접시에 올린 장기 수.</summary>
        public int Organs => placed;
        public bool Busy { get; private set; }
        /// <summary>소희를 조작할 수 있는 동안 (연출·대사 중이 아님).</summary>
        public bool Free { get; private set; }

        int placed; [System.NonSerialized] Spot carry;   // 접시에 올린 수 · 지금 들고 있는 장기 (한 번에 하나)
        float statBase;           // 늘 깔리는 지지직 (깨진 집에서)
        readonly Dictionary<Spot, Vector3> organHome = new Dictionary<Spot, Vector3>();

        [System.NonSerialized] Spot hiding;
        string[] lines; int lineAt = -1;
        float toastLeft;

        // 목업 LINES (이름|대사, 이름이 없으면 지문)
        static readonly string[] LFlesh = { "소희|으…", "|벽이 숨을 쉰다. 천장에서 무언가가 뚝, 뚝 떨어진다. 벽의 눈이 소희를 따라 구른다.", "소희|…저 입. 저기밖에 길이 없어." };
        static readonly string[] LBrick = { "|벽돌. 창. 벽돌. 창. 똑같은 것이 끝없이 반복된다.", "|창밖은 검붉다. 구름이 미친 듯이 흘러가고, 무언가 거대한 것이 벽을 감싸고 꿈틀거린다." };   // 촉수 규칙은 말 대신 보여 준다 (Room의 BrickShow)
        static readonly string[] LBrickCaught = { "|<shake>…무언가가 몸을 휘감았다.</shake> 정신을 차리니 다시 복도 입구다." };
        static readonly string[] LHotel = { "|색이 없다. 전부 흑백이다.", "소희|…배가 이상해. 텅 빈 것 같아.", "|무언가를 잃어버렸다. 되찾아야 한다." };
        static readonly string[] LHotelLocked = { "|잠겨 있다. 문 옆 탁자에 빈 접시가 놓여 있다.", "|떼인 것들을 전부 저기에 올려놓아야 열릴 것 같다." };
        static readonly string[] LHotelOpen = { "|접시 세 개가 다 찼다. 문이 숨을 쉬듯 열린다." };
        static readonly string[] LHotelTray = { "|흰 접시가 세 개. 떼인 것을 찾아 하나씩 올려놓자." };
        static readonly string[] LHotelFull = { "|접시 세 개가 다 찼다." };
        static readonly string[] LHotelHands = { "|두 손이 꽉 찼다. 이것부터 접시에 올려놓아야 한다." };
        static readonly string[] LHotelCaught = { "|<shake>…붙잡혔다.</shake> 정신을 차리니 다시 복도 입구다." };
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
            foreach (var sp in world.spots) if (sp.kind == SpotKind.Organ && sp.obj) organHome[sp] = sp.obj.transform.position;
            Begin(startStage);
        }

        void Begin(DemoStage s)
        {
            StopAllCoroutines();
            CloseLines(); placed = 0; carry = null; hiding = null; player.Show(true);
            if (tone) { tone.warp = 0; tone.stat = 0; tone.dark = 0; }
            if (sfx) sfx.Static(0);
            if (brick) brick.Clear();
            if (hotelMonster) hotelMonster.Off();   // 2026-12-31: 호텔에서도 장기를 하나 줍기 전에는 괴물이 없다 (첫 장기를 집을 때 Home)
            if (endCard) endCard.gameObject.SetActive(false);
            rig.ClearOverride(); world.ResetDoors(); FrontReset();
            foreach (var sp in world.spots)
            {
                if (sp.kind != SpotKind.Talk) sp.on = sp.kind != SpotKind.Door;   // 이야기 자리(Talk)는 FrontReset이 정한 대로
                if (sp.obj) { sp.obj.SetActive(true); if (organHome.TryGetValue(sp, out var home)) sp.obj.transform.position = home; }
                if (sp.kind == SpotKind.Hide) sp.prompt = "[E] 숨기";
            }
            switch (s)
            {
                case DemoStage.House: BeginHouse(); break;
                case DemoStage.Flesh: StartCoroutine(Room(s, new Vector3(67, 0, 15.3f), 180, LFlesh, "mouth", "저 입으로 가자")); break;
                case DemoStage.Brick: StartCoroutine(Room(s, new Vector3(230, 0, 3.2f), 0, LBrick, "brick_exit", "복도 끝까지 가자")); break;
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
            Free = free && hiding == null;
            player.control = free && hiding == null;
            if (hiding != null) player.transform.position = hiding.inside;
            var near = free ? (hiding ?? world.NearestSpot(player.transform.position)) : null;
            SetText(prompt, near != null ? near.prompt : "");

            FrontUpdate(free);
            HotelUpdate(free);

            // 끊긴 계단 끝을 넘어가면 떨어짐 → 눈뜸
            if (Stage == DemoStage.Stairs && !Busy && player.transform.position.z > fallZ) StartCoroutine(Wake());
        }

        /// <summary>[E]: 대사 넘기기 → 숨은 곳에서 나오기 → 가까운 자리 조사.</summary>
        public void Interact()
        {
            if (Stage == DemoStage.End && !Busy) { Begin(startStage); return; }   // 끝 화면에서 [E] = 처음부터
            if (lineAt >= 0) { if (typer && typer.IsShowingText) typer.SkipTypewriter(); else NextLine(); return; }   // 글자가 나오는 중이면 한 번에 다 띄우고, 다 나왔으면 다음 줄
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
                case SpotKind.Organ:   // 장기는 한 번에 하나만 들 수 있다 — 접시에 올려놓아야 다음 것을 주울 수 있음
                    if (carry != null) { Say(LHotelHands); break; }
                    if (hotelMonster && !hotelMonster.isActiveAndEnabled) hotelMonster.Spawn(player.transform.position);   // 첫 장기: 이때부터 괴물이 나타남 (이 구역의 먼 쪽 끝에서)
                    s.on = false; carry = s; if (sfx) sfx.Click();
                    Toast($"{s.label}을 집었다"); HotelGoal();
                    break;
                case SpotKind.Tray:    // 나가는 문 옆 접시: 들고 있는 장기를 올려놓는다
                    if (carry == null) { Say(placed < 3 ? LHotelTray : LHotelFull); break; }
                    if (carry.obj && placed < world.plates.Length) carry.obj.transform.position = organHome[carry] + (world.plates[placed] - carry.itemBase);
                    placed++; if (sfx) sfx.Click();
                    Toast($"{carry.label}을 접시에 올렸다 ({placed}/3)"); carry = null; HotelGoal();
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
                        if (placed < 3) Say(LHotelLocked);   // 장기 3개를 다 접시에 올려야 열림
                        else { s.on = false; StartCoroutine(StAgain(true)); }   // 호텔을 빠져나오면 다시 소희 방 (새 결말)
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
            if (s == DemoStage.Brick && brick)   // 벽돌 복도: 촉수 규칙을 말 대신 두 번 보여 준다 — 저 앞 바닥에 그림자가 지고 촉수가 내리꽂힘 (먼 곳 → 조금 가까운 곳. 목업 stBrick)
            {
                yield return new WaitForSeconds(0.4f); brick.Show(0.5f, 12.6f, 1.3f);
                yield return new WaitForSeconds(2.4f); brick.Show(-0.4f, 7.1f, 1.3f);
                yield return new WaitForSeconds(2.5f);
            }
            if (doorId != null) { var d = world.spots.Find(x => x.id == doorId); if (d != null) d.on = true; }
            SetGoal(goalText);
            Busy = false;
        }

        // ---------------- 흑백 호텔: 괴물·지지직·들고 있는 장기 / 벽돌 복도: 촉수에 닿음 ----------------

        void HotelGoal() { if (Stage == DemoStage.Hotel) SetGoal(carry != null ? $"접시에 올려놓자 — 복도 끝 문 옆 ({placed}/3)" : placed < 3 ? $"떼인 것들을 되찾자 ({placed}/3)" : "복도 끝의 문으로 가자"); }

        void HotelUpdate(bool free)
        {
            float near = 0; Vector3 p = player.transform.position;
            if (Stage == DemoStage.Hotel && hotelMonster && hotelMonster.isActiveAndEnabled)
            {
                if (free && hotelMonster.Step(Time.deltaTime, placed + (carry != null ? 1 : 0), p, hiding != null, hiding != null ? hiding.pos : p)) StartCoroutine(HotelCaught());
                if (!Busy) near = Mathf.Pow(hotelMonster.Near(p), 1.5f);
                if (carry != null && carry.obj) carry.obj.transform.position = organHome[carry] + (p + player.transform.forward * 0.3f + Vector3.up * 0.6f - carry.itemBase);   // 든 장기는 가슴 앞에
            }
            if (tone) { tone.stat += (Mathf.Max(near, statBase) - tone.stat) * Mathf.Min(1, Time.deltaTime * 5); if (sfx) sfx.Static(tone.stat); }   // 가까울수록 화면·소리가 지지직
        }

        // 붙잡힘 → 복도 입구로. 들고 있던 장기는 제자리로, 접시에 올린 것은 그대로
        IEnumerator HotelCaught()
        {
            Busy = true; if (sfx) sfx.Roar(); Lofelt.NiceVibrations.HapticPatterns.PlayPreset(Lofelt.NiceVibrations.HapticPatterns.PresetType.Failure);
            for (float t = 0; t < 0.5f; t += Time.deltaTime) { SetFade(t / 0.5f); if (tone) tone.stat = 1; yield return null; }
            SetFade(1);
            if (carry != null) { carry.on = true; if (carry.obj) carry.obj.transform.position = organHome[carry]; carry = null; }
            if (hiding != null) { hiding.prompt = "[E] 숨기"; hiding = null; player.Show(true); }
            player.Warp(new Vector3(120, 0, 3.5f), 0); rig.Refresh(); hotelMonster.Home(); if (placed == 0) hotelMonster.Off(); if (tone) tone.stat = 0;   // 아직 하나도 못 올렸으면 괴물도 다시 없어짐
            yield return new WaitForSeconds(0.5f);
            yield return Fade(1, 0, 0.7f);
            yield return SayAndWait(LHotelCaught);
            HotelGoal(); Busy = false;
        }

        /// <summary>벽돌 복도: 촉수가 곧 내리친다 (그림자가 드리움) / 내리침 / 닿음 — DemoBrick이 부른다.</summary>
        public void BrickWarn() { if (sfx) sfx.Click(); }
        public void BrickSlam() { if (sfx) sfx.Slam(); Lofelt.NiceVibrations.HapticPatterns.PlayPreset(Lofelt.NiceVibrations.HapticPatterns.PresetType.HeavyImpact); }
        public void BrickCaught() { if (!Busy) StartCoroutine(BrickCaughtCo()); }
        IEnumerator BrickCaughtCo()
        {
            Busy = true;
            for (float t = 0; t < 0.35f; t += Time.deltaTime) { SetFade(t / 0.35f); if (tone) tone.warp = 0.6f * t / 0.35f; yield return null; }
            SetFade(1); if (brick) brick.Clear();
            player.Warp(new Vector3(230, 0, 3.2f), 0); rig.Refresh(); if (tone) tone.warp = 0;
            yield return new WaitForSeconds(0.5f);
            yield return Fade(1, 0, 0.7f);
            yield return SayAndWait(LBrickCaught);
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
            var gb = System.Text.RegularExpressions.Regex.Match(text, @"^~([\d.]+)~");   // ~0.8~ = 깨진 글자의 비율 (깨진 엄마의 말): 글자를 깨뜨리고 흔든다
            if (gb.Success) text = "<shake>" + Garble(text.Substring(gb.Length), float.Parse(gb.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture)) + "</shake>";
            if (linePanel) linePanel.SetActive(true);
            SetText(lineName, who);
            if (lineText)
            {
                lineText.fontStyle = who == "" ? FontStyles.Italic : FontStyles.Normal;
                if (typer) typer.ShowText(text); else lineText.text = System.Text.RegularExpressions.Regex.Replace(text, "</?(shake|wiggle|wave)[^>]*>", "");   // 글자 효과 태그: <shake> 떨림 · <wiggle> 흔들림
            }
        }

        static string Garble(string t, float rate)
        {
            const string A = "▓▒░█▚▞◢◣ㅁㄹㅎㅃㅉ뷁쀍읋#&%@01xF"; var sb = new System.Text.StringBuilder(); var rng = new System.Random(t.Length * 31 + (int)(rate * 100));
            foreach (char c in t) sb.Append(c != ' ' && rng.NextDouble() < rate ? A[rng.Next(A.Length)] : c);
            return sb.ToString();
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

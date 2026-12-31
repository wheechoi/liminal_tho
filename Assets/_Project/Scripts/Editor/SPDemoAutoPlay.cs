using UnityEngine; using UnityEditor; using Liminal.Demo; using System.Text; using System.IO; using System.Linq;
namespace Liminal.Editor {
/// <summary>
/// 시험용 자동 플레이: 재생(▶) 중에 메뉴 Surplus Person > Auto Play Demo (test)를 누르면 데모를 처음부터 끝까지 스스로 진행시킨다
/// (소희를 다음 자리로 순간 이동시키고 E를 대신 누름). 기록과 화면 그림은 프로젝트의 Logs/SPAutoPlay/ 에 남는다 (유니티를 닫아도 남음). 걷는 느낌은 확인하지 못한다.
/// </summary>
public static class SPDemoAutoPlay {
  static readonly string Dir = Path.GetFullPath("Logs/SPAutoPlay") + Path.DirectorySeparatorChar;
  static DemoGame g; static double next, shotAt, t0, beat, prev, act; static int shot, step; static string last = ""; static bool caughtOnce, loopDone, doorBDone; static int organs;
  static void Log(string s){ File.AppendAllText(Dir + "log.txt", $"{EditorApplication.timeSinceStartup - t0:0.0} {s}\n"); }
  static void At(float x, float y, float z){ g.player.transform.position = new Vector3(x, y, z); g.rig.Refresh(); }
  [MenuItem("Surplus Person/Auto Play Demo (test)")] static void Menu() => Debug.Log("[SP] 자동 플레이: " + Run() + " → " + Dir);
  // 명령줄로 돌리기 (유니티를 직접 만지지 않고 확인할 때): Unity.exe -projectPath <폴더> -spAutoPlay
  //   → 데모 씬을 열고 재생 → 자동 플레이 → 끝나면 재생을 멈추고 유니티를 닫는다. 오류는 log.txt에 ERROR 줄로 남는다.
  static bool CmdLine => System.Environment.GetCommandLineArgs().Contains("-spAutoPlay");
  [InitializeOnLoadMethod] static void CommandLine(){
    if(!CmdLine) return;
    EditorApplication.playModeStateChanged += s => {
      if(s == PlayModeStateChange.EnteredPlayMode){ Application.logMessageReceived += OnLog; Run(); }
      if(s == PlayModeStateChange.EnteredEditMode && SessionState.GetBool("SPAuto.done", false)) EditorApplication.Exit(0);
    };
    EditorApplication.delayCall += () => {
      if(EditorApplication.isPlayingOrWillChangePlaymode || SessionState.GetBool("SPAuto.started", false)) return;
      SessionState.SetBool("SPAuto.started", true);
      UnityEditor.SceneManagement.EditorSceneManager.OpenScene("Assets/_Project/Scenes/SP_Demo_Rooms.unity"); EditorApplication.EnterPlaymode();
    };
  }
  static void OnLog(string msg, string stack, LogType type){ if(type == LogType.Exception || type == LogType.Error) Log("ERROR " + msg.Replace((char)10, ' ') + " @ " + stack.Split((char)10).FirstOrDefault()); }
  /// <summary>지금 게임 화면(게임 카메라 그림 + 화면 효과)을 그림 파일로. 유니티 창이 가려져 있어도 찍힌다.</summary>
  public static string Shot(string name){
    var cam = GameObject.Find("GameCamera")?.GetComponent<UnityEngine.Camera>(); var tone = Object.FindAnyObjectByType<Liminal.Rendering.ScreenTone>();
    if(cam == null || cam.targetTexture == null) return "no camera";
    cam.Render();
    var rt = RenderTexture.GetTemporary(960, 720, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
    if(tone && tone.view && tone.view.material){ tone.view.material.SetTexture("_MainTex", cam.targetTexture); Graphics.Blit(cam.targetTexture, rt, tone.view.material); } else Graphics.Blit(cam.targetTexture, rt);
    var prevRt = RenderTexture.active; RenderTexture.active = rt; var tex = new Texture2D(960, 720, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 960, 720), 0, 0); tex.Apply(); RenderTexture.active = prevRt;
    Directory.CreateDirectory(Dir); string path = Dir + name + ".png"; File.WriteAllBytes(path, tex.EncodeToPNG()); Object.DestroyImmediate(tex); RenderTexture.ReleaseTemporary(rt);
    return path;
  }
  static void Finish(){ EditorApplication.update -= Tick; EditorApplication.isPaused = false; if(CmdLine){ SessionState.SetBool("SPAuto.done", true); EditorApplication.ExitPlaymode(); } }
  public static string Run(){
    if(!Application.isPlaying) return "not playing";
    Directory.CreateDirectory(Dir); foreach (var f in Directory.GetFiles(Dir)) File.Delete(f);
    g = Object.FindFirstObjectByType<DemoGame>(); t0 = EditorApplication.timeSinceStartup; next = 0; shot = 0; step = 0; last = ""; prev = t0; act = 0; beat = 0; caughtOnce = loopDone = doorBDone = dadDone = flickDone = brDone = false; organs = 0;
    EditorApplication.update += Tick; return "started";
  }
  static void Tick(){
    if(!Application.isPlaying || g == null){ EditorApplication.update -= Tick; return; }
    // 유니티 창이 앞에 있지 않으면 재생이 멈춰 선다 → 일시정지해 두고 한 프레임씩 넘긴다 (프레임마다 0.02초). 창이 앞에 오면 평소대로
    if(!UnityEditorInternal.InternalEditorUtility.isApplicationActive){ if(!EditorApplication.isPaused) EditorApplication.isPaused = true; EditorApplication.Step(); }
    else if(EditorApplication.isPaused) EditorApplication.isPaused = false;
    EditorApplication.QueuePlayerLoopUpdate(); UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
    double now = EditorApplication.timeSinceStartup; act += System.Math.Min(now - prev, 1); prev = now;   // act = 실제로 돌아간 시간 (다른 창이 유니티를 멈춰 세운 동안은 세지 않음)
    string state = g.Stage + "/" + g.Front + (g.Busy ? "*" : "");
    if(state != last){ Log("STATE " + state + " goal='" + g.goal.text + "' pos=" + g.player.transform.position + " zone=" + (g.rig.Zone != null ? g.rig.Zone.name : "-")); last = state; shotAt = now + 1.2; }
    if(shotAt > 0 && now > shotAt){ shotAt = now + 4; Shot($"s{shot++:00}_{state.Replace('/', '_').Replace("*", "b")}"); }
    if(now > beat){ beat = now + 15; Log($"  .. 게임 시간 {Time.time:0.0} 프레임 {Time.frameCount} 창 활성 {UnityEditorInternal.InternalEditorUtility.isApplicationActive}"); }
    if(act > 900){ Log("TIMEOUT"); Finish(); return; }
    if(now < next) return; next = now + 0.35;
    if(g.linePanel.activeSelf){ if(step++ % 2 == 1) { Log("  line: " + g.lineName.text + " | " + g.lineText.text); g.Interact(); } return; }
    if(g.Busy) return;
    var p = g.player.transform.position; string goal = g.goal.text;
    if(g.Stage == DemoStage.House) switch(g.Front){
      case FrontStage.Wake: Log("→ 거실로"); At(19, -3.6f, 7.2f); break;
      case FrontStage.Breakfast:
        if(goal.Contains("엄마에게")) Talk("mom", 0.8f, -0.3f);
        else if(p.z > -0.2f){ Log("→ 다이닝룸"); At(18.3f, -3.6f, -0.8f); }                      // 들어서면 차려진 음식을 봄
        else Talk("table", 0.3f, 0);
        break;
      case FrontStage.Greet: case FrontStage.Fruit:
        if(goal.Contains("가족들에게")){ if(goal.Contains("(0/2)") || !goal.Contains("(1/2)") || !dadDone){ dadDone = true; Talk("dad", 0, -0.3f); } else Talk("mihee", 0.3f, 0); }
        else if(goal.Contains("아빠에게 아침 인사를 하자 — 서재")) Talk("dad", 0, -0.3f);
        else if(goal.Contains("냉장고")){ if(p.z > -0.2f || p.x < 13.5f){ Log("→ 다이닝룸 (치워진 식탁)"); At(16.5f, -3.6f, -2.2f); } else Talk("fridge", 0.3f, 0.3f); }
        else if(goal.Contains("과일을 언니에게")){ Log("→ 거실 (액자가 바뀜)"); At(15, -3.6f, 6); }
        break;
      case FrontStage.Frames:
        if(!flickDone){ flickDone = true; Log("→ 2층 로비 (깜빡임)"); At(16, 0, -1); }
        else Talk("mihee", 0.3f, 0);
        break;
      case FrontStage.Odd:
        if(goal.Contains("옷장")) Talk("ward", 0.3f, 0.2f);
        else { Log("→ 복도 (혼잣말)"); At(10, 0, 2.3f); }
        break;
      case FrontStage.Dizzy: Log("→ 내 방"); At(10.95f, 0, 4.9f); break;
      case FrontStage.Eye: Talk("window", 0.3f, -0.3f); break;
      case FrontStage.Walls:
        if(goal.Contains("언니 방부터")) Talk("mihee", 0.1f, 0.1f);
        else if(goal.Contains("(0/3)")) Talk("mom", 0.2f, 0.1f);
        else if(goal.Contains("(1/3)")) Talk("dad", 0.1f, 0.2f);
        else if(goal.Contains("(2/3)")) Talk("lwin", -0.3f, 0);
        break;
      case FrontStage.Avoid: Talk("door_front", -0.4f, 0); break;
      case FrontStage.Chase:
        if(!caughtOnce){ if(!g.monster.gameObject.activeSelf) Log("괴물 꺼짐?"); if(Vector3.Distance(p, g.monster.transform.position) < 1.2f) { caughtOnce = true; Log("잡힐 거리 mon=" + g.monster.transform.position); next = now + 5; } else if(step++ % 6 == 0) Log("  mon " + g.monster.transform.position + " sohee " + p); }
        else Talk("door_bedroom", 0, -0.5f);
        break;
      case FrontStage.Backrooms:
        if(!brDone){ brDone = true; Talk("door_bedroom", 0, 0.5f); }                               // 텅 빈 방: 망설이는 혼잣말 → 문이 열림
        else { Log("텅 빈 집: 현관 밖으로 frontLocked=" + g.world.Door("front").locked); At(20.6f, -3.6f, 10.7f); }
        break;
      case FrontStage.Grid: next = now + 3; if(p.x > 23) { Log("그리드 세계 zone=" + (g.rig.Zone != null ? g.rig.Zone.name : "-")); At(22.5f, -3.6f, 10.7f); } else At(20.9f, -3.6f, 10.7f); break;
      case FrontStage.Search:
        if(!loopDone){ loopDone = true; Log("복도 문 A 너머로"); At(8.5f, 0, 0.7f); }
        else if(!doorBDone){ doorBDone = true; Talk("door_hallB", 0, 0.5f); next = now + 6; }
        else Talk("door_study", 0.5f, 0);
        break;
      case FrontStage.Again:
        if(goal.Contains("1층으로")) Talk("mom", 0.8f, -0.3f);
        else { Log("→ 다이닝룸 (깨진 음식)"); At(16.6f, -3.6f, 0.1f); }
        break;
      case FrontStage.Glitch:
        if(goal.Contains("거실로")){ Log("→ 거실 (깨진 집)"); At(15, -3.6f, 7); }
        else Talk("mom", 0.8f, -0.3f);
        break;
      case FrontStage.Rope: Talk("door_hallA", 0, 0.3f); break;
    }
    else switch(g.Stage){
      case DemoStage.Flesh: At(67, 0, 2.6f); g.Interact(); break;
      case DemoStage.Brick: Talk("brick_exit", 0, -0.4f); break;
      case DemoStage.Hotel:
        if(goal.Contains("접시에")) Talk("hotel_tray", 0, -0.2f);
        else if(g.Organs < 3){ var s = g.world.spots.Where(x => x.kind == SpotKind.Organ && x.on).First(); g.player.transform.position = s.pos + new Vector3(s.pos.x < 120 ? 0.9f : -0.9f, 0, 0.5f); g.rig.Refresh(); g.Interact(); Log("장기 집음 → 접시로. 올린 수 " + g.Organs + " 괴물 " + (g.hotelMonster ? g.hotelMonster.transform.position.ToString() : "-")); }
        else Talk("hotel_exit", 0, -0.6f);
        break;
      case DemoStage.Stairs: At(160, 23.04f, 52.3f); break;
      case DemoStage.End: Log("END card=" + g.endCard.gameObject.activeSelf + " '" + g.endCard.text.Replace("\n", " ") + "'"); Finish(); break;
    }
  }
  static bool dadDone, flickDone, brDone;
  // 조사 자리 옆으로 가서 E
  static void Talk(string id, float dx, float dz){
    var s = g.world.spots.Find(x => x.id == id);
    if(s == null){ Log("자리 없음: " + id); return; }
    g.player.transform.position = s.pos + new Vector3(dx, 0, dz); g.rig.Refresh();
    var n = g.world.NearestSpot(g.player.transform.position);
    Log("E @" + id + " near=" + (n != null ? n.id : "-") + " on=" + s.on); g.Interact();
  }
}
}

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
  static void Finish(){ EditorApplication.update -= Tick; if(CmdLine){ SessionState.SetBool("SPAuto.done", true); EditorApplication.ExitPlaymode(); } }
  public static string Run(){
    if(!Application.isPlaying) return "not playing";
    Directory.CreateDirectory(Dir); foreach (var f in Directory.GetFiles(Dir)) File.Delete(f);
    g = Object.FindFirstObjectByType<DemoGame>(); t0 = EditorApplication.timeSinceStartup; next = 0; shot = 0; step = 0; last = ""; prev = t0; act = 0; beat = 0; caughtOnce = loopDone = doorBDone = false; organs = 0;
    EditorApplication.update += Tick; return "started";
  }
  static void Tick(){
    if(!Application.isPlaying || g == null){ EditorApplication.update -= Tick; return; }
    EditorApplication.QueuePlayerLoopUpdate(); UnityEditorInternal.InternalEditorUtility.RepaintAllViews();
    double now = EditorApplication.timeSinceStartup; act += System.Math.Min(now - prev, 1); prev = now;   // act = 실제로 돌아간 시간 (다른 창이 유니티를 멈춰 세운 동안은 세지 않음)
    string state = g.Stage + "/" + g.Front + (g.Busy ? "*" : "");
    if(state != last){ Log("STATE " + state + " goal='" + g.goal.text + "' pos=" + g.player.transform.position + " zone=" + (g.rig.Zone != null ? g.rig.Zone.name : "-")); last = state; shotAt = now + 1.2; }
    if(shotAt > 0 && now > shotAt){ shotAt = now + 4; ScreenCapture.CaptureScreenshot(Dir + $"s{shot++:00}_{state.Replace('/', '_').Replace("*", "b")}.png"); }
    if(now > beat){ beat = now + 15; Log($"  .. 게임 시간 {Time.time:0.0} 프레임 {Time.frameCount} 창 활성 {UnityEditorInternal.InternalEditorUtility.isApplicationActive}"); }
    if(act > 420){ Log("TIMEOUT"); Finish(); return; }
    if(now < next) return; next = now + 0.35;
    if(g.linePanel.activeSelf){ if(step++ % 3 == 2) { Log("  line: " + g.lineName.text + " | " + g.lineText.text); g.Interact(); } return; }
    if(g.phonePanel.activeSelf){ g.Interact(); return; }
    if(g.Busy) return;
    var p = g.player.transform.position;
    if(g.Stage == DemoStage.House) switch(g.Front){
      case FrontStage.Wake: Log("→ 거실로"); At(14.5f, -3.6f, 7); break;
      case FrontStage.Deliver: case FrontStage.Avoid: At(19.0f, -3.6f, 6.5f); Log("현관문 near=" + g.world.NearestSpot(g.player.transform.position)?.id); g.Interact(); break;
      case FrontStage.Chase:
        if(!caughtOnce){ if(!g.monster.gameObject.activeSelf) Log("괴물 꺼짐?"); if(Vector3.Distance(p, g.monster.transform.position) < 1.2f) { caughtOnce = true; Log("잡힐 거리 mon=" + g.monster.transform.position); next = now + 5; } else if(step++ % 6 == 0) Log("  mon " + g.monster.transform.position + " sohee " + p); }
        else { At(3.6f, 0, -1.1f); Log("방문 near=" + g.world.NearestSpot(g.player.transform.position)?.id); g.Interact(); }
        break;
      case FrontStage.Backrooms: Log("텅 빈 집: free@door " + g.world.Free(19.8f, 6.5f, -3.6f) + " frontLocked=" + g.world.Door("front").locked); At(20.6f, -3.6f, 6.5f); break;
      case FrontStage.Grid: next = now + 3; if(p.x > 23) { Log("그리드 세계 zone=" + (g.rig.Zone != null ? g.rig.Zone.name : "-")); At(22.5f, -3.6f, 6.5f); } else At(20.9f, -3.6f, 6.5f); break;
      case FrontStage.Search:
        if(!loopDone){ loopDone = true; Log("복도 문 A 너머로"); At(6.5f, 0, -2.6f); }
        else if(!doorBDone){ doorBDone = true; At(9.5f, 0, -1.7f); Log("문 B near=" + g.world.NearestSpot(g.player.transform.position)?.id); g.Interact(); next = now + 6; }
        else { At(9.0f, -3.6f, 11.5f); Log("식당 문 near=" + g.world.NearestSpot(g.player.transform.position)?.id + " mon=" + g.monster.gameObject.activeSelf); g.Interact(); }
        break;
    }
    else switch(g.Stage){
      case DemoStage.Flesh: At(67, 0, 2.6f); g.Interact(); break;
      case DemoStage.Brick: At(140, 0, 62.5f); g.Interact(); break;
      case DemoStage.Hotel:
        if(g.Organs < 3){ var s = g.world.spots.Where(x => x.kind == SpotKind.Organ && x.on).First(); g.player.transform.position = s.pos + new Vector3(s.pos.x < 120 ? 0.9f : -0.9f, 0, 0.5f); g.rig.Refresh(); g.Interact(); Log("장기 " + g.Organs); }
        else { At(120, 0, 49.4f); g.Interact(); }
        break;
      case DemoStage.Stairs: At(160, 23.04f, 52.3f); break;
      case DemoStage.End: Log("END card=" + g.endCard.gameObject.activeSelf + " '" + g.endCard.text.Replace("\n", " ") + "'"); Finish(); break;
    }
  }
}
}

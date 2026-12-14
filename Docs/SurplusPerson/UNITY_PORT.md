# 유니티로 옮기기 — 진행표

목업(`SP_1-1_mockup.html`)의 데모(단계 1~16, `SP_1-1_NOTES.md` "데모 흐름")를 유니티로 옮기는 작업의 진행 상황. **작업을 이어받을 때 이 표부터 읽고, 끝낸 항목은 체크하고 날짜를 적는다.**

## 정해 둔 것
- 좌표: 목업의 (x, y, z) → 유니티 (x, y, **-z**). 방의 자리는 목업과 같은 숫자 (살덩이 방 67 / 흑백 호텔 120 / 벽돌 복도 140 / 계단 160, 전부 목업 z -1 → 유니티 z 1에서 +z 쪽으로 뻗음).
- 방·장기 모델: `Tools/Blender/sp_*.py`가 목업용 `.js`와 함께 유니티용 `Assets/_Project/Meshes/SP/Environment/SP_Room_*.fbx` + `.json`(재질·안개·meta: 걷는 범위·카메라·장기·숨는 곳) + `Textures/SP/Rooms/T_*.png`를 뽑는다. FBX는 Y축 180° 돌려 놓는다.
- 방 재질: `Liminal/RoomUnlit` (꼭짓점 색 × 질감, 조명 없음, 방마다 안개 거리). 재질 파일은 `Materials/SP/Rooms/` — 빌더가 만든다.
- 화면 효과: 기존 `Liminal/IllustratedScreen` (저해상도 RenderTexture를 RawImage에 띄움)을 쓴다. 목업에서 늘어난 것(keep = 진한 색만 남김, 채도 0이면 완전 흑백, warp·tint)을 추가해야 함.
- 기존에 있는 것 (예전 씬 1-1용, 소희 방만): `SPScene11Builder`(메뉴 Surplus Person > Build Scene 1-1), `TankController`, `GirlAnimator`, `CameraZone`·`ShotRig`·`RailCamera`, `DialogueBox`, `InspectPoint`·`StoryInspectPoint`, `SurplusHud`, `ScreenFx`, `AlarmClock`·`WakeUpDirector`, `StoryFlags`. 되도록 이것들을 고쳐 쓴다.
- 이 컴퓨터에서 유니티가 자동으로 바꾼 파일(`Assets/Plugins/**`, `Assets/Feel/**`의 `.meta` 삭제 등)과 `.mcp.json`은 **커밋하지 않는다**.

## 진행
- [x] 유니티 6000.6.4f1 설치·MCP 연결 (2026-12-14, 이 컴퓨터)
- [x] 방 4개(살덩이 방·흑백 호텔·벽돌 복도·계단)와 장기를 FBX로 뽑아 넣기 (2026-12-14)
- [x] `Liminal/RoomUnlit` 셰이더, `SPDemoRoomsBuilder` (메뉴 Surplus Person > Build Demo Rooms → `Scenes/SP_Demo_Rooms.unity`, 확인용 카메라만 있음) (2026-12-14)
- [x] 화면 효과를 데모 씬에 연결 (480×360 RenderTexture + IllustratedScreen) + keep·흑백·방별 톤(json의 meta.tone) (2026-12-14)
  - 셰이더에 keep·완전 흑백·warp(일렁임)·tint(색 덧씌우기)·`_GammaMath`(목업 three.js r128처럼 감마 색으로 계산, 데모 재질만 켬 — 예전 씬 1-1 재질은 그대로) 추가. 새 스크립트 `Rendering/ScreenTone` = 목업의 applyTone (기본 톤 TONE_DEF + 방별 톤, 연출용 warp·tintAmount·gradAdd). 빌더가 GameCamera → `SP_GameView` → 4:3 화면(`M_SP_DemoScreen`)을 만든다.
  - 확인: 컴파일·셰이더 오류 없음. 방 4곳을 카메라로 찍어 톤을 씌운 그림을 직접 봄 (호텔 = 흑백 + 심장만 붉게, 벽돌 복도·계단·살덩이 방 톤, 붉은 덧씌우기+일렁임).
  - 못 한 것: 플레이 모드에서 방을 옮길 때 톤이 바뀌는지(지금은 카메라 위치 기준 — 소희를 넣으면 `ScreenTone.target`을 소희로 바꿀 것), 목업 화면과 나란히 비교, 목업의 밝기(bright — 조명 없는 재질이라 쓸 곳이 없음).
- [x] 소희를 데모 씬에 넣기: 걷는 범위·가구·계단 높이 (2026-12-14)
  - 새 폴더 `Scripts/Demo/` — `DemoWorld`(걷는 네모·막힌 네모·카메라 구역·조사 자리, 목업의 WALK·SOL·ZONES·spots와 같은 방식. 콜라이더 안 씀), `DemoPlayer`(목업과 같은 화면 기준 이동 — TankController 대신), `DemoCamera`, `DemoGame`. 값은 빌더가 방 json(meta)에서 읽어 채움. 소희 모델은 `SPScene11Builder.BuildSohee` 그대로.
- [x] 카메라 구역: 살덩이 방 3 + 호텔 복도 5·객실 3 + 벽돌 복도 7 + 계단 9 = 27개 (목업과 같은 자리·화각) (2026-12-14)
- [x] 조사(E): 장기 줍기, 캐비닛 숨기, 방 사이 문 (입 → 벽돌 복도 → 호텔 → 계단), 호텔 문은 장기 3개 필요 (2026-12-14)
- [x] 단계 12~16의 진행 (`DemoGame`): 암전 → 방 이동 → 대사(목업 LINES) → 목표 글자, 계단 끝에서 떨어지면 끝 화면. 숫자 키 1~4 = 그 방에서 바로 시작 (시험용) (2026-12-14)
  - 확인: 플레이 모드에서 스크립트로 처음부터 끝까지 진행해 봄 (걷기 판정으로 입까지 → 벽돌 복도 끝 → 호텔에서 장기 3개·숨기·잠긴 문 → 계단 꼭대기 → 떨어짐 → 끝 화면). 방마다 화면 그림을 봄.
  - 못 한 것: 실제 키보드로 걸어 보기(사람이 해야 함), 걷는 모습, 소리. 지금 있는 방만 켜 둠(옆방이 어둠 속에 비쳐 보여서).
- [ ] 단계 진행 틀을 앞부분(단계 1~11)에도 쓸 수 있게 넓히기 (목업의 cs 연출 큐: 걷게 하기·카메라 덮어쓰기 등)
- [x] 연구소 + 인큐베이터에서 눈뜨는 끝 장면 (2026-12-14)
  - 연구소는 블렌더로 옮김 (`Tools/Blender/sp_room_lab.py` → `SP_Room_Lab.fbx`, 자리 = 목업과 같은 (88, 2)). 계단에서 떨어지면 암전 → 인큐베이터에 누워 올려다보는 시점(`DemoWorld.wakePos`, `DemoCamera.SetOverride`) → 삐 소리 대사 → 눈꺼풀이 열렸다 감겼다 → 눈뜸 → 대사 → 끝 화면.
  - 확인: 플레이 모드에서 계단 끝 → 떨어짐 → 눈뜨는 화면 → 끝 화면까지 진행해 봄.
  - 못 한 것: 화면 깜빡임(목업은 기둥 화면이 깜빡임), 유리 뚜껑(지금은 둥근 살만), 삐 소리.
- [x] 집 전체(2층 소희 방·복도·로비·계단, 1층 거실·서재·식당·부엌·손님방, 현관 밖)와 가구 (2026-12-14)
  - 새로 만들지 않고 **목업에서 그대로 뽑아 옴**: `Tools/MockupExport/export_house.sh`(화면 없는 크롬으로 목업을 열어 메시·재질·질감·조명·걷는 범위·막힌 곳·카메라 구역·문·조사 글을 뽑음) → `Tools/Blender/sp_house.py` → `SP_House.fbx` + `SP_House.json` + `Textures/SP/House/` 135장. 집을 고치려면 목업을 고치고 이 둘을 다시 돌린 뒤 Build Demo Rooms.
  - 빌더 `PlaceHouse`: 재질 190개(`Materials/SP/House/`, `Liminal/PS1Lit`, 벽은 목업처럼 안쪽 면만 그림 — 카메라가 벽 밖에 있어서), 조명 17개, 문 7개(열고 닫힘, 닫히면 못 지나감), 조사 자리(시계·창·옷장·거울), 2층 구조(구역·바닥에 높이 범위). 물건마다 조각이 나뉘어 있음(`o<번호> 방·이름`) → 나중에 단계별로 숨기기 가능.
  - `DemoStage.House` = 지금은 자유롭게 돌아다니기만 됨 (시작 = 소희 방 가운데). 숫자 키: 1 집, 2 살덩이 방, 3 벽돌 복도, 4 호텔, 5 계단.
  - 확인: 방마다 화면 그림을 봄(소희 방·복도·계단·거실·부엌·현관 밖). 걷기 판정으로 소희 방 → 문 열기 → 복도 → 로비 → 계단 내려가기 → 거실 → 현관문 앞.
  - 안 뽑은 것: 인물(엄마·아빠·미희)·괴물, 목업에서 숨겨져 있던 것 21개(나중 단계에 나타나는 것들), 창밖의 눈.
- [ ] 단계 1~11: 기상, 가족, 스마트폰 피자 주문, 배달, 두통·삐 소리, 창밖의 눈, 괴물 추격, 텅 빈 집, 그리드 세계, 혼자 헤매기
- [ ] 괴물 (추격 + 호텔의 단계별 지능: NOTES "흑백 호텔 복도" 표)
- [ ] 살덩이 방: 눈알이 소희를 따라 구르기, 숨 쉬는 혹, 조명(목업은 Phong) — 지금은 조명 없는 재질
- [ ] 소리 (목업은 코드로 합성 → 파일로 뽑기)
- [ ] 처음부터 끝까지 플레이 확인, Windows 빌드

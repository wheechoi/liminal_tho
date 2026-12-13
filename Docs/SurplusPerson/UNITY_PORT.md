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
- [ ] 소희(TankController)를 데모 씬에 넣기: 걷는 범위(meta.walks·solids → 콜라이더 또는 범위 제한), 계단 높이(meta.height)
- [ ] 카메라 구역: 목업의 복도 구역·객실 고정 카메라(meta.zones)·계단 구역 → CameraZone
- [ ] 조사(E): 장기 줍기, 캐비닛 숨기, 방 사이 문 (입 → 벽돌 복도 → 호텔 → 계단), 호텔 문은 장기 3개 필요
- [ ] 단계 진행 틀 (목업의 STORY·cs 연출 큐 → 유니티): 단계 12~16 먼저 (살덩이 방 ~ 눈뜸)
- [ ] 연구소 + 인큐베이터에서 눈뜨는 엔딩 (목업에서는 코드로 만든 방 — 블렌더로 옮기거나 빌더로 다시 만들기)
- [ ] 집 전체(2층 소희 방·복도·로비, 1층 거실·서재·식당·부엌·손님방)와 가구 — 목업에서 코드로 만든 것. `SPScene11Builder`는 소희 방만 있음
- [ ] 단계 1~11: 기상, 가족, 스마트폰 피자 주문, 배달, 두통·삐 소리, 창밖의 눈, 괴물 추격, 텅 빈 집, 그리드 세계, 혼자 헤매기
- [ ] 괴물 (추격 + 호텔의 단계별 지능: NOTES "흑백 호텔 복도" 표)
- [ ] 살덩이 방: 눈알이 소희를 따라 구르기, 숨 쉬는 혹, 조명(목업은 Phong) — 지금은 조명 없는 재질
- [ ] 소리 (목업은 코드로 합성 → 파일로 뽑기)
- [ ] 처음부터 끝까지 플레이 확인, Windows 빌드

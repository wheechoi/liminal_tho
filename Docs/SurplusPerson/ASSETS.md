# Surplus Person 에셋 목록

프로젝트에 넣은 에셋과 출처. 폴더 규칙은 `CLAUDE.md`의 "에셋 넣기" 참고.

## 인물 모델 — `Assets/_Project/Meshes/SP/Characters/`

NPC 작업실(`Docs/SurplusPerson/SP_NPC_workshop.html`)에서 만든 모델. 형식은 `.dae`(콜라다)로, 유니티가 별도 패키지 없이 읽는다.

| 파일 | 인물 | 차림 | 키 | 넣은 날 |
|---|---|---|---|---|
| `SP_Sohee_Basic.dae` | 소희 | 기본 (잠옷 원피스) | 145cm | 2026-10-21 |
| `SP_Sohee_Poor.dae` | 소희 | 가난 (빛바랜 원피스) | 145cm | 2026-10-21 |
| `SP_Mihee_Basic.dae` | 미희 (언니) | 기본 (가디건·주름치마) | 160cm | 2026-10-21 |
| `SP_Mihee_Poor.dae` | 미희 (언니) | 가난 (늘어난 스웨터) | 160cm | 2026-10-21 |
| `SP_Mom_Basic.dae` | 엄마 | 기본 (블라우스·진주 목걸이) | 162cm | 2026-10-21 |
| `SP_Mom_Poor.dae` | 엄마 | 가난 (앞치마·머릿수건) | 162cm | 2026-10-21 |
| `SP_Dad_Basic.dae` | 아빠 | 기본 (셔츠·조끼·넥타이) | 177cm | 2026-10-21 |
| `SP_Dad_Poor.dae` | 아빠 | 가난 (러닝셔츠·멜빵) | 177cm | 2026-10-21 |

- 모델 안 구조: `SP_<인물>_<차림>` → `Size` → `Pose` → `Body` → `Hip_L/R` → `Knee_L/R`, `Shoulder_L/R` → `Elbow_L/R` (미희는 `Ponytail` 추가). 관절 그룹을 돌리면 걷기·앉기 동작을 만들 수 있다 (뼈대·스킨 방식은 아님).
- 재질은 옷 부위마다 하나 (예: `SP_Mom_Poor_apron`). 유니티에서 재질 색을 바꾸면 그 부위 색이 바뀐다.
- 다시 뽑기: `powershell -ExecutionPolicy Bypass -File Tools\NpcExport\export_npc_models.ps1` (작업실 "설정 복사" 값을 파일로 저장해 `-Settings <파일>`로 주면 고른 색·키 반영). 같은 이름으로 덮어써서 `.meta`(GUID)는 유지된다.

## 블렌더 모델 (목업용) — `Docs/SurplusPerson/models/`

블렌더 스크립트로 만든 모델. 목업 HTML이 `.js` 파일로 읽는다. 아직 유니티에는 안 들어감 (필요하면 같은 스크립트에서 `.fbx`로 뽑을 수 있음).

| 파일 | 내용 | 만든 곳 | 넣은 날 |
|---|---|---|---|
| `sp_flesh_room.js` | 살덩이 방: 길이 35m 내장 굴 + 얼굴 문(벌린 입·이빨·눈알 두 개, 유니티 이름 `SP_Flesh_FaceDoor`) + 살에 먹힌 입구 문(`SP_Flesh_EntranceDoor`) | `Tools/Blender/sp_flesh_room.py` | 2026-11-18 |

### 방 모듈 — 「깨지고 오류 난 시뮬레이션 세상」 (세 방 모두 목업에 붙임 — 데모 단계 13 벽돌 복도 · 14 흑백 호텔(숫자키 `=`) · 15 계단. 흐름: `SP_1-1_NOTES.md` "데모 흐름")

만들어 두었다가 "붙여 줘" 할 때 목업에 붙이는 방들. 공통 도구: `Tools/Blender/sp_room_common.py`. 방마다 들어오는 문 = (0,0,0), 방은 -z 쪽으로 뻗음. 붙일 때 필요한 값(크기·문·걷는 범위·안개·카메라)은 모델 파일의 `meta`에 있음.
게임 화면 효과 그대로 보기: `Docs/SurplusPerson/SP_room_viewer.html` (http://localhost:8765/SurplusPerson/SP_room_viewer.html) — 방을 새로 만들면 이 페이지에 `<script src="models/…">` 한 줄 추가. 질감은 게임처럼 작은 픽셀 그림(32×32)으로, 줄눈 같은 무늬는 대비를 약하게 (잉크선 효과가 전부 테두리로 잡지 않게).

| # | 방 | 파일 (`SP_MODELS` 이름) | 내용 | 만든 곳 | 만든 날 |
|---|---|---|---|---|---|
| 1 | 흑백 호텔 복도 | `sp_room_mono_hotel.js` (`monoHotel`) | 폭 4.5m·높이 2.7m·길이 50m, 객실 문 10쌍. **떼인 장기를 되찾아 나가는 방**: 열린 객실 3개(침대·협탁·옷장)에 색이 남은 장기 심장·눈·간(`meta.items`), 숨는 곳 5개 = 복도 캐비닛 2 + 객실 옷장 3(`meta.hides`), 걷는 범위 `meta.walks`·가구 `meta.solids`·객실 고정 카메라 `meta.zones`. 흑백은 화면 톤(`meta.tone`: 채도 0·회색 4단계, `keep` 1 = 진한 색만 남김) — 목업에 붙일 때 목업 셰이더에 미리보기 페이지의 "흑백 방용 덧붙임" 세 줄 필요. 괴물·출구 연출 설계: `SP_1-1_NOTES.md`의 "흑백 호텔 복도" | `sp_room_mono_hotel.py` + `sp_organs.py`(장기 3개: 덩어리를 복셀 리메시로 녹여 붙인 블렌더 모델) · **목업에 붙임** (x 113.7~126.3, z -51~-1) | 2026-12-13 |
| 2 | 어둠 속 계단 | `sp_room_dark_stairs.js` (`darkStairs`) | 새까만 허공에 뜬 폭 1.6m 녹슨 철계단. 문 없음(맨 아래 층계참에 나타남). 8층(높이 23m·길이 48m)을 오르면 계단이 뚝 끊겨 있고, 끝을 넘으면 아래로 떨어짐(`meta.fall` → 다음 방으로 넘기는 지점). 아래로는 장식 계단이 어둠 속까지 이어짐, 검은 안개(4~24m). 바닥 높이는 `meta.height` | `sp_room_dark_stairs.py` | 2026-12-13 |
| 5 | 벽돌 복도 | `sp_room_brick_corridor.js` (`brickCorridor`) | 폭 4m·높이 6.9m·길이 63m. 흰 벽돌 벽·천장, 검정에 가까운 벽돌 바닥, 양옆에 위아래 두 줄 창 구멍과 천장 네모 구멍이 반복. 검은 안개(6~44m)로 출발점에서는 끝이 안 보이고, 끝까지 걸어가면 출구 문 | `sp_room_brick_corridor.py` | 2026-12-13 |
| — | 연구소 | `sp_room_lab.js` (`lab`) | 16×16m·높이 7m 철판 방. 가운데 컴퓨터 기둥, 인큐베이터 8개(1번은 비어 있음 = 소희 자리), 계기판·의자, 위쪽 철제 통로, 높은 창, 바닥의 붉은 빛 선. 목업에서 코드로 만들었던 방을 옮김. `meta.wake` = 인큐베이터에 누워 올려다보는 시점 (데모의 끝). 유니티에서만 씀 (목업은 예전 코드 그대로) | `Tools/Blender/sp_room_lab.py` → 유니티 `SP_Room_Lab.fbx` | 2026-12-14 |
| — | 집 (2층 저택 + 현관 밖) | 유니티 전용 `SP_House.fbx` + `SP_House.json` | 목업이 코드로 만든 집을 그대로 뽑아 옮긴 것 (물건 96개 조각·재질 190개·질감 135장·조명·걷는 범위·카메라 구역·문·조사 글). 모양은 목업에서 고친다 | `Tools/MockupExport/export_house.sh` → `Tools/Blender/sp_house.py` | 2026-12-14 |

- 다시 뽑기 (블렌더 설치는 `CLAUDE.md`의 "블렌더 모델링" 참고): `<블렌더 폴더>\blender.exe -b --factory-startup --python Tools\Blender\sp_flesh_room.py` (뒤에 `-- --preview <폴더>`를 붙이면 확인용 그림도 그림)

## 그래픽 레퍼런스 — `Docs/SurplusPerson/refs/` (게임에 안 들어감)

| 파일 | 내용 | 넣은 날 |
|---|---|---|
| `1.webp` ~ `7.png` | 단면 저택 일러스트, 픽셀 어드벤처, 잉크·디더링 톤 등 첫 레퍼런스 7장 | 2026-10-10 |
| `be9554f1f7376513f51e2fcd1a345539.jpg` | PS1풍 어두운 부엌 (초록빛 실내, 창밖 붉은 숲) — 저장소 맨 위 `이미지/`에 있던 것을 옮김 | 2026-10-22 |

- 호텔 괴물 「연구원」: `Tools/Blender/sp_hotel_monster.py` → `models/sp_hotel_monster.js` (`hotelMonster`). 키 약 2.05m, 관절 조각 22개. 가운·넥타이·명찰·바지·구두, 허리·팔·다리·목이 비틀리고 꺾임 (2026-12-31).

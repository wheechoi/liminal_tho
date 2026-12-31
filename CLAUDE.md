# CLAUDE.md — Liminal_tho

Claude Code가 이 저장소에서 작업할 때 따르는 지침입니다.

## 프로젝트 개요

- **엔진**: Unity 6000.6.4f1 (Unity 6)
- **렌더 파이프라인**: URP 17.6 (PC / Mobile 렌더러 둘 다 있음, `Assets/Settings/`)
- **입력**: New Input System 1.20 (`Assets/InputSystem_Actions.inputactions`)
- **게임**: **Surplus Person (잉여인간)** — 공포 게임. 빌드 이름도 Surplus Person. (폴더·저장소 이름 `Liminal_tho`는 MCP 경로 때문에 유지)
- **현재 상태**:
  - `Assets/_Project/Scenes/SP_1-1_Wake.unity` — 씬 1-1 목업 (소희 기상). 메뉴 `Surplus Person > Build Scene 1-1`로 생성. 메모: `Docs/SurplusPerson/SP_1-1_NOTES.md`
  - `Assets/_Project/Scenes/B58.unity` — 이전 버티컬 슬라이스 「지하 58층」. 메모: `Docs/B58/`
  - 기획 위키: `Docs/SurplusPerson/SP_Wiki.html` (Confluence 스타일, 파일 하나). 폴더 연결 시 `Docs/SurplusPerson/wiki/`에 `wiki.json`(원본)·`INDEX.md`·페이지별 `.md` 자동 저장. 기획서 읽을 땐 이 `.md`를, 밖에서 고칠 땐 `wiki.json` 수정 + `savedAt` 갱신
  - 그래픽 레퍼런스: `Docs/SurplusPerson/refs/` (단면 저택 일러스트, 픽셀 어드벤처, 잉크·디더링 톤)
  - `Assets/Scenes/SampleScene.unity`, `Assets/TutorialInfo/` — 템플릿 잔재, 삭제해도 됨
- **저장소**: https://github.com/wheechoi/liminal_tho (private)
- **로컬 경로**: `C:\Users\user\Desktop\Liminal_tho` (경로에 공백 금지 — Unity-MCP 요구사항)

## Unity-MCP (AI Game Developer)

에디터 조작은 IvanMurzak/Unity-MCP 플러그인을 통해 합니다.

- 패키지: `com.ivanmurzak.unity.mcp` 0.93.2 (OpenUPM, `Packages/manifest.json`에 scopedRegistry 등록됨)
- 에디터 메뉴: **Window > AI Game Developer**
- Claude Code 연결:
  1. 유니티 에디터에서 프로젝트를 열고 `Window > AI Game Developer`에서 포트 확인
  2. 프로젝트 루트에서:
     ```bash
     claude mcp add ai-game-developer "C:/Users/user/Desktop/Liminal_tho/Library/mcp-server/win-x64/gamedev-mcp-server.exe" port=<포트> client-transport=stdio
     ```
     또는 같은 창에서 `Auto-generate` Skills / `Configure`를 눌러 자동 설정
- MCP 도구는 **유니티 에디터가 켜져 있을 때만** 동작합니다. 연결이 안 되면 먼저 에디터가 열려 있는지, 컴파일 에러가 없는지 확인할 것.

## 블렌더 모델링

모델은 도형 조립 대신 **블렌더 스크립트**로 만든다 (사용자 요청). 블렌더 화면을 직접 만지지 않고, 파이썬 스크립트로 모양을 만들고 → 확인용 렌더 그림을 보며 고치고 → 목업용 파일로 내보낸다.

- **블렌더는 저장소에 없다 — 컴퓨터마다 설치 필요.** 없으면 사용자에게 받아도 되는지 물은 뒤 공식 사이트(download.blender.org)에서 Windows zip(LTS, 예: 5.2.x)을 받아 체크섬(`.sha256`) 확인 후 `C:\Users\<사용자>\Tools\Blender-<버전>`에 압축만 푼다 (관리자 권한·설치 불필요, 경로에 공백 금지). PATH에는 안 들어가므로 전체 경로로 실행.
- 실행 (화면 없이): `<블렌더 폴더>\blender.exe -b --factory-startup --python <스크립트> -- [--preview <폴더>] [--blend <파일.blend>]`
  - `--preview`: 확인용 렌더 그림(png)을 그 폴더에 저장 → 그림을 보고 모양을 고친다. 임시 폴더(스크래치패드)에 둘 것
- 스크립트 위치: `Tools/Blender/` (예: `sp_flesh_room.py` = 살덩이 방). 모양을 고칠 땐 **스크립트를 고쳐 다시 뽑는다** — 결과 파일을 손으로 고치지 말 것
- 목업용 결과: `Docs/SurplusPerson/models/*.js` (목업 HTML이 `<script src="models/...">`로 읽음). 스크립트와 결과 파일을 같이 커밋
- 움직이는 인물·괴물은 관절로 나눈 조각 + 뼈대(meta.parts)·기본 자세(meta.base)로 내보내고, 걷는 움직임은 목업·유니티 코드가 관절을 돌려 만든다 (예: `sp_hotel_monster.py` = 흑백 호텔의 괴물 「연구원」)
- 좌표는 목업(three.js) 기준으로 짜고(y가 위), 블렌더 안에서는 `(x, -z, y)`로 바꿔 넣는다
- 유니티용이 필요하면 같은 스크립트에서 `.fbx`로 뽑아 위 "에셋 넣기" 규칙대로 넣는다

## 유니티에 옮기기 (목업 → 유니티)

유니티 데모 씬은 목업에서 뽑은 것으로 **통째로 다시 만든다** (손으로 씬을 고치지 않는다). 진행 상황과 못 옮긴 것은 `Docs/SurplusPerson/UNITY_PORT.md`.
- 집: `export_house.sh` → `sp_house.py -- --dump …` (그늘 굽기 20분) → `SP_House.fbx`·`SP_HouseEmpty.fbx`·`SP_DemoActors.fbx`·`SP_House.json`
- 방: `sp_room_*.py` (목업용 `.js`와 유니티용 `.fbx`·`.json`을 같이 뽑음), 호텔 괴물: `sp_hotel_monster.py -- --fbx`
- 대사·액자 그림: `extract_story.py` (위 "게임 글" 참고)
- 구역(범위)·카메라만 고쳤을 때: 집을 다시 굽지 않고 `export_house.sh <임시 폴더>` → `<블렌더 파이썬> -X utf8 Tools/MockupExport/update_zones.py <임시 폴더>/house_dump.html` (`SP_House.json`의 구역 목록만 갈아 끼움) → 씬 다시 만들기
- 씬: 유니티 메뉴 `Surplus Person > Build Demo Rooms` (MCP `script-execute`로 `Liminal.Editor.SPDemoRoomsBuilder.Build()`)
- 확인: 재생 중에 `Surplus Person > Auto Play Demo (test)` — 처음부터 끝 화면까지 스스로 진행, 기록·화면 그림은 `Logs/SPAutoPlay/`
- 이야기 흐름은 `Scripts/Demo/DemoGame.Front.cs`(집)·`DemoGame.cs`(방들)가 목업의 연출 함수를 그대로 옮긴 것 — 목업의 연출을 고치면 여기도 같이 고친다. 좌표는 목업 숫자를 `M(x, y, z)`로 넣는다 (z 부호만 반대).

## 작업 규칙

### 파일
- **`.meta` 파일을 절대 지우거나 따로 만들지 말 것.** 에셋을 옮기거나 이름을 바꿀 때는 `.meta`도 같이 옮긴다(GUID가 깨지면 참조가 전부 끊김). 가능하면 MCP 도구나 에디터 API로 옮긴다.
- `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `*.csproj`, `*.slnx`는 자동 생성물 — 수정·커밋 금지 (`.gitignore`에 등록됨).
- 씬(`.unity`)·프리팹(`.prefab`)은 YAML이지만 손으로 편집하지 말고 MCP 도구로 수정한다.
- 큰 바이너리(png, fbx, wav 등)는 Git LFS로 관리된다 (`.gitattributes`).

### 코드
- 스크립트 위치: `Assets/_Project/Scripts/` 아래에 기능별 폴더 (예: `Player/`, `UI/`, `Systems/`)
- 네임스페이스: `Liminal.<폴더명>`
- 입력은 구 `Input.GetKey` 말고 **Input System**(`InputSystem_Actions`)을 쓴다.
- 에디터 전용 코드는 `Editor/` 폴더 또는 `#if UNITY_EDITOR`로 분리.
- 스크립트를 추가·수정한 뒤에는 유니티가 리컴파일하므로, MCP로 콘솔 에러를 확인하고 다음 단계로 넘어간다.

### Git
- 기본 브랜치: `main`
- 기능 단위로 브랜치를 따서 작업 (`feature/<이름>`), 커밋 메시지는 한국어 가능.
- 커밋 전 확인: 컴파일 에러 없음, 불필요한 `Library/` 변경 없음.

## 에셋 넣기 (사용자가 "이거 넣어줘" 할 때)

사용자가 **로컬 파일·폴더 경로를 주며 넣어달라고 하면**, 종류를 보고 아래 폴더로 **복사**한다 (원본은 그대로 둠). 폴더가 없으면 만든다.

| 종류 | 확장자 예 | 넣는 곳 | 파일 이름 |
|---|---|---|---|
| 인물 모델 (NPC·주인공) | `.fbx` `.dae` `.obj` `.blend` | `Assets/_Project/Meshes/SP/Characters/` | `SP_<인물>_<차림>` (예: `SP_Mom_Poor`) |
| 가구·소품 모델 | 위와 같음 | `Assets/_Project/Meshes/SP/Props/` | `SP_<물건>` |
| 건물·방 모델 | 위와 같음 | `Assets/_Project/Meshes/SP/Environment/` | `SP_<공간>` |
| 텍스처·이미지 (게임에 쓰는 것) | `.png` `.jpg` `.tga` `.psd` | `Assets/_Project/Textures/SP/` (인물용은 `Textures/SP/Characters/`) | `T_SP_<이름>` |
| UI 이미지·아이콘 | `.png` | `Assets/_Project/Textures/SP/UI/` | `UI_SP_<이름>` |
| 재질 | `.mat` | `Assets/_Project/Materials/SP/` | `M_SP_<이름>` |
| 애니메이션 | `.anim`, 애니메이션만 든 `.fbx` | `Assets/_Project/Animations/SP/` | `A_SP_<인물>_<동작>` |
| 효과음 | `.wav` `.ogg` `.mp3` | `Assets/_Project/Audio/SP/SFX/` | `SFX_<이름>` |
| 배경음 | 위와 같음 | `Assets/_Project/Audio/SP/BGM/` | `BGM_<이름>` |
| 대사 음성 | 위와 같음 | `Assets/_Project/Audio/SP/Voice/` | `VO_<인물>_<번호>` |
| 폰트 | `.ttf` `.otf` | `Assets/_Project/Fonts/` | 원래 이름 |
| 그래픽 레퍼런스 (게임에 안 들어감) | 이미지 | `Docs/SurplusPerson/refs/` | 원래 이름 |
| 에셋스토어·유니티 패키지 | `.unitypackage` | 직접 풀지 말 것 → 사용자에게 유니티에서 더블클릭해 Import 하도록 안내 | — |

- 종류가 애매하면(예: 모델+텍스처가 든 압축 파일) 풀어서 각각 위 규칙대로 나누고, 그래도 모르겠으면 넣기 전에 물어본다.
- 같은 이름이 이미 있으면 덮어쓰기 전에 물어본다.
- `.meta`는 만들지 않는다. 유니티 에디터가 켜져 있으면 MCP `assets-refresh`로 읽어 들이게 해서 유니티가 만들게 한다 (만들어진 `.meta`는 에셋과 같이 커밋).
- 넣은 뒤에는 **넣은 파일의 전체 경로 목록**과 폴더 `file:///` 링크를 사용자에게 알려주고, `Docs/SurplusPerson/ASSETS.md` 목록에 한 줄씩 추가한다.
- NPC 모델은 작업실(`Docs/SurplusPerson/SP_NPC_workshop.html`)에서 만들고 `Tools/NpcExport/export_npc_models.ps1`로 다시 뽑는다 (작업실 "설정 복사" 값을 `-Settings`로 주면 고른 색·키 반영). 다시 뽑은 뒤에는 `Tools/Blender/sp_npc_polish.py`를 돌려 팔다리·손·신발을 다듬는다 (블렌더, 위 "블렌더 모델링" 참고).

## 목업 에셋 규칙 (`Docs/SurplusPerson/SP_1-1_mockup.html`)
- 목업에 새로 만드는 물건(가구·소품·문·창·방 장식)은 **전부 보관함 에셋**으로 만든다. 그래야 편집 모드에서 옮기기·복제·빼기·색·조사 범위·대사를 바꿀 수 있다.
  - 방법 1: `O('방/이름',()=>{…})`로 만들고 `ASSET_META`에 `[보관함 이름, 유니티 파일 이름, 분류]`를 한 줄 추가 (모양이 같은 물건은 같은 파일 이름 = 같은 에셋)
  - 방법 2: `LIB`에 넣고 `libObj(id,'방/이름',x,y,z,ry)`로 놓기
- 유니티 파일 이름은 `SP_<물건>` (나중의 프리팹 이름). 맨 바닥·벽·천장 판처럼 옮길 일이 없는 것만 예외.
- 문은 벽 구멍과 붙어 있어 옮기기·빼기를 막아 둔다 (`fixed`). 색·조사 범위·대사만 편집.
- **집 평면** (2026-12-31 다시 지음): 1층·2층 외곽이 같은 네모이고, 거실 큰 칸의 남쪽 벽은 문도 물건도 없는 "카메라 벽"이다 — 방·문을 새로 낼 때 집 밖으로 튀어나오게 하거나 이 벽에 달지 말 것. 2층 방들(소희 방·복도·언니 방)의 코드는 처음 지은 자리의 숫자로 적혀 있고 `blkEnd(TS)`·`blkEnd(TW)`가 지금 자리로 옮긴다. 그 방 안의 자리를 이야기 코드에 적을 때는 처음 숫자를 `srP/srV/srCam/srPath/srA`(소희 방)·`hwP/hwV/hwXZ`(복도·언니 방)로 감싼다 (유니티: `SR()`·`SRYaw()`·`HW()`). 평면 설명은 `SP_1-1_NOTES.md`의 "집 평면".
- **구역 카메라**를 만들거나 고칠 때: 문 없이 이어지는 구역끼리는 카메라가 보는 쪽(위에서 본 방향)이 60° 넘게 차이 나지 않게 한다 (많이 틀어지면 컷이 바뀔 때 이동 방향이 어긋남 — 사용자 지적). 거실은 큰 칸 하나 + 벽난로 자리 하나 + 계단 하나 — 구역을 멋대로 더 나누지 말 것 (나누는 건 사용자가 구역 도구로 직접). 구역은 네모 또는 꼭짓점 도형(`zone(…, 표시 이름, [[x,z],…])`)이고, "값 내보내기"의 `[카메라 구역]` 줄에 `꼭짓점 …`이 있으면 그대로 확정한다. 브라우저에 저장된 옛 구역·카메라가 새 값을 가리므로 `sp11_mig_*` 식의 한 번짜리 정리 코드를 같이 넣을 것.
- **다듬은 모양 (블렌더)**: 목업은 가구·소품·문·인물(엄마·미희·아빠·괴물)을 도형 코드로 먼저 만든 뒤 `models/sp_remake.js`의 다듬은 모양으로 갈아 끼운다 (유니티와 같은 모양, 규칙은 `Tools/Blender/sp_furniture.py`·`sp_actors.py`, 음식은 `sp_food.py` — 도형의 이름·색·둥근 정도로 무엇인지 알아보므로 목업 쪽 도형을 바꾸면 규칙도 같이 볼 것). 목업에서 물건 모양 코드를 고치거나 새 물건을 만들면 다시 뽑는다: 목업 서버 켜기 → `sh Tools/MockupExport/export_house.sh <임시 폴더>` → `blender -b --factory-startup --python Tools/Blender/sp_house.py -- --dump <임시 폴더>/house_dump.html --mockup`. 짝이 안 맞은 물건은 도형 그대로 남고 브라우저 콘솔의 `RMK_STAT.miss`에 이름이 나온다. 주소 끝에 `?plain`을 붙이면 다듬기 전 도형으로 본다.

## 게임 글 (대사·조사 글·목표·안내)
- 글은 목업(`SP_1-1_mockup.html`)과 유니티(`Scripts/Demo/DemoGame*.cs` 등) 두 곳에 따로 적혀 있다. 한쪽을 고치면 다른 쪽도 같이 고칠 것.
  - 2026-12-31부터 집 이야기의 대사(목업의 `LINES`)는 유니티에서 `Scripts/Demo/DemoGame.Lines.cs`로 **자동 생성**된다 — 목업을 고친 뒤 `sh Tools/MockupExport/export_house.sh <임시 폴더>` → `<블렌더 파이썬> -X utf8 Tools/MockupExport/extract_story.py <임시 폴더>/house_dump.html`. 이 파일은 손으로 고치지 말 것. 목표 글·안내 글·호텔과 벽돌 복도의 글은 `DemoGame.cs`·`DemoGame.Front.cs`에 따로 적혀 있으니 같이 고친다.
- 표로 뽑기·다시 넣기: `Tools/Strings/sp_strings.py` (블렌더에 든 파이썬으로 실행 — `<블렌더 폴더>\5.2\python\bin\python.exe -X utf8 Tools/Strings/sp_strings.py export Docs/SurplusPerson/SP_Strings.xlsx` / `apply <고친 파일.xlsx> [--dry]`).
  사용자가 고친 엑셀을 보내면 `apply --dry`로 먼저 확인 → `apply` → "손볼 것" 목록(숫자가 끼어드는 글, 새 줄, 화자 바꿈)은 손으로 넣는다. 유니티 씬에는 글이 구워져 있으니 넣은 뒤 `Surplus Person > Build Demo Rooms`로 다시 만든다.
- **내 조사 지점**: 목업 편집 모드의 "조사" 도구(I)에서 바닥의 아무 자리나 찍어 조사 지점을 만들고 글을 적을 수 있다 (사용자 브라우저에만 저장됨). "값 내보내기"의 `[내 조사 지점]` 줄을 받으면 목업의 `FREE_BAKE` 목록에 그대로 넣어 확정한다.
- 화면 왼쪽 위의 **구역 이름·목표 글**은 목업 편집 모드의 "화면 글" 도구(H)에서도 고칠 수 있다 (사용자 브라우저에만 저장됨). 사용자가 "값 내보내기"를 붙여 주면 `[구역 표시 이름]`은 `zone(…,'표시 이름')`의 마지막 인자로, `[목표 글]`은 `goal('…')` 글과 `GOAL_LIST`(같은 글을 한 번 더 적어 둔 목록)에 같이 확정한다. 목표를 새로 만들 때도 `GOAL_LIST`에 한 줄 넣을 것. 같은 도구에서 구역 이름·목표 글의 **크기·글자색·외곽선 색(RGB)**도 고를 수 있다 — `[화면 글 모양]` 줄을 받으면 `HUDFX_DEF`에 확정한다 (색은 `#rrggbb`로 바꿔 넣음).

## 사용자 정보
- 작업자는 서사/기획 쪽 배경. 코드 설명은 짧고 쉽게, 결과 위주로 보고할 것.
- 응답 언어: 한국어

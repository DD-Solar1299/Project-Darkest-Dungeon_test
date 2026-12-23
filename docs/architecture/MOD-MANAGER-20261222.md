# 모드 관리 (tools.mod_manager) — 2026-12-22

요구사항: REQ-MOD-001 MOD-001~005, SDD-V2-MM-001. 원본 규칙표: Viewer 저장소 `docs/architecture/Mod-Manager-Rules-20261221/`.

## 구성

| 부분 | 파일 | 하는 일 |
|---|---|---|
| 규칙표 | `shared/models/mod_rules.py` | 규칙 이름·뜻·고치는 법(한국어·영어), 심각도, 근거, 검사 방법 |
| 모델 | `shared/models/mod_manager.py` | 모드 목록, 검사 결과, 순서 계획, 로그 비교 |
| 폴더 읽기 | `backend/discovery/mod_files.py` | 모드 폴더를 읽기만 함. 링크는 따라가지 않음 |
| 검사 | `backend/services/modding/mod_check.py` | `list`, `check`. 켠 모드를 위에서부터 받음 |
| DLL 비교 | `backend/services/modding/dll_check.py` | DLL이 찾는 게임 코드가 `Darkest.exe`에 있는지 비교 |
| 계획 | `backend/services/modding/mod_plan.py` | 프로필, 켜기, 순서, Save 순서 읽기, 로그 비교 |
| 저장 | `backend/settings/mod_plan_storage.py` | 앱 데이터 `mod_plans.json` |
| 읽기 명령 | `MODULE_READ`(`mods.list`, `mods.check`), `MOD_FOLDER` | 작업 스레드에서 실행. `MOD_FOLDER`는 먼저 보여 주고 확인 뒤 등록 |
| 화면 | `frontend/app/mod_manager_panel.py` | 모드와 순서 / 검사 결과 / 게임 로그 비교 |
| 문구 | `modules/mods.json` | 한국어·영어, 접두사 `alpha.mods.` |

검색 색인을 쓰지 않고 폴더를 직접 읽는다. 색인은 읽지 못하는 파일이 하나라도 있으면 그 모드 전체를 받지 않는데, 모드 관리는 바로 그런 모드를 설명해야 하기 때문이다.

## 가정

- 폴더 이름이 `262060`이면 Steam 창작마당, 아니면 로컬 모드로 등록한다.
- E03은 정적 결과가 실제 로그에 나오지 않아 심각도 1, 추정으로 낮췄다.
- C10(공용 캠핑 스킬 재정의)은 정상이라 규칙에 넣지 않고 `hero_classes` 차이를 무시한다.
- 순서와 켜기는 프로그램 안의 계획이다. 게임, 모드 폴더, Save에는 쓰지 않는다.

- L07은 `"이름".필드`처럼 띄어쓰기가 빠진 표기를 문제로 보지 않는다. 원본 게임 파일 11개에도 같은 표기가 있다.

## 실제 모드 확인 (2026-12-22)

사용자 PC의 게임 데이터와 모드 7개(LLE, 선워드, 버민타이드, 농장+, 검은 성물, 핏빛 궁정+, 병합 패치 시제품), seidoreiseijyo를 읽기 전용으로 가져와 Linux에서 검사했다. 글자 파일은 실제 내용이고, 그림과 소리는 목록의 SHA-256으로 대신했다(LLE는 글자 파일만). 원본 영웅과 DLC는 일부만 가져와서 T04R은 판단하지 않는다.

- 모드 7개, 파일 약 9,500개 검사에 1.6초.
- 2026-12-22 00:26 실행 로그와 비교: 이벤트 오류(R01)는 로그의 1건과 같았고, 로그의 없는 기벽(R03) 11종이 모두 정적 결과에 있었다. E03은 이번에도 로그와 겹치지 않아 추정으로 둔다.
- 실행 로그 4개를 읽었고, 가장 큰 로그 2개는 문제 줄 1,132개 중 1,111개, 1,076개 중 1,041개가 규칙에 연결됐다.
- 고친 것: 병합 패치가 합친 대상과 충돌한다고 나오던 것, L07의 띄어쓰기 오탐, 번역 도구가 남긴 파일(.bat, missing_*) 겹침.

## Save의 모드 순서 (2026-12-22, 사용자가 허락한 Save 사본으로 확인)

- `persist.game.json`의 `applied_ugcs_1_0`에서 번호 0이 목록 맨 위다. non-Steam `profile_1`(모드 10개, 12-21 08:43 저장)과 같은 날 08:41 실행 로그를 맞추면 게임이 기벽 행동 파일을 8, 7, 6, 5, 2번 모드 순으로 읽었다. 나중에 읽은 것이 이기므로 0번이 맨 위다. 기벽 목록도 원본과 같은 경로인 농장+ 파일 하나를 빼면 같은 순서다.
- 모드가 모두 꺼진 Save에는 `applied_ugcs_1_0`이 없다. `persistent_ugcs`는 지금 목록과 달라서 순서로 쓰지 않는다.
- Steam과 non-Steam은 파일 형식과 필드가 같고, 모드 이름 적는 법만 다르다.

| | Steam (`remote`) | non-Steam (`Darkest`) |
|---|---|---|
| 창작마당 모드 | `name`=창작마당 번호, `source`=`Steam` | 폴더에 복사한 모드라 아래와 같음 |
| 직접 넣은 모드 | `name`=project.xml의 Title, `source`=`mod_local_source` | 같음 |

- Title은 앞뒤 공백까지 그대로 적힌다. 비교할 때는 공백을 떼고, 같은 이름이 여럿이면 차례대로 짝짓는다.

## 순서 내보내기

'순서 내보내기'는 사용자가 고른 폴더 안에 새 폴더 `mod_order_<시각>`을 만들고 파일 3개를 쓴다(`mod_order_export.py`). 게임, Steam, 모드, Save 폴더는 거절한다. 게임에 적용하지는 않는다.

| 파일 | 읽는 쪽 | 형식 |
|---|---|---|
| `launch_options.json` | 게임(`-mod_profile <파일>`) | `{"version": 1, "mods": [{"name", "source"}]}`, 위가 먼저 |
| `mod_manager_profile.json` | 공식 모드 매니저의 프로필 가져오기 | 판 3. 항목마다 정해진 필드만 허용 |
| `README.txt` | 사람 | 순서, 쓰는 방법 두 가지 |

- 근거: 공식 모드 매니저 0.9.22의 `LaunchOptionsWriter`, `ProfileRepository`, `ModIdentity`, `GameLaunchService`를 읽어 확인했다. 모드 매니저는 `launch_options.json`을 실행할 때마다 직접 만들고, 가져오지는 않는다. 그래서 프로필 파일을 따로 만든다.
- 직접 넣은 모드의 `mod_guid`는 UUID v5(이름 공간 `4b72e757-…`, `saved-local-title:` + Title)여야 가져오기가 받아들인다. 창작마당 모드는 이름 공간 `da27297e-…`에 번호를 쓴다.
- Title은 project.xml에 적힌 공백까지 그대로 쓴다. 게임이 Title로 모드를 찾으므로 제목이 같은 모드는 위의 하나만 넣고 나머지는 빠졌다고 알린다.
- 폴더를 열 수 없는 모드, Title이 없는 직접 넣은 모드, 번호를 모르는 창작마당 모드도 빠졌다고 알린다.
- `-mod_profile`은 2026-10-30에 만들어진 `_windowsnosteam` 실행 파일에서 문자열로 확인했다. 옛 버전에 있는지는 모른다.
- 실제 게임과 모드 매니저에서 열어 보는 시험은 하지 않았다.

## DLL 모드와 검은 성물 경고

DLL은 바이트로만 읽는다. 불러오거나 실행하지 않는다(`dll_check.py`).

| 규칙 | 판단 | 근거 |
|---|---|---|
| L04 DLL 모드 | 게임 도구에 딸린 DLL(SDL2, fmod, glew32, steam_api 등)을 뺀 `.dll`이 있음 | 확인 |
| L08 게임 업데이트로 멈췄을 수 있음 | DLL 안의 32바이트 기록(주소, 길이, 기준점, 바이트와 마스크 위치)이 가리키는 게임 함수가 `Darkest.exe`에 없음. `28/72`는 72개 중 28개가 없다는 뜻. 기록이 없는 DLL은 알려진 게임 SHA-256(`4d78fbfa…`)을 요구하는지만 봄 | 추정 |
| L09 다키스트 던전 1용 모드를 검은 성물에 넣음 | 기본 게임이 검은 성물이고, 모드의 의뢰·전리품·골동품 파일이 게임에도 켠 모드에도 없는 몬스터, 골동품(종류), 기벽, 장신구를 가리킴. "검은 성물용으로 변환"으로 고친 사본을 만든다(BR-CONVERT-20261223.md) | 추정 |

- 비교하는 게임 파일은 `winmm.dll`이 있는 쪽의 `win64/Darkest.exe`이고, 없으면 `_windows`, `_windowsnosteam` 순이다. 32비트 게임이나 게임을 등록하지 않은 경우는 판단하지 않는다.
- L04와 L08을 고르면 "DLL 수정에서 열기"로 그 모드의 DLL을 연다(DLL-EDIT-20261223.md).
- DDModLoader용 DLL에는 기록이 없어 L04만 나온다. L08이 없다고 지금 게임에서 동작한다는 뜻은 아니다.
- 검은 성물은 영웅 `dredge`, `judicator`가 있고 `shared/quirk/quirk_library.json`이 없는 것으로 알아본다. 검은 성물 폴더를 기본 게임으로 등록해야 검사한다.
- 골동품은 모드가 게임의 `quest.types.json`을 통째로 바꿨을 때만 본다. 의뢰용 골동품은 `curio_props.csv`에 없어도 정상이라(검은 성물의 `quest_cache`, 농장+의 `sigil_rock`) 모드 자체 의뢰 파일로는 판단할 수 없다. 이름은 `curio_props.csv`와 게임이 이미 쓰는 이름으로 확인한다.
- 실제 파일 대조(2026-12-22): 누더기팩 V3-001의 DLL 13개에서 `check_code_contracts.py`와 빠진 수가 모두 같았다(TownRules 34/102, CurioReveal만 통과). TownRules 거부는 실행 로그로도 확인됐고 나머지는 정적 예측이다. 검은 성물에서 사용자가 본 시작 오류 7개(`necromancer_A`, `reliquary`, `iron_maiden`는 LLE, `cc_coven_signet`, `viscount_C`는 궁정+, `skull_altar`, `kleptomaniac`은 버민타이드)가 모두 나왔고, 검은 성물 자체 모드 4개(hexer, philo, thrall, veiled)는 나오지 않았다. 이 대조에서 검은 성물 몬스터는 폴더 목록으로 만든 빈 파일을 썼다.

## 병합 패치 알아보기

`project.xml`의 설명이 `Place it ABOVE: 이름, 이름.`으로 끝나면 병합 패치로 본다(P01~P03). 제목은 보지 않는다. 이름은 대상 모드의 Title이고, 같은 Title이 여럿이면 두 번째부터 ` (2)`가 붙는다.

## 등록

`dd_viewer/modules/mods.py`(화면 모듈, SCREEN-MODULES-20261222.md). 목록과 검사는 `MODULE_READ`의 `mods.list`, `mods.check`이고, 폴더 등록은 출처 등록부를 바꾸므로 별도 명령 `MOD_FOLDER`다.

## 남은 것

- 내보낸 순서 파일을 실제 게임과 공식 모드 매니저에서 열어 보기(내보내기 자체는 위 '순서 내보내기'로 끝남).
- 검사하지 않는 규칙: R05, R06, T19X.
- 실제 모드·Save·로그로 시험.
- 계획을 공식 모드 매니저의 `launch_options.json`으로 내보내기, 모드 사이 내용 비교, API·MCP 공개.

## 모드 생성으로 넘기기

검사 결과의 "모드 생성에서 합치기"와 목록의 "켜 둔 모드 합치기"는 모드 목록을 `dd1://tools.mod_builder?mods=`로 보낸다. 규칙은 [모드 생성 문서](MOD-BUILDER-20261222.md)의 "모드 관리에서 넘겨받기"에 있다.

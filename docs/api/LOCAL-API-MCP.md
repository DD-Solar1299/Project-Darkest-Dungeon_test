# 로컬 API와 MCP 연결 (SDD-API-001)

## 켜기
API는 기본으로 꺼져 있다. 설정 > CFG-09 AI 연동에서 "로컬 API 켜기"를 체크하면 다음 실행부터 같은 사용자 계정 전용 로컬 서버가 열린다(앱 데이터의 `api_settings.json`). 시험용으로 `--api` 실행 옵션도 있다(1등급만).

```
python -m dd_viewer --api
```

"확장 기능도 허용"을 함께 체크하면 2등급 메서드(화면 열기, 파일 미리보기, 번역 검사)도 쓸 수 있다. 쓰기·Export(3등급)는 API로 실행되지 않는다.

## MCP 클라이언트에 연결
MCP 연결 프로그램은 별도 프로그램(`dd1-mcp`)이다. 게임 데이터나 권한을 갖지 않고, 실행 중인 앱에 요청만 전달한다. 앱이 꺼져 있으면 도구 오류로 "start it with --api"라고 알려 준다.

프로그램만으로 모든 작업을 할 수 있고, AI 연결은 반복 작업·계산·초안을 맡기는 선택 기능이다. 설정 > CFG-09에 안내와 단추 세 개가 있다(`api/connect.py`).

- **Claude 데스크톱용 연결 파일 저장**: `.mcpb` 파일을 만든다. Claude 데스크톱의 설정 > 확장 프로그램에 끌어다 놓는다. 파일 안에는 이 PC에 설치된 `dd1-mcp`의 위치만 있으므로, 프로그램 폴더를 옮기면 다시 만든다.
- **연결 설정 복사**: 아래 모양의 글을 복사한다. LM Studio 등은 `mcp.json`에 붙여 넣는다.
- **도구를 줄인 연결 설정 복사**: `--basic`을 붙인다. 도구 11개만 보여 준다. 전체 목록은 글자 수가 약 65,000자라 문맥이 짧은 로컬 모델에는 너무 길 수 있다(실제 로컬 모델 시험은 아직 안 함).

```json
{
  "mcpServers": {
    "dd1-viewer": { "command": "C:\\...\\DD Viewer\\dd1-mcp.exe", "args": [] }
  }
}
```

설치용 폴더에는 `DD Viewer.exe` 옆에 `dd1-mcp.exe`가 있어 파이썬이 필요 없다. 파이썬으로 실행한 경우에는 그 파이썬과 `-m dd_viewer.api.mcp_adapter`가 들어간다.

도구 이름은 `dd1_data_search`처럼 밑줄만 쓴다. Claude 데스크톱은 이름에 점이 있는 도구가 하나라도 있으면 서버 전체를 거절한다고 알려져 있다(`^[a-zA-Z0-9_-]{1,64}$`). 이전 이름(`dd1.data.search`)으로 불러도 동작한다.

## 도구 (모두 읽기 전용, 원본 파일은 바꾸지 않음)
| MCP 도구 | API 메서드 |
|---|---|
| dd1_system_status | system.status |
| dd1_source_list | source.list |
| dd1_data_search | data.search |
| dd1_data_list | data.list |
| dd1_data_get | data.get |
| dd1_hero_get / build / codex / skins | hero.get / hero.build / hero.codex / hero.skins |
| dd1_catalog_list / dd1_catalog_get | catalog.list / catalog.get — 장신구·몬스터·던전·마을 건물·기벽·골동품·질병·효과·버프·스킬·미덕/고뇌·아이템·내레이션·일지·미디어 도감 15종 (목록 항목의 `ref`를 `record_ref`로) |
| dd1_translation_table | translation.table — 파일별 번역 키와 상태(누락, 원문과 같음, 기호 불일치 등) |
| dd1_loc_resolve | loc.resolve — 번역 키(최대 200개)로 글 찾기. 상태는 FOUND, SEVERAL(글이 여러 개, 게임이 무엇을 쓰는지는 정하지 않음), FALLBACK(대체 언어에만 있음), MISSING |
| dd1_hero_template_catalog / check_id | mod.hero_template.catalog / check_id — 새 영웅 모드 구성 요소 목록, 새 영웅 ID 검사 |
| dd1_hero_template_plan / check (2등급) | mod.hero_template.plan / check — 영웅 모드 파일 계획(쓰지 않음), 기존 모드 폴더 검사. 사용자가 지정한 폴더를 읽으므로 확장 허용 필요 |
| dd1.<화면 모듈 명령> | 화면 모듈이 자기 서비스의 `COMMANDS`에 "read"로 선언한 읽기 명령이 자동으로 붙는다: monster.list/viewer/build/codex/skin, dungeon.viewer/build/codex/skin, curio.list/viewer/codex/skin, hamlet.list/get, mods.list/check, resource.list/get, analysis.relations.*, analysis_systems.*, analysis_combat.*, analysis_balance.*, analysis_performance.sources, analysis_reports.sources/build, codex.choices. `"tier": 2`를 적은 명령은 확장 허용이 필요하다(analysis_performance.run — 오래 걸리고 그동안 화면 조회가 기다린다). 인자는 공통(language, text, filters, sort, page, source_types, source_ids). 원본 바이트·원문 텍스트를 돌려주는 monster.image/settings, dungeon.image/settings, curio.source, codex.record는 제외 |
<<<<<<< HEAD
| dd1.mod.builder.saved_copies / inspect_all / plan (2등급) | 모드 합치기 미리보기: 저장본 목록, 모드 내용, 합친 결과 계획과 충돌 |
| dd1.mod.dlc.inspect / plan (2등급) | DLC 폴더 만들기 미리보기 |
| dd1.mod.overwrite.plan / status (2등급) | 덮어쓰기 묶음 미리보기, 이미 만든 묶음의 적용 상태 |
| dd1.mod.br.plan (2등급) | 다키스트 던전 1용 모드의 검은 성물용 사본 미리보기(바꾸거나 빼는 것, 합치는 파일) |
| dd1.creation.ids / plans / requests | 등록된 자료의 ID 목록, 저장한 제작 계획 목록, 사용자가 외부 AI에 열어 둔 요청 |
| dd1.creation.samples (2등급) | 전투·퀘스트 양식의 출발점이 되는 게임 기록. 원문이 들어 있어 2등급이다. `filters`의 `names_only`로 ID만 보고, `ids`로 고른 기록을 받아 `samples` 인자로 넘긴다 |
| dd1.mod.creation.check / build / combine (2등급) | 시스템·오버홀 제작 미리보기: 계획 검사(`plan_id`로 저장한 계획 지정), 시스템 한 개의 파일(combat·quests는 `samples` 필요), 완성한 조각을 합친 모드 |
| dd1.mod.creation.tool_list / run_tool (2등급) | 사용자가 저장한 제작 도구 목록, 도구 결과 미리보기(`tool_id`로 지정, `answers`는 입력 칸 순서대로) |
| dd1.ui.open (2등급) | ui.open — `dd1://` 주소의 화면을 앱에 띄움 |
| dd1.file.read (2등급) | file.read — 영웅 관련 파일의 확정된 텍스트 미리보기(128KB까지) |
| dd1.loc.files / dd1.loc.diagnose (2등급) | loc.files / loc.diagnose — 번역 파일 목록·누락 검사 |
=======
| dd1_mod_builder_saved_copies / inspect_all / plan (2등급) | 모드 합치기 미리보기: 저장본 목록, 모드 내용, 합친 결과 계획과 충돌 |
| dd1_mod_dlc_inspect / plan (2등급) | DLC 폴더 만들기 미리보기 |
| dd1_mod_overwrite_plan / status (2등급) | 덮어쓰기 묶음 미리보기, 이미 만든 묶음의 적용 상태 |
| dd1_creation_ids / plans / requests | 등록된 자료의 ID 목록, 저장한 제작 계획 목록, 사용자가 외부 AI에 열어 둔 요청 |
| dd1_creation_samples (2등급) | 전투·퀘스트 양식의 출발점이 되는 게임 기록. 원문이 들어 있어 2등급이다. `filters`의 `names_only`로 ID만 보고, `ids`로 고른 기록을 받아 `samples` 인자로 넘긴다 |
| dd1_mod_creation_check / build / combine (2등급) | 시스템·오버홀 제작 미리보기: 계획 검사(`plan_id`로 저장한 계획 지정), 시스템 한 개의 파일(combat·quests는 `samples` 필요), 완성한 조각을 합친 모드 |
| dd1_mod_creation_tool_list / run_tool (2등급) | 사용자가 저장한 제작 도구 목록, 도구 결과 미리보기(`tool_id`로 지정, `answers`는 입력 칸 순서대로) |
| dd1_ui_open (2등급) | ui.open — `dd1://` 주소의 화면을 앱에 띄움 |
| dd1_file_read (2등급) | file.read — 영웅 관련 파일의 확정된 텍스트 미리보기(128KB까지) |
| dd1_loc_files / dd1_loc_diagnose (2등급) | loc.files / loc.diagnose — 번역 파일 목록·누락 검사 |
>>>>>>> origin/main

2등급 도구는 앱이 확장 기능을 허용할 때만 MCP 도구 목록에 나타난다.

검색 결과 항목의 `record_ref`와 페이지의 `index_revision`을 그대로 넘겨 상세를 조회한다. 파일 경로와 원본 파일 내용은 내보내지 않는다.

## 프로토콜
- 앱 API: JSON-RPC 2.0, UTF-8 JSON 한 줄 = 메시지 하나, Qt QLocalServer(Windows 명명 파이프, macOS·Linux Unix 소켓).
- MCP: 두 방식을 한 프로그램에서 함께 지원한다.
  - 2026-07-28 무상태 방식: 요청마다 `_meta`에 `io.modelcontextprotocol/protocolVersion`과 `clientCapabilities`가 있어야 한다. `server/discover`, `tools/list`, `tools/call`을 지원하고, 모르는 버전은 오류 -32022와 지원 버전 목록으로 답한다.
  - 2025-11-25와 그 이전: `initialize` 방식.
- 폴더를 읽는 2등급 명령은 화면을 멈추지 않도록 별도 스레드에서 한 번에 하나씩 실행한다(대기 최대 8개, 넘으면 다시 시도하라는 CONFLICT).

## Workspace 사본 (가정, 2026-12-21)
API는 Workspace 사본의 목록·계획 미리보기·확정을 하지 않는다. 사본 세션은 앱 화면과 상태(후보 목록, 대기 중인 계획, 스킨 계획)를 함께 쓰므로, API 호출이 사용자가 화면에서 하던 작업을 지울 수 있기 때문이다. 외부 프로그램은 `ui.open`으로 `dd1://data.workspace` 화면을 열고, 사용자가 앱에서 고르고 확정한다. 세션 분리가 생기면 "API는 계획 미리보기까지, 확정은 화면 승인"으로 넓힌다.

## 영웅 제작 틀 쓰기 (가정, 2026-12-22)
`mod.hero_template.write`(파일 묶음 생성)는 API·MCP에 열지 않는다. 쓰기는 앱 화면 승인 규칙을 따른다. 외부 프로그램은 `ui.open`으로 영웅 제작 화면을 열어 입력 칸을 채우고, 사용자가 앱에서 확인 후 만든다. 화면 주소는 `hero_template.ADDRESS`를 따른다(PR 11 이후 `dd1://hero.settings?new=hero&id=..&base=..`, 그 전에는 `dd1://tools.mod_builder?kind=hero&id=..&base=..`). API 코드는 주소를 직접 쓰지 않으므로 화면 이동만 바뀐다.

## 모드 도구 쓰기 (가정, 2026-12-23)
모드 합치기·DLC·덮어쓰기 묶음·시스템·오버홀 제작은 미리보기(plan)까지만 API에 연다. 저장·쓰기(`mod.builder.save`, `mod.dlc.write`, `mod.overwrite.write`, `mod.br.write`, `mod.creation.save_*`·`write_tool`)는 앱 화면에서 사용자가 실행한다. 긴 목록은 기본 200줄로 줄이고(`max_rows`로 1~5000), 줄인 목록의 원래 길이는 `cut`에 적는다. 몬스터·던전·골동품·마을·도감의 모드 만들기 계획은 원문 텍스트가 있어야 해서 열지 않으며, `ui.open`으로 해당 설정 화면을 연다.

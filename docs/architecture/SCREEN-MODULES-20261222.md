# 화면 모듈 등록 (공통 뼈대 분리, 2026-12-22)

새 화면은 공통 파일(bootstrap.py, shell.py, navigation.py, Alpha/delta.json, 키 개수 시험)을 고치지 않고
**자기 파일만 추가**해서 붙인다. 앱은 시작할 때 `src/dd_viewer/modules/` 안의 파일을 모두 읽는다.

## 등록 파일 하나: `src/dd_viewer/modules/<이름>.py`

```python
from dd_viewer.modules import ScreenModule, ModuleGroup, ModuleRoute

MODULE = ScreenModule(
    module_id="analysis",                       # 소문자, 문구 접두사 alpha.analysis.
    groups=(ModuleGroup("analysis", "분석 및 연구", "Analysis & Research", icon="book", after="codex"),),
    routes=(ModuleRoute("analysis.relations", "데이터 관계 탐색기", "Data Relations"),  # 새 경로
            "monster.viewer"),                  # 이미 있는 경로 id는 문자열로: 켜고 이 모듈이 맡음
    panel="dd_viewer.frontend.app.analysis_panel:AnalysisPanel",       # Class(shell, bridge)
    address_params=frozenset({"type", "id", "source"}),                # dd1://<경로>?type=..&id=..
    read_scope="analysis",                      # Query.scope가 "analysis" 또는 "analysis.<x>"
    service="dd_viewer.backend.services.analysis.relations:create",    # create(store) -> 서비스
    strings="analysis.json",                    # modules/analysis.json {"ko": {...}, "en": {...}}
)
```

- 모듈 파일은 데이터만 둔다(문자열·튜플). 패널·서비스는 `"패키지.모듈:이름"` 문자열로 적고, 앱이 필요할 때 import한다.
- 켜지는 경로 = `routes`에 적은 모든 경로(+ 아래 `categories`의 경로). 다른 모듈과 같은 경로를 맡으면 시작할 때 오류.
- 새 대분류는 `groups`에, 위치는 `after=<기존 대분류 id>`(없으면 맨 끝). 아이콘 키: folder, star, shield, skull, box, map, home, book.
- 메뉴 이름: `menu.<경로>` 공통 문구가 있으면 그것, 없으면 `ModuleRoute`/`ModuleGroup`의 ko/en.

## 앱 정보

`from dd_viewer.modules import app_context` → `app_context().app_root`(앱 데이터 폴더), `.protected_roots`(쓰면 안 되는 폴더), `.workspace_saves()`(모드 내보내기와 같은 작업공간 저장소). 패널·서비스 factory 안에서 부른다.

## 패널

`translate()`, `show_route(route)`(자기 경로면 보이고 아니면 숨김), 주소 매개변수를 받으면 `open_params(route, params)`.
패널 하나가 여러 경로를 맡을 수 있다. 모듈이 맡은 경로는 공통 카탈로그 화면보다 우선한다(예: `curio.list`).
선언하지 않은 매개변수가 오면 주소는 "지원 안 함"으로 거절된다.

## 읽기 명령

`ReadCommand(ReadOperation.MODULE_READ, query=Query(scope="analysis.relations", ...), source_types=(...))`
→ `service.read(query, allowed_sources=ids, scopes=SourceScopes, cancelled=fn) -> Result`.
허용 출처(차단·다른 종류 제외)는 세션이 거른다. API·MCP 노출은 이 명령 하나에 이름만 붙이면 된다.

## 문구

`modules/<이름>.json` = `{"ko": {...}, "en": {...}}`, 키는 모두 `alpha.<module_id>.`로 시작.
한국어 UI는 ko, 나머지 언어는 en. 공통 문구·delta와 키가 겹치면 시험이 실패한다. ko·en 키 목록이 같아야 한다.
`Alpha/delta.json`은 이제 새 키를 받지 않는다(기존 키 개수 시험은 하한으로 바뀜).

## 공통 카탈로그(도감 등) 확장

- `categories=({"category_id": "skill", "route_id": "codex.skill", "entity_types": ("codex_skill",), "name_key": None, "description_key": None, "ko": "스킬", "en": "Skills"},)`
  + `catalog_provider="패키지.모듈:create"` → `create(store)`가 `list(query, allowed_sources=)`, `find(category_id, data_id, allowed_sources=, source_id=)`,
  `detail(ref, allowed_sources=, language=, expected_index_revision=)`를 가진 객체. CatalogService가 그 대분류를 이 객체로 넘긴다.
  공통 카탈로그 화면과 `?id=`/`?q=` 주소가 그대로 쓰인다.
- `catalog_sections="패키지.모듈:함수"` → `함수(category_id, ref, snapshot, allowed, language, store)`가 돌려준 `CatalogSection`들을 기존 상세 뒤에 붙인다.
- 상세의 `image_path`를 제공자가 채우면 아이콘은 그 경로로 찾는다.

## 시험

`tests/unit/test_screen_modules.py`: 견본 모듈(`tests/unit/screen_module_sample`)로 새 대분류·경로, 기존 경로 인수, 카탈로그보다 우선,
주소 매개변수, MODULE_READ, 문구를 확인하고, 실제 모듈 파일 전부의 형식·ko/en 짝·키 겹침을 검사한다.

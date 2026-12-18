# Alpha 프론트엔드 ↔ Beta 제품 개발 인계 확인 v0.1
2026-12-09 KST · REVIEW / PROPOSED_HANDOFF / UX-10 HOLD / V2-V3 FULL TASKS NO-GO
사용자 요청에 따른 현행 상태 검토 및 인계 제안. 공식 SDD/PLAN/AC/TV/기술 게이트 및 제품 코드 변경 없음.

## 1. 구현 구조 및 범위 구분
공식 통합 요구사항의 V1 Alpha와 V3 Beta는 출시 범위다. PR79의 V3 Alpha는 V3 UI 검토·프론트엔드 제작 작업명이며 V1 제품 Alpha의 대체나 V3 제품 출시 승인 아님. 별도 Beta BUX01 기록도 이 구분을 명시한다.
실제 확인: PR79 open draft, branch feature/v3-alpha-frontend-review, 검토 소스 7c737cfed62b855e85a1fb11d676248c2d84e0b7; 조회한 main 81e21c07e6b7ed2a9e4f441281ff7e138d186443. main의 bootstrap.py는 AppShell, RouteRegistry, TaskBridge, FavoriteService, SettingsService, DiagnosticService를 구성하고 기존 Qt Widgets의 GroupWidget/IntentToolButton/SelectField/ScrollContainer/SummaryCard/NavigationState/ReadPanel/WorkspacePage 등을 사용한다. 기존 서비스 연결을 유지해야 한다.
review/v3-alpha/alpha.html은 단일 오프라인 HTML, launch.py는 14개 원본 언어 카탈로그 projection 일치 검사를 한 뒤 격리 QWebEngine으로 표시하는 검토 호스트. 실제 게임/서비스 bridge가 없고 외부 요청 제한, 종료 처리만 존재. native Qt Widgets 교체 결정 아님.
권장(미승인 기술 변경 아님): 기존 native Qt Widgets를 제품 기준으로 유지. Alpha가 실제 제품용 프론트엔드 위젯/상태/adapter interface까지 제작·검증하고 Beta는 해당 UI를 재작성하지 않고 실제 승인 서비스·DTO를 연결. HTML은 시각 검수 및 회귀 참고. WebEngine 제품 전환이 필요하다면 별도 설계 변경 및 A02/A03 등 관련 검증을 거쳐야 하며 이번 범위 밖.
재사용 직접: JSON 화면 정의/route·subview 식별자·기존 키와 원본 locale 자료(승인 후 정식 경로 사용), 의미 토큰/아이콘 SVG 원본 후보, 테스트 시나리오·공통 상태 규칙. 기존 Qt 컴포넌트 및 실제 V1 화면 자체는 재사용 우선. 변환 필요: HTML DOM/CSS/JS 이벤트→QWidget layout/QSS/QPalette/Qt signal-slot/presenter, 상태 소유·정확 ref·비동기 작업·dirty/back/접근성/실제 preview. DOM 패널을 Qt 완성 코드로 간주하지 않음. 화면별 레이아웃과 코드 재사용 구분.

## 2. 현재 제작 결과
10대분류/55소분류 + Home/Favorites/Settings 3 global, P09 내부 30 후보(독립 sidebar 아님). 298 전문 탭, 652 패널 인스턴스, 203 공유 패널 정의, 설정 13 탭. 수치는 UI 구조이며 고유 위젯/완성 요구사항 수 아님. UX04 색 토큰 및 UX07 영웅 6/UX08 기타 V1/P09 계승·신규 profile 연결. 49 계승+6 신규 route. 72개 후보 및 V2 784 분류를 V3 전수 승인으로 오해 금지.
실제 알파 세션 동작: 메뉴/메뉴 검색(데이터 검색 아님), 탭, 일부 목록/구성/skin 표시 상태 전환, 별도 모드관리 scope, 테마/언어, 페이지 즐겨찾기, Back, 출처 staged apply/cancel. 실제 검색/레코드/정확 참조, 레코드 Favorite/Pin, 저장/검증/출력, game localization, Spine, 전투 및 계산, 영속 설정/복구 미연동. 값 —/미조회, 데이터 조작 차단, 가짜 성공/게임 데이터 없음. UI 검토 상태는 제품 업무 상태와 별개. 영웅 8+8/HSET14/스킨3열, CS 독립, 비영웅 일부는 P09 기반 후보. 신규 사용자 검수 필요.
공통: AppShell, 메뉴, 선택/검색/정렬/필터, 목록·카드/상세, Raw/Related/LOC/Source, Pin/Favorite, Compare, Validation, Modal, 상태 및 Preview. 전문: 영웅 Build/Skin/HSET, 몬스터 Encounter, 골동품 상호작용, 던전/마을 Scene, 도감 분류, 분석별 결과, 모드/번역/문서 등. 실제 세부 위젯 및 상태 전수 매핑은 Alpha 잔여. Beta의 UI 추가는 실제 서비스 결과·기술 제약에 따른 최소 보완 및 제품 검수에 제한; 공통 구조나 화면 신규 재제작은 Alpha 담당 원칙.

## 3. 연동 경계 및 화면별 계약
P09 및 B02~B06 최신 설계 우선. P09 owner/port는 UNBOUND_DESIGN_CANDIDATE이며 실제 승인된 API/DTO로 착각하지 않는다. B02 TARGET_CONTRACT_CONSOLIDATION_PARTIAL / ACTUAL_BINDINGS_OPEN; B03 scoped design with gates, P03 PARTIAL; B06 선행 능력 PARTIAL / FULL TASKS NO-GO. 구체 DTO 중첩·실제 DI/저장/기술 검증은 관련 최신 원문 적용. 기존 V1 API 유지, 임의 신규 포트·enum/모듈/간선/범용 payload 금지. 사용자 입력 DTO와 owner 검증 capability/approval 별개.
공유 인터페이스 후보(확정 API 아님): RouteDescriptor/NavigationIntent/NavigationContext/RouteResolution의 exact RecordRef/SourceRef/FileRef/workspace/build ref, revision vector 및 request generation; 기존 typed Result/RequestContext/TaskRef 계약, 지원/권한/실행 결과/근거. UI 이벤트 query/filter/sort/selection/tab/navigation/preview/change/validate/approve/commit는 실제 지원 port에만 매핑; request generation 및 index/record/workspace revision 일치, stale 무시(실제 receipt 보존), busy/empty/partial/unknown/error/cancel/unsupported 분리, 0/미확인 분리. Back100 실제 이동 문맥, dirty 유지, 교체/종료 save/discard/cancel, 정확 참조 누락/모호/제외 구분. Scope Apply는 generation, 재스캔/index 증가 아님. P01/P02 기존 간선만; P02→A19 금지(P01 신뢰 projection); A09 메타데이터 resolver, A11/I11 앱 설정·등록, A13 Workspace writer, A17 별도 패키지, A18 문서, 원본/Save RO. UI에서 FS/DB/parser 직접 호출 금지. NM009 exact context 조건부, NM010/011 CS에서 구성 가져오기, 자동 실행/역전파 금지.
아래 55행은 manifest/P09의 owner 후보와 프로파일에 따른 **UI 입출력 인계 후보**(구체 DTO 필드 계약/실제 지원/AC 승인 아님). 실제 이벤트-메서드-DTO-ResultStatus-상태-요구사항 양방향 행별 표는 FA-04/05와 BUX02/03 및 B02 대조 후 공동 확정.
| Route | owner 후보 | 입력/이벤트 문맥 후보 | 출력/표시 후보 | 연결 |
|---|---|---|---|---|
| data.base | A05, A06, A08 | 출처·경로·선택/검색 조건 | 파일·메타데이터·검사/근거 | UNBOUND |
| data.local | A05, A06, A08 | 출처·경로·선택/검색 조건 | 파일·메타데이터·검사/근거 | UNBOUND |
| data.steam | A05, A06, A08 | 출처·경로·선택/검색 조건 | 파일·메타데이터·검사/근거 | UNBOUND |
| data.custom | A05, A06, A08 | 출처·경로·선택/검색 조건 | 파일·메타데이터·검사/근거 | UNBOUND |
| data.workspace | A13, A14 | 정확 Workspace·revision·변경 초안 | Diff/검증/commit receipt·복구 상태 | UNBOUND |
| data.export | A17 | committed Workspace·출력 계획·별도 승인 | 패키지 계획/검증/실제 출력 receipt | UNBOUND |
| hero.list | A05, A06 | 검색·필터·정렬·scope·정확 선택 | 목록/카드 projection·개수·coverage | UNBOUND |
| hero.viewer | A06, A08, A12 | exact ref·skin/action/level·preview intent | 정보/Raw/LOC/Related 및 runtime 상태 | UNBOUND |
| hero.build | A06, A11 | exact hero·가상 장비/스킬/직접값 | BuildSnapshot·검증된 계산/비교·미확인 | UNBOUND |
| hero.codex | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| hero.skin | A12, A13, A14 | exact ref·후보/슬롯/FX·계획 | 자원/preview·계획/Diff/검증 | UNBOUND |
| hero.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| monster.list | A05, A06 | 검색·필터·정렬·scope·정확 선택 | 목록/카드 projection·개수·coverage | UNBOUND |
| monster.viewer | A06, A08, A12 | exact ref·skin/action/level·preview intent | 정보/Raw/LOC/Related 및 runtime 상태 | UNBOUND |
| monster.build | A06, A08 | exact dungeon/encounter·선택 | 출현/구성/조건·근거 | UNBOUND |
| monster.codex | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| monster.skin | A12, A13, A14 | exact ref·후보/슬롯/FX·계획 | 자원/preview·계획/Diff/검증 | UNBOUND |
| monster.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| curio.list | A05, A06 | 검색·필터·정렬·scope·정확 선택 | 목록/카드 projection·개수·coverage | UNBOUND |
| curio.viewer | A06, A08, A12 | exact ref·skin/action/level·preview intent | 정보/Raw/LOC/Related 및 runtime 상태 | UNBOUND |
| curio.codex | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| curio.skin | A12, A13, A14 | exact ref·후보/슬롯/FX·계획 | 자원/preview·계획/Diff/검증 | UNBOUND |
| curio.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| dungeon.list | A05, A06 | 검색·필터·정렬·scope·정확 선택 | 목록/카드 projection·개수·coverage | UNBOUND |
| dungeon.viewer | A06, A08, A12 | exact ref·skin/action/level·preview intent | 정보/Raw/LOC/Related 및 runtime 상태 | UNBOUND |
| dungeon.build | A06, A13, A14 | exact scene/Workspace·선택/배치 draft | 장면/속성·Diff/검증 | UNBOUND |
| dungeon.codex | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| dungeon.skin | A12, A13, A14 | exact ref·후보/슬롯/FX·계획 | 자원/preview·계획/Diff/검증 | UNBOUND |
| dungeon.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| hamlet.list | A06, A12 | exact 시설/영역·선택 | 시설/장면·근거 | UNBOUND |
| hamlet.viewer | A06, A08, A12 | exact ref·skin/action/level·preview intent | 정보/Raw/LOC/Related 및 runtime 상태 | UNBOUND |
| hamlet.build | A06, A13, A14 | exact scene/Workspace·선택/배치 draft | 장면/속성·Diff/검증 | UNBOUND |
| hamlet.codex | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| hamlet.skin | A12, A13, A14 | exact ref·후보/슬롯/FX·계획 | 자원/preview·계획/Diff/검증 | UNBOUND |
| hamlet.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| codex.quirk_disease | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.buff | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.trinket | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.item | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.effect | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.affliction | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.journal | A06, A08 | exact ref·분류·조회 조건 | 정의/대사/관련·근거 | UNBOUND |
| codex.raw_data | A06, A08 | 유형·정확 FileRef/RecordRef | 원문·출처/참조·지원 미리보기 | UNBOUND |
| codex.settings | A13, A14 | exact Workspace·field/ref·draft revision | 원본/저장본/변경·검증/commit receipt | UNBOUND |
| analysis.relations | A08 | exact 시작점·scope·방향 | 관계 경로/그래프·근거 | UNBOUND |
| analysis.systems | A06 | 규칙·조건·scope | 규칙 평가/근거·미확인 | UNBOUND |
| analysis.combat | A06 | 양 진영/구성 snapshot·skill/target·step | 가상 단계 결과·근거·검증 상태 | UNBOUND |
| analysis.balance | A06 | 비교 범위·지표 | 비교/분모·근거 | UNBOUND |
| analysis.performance | A19 | 측정 범위·방법 | 관측/정적 구분·근거 | UNBOUND |
| report.main | A06, A18 | scope·지표·템플릿 | 표/차트·근거/시점 | UNBOUND |
| tools.mod_manager | A15, A11 | 설치 모드·프로필·독립 scope·계획 | 차이/의존성/충돌·순서 후보 | UNBOUND |
| tools.mod_builder | A16, A13, A14 | Workspace·선택 구성·제작 계획 | 구성/병합·검증/작업 결과 | UNBOUND |
| tools.batch_automation | A13, A14 | 대상·규칙·dry-run·별도 승인 | Diff/검증·승인 후 receipt | UNBOUND |
| tools.document_export | A18 | 대상·형식·템플릿·고정 데이터셋 | 문서 미리보기/검증·출력 receipt | UNBOUND |
| tools.resource_manager | A07, A12, A13, A14 | exact 자원/entry·언어·편집 draft | 미리보기/참조·번역 후보/검증 | UNBOUND |
P09 명시 예: A08.trace_relation_paths(RelationPathRequest, RequestContext)→Result[RelationPathProjection]; A06.evaluate_rule_scope(RuleEvaluationRequest, RequestContext)→Result[RuleEvaluationProjection]; A06.simulate_combat_step(CombatStepRequest, RequestContext)→Result[CombatStepProjection]; A06.compare_battle_metrics(BattleMetricRequest, RequestContext)→Result[BattleMetricProjection]; A19.summarize_measurements(MeasurementRequest, RequestContext)→Result[MeasurementProjection] via P01; A13.preview_batch_rule(BatchRuleRequest, RequestContext)→Result[BatchRuleProjection]. 모두 후보, 실구현 아님. A15.analyze_mod_difference/propose_advanced_order, A07.propose_translation_candidates, A06.review_technique/analyze_play_history 및 기타 P09 bindings는 원문 참조. 실제 서비스 연결 전 B02 최신 typed 계약 대조.
공유 인계 항목: route/subview·REQ/AC/TV 및 revision; UI component ID/props/input-output/event/state; owner/caller/method/exact DTO/Result/guards; capability and disabled reason; async generation/revision; sample/test provenance; commit/검증. 실제 DTO 결과에 따라 필드/표/그래프, 정확 선택, 비동기/오류, validation/approval/receipt 등의 구조 수정 필요 가능. API 변경은 계약 검토로 처리, Beta가 HTML 상태를 서비스 계약으로 정하지 않음.

## 4. 다국어·UI 변경
14×1189=16646 원본 항목 blob 일치; 182 기존 키 연결, 163 신규 EN/KO 후보는 ko-x-project에도 KO 후보, 다른 11개 영어 fallback. 공식 카탈로그 수정/승인 없음. language-delta-draft.json을 기준으로 기존 키 의미/placeholder/문맥 확인 후 신규/변경/누락만 리뷰, 승인된 정식 카탈로그에 증분 반영; UTF-8/중복/변수/폴백/문자열 길이/재시작/override/언어 독립 검증. review 사본과 제품 카탈로그 중복 권위 금지. UI 언어와 게임 데이터 언어 독립.
하단 Data Sources 4개 체크 dropdown·적용/취소·빈 scope/Records 분리, 열린 chevron 아래·닫힌 오른쪽, Hover/고정 동일 열림, 10대분류 아이콘은 HTML 반영. 모의 DOM 검증 범위, native Qt 제품 동일 구현/실제 브라우저 검증 아직 없음. 설계 픽셀 조절 및 강제 상태 도구는 제품 일반 UI 제외; 승인 사용자 설정/모드 편집 및 진단 유지.

## 5. 병행 및 PR 인계
PR79는 review 영역, 현행 head 7c737cfed62b855e85a1fb11d676248c2d84e0b7. 현재 main/제품 기존 V1 Tasks를 건드리지 않음. Beta에서 최신 main의 실제 구현 및 승인 계약/게이트를 먼저 확인하고 별도 브랜치. PR79 전체를 지금 main에 병합하거나 HTML을 native UI 대신 연결하지 않음. Alpha에서 공통/전문 위젯/프론트엔드 adapter·언어/UX 완성 후 고정 commit+명세+검사, Beta에 선택적 재사용 대상으로 인계. Native 제품 연결 변경은 제품 경로별 승인/충돌/테스트 검토 후 별도 PR로 이관, 충돌 시 공통 계약 기준 대조, 같은 파일 동시 수정 금지. 기존 14 카탈로그 원본 유지 및 정식 경로 단일화. 이 인계 문서는 문서 전용 변경이며 병합/구현 승인 아님.
Alpha 담당 FA02~04 전문 UI/언어/요구 추적, FA05 native 제품 frontend 구현과 typed adapter 경계(미지원 안전 상태), FA06 배치/DPI, FA07 브라우저+실제 Qt UI 검증, FA08 사용자 UI 검수 및 승인 요청. Beta 담당 기존 V1 Tasks/선행 증거, V2/V3 승인 상세 계약과 실제 서비스·DB·파싱·권한·기술 검증, 승인된 범위 연결/통합 테스트/UAT/패키징. Alpha와 병행 독립 설계/검증 가능하되 V2/V3 전체 Tasks 승인 없음; 제한 후보도 별도 승인.
현재 구문 PASS/모의 DOM 2019 한 회차, 14 blob 일치; 실제 브라우저/Qt/Windows DPI/접근성/제품 AC/TV NOT_RUN. 55 전수 상세 REQ/AC/TV 및 V3 component 적용성 미완료. 제품 Alpha/Beta 이름 구분 및 기존 사용자 검수 이력 유지; v0.2 신규 변경 검수 대기.
## 6. 종료 및 서비스 연결 기준(제안, 기존 gate 대체 아님)
Alpha 종료: (a) 해당 버전 최신 요구사항-UI/비UI 책임/AC/TV 추적, 전 화면·내부 진입·상태/이벤트 확정 및 미지원 명시; (b) native 제품용 위젯/공통 UX/전문 UI와 mock/typed adapter 조작, 기존 V1 회귀 없이 실제 실행; (c) 신규 언어 검수/14개 전환/폴백/재시작/override, 정확 메뉴와 사용자 변경; (d) Windows Qt 실제 1920/1280/800·DPI·키보드·IME·접근성·실제 레이아웃 검증, 브라우저 리뷰 결과; (e) 실제 서비스 미연동은 명시적으로 차단하고 UI-only 검수 통과, 사용자 검수/별도 UX10 승인·인계 기록. Backend 미구현 자체는 Alpha UI 종료를 막지 않되 실제 제품 frontend 실행/계약 검증을 생략하지 않음. 현재 미충족.
Beta 연결 시작(개별 승인 기능): 관련 버전 Tasks/제한 범위 승인, 최신 B02 정확 typed API·DTO 및 UI 이벤트/owner·permission·capability, 선행 구현과 실제 검증 증거(B06 등), 관련 A01~A06/저장/런타임/권리/효과 게이트, 안전 adapter 및 테스트 준비, 변경 범위 분리/통합 검증 PR. 전체 Alpha 완료 전에도 이미 승인된 개별 기능의 독립 구현/계약 검증 가능; 실제 서비스 연결은 해당 범위 승인 확인 후만. 미승인 V2/V3 일괄 활성화 금지. 제품 Beta 완료는 실제 전체 기능/통합·성능·안전·복구·UAT/패키징 별도.

## 7. 고정 자료
- [UI/UX 통합 문서 §16](https://app.notion.com/p/430c68f5db4c815c8aded80522af44e0), [요구사항 통합](https://app.notion.com/p/430c68f5db4c81e09590d863c53212b2), [설계 통합](https://app.notion.com/p/430c68f5db4c8192a9b6fa280deb5948)
- [Alpha HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/alpha.html), [화면 정의](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/screen-specs.json), [manifest](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/manifest.json), [언어 차이](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/language-delta-draft.json), [실행 호스트](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/launch.py), [검증](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/verify-model.cjs), [상세 제작](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7c737cfed62b855e85a1fb11d676248c2d84e0b7/review/v3-alpha/FA-02-04-SPECIALIST-SCREENS.md)
- [PR79](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/79), [BUX01 최신 매핑](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/606ac98a984b2adb1aac7cd45b1145d1dac56096/docs/uiux-lab/V3-BETA-UIUX-MAPPING.md), [P09](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json)
- [B02](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/abff9d3d708924fde87b94c71c493483a7810318/docs/architecture/B02-V2-V3-PORT-AND-NESTED-DTO-CONSOLIDATION_v0.1.json), [B03](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/52f64e3dd43174aa33e48d22188f513ce8fe470a/docs/architecture/B03-V2-V3-PERSISTENCE-TRANSACTION-AND-MIGRATION-CONTRACT_v0.1.json), [B06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/33cdc10793d6c0e86dc44fcc45ece67078321ae1/docs/architecture/B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json); B04/B05 및 이후 보완은 설계 통합 허브 최신 원문 참조.
- [UI 언어 기준 인계](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9dd596795d403e9b7a391510f439e83645cdac40/docs/architecture/ui-terminology/UI-LANGUAGE-BASELINE-HANDOFF_v1.0.md), catalog pin eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1.
다음: Alpha FA02~04 전문 위젯/언어/개별 추적 및 FA05 준비, Beta BUX02/03에서 공유 계약 검토. 이번 실제 제품 시험 재실행 없음.

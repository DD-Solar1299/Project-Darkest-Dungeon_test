# SDD — AI 현행 작업용 계약 색인 및 본문 v0.3

2026-12-10 KST. 작성 기록과 현행 계약 분리. 기존 승인 원문·ID·Revision·AC/TV가 권위. 이 파일은 파생 작업용이며 승인 변경 없음. R1~R6 1차 통합 종료; 개별 의미·물리 계약 및 제품 시험 PARTIAL. V1 동결·독립 기술 검증/개발 병행, V2/V3 전체 Tasks NO-GO·제한 범위 별도 승인.

## 조회 순서
1. 작업 버전/기능/REQ ID를 식별하고 해당 Notion 하위 영역 또는 아래 정확한 절만 조회.
2. 승인 원문 및 해당 Revision, 변경 승인, 현재 코드/실제 gate를 대조. 후보 계약을 승인·실행 API로 간주 금지. 불명확하면 OPEN.
3. 입력·출력·owner·권한·오류·AC/TV를 확인한 범위만 구현하고 실제 증거를 Tasks/Verify에 기록. 전체 본문이나 과거 기록을 매번 읽지 않는다.
4. 변경 시 owner 원문과 해당 현행 절만 갱신. 제작자 상태는 WORK-AREA-001에만 기록. 중복 DB/관리 ID 없음.

| 대상 | Notion 선택 조회 |
| --- | --- |
| 공통/기능별 REQ | [요구사항 01](https://app.notion.com/p/431c68f5db4c812b82cfdc849f4c2ad9) |
| 적용 버전·Revision | [요구사항 02](https://app.notion.com/p/431c68f5db4c81d6a3e6ef826f630943) |
| AC/TV/Inventory | [요구사항 03](https://app.notion.com/p/431c68f5db4c818c8129e40ad5d21528) |
| 상위 정책/계약 | [설계 01](https://app.notion.com/p/431c68f5db4c8149b60bd490f1d9c111) |
| 데이터/API/저장 | [설계 02](https://app.notion.com/p/431c68f5db4c81778404edba9c9250d3) |
| UI/Route/언어 | [설계 03](https://app.notion.com/p/431c68f5db4c8157b5aaee0a1f52b5fd) |
| 버전 증분 | [설계 04](https://app.notion.com/p/431c68f5db4c810b85a1c172cafa5ac0) |
| 권한/검증/인계 | [설계 05](https://app.notion.com/p/431c68f5db4c815fb97fe20b57f0793b) |
| 제작자 현황 | [WORK-AREA-001](https://app.notion.com/p/430c68f5db4c810b903df98dcce3d0ac) |

과거 감사·선정 원문·충돌 판정: [R1~R6 고정 이력](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0bea99917376a5e64aac5ac9b8bed4886331f6c2/docs/architecture/SDD-MASTER-REQUIREMENTS-AND-DESIGN-CONSOLIDATED.md). [정제 전 Notion 상위 2개 페이지 전체 보존본](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a69ec8bdda475a59f67f26bb63b8dd4c6f7b844d/docs/architecture/SDD-MASTER-REQUIREMENTS-AND-DESIGN-CONSOLIDATED.md). 원문 삭제 없음. R2 808 후보/805 활성/757 anchor/601 선정 원문, V2 등록93은 범위가 다른 분모; 전수 의미 검수 아님. 64개 GitHub 경로 및 13개 Notion 핵심 페이지는 R6 당시 존재 검증. 545 후보 전수 감사 및 모든 Notion 원문 링크 검증은 미완.

## 요구사항 — V1 Alpha 승인 범위
V1 및 실제 착수 범위 동결. V1 대분류 도감·몬스터·골동품·던전·마을 전문 기능은 제외(필수 참조 및 메뉴는 유지), 영웅 도감 포함. 2026-12-03 승인 및 2026-12-06 동결. 아래는 V1 승인 기준선의 주요 범위/영웅 세부 기준에서 추출(원문 URL 유지, 표시 태그만 변환).
## 요구사항 기준 및 원문

| 영역 | 현행 요구사항 | 원문 |
| --- | --- | --- |
| 공통 | 원본 4개 출처 및 Save 읽기 전용; Workspace만 편집; 명시 승인 Export | [SDD-CORE-001 — 프로젝트 공통 원칙 — v1.0](https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36) |
| 프레임/UI | T-01~11, S-01~12, H-01~09, B-01~09; 메뉴/상태/검색/언어/설정/종료, 이전 화면 복원 | [UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1) |
| 데이터 경로 | P-01~32, SRC-001~004; 자동 탐색, 중복 경로 차단, 독립 오류 처리; 기본 게임/로컬/Steam/User Custom/Workspace/모드 내보내기 | [REQ-COM-001 — Source 및 공통 Viewer 요구사항 — v1.0](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee) / [SDD-DS-001 — 데이터 소스 등록 및 탐색 — v1.0](https://app.notion.com/p/41cc68f5db4c81e0b700d7274fe7ac87) |
| 검색·즐겨찾기 | Q-01~52; 문장 강조, 범주 및 정확한 RecordRef 이동; 번역 별도 UI, 모드 관리 독립 필터; 현재 페이지 등록/재클릭 해제, 전체/메뉴/데이터 탭, Pin 독립 | [REQ-COM-002 — 화면 공통 상태·검색·즐겨찾기 — v1.0](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8) |
| 설정 | CFG-01~09, UI/게임 언어 독립, 경로/검색/Workspace/로그/단축키/외부 링크/MCP | [UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1) |
| 서비스 | Source/Scanner/Parser/Index/Search/Viewer/Localization/Relation/Navigation/Resource/Workspace/Validation/Export 등 공통 책임; 동일 ID 복수 출처 보존, 근거 및 revision | [API-COM-001 — 공통 Viewer Service 계약 — v1.0](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def) / [DATA-001 — 공통 데이터 모델 — v1.0](https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad) |
| MCP | MCP-001~015/C01~12/T01~10; 기본 OFF, 외부 AI, 동일 서비스, 명시 승인, 자체 채팅 제외 | [SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d) |
| 영웅 | 목록/뷰어/구성/도감/스킨/설정 6개; 가상 계산과 실제 편집 분리 | [REQ-HERO-001 — 영웅 공통 요구사항 — v1.1](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049) / [COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79) |
| 도구 (Tools) | 번역 도구·모드 관리·모드 생성·내보내기 4개 소분류. 아래 4개 행의 상세 요구사항 적용 | REQ-LOC-001 / REQ-MOD-001 / SDD-MOD-BUILDER-001 / SDD-DOC-004 |
| 번역 | LOC-001~027; 최소 조회/생성/수정/검증/저장 P0, 고급 기존 우선순위, 외부 AI 후보 검수, 내부 API 제외 | [REQ-LOC-001 — Localization 기능 요구사항 — v1.1](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8) |
| 모드 관리 | MODMETA-001~002/MOD-001~005/ADV; 목록/태그/Diff/충돌 후보/순서 계획, 실제 적용과 분리 | [REQ-MOD-001 — Mod Manager 및 설정 모드 요구사항 — v1.0](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9) |
| 모드 생성 | MB-01~20; 명시 저장 자동 등록, 병합/분리 새 Workspace, 의존성/검증/직접 Export | [SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351) |
| 내보내기 | PPTX/XLSX/DOCX/TXT; 범위/템플릿/검증/실패 표시, PDF/MD 제외; Custom Mod 별도 | [SDD-DOC-004 — 다중 형식 Export — v1.0](https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043) |
| Workspace | W-01~26, IMP-001~007; User Custom 보관 후 Workspace 편집, Skip+알림, 복구 초안과 명시 저장 분리, 정상본 보호 | [REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2) / [SDD-WORK-001 — Workspace Copy 및 Export — v1.0](https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83) |

## 영웅 세부 기준

- [SDD-HERO-LIST-001 — 영웅 목록·영웅 카드 요구사항 — v1.1](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1)
- [SDD-HERO-001 — Hero Viewer 요구사항 — v1.1](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926)
- [SDD-HERO-BUILD-001 — 영웅 구성 요구사항 정의서 — v1.0](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c)
- [SDD-HERO-CODEX-001 — 영웅 도감 요구사항 정의서 — v1.0](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7)
- [REQ-HERO-SKIN-001 — 영웅 스킨 요구사항 — v1.0](https://app.notion.com/p/42ac68f5db4c816b8767deef19534586)
- [영웅 설정 — SDD 요구사항 정의서](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) 스킬 launch/target 1~4 및 조건, 전투 결과와 가상 구성, 실제 파일 편집 분리. Spine runtime 및 계산식 검증 전 확정 결과 표시 금지.

Steam 빌드 `27064903`에서 확인한 영웅·DLC·Workshop의 화면별 입력 파일, 연결 키, 실제 값은 [DATA-002 — 게임 파일 구조 및 Parser 입력 — v1.0](https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0)의 「실파일 입력 및 화면 매핑」을 적용 근거로 사용한다. 승인된 수락 기준의 통과 여부는 구현·게임 검증에서 판정한다.

## R4 — Version Plan: 재사용·확장·신규 및 적용 경계

2026-12-09 KST. 기존 승인 원문 보존, R1~R3와 함께 기능별 선택 조회. R4는 기존 W14/W43 범위 내 실내용 통합.

### 통합 적용 규칙

R4 Version Plan은 공통 계약을 재정의하지 않고 실제 버전별 사용 책임을 정리한다. 승인 범위/논리 설계/물리 후보/실제 구현·시험은 독립. 공통 원문은 [설계 02 데이터·API·저장](https://app.notion.com/p/431c68f5db4c81778404edba9c9250d3), [설계 03 UI/Route/언어](https://app.notion.com/p/431c68f5db4c8157b5aaee0a1f52b5fd), [설계 05 권한·검증](https://app.notion.com/p/431c68f5db4c815fb97fe20b57f0793b) 및 본 파일 R3 계약. 기존 PLAN/REQ/AC/TV/Revision·권리/안전 원문 우선. 아래 재사용/확장/신규는 R4 관리 분류이지 정식 요구사항·새 module/edge/실행 승인 아님.

| 분류 | 판정 | 관리 방식 |
| --- | --- | --- |
| 재사용 | 기존 의미·권한·데이터/서비스 경계 동일 | 현행 ID/Revision 참조, 적용 범위·선행 검증만 기록 |
| 확장 | 기존 기능/계약에 버전별 능력·필드·문맥 추가/변경 | 기존 ID 및 승인 overlay 참조, 호환·이관·회귀 조건 명시 |
| 신규 | 기존 기능에 없는 사용자 가치/도메인 책임 | 해당 버전 고유 요구·설계만 관리; 신규 module/edge/DB 여부는 별도 설계/승인 |

V1 및 착수 범위 동결(MP-CR-03 v0.2); 미착수 V2~6은 승인 개정 허용, 실제 구현 착수 시 고정. Alpha V1 전체 승인 범위, V2 중간 이정표, Beta 누적 V1/V2/V3. V4~6 별도 후속; 이후 버전은 아래 확장 규칙. V2/V3 FULL TASKS NO-GO, 기존 제한 후보는 별도 사용자 승인 전 미착수. 기존 V1 Tasks 및 기술 검증 계속.

### V1 — Alpha 승인 기준 및 최초 소비

권위: [V1 기준선 v1.0](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68) · [PLAN-001 01~10 10/10 승인](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921) · [TASKS-001](https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b). FIX15/29 및 D01~08/D08-A/B 유지. R2 등록724와 후보808/활성805는 서로 다른 분모. V1 메뉴 9/51은 전체 실제 활성 범위 아님. 아래 고유 초기 제품 범위 외 나머지 전문 콘텐츠는 참조만, 대분류 도감 제외 및 영웅 도감 유지.

| 기능 범위 | V1 적용·고유 설계 | 공통 계약/게이트 |
| --- | --- | --- |
| 데이터 파일·공통 Viewer | 4종 원본 등록/정확 출처 및 Workspace·출력, 검색·즐겨찾기·Pin·설정 | R3 A01~A12, Index/Route; source/identity/LOC 실제 검증 |
| 영웅 6개 | 목록·뷰어·구성·도감·스킨·설정; virtual build와 편집 분리; HD-U01/X01 현행, HS18/19 내부 계획·파일 근거 | PLAN07; A06/A07/A08/A12, A13/A14/I08, A11/I11 앱 라이브러리; 실제 계산·Spine·파일 보호 |
| 번역 도구 | LOC-001~027 중 LOC014 제외, 지원 형식 및 실제 검증 범위만; 독립 메뉴 유지 | A07→지원된 Workspace 변경, LOC2 A04; 새 V2 Resource Manager UI 금지 |
| 모드 관리/생성 | MODMETA/MOD/ADV(ADV004 제외), MB01~20, diff/order plan≠실제 적용, 저장된 Workspace만 등록 | PLAN08; A15/A16/A13/A14, 실제 package/load order 미확인 |
| 내보내기·MCP | Custom Mod와 PPTX/XLSX/DOCX/TXT 분리; MCP001~015 기본 OFF, 로컬 명시 승인 | PLAN09 A17/I09 A18/I10 I13; 지원/권리/안전 gate |
| 미지원 전문 영역 | 몬스터/골동품/던전/마을/대분류 도감 상세 V2, V1 필수 참조만 | 정확 ref/미지원 사유, V2 Route 강제 이동 금지 |

실제 상태: R3 확인 main 81e21c07e6b7ed2a9e4f441281ff7e138d186443, PR76 병합; LOC_FILES/LOC_DIAGNOSE 읽기 진단, CI122 기존 PR 450 PASS 기록. B06 당시 17 묶음 1 제한 검증/12 기반/3 제품 미구현/1 검증 필요는 역사 분류이며 현재 완성률 아님. 메모리 I05/I08/I11/I12, A01/WRITE·실제 Save/LOC2/Spine/package/권리/제품 수락 잔여. PLAN07~09 기존 상세 본문은 본 파일 후반에 유지. V1 Tasks의 우선순위·동결·실제 수락 조건 변경 없음.

### V2 — 콘텐츠·편집·도구 확장

권위: [V2 기준선 v1.5](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db) · [V2 Detail Plan](https://app.notion.com/p/42fc68f5db4c814aa60ad247386e85f1) · [B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json). 10/10 논리 종료; DP2-03~09 7개 계약별로 공통 재사용과 신규/확장 분리. 93 등록 부분집합/57 조건(32 기능별+RPT25 그룹)/E04 50 제한+4 유지, V2 전체 formal leaf 분모 아님. G13 49×16=784 M397/O342/N17/E28. 실제 소비 PASS0은 B06 당시 판정; 이번 신규 실제 소비 검증0.

| 계약 | 적용 유형 | 버전별 고유·증분 설계 | 재사용 계약(B06) | 실제 차단 조건(B06) |
| --- | --- | --- | --- | --- |
| DP2-03 공통 UI/UX·NAV·ERR | 확장 | NAV19/ERR8, 9/49, 화면 적용 및 호환 | V1 route, task diagnostics, query | P09 actual route/dirty/migration; B03/B05 storage/identity; P08 error categories |
| DP2-04 몬스터·골동품 | 신규+재사용 | 몬스터6·골동품5; AI/출현/보상 및 상호작용/조건 | V1 source/parser/index and common Viewer | domain grammar, stats/interaction/conditions exact typed corpus, actual pages |
| DP2-05 던전·마을 | 신규+재사용 | 던전6·마을6; Quest/시설/이벤트/배치 | V1 source/relations and limited building evidence | domain models, quest/event/building relations and actual pages |
| DP2-06 도감·전문/공용 편집 | 신규+확장 | 도감9 통합, 내부 raw lookup 11 영역, 전문/공용 편집과 Loot 예외, 수동 Batch/4종 템플릿 | V1 exact read + Workspace/validation memory foundation | 12 domain pages, semantic rules and safe edits, A01 |
| DP2-07 자원·모드 관리/생성·Workspace/Export | 확장 | 자원 관리자·모드 관리/생성, Scene Composer·제작자 가이드, Workspace/Export | V1 skin/resource/Workspace/export review, XML lookup | A03/A04/A05/A01, T06/T07 actual tools, A11/P05 adapter and I09 actual package |
| DP2-08 Report·문서 출력·Save | 신규+확장 | Report/Save 수동 RO, 복수 Save·챌린지 조건부, 6 전용 템플릿, 4형식 출력 | V1 exact read/hero projection only | P04 Save decoder/identity A06 technical, A18/I10 actual output, trusted I12 and rights |
| DP2-09 공통 서비스·DTO·권한 | 확장 | B02 typed 포트/DTO, B03 저장·이관, B04/B05 owner 제한 | V1 15 observed service paths/15 read-operation members in prior P03; current bootstrap still fixed session | B01/B02 exact trace/typed ports/DI/dispatch, B03 persistence, B04/B05 owner and permission proofs |

**현행 개정 우선순위**: MEDIA R002 CSET-012(P1, 리소스 참조/복사/검사, 권리·폰트·충돌); M01 그룹/미지원 기법 구분. RES R003→R004→R005: 자원 관리자에 번역 전체 편입, 독립 번역 메뉴는 V2부터 제외; Scene Composer/통합 수정·검증은 모드 생성, 명시 최종 package는 내보내기, 제작자 가이드는 모드 생성 내부 대표 위치 및 자원/출력 문맥 링크. 외부 매니저는 P05/B04의 별도 version/schema/lock/backup/readback/권리/승인, actual config 적용≠게임 runtime. Report 분석과 A18 문서 제작 분리. NAV A~D 정확 ref/복귀 및 ERR Home 8종; R3 P09/B07 physical binding, A01~06/RIGHTS, B01~05 유지. 기존 V1과 별개로 적용하며 신규 도구/메뉴 중복 금지.
근거: [RES R005](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673) · [MEDIA R002](https://app.notion.com/p/42ec68f5db4c818d8b89e2869f5a64ff) · [NAV 매트릭스](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb).

### V3 — Beta 분석·연구·자동화 증분

권위: [V3 기준선](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0) · [V3 Detail Plan](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691) · [B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json) · [P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json). FIX30+승인 overlay+EXT R002+NAV A~D+ERR, 265 REQ/365 AC/141 TV(140 활성, PH-TV15 보류), 13영역 논리 종료. 259/359/136 및 10/57은 역사. P06/P09/B06의 실제 의존성을 사용. 아래 domain별 분류는 기능 배치 관리용, 공통 engine/API 구현 승인 아님. 모든 신규 port UNBOUND, 실제 선행 능력 OPEN.

| 영역 | REQ | R4 분류 | 배치 후보(P09) | 호출 후보(P09) | 실제 선행 증거(B06) |
| --- | --- | --- | --- | --- | --- |
| COM 공통 분석 | 13 | 확장 | all supported analysis surfaces, no new menu | A06.analyze_scope | V1 identity/index baseline reusable in session; V2 typed scope/query and durable identity not proven |
| NAV 메뉴·확장 | 22 | 확장 | global P01/P02 route context | A09.resolve_analysis_route | V1 route policy reusable; V2 route/migration/dirty state and EXT runtime held |
| MA 모드 분석 | 13 | 확장 | tools.mod_manager / tools.mod_builder per C01; exact MA leaf placement review | A15.analyze_mod_difference | No active V2 Mod List/Diff/Order; A05 actual winner, P05 optional external adapter |
| DRE 데이터 관계 탐색 | 15 | 신규 | analysis.relations | A08.trace_relation_paths | Hero relationship evidence only; V2 exact domain relation/reverse graph/corpus |
| GSE 게임 시스템 탐색 | 16 | 신규 | analysis.systems | A06.evaluate_rule_scope | No effective game formula/condition evaluator accepted; V2 domain rule corpus + D03 |
| MTL 모딩 기법 도감 | 16 | 신규 | tools.mod_builder / modding_techniques | A06.review_technique | V2 creator/guide/document renderer and rights/storage not proven |
| CS 전투 시뮬레이션 | 22 | 신규 | analysis.combat; hero.viewer conditional link | A06.simulate_combat_step | Hero build projection not verified combat; V2 monster/skill and actual formulas/RNG |
| BA 밸런스 분석 | 22 | 신규 | analysis.balance | A06.compare_battle_metrics | V2 Report/metrics and comparable evidence; selected MA/GSE/CS results only when actual consumer needs them |
| PH 플레이 이력 | 26 | 확장 | report.main / play_history | A06.analyze_play_history | P04 Save manually selected observation + A06 technical actual decoder/identity, I12 trust; PH-TV15 held |
| PERF 성능 분석 | 24 | 신규 | analysis.performance plus tools.mod_manager / mod_performance; P01 A19 bridge | A19.summarize_measurements | CI is not product performance; actual repeatable measurements and A02/A03/rights per feature, PERF018 separate |
| AMM 고급 모드 관리 | 24 | 확장 | tools.mod_manager | A15.propose_advanced_order | V2 P05 compare/profile/adapter design, actual A05 order and B04 grants; no auto sync |
| BAA 일괄 조정 및 자동화 | 26 | 확장 | tools.batch_automation | A13.preview_batch_rule | V1 memory draft/validation only; V2 actual edit/validate/apply, A01, P08 recheck and owner approval |
| AL 고급 번역 | 26 | 확장 | tools.resource_manager / localization_fonts | A07.propose_translation_candidates | V1 read-only A07; V2 translation edit/format/occurrence, A04 matched pair, A01 and separate MCP/addon gates |

- NAV EXT R002의 6 REQ/6 AC/5 TV는 NAV22/32/15에 포함(별도 합산 금지). 외부 링크 ON, 외부/내부 Add-on/사용자 가이드 OFF; 등록≠활성≠실행, actual OS 격리/권한/owner 승인 전 차단. V1 MCP와 별개.
- MA 구조/변경점/의존성·충돌은 모드 관리, 구현 방식·기법은 모드 생성 내부. MTL과 제작자 가이드는 용도 독립·상호 참조. AL 자원 관리자 내부, BAA 별도 도구. CS 별도 분석 화면, 영웅 정보/애니메이션 유지 및 조건부 연결, auto simulate/writeback 금지. PH report.main 내부 수동 Save 분석; raw Save/자동 감시 금지. PERF P01→A19/I12 projection(직접 P02→A19 금지). AMM/BAA 효과는 기존 A13/A14/I08 및 P05 gated owner, 별도 명시 승인/재검사.
- 제한 후보 V3 COM-01, COM-02, COM-04, COM-07, COM-12, COM-13, NAV-009, NAV-011, NAV-014 및 V2 16그룹: 별도 승인 후 정확 read-only/격리 합성(특히 COM-12 모의)만; actual effect/제품 Tasks 미승인. 13 domain/265 REQ 전체 actual predecessor OPEN; B07~09 및 V1/V2 선행 수락 유지.

### V2→V3 화면·이관 차이

P09 고정 104 versioned rows(49+55), 55 unique target ID, V2/V3 각각 V1 ID45 재사용 후보, 10 신규 후보, 130 방향(97 정적 후보/25 동적·미해결/8 보류). 9/49 및 10/55에는 즐겨찾기 독립 화면 0 포함. 정확한 route_id/required_context/owner_ports 및 784 분류는 P09 versioned_routes/내부 subview의 원문을 선택 조회. 신규 binding 실행 NOT_RUN.

| 대분류 | V2 | V3 |
| --- | --- | --- |
| 데이터 파일 | 6 | 6 |
| 영웅 | 6 | 6 |
| 몬스터 | 6 | 6 |
| 골동품 | 5 | 5 |
| 던전 | 6 | 6 |
| 마을 | 6 | 6 |
| 도감 | 9 | 9 |
| 도구 | 5 | 5 |
| 분석 및 연구 | 0 | 6 |

V3에는 아래 6개 신규 대상 후보, Report는 같은 report.main 후보를 도구→분석 및 연구로 이동(새 route 아님).
| 신규 대상 후보 | route_id | owner ports(후속) |
| --- | --- | --- |
| 데이터 관계 탐색기 | analysis.relations | A08 |
| 게임 시스템 탐색기 | analysis.systems | A06 |
| 전투 시뮬레이션 | analysis.combat | A06 |
| 밸런스 분석 | analysis.balance | A06 |
| 성능 분석 및 최적화 | analysis.performance | A19 |
| 일괄 조정 및 자동화 | tools.batch_automation | A13, A14 |

공통 UI·Route 이관은 R3/MP08/P09 규칙만 사용. quirk/disease·skill/narration/media→통합 도감/raw lookup, translation→resource_manager/localization_fonts; media 모호 시 원래 ref 및 사유 유지·선택, 표시명으로 이관 금지. Back/dirty/cancel·exact identity·scope/revision 보존, preview→명시 승인→backup/copy→검증→원자 activation 후보. Favorite/record Pin/sidebar Pin 독립. 실제 저장 schema/Route 지원·이관/회귀 B07, UX10 HOLD. V4~6 메뉴/Route 미확정.

### V4 — 창작·콘텐츠 확장 (Pre-Plan 경계)

권위: [V4 기준선](https://app.notion.com/p/42ec68f5db4c8130a0ead38b5901524c) 및 [THM R002](https://app.notion.com/p/42ec68f5db4c819c86cdd03a9328f04c) + CM R002, 96/96/40, 8개 REQ/AC R002, AIC 오류 통합 및 NAV 승인. 추가 요구사항 작업 진행 중이므로 이 수량은 확인한 승인 기준본이며 후속 작업 전체 종료 아님. 신규 DB/독립 창작 메뉴/실제 Route 미승인. 아래는 승인 CL 범위의 설계 인계 분류, V4 상세 Plan 대체 아님.

| 영역 | REQ/AC/TV | 적용 분류 | 버전별 설계 경계 |
| --- | --- | --- | --- |
| COM | 8/8/0 | 재사용·확장 | 기존 원본 보호/권리/공통 창작 계획·Workspace 선택·출력 |
| THM | 12/12/5 | 신규 | 테마 기반 복수 콘텐츠 후보, THM 기본9종, 질병/퀘스트 테마 확대 후보. R002 C01~05 채택, C06 연구/지원 분류만 |
| AIC | 12/12/5 | 확장 | 기존 외부 MCP를 통한 선택적 텍스트/대사/설정·구조화 초안; 검수·토큰·revision, 실제 게임 실시간 AI/자체 Provider 제외 |
| STY | 12/12/5 | 신규 | 분기·연쇄 이벤트/퀘스트, 관계·질병, CM R002 STY002/005 변경; 실제 지원 별도 |
| SYS | 12/12/6 | 신규 | 상태/조건 표현의 검증된 기존 형식 조합, 새 Save 필드·임의 런타임 변수 보장 금지 |
| ECO | 12/12/6 | 신규 | 시설/이벤트/아이템/자원 기반 경제·생활 표현 후보, 신규 통화/엔진 보장 금지 |
| DUN | 12/12/6 | 신규 | 캠페인/동적 던전 기획, 기존 지원 규격과 검증 기법, 게임 중 임의 재구성 미승인 |
| UCT | 12/12/5 | 확장 | 구성형 도구·입력양식·BAA Workflow/템플릿, 등록/Import≠실행/권한; SDK·임의 스크립트 미승인 |
| NAV | 4/4/2 | 확장 | 모드 생성 내부 진입 우선, 독립 창작 메뉴 대안, 실제 메뉴/Route 미확정 |

V3 연구 근거/MTL·BAA·모드 생성/Validation/Workspace/Export 재사용. GR/BM/CM은 연구·원문 등급 유지, 실제 지원 보장 금지. V4 기존 형식으로 표현 가능한 기능과 V5 엔진 연구/V6 외부 I/O를 capability 단위로 분리. 권리 및 실제 실행·생성 검증 별도.

### V5·V6 — 엔진 및 외부 I/O (Pre-Plan 경계)

V5 [기준선](https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b) 35/35/17, 6 CL A안, G14 OPEN. V6 [기준선](https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154) 24/24/14, 7 CL A안, D06/D18 OPEN. 두 기준선은 연구·지원 분류와 보호 계약 승인이지 실제 엔진·Provider·API/ABI·실행·송신·비용·배포 승인 아님. 기존 추가 요구사항 작업 진행, 독립 상세 Plan 미확인.

| 버전 영역 | R4 분류 | 승인 범위 및 고유 설계 인계 |
| --- | --- | --- |
| V5 COM/ENG | 재사용+신규 | 보호/회귀 및 권한 있는 기존 접근 우선, DLL/엔진/API/ABI 연구; 실제 접근 방식 미선정 |
| V5 AI | 신규 | 게임 중 대사 연구, 기본 OFF·수동 호출, 제공자/실시간 실행·자동 비용 별도 |
| V5 SYS/ECO/DUN | 신규 | 신규 상태 모델·지속성/경제·통화/동적 던전 엔진 의존 연구, Save RO |
| V5 GFX | 확장 | GFX001/002 최소 표시 연구 우선, G11 속성별 대체, 프리셋·출력 구분; G13 독립 CM ID 보류, G14 입력·실증 OPEN |
| V6 COM/OPS | 재사용+확장 | 기존 보호·설정·상태/진단, 최소 데이터·권리·비용·보존/감사 독립 승인 |
| V6 BRG/EVT | 신규 | 수동 Save/별도 승인 세션 관측·허가 API 우선, V5 실제 엔진 필요 시 G14; 인증→이벤트 후보→매핑→preview→독립 승인, 자동/무인 실행 금지 |
| V6 G2G | 신규 | 개체/단위/revision/방향/권위 명시, 단방향 모의 우선, 양방향 별도 연구, 실제 통화 제외 |
| V6 STR/DEV | 신규 | 방송·후원과 안전한 조명/소리/진동 연구, 실제 전송/기기 출력 OFF·안전 한도/긴급 중지·실증 별도 |

V5 CL06/V6 CL06 기존 도구·연구 진입점 및 공통 설정·권한/상태·미리보기·감사 표시 우선 재사용, 메뉴·Route·데이터 스키마·실제 서비스 책임 미확정. 실제 장기 기억/새 Save 필드/자동 Save 수집·상주/무인 적용/자동 복구/자동 비용 집행 금지. V5 G14 및 V6 D06/D18, 역사 예외 BL-R04/05, 기술·권리 게이트 유지. Alpha/Beta 직접 의존성이 아닌 연구는 독립 관리.

### 버전 호환·V7 이후 및 개발 인계

[MP-08-INTEGRATED-VERSION-COMPATIBILITY_v0.1.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d60ddf22f4d9e61c948df9a79d736c0baf506369/docs/architecture/MP-08-INTEGRATED-VERSION-COMPATIBILITY_v0.1.md) · [MP-11-INTEGRATED-EXTENSIBILITY-DESIGN_v0.1.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/27df6345504f5fbc9e168887b60f06ba15297512/docs/architecture/MP-11-INTEGRATED-EXTENSIBILITY-DESIGN_v0.1.md). 기존 13 이관 데이터군(경로/설정/Route·Favorite·Pin/검색·필터·프로필/build·collection/모드 순서·계획/Workspace/번역 자료/템플릿·Report·출력/Index·cache/외부 AI 권한/EXT/ERR)과 11 semantic mapping 그룹·14 MX 후보 유지. 실제 schema/owner별 activation·권리·실증은 R3 및 B07~09. 프로그램 버전≠스키마≠source/record/index/workspace revision. 모르는 형식 보존, 새 키에만 기본값, 권한 자동 이전 금지; 다운그레이드는 이전 검증본 사용, 자동 reverse 변환 금지. 앱 Add-on≠게임 Mod≠엔진 모듈≠외부 I/O.

V7+ 관리 원칙(사용자가 요청한 구조 개선의 적용 방식, 아직 신규 버전 범위/아키텍처 승인 없음): 재사용은 existing ID/Revision, 확장은 승인된 changed revision/기존 계약 호환 조건, 신규는 고유 책임과 승인된 신규 ID만. 기능별 적용 버전/의존성/데이터 이관/API/UI/권한/회귀/권리·비용 영향 기록. V1~6 소급 적용 금지, 검증 없이 공통 엔진/SDK/새 edge·DB 확정 금지. 기능 단위 책임에 따라 기존 형식(V1/V2/V4)·미검증 기법(V3 연구→V4)·엔진(V5)·외부 I/O(V6)·불명(연구)으로 분류. 미래 버전 추가 시 본 문서/기존 Registry와 계약 색인만 갱신; 독립 DB/관리 ID 생성 금지.

R4 판정: V1~6 승인 경계, V2 7 논리 계약 및 V3 13 영역/265 REQ의 관리 분류·공통 재사용/증분·선행 조건, V4~6 Pre-Plan 경계, Route/이관 연결 1차 통합 완료. 모든 개별 요구사항/AC/TV/Revision 의미 감사, V2/V3 actual predecessor/물리 binding, V4~6 추가 요구사항 최신 전수 대조/독립 상세 Plan, R3 잔여, B07~09 및 실제 UAT/릴리스 잔여. R4 전체 부분 완료. R5/R6 후속 통합 및 정합성 검수 결과는 상단 R6과 R5 절 참조. V1 구현/기술 검증 병행; 새 제품 시험/CI/승인/ID/DB/edge/code/main/Tasks 변경 없음. R4 분류 및 새 구조는 통합 조회용이지 새 기능 승인 아님.
| 근거 | blob |
| --- | --- |
| [B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json) | f32c2aeef05f8bcd9294a5f8b2cd26faffdc0929 |
| [P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json) | 94bce4b0332b25365c6642762cf472fdf98f770f |
| [V2-V3-MASTER-FINAL-INTEGRATED-REVIEW_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e25336c9115df28d22b58830be3180cd8d6546e/docs/architecture/V2-V3-MASTER-FINAL-INTEGRATED-REVIEW_v0.1.json) | ebb896b3667f093fae61edc4b162cba45e76c007 |

## 요구사항 추적 — 기존 등록부 유지
Inventory MP12는 V1 등록724, V2 등록93(전체 기능 분모 아님), 별도 V1 trace808 후보/805 활성/2 제외/1 번호 공백, V3~6 정식 ID1152, G13 784셀, 메뉴51+49+55=155, H01~34. 69 overlay, 역사503/Viewer33, E04 50 제한/4 유지, BL-R04/05·역사 82/16 및 FAV004/WORKS UNKNOWN 그대로. 후보/정식 REQ/AC/TV/실제 PASS 혼합 금지. [Inventory](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md), [808 Trace](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/PLAN-01-808-AC-TV-RECONCILIATION.md). 초기 literal union 및 이후 append 수치는 의미적 기능 총량 아님. 개별 ID 전수 의미·원문/AC/TV 충족성 감사 미완. 별도 Inventory 복제 없음.

## 추적 세부 근거

R2 전체 감사 기록 및 정확한 참조는 [R1~R6 고정 이력](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0bea99917376a5e64aac5ac9b8bed4886331f6c2/docs/architecture/SDD-MASTER-REQUIREMENTS-AND-DESIGN-CONSOLIDATED.md)의 R2 절. 기존 Inventory/AC-TV 파일 및 예외는 그대로 사용. 정식 요구사항을 추가하거나 수락 판정 변경 금지.

## 공통 설계 — 승인 D01~08
아래는 PLAN02-10 최종 결정 원문의 해당 절 그대로(출처 pin 포함). D08 이후 D08-A/B 및 실제 사용자 승인 개정은 해당 영향 범위에만 우선한다.
## 1. 설계 확정 및 해소 항목

### D01 — 조회/편집 계약 격리 (P02-R04)

A07 내부 조회와 번역 편집 조율의 공개 Protocol/권한을 분리한다. A06 및 일반 조회용 I13 capability에는 조회용 계약만 주입한다. A05는 승인된 03-05에 따라 A04 검색/index 계약만 사용한다. A05→A07은 DEP-02 최대 허용 목록에 남지만 현행 검색 실행 경로로 사용하지 않는다. A07 편집 진입은 P02 또는 명시적으로 승인된 I13 편집 capability에서만; A07→A13은 승인된 변경안/expected revision/scope 전달. A13 및 I08 최종 쓰기 경계에서 별도로 재검증. 조회로 변경안 승인/저장/출력 권한 획득 불가. 구현 시 권한별 DI 테스트 및 negative test. 03-06 기존 fallback 및 LOC2 검증 유지; PLAN04/06/08/09.

### D02 — Source 등록 후 refresh 작업 흐름 (P02-R05)

A01의 출처 등록/검증/적용/제거는 A11/I11 저장을 성공한 후 검증된 SourceRef, 변경 scope, source_revision 및 작업 요청에 필요한 exclusion/evidence를 결과로 반환. 등록 실패/취소는 refresh를 요청하지 않는다. 기존 공통 작업 계약을 이용해 등록 요청의 호출자가 명시적으로 RefreshSource 작업을 제출하고 I12의 고정 등록 handler를 통해 A04가 작업을 수행한다. bootstrap은 typed handler를 조립만 하며 실제 스캔/DB/업무 판단을 수행하지 않는다. 이 등록→작업 제출→A04 실행은 명시적인 작업 흐름이며 범용 이벤트 구독, 동적 서비스 탐색, I12의 업무 서비스 import, A01→A04 또는 A04→A01 직접 호출을 허용하지 않는다. UI/MCP/초기 시작에서 동일한 제한 계약 및 권한 사용. 스케줄러는 최신 검증 snapshot과 generation/revision을 작업에 제공하고 게시 시 비교할 수 있도록 한다. 오래된 결과/취소 전 미커밋 결과 폐기; 부분 실패/제거 범위와 stale 분리. 저장 성공 후 작업 제출/실행이 실패해도 등록값과 이전 정상 snapshot을 유지하고 stale 표시. 재시작/수동 갱신 시 영속 등록 revision과 마지막 게시 revision을 대조하여 누락된 작업 재요청, 동일 scope/revision 중복 합침. A04→A02→I02 및 A04→A03→I03/I04/I05/I06/I07 기존 흐름 그대로. 03-01/02/05 및 PLAN04/05. 작업 handler 등록, dispatch, generation 검사 및 실패 후 재요청은 DEP-AC07/TASK-AC로 실증; 기존 직접 업무 간선 97개와 구분하여 명시 작업 경로를 검사한다.

### D03 — 저장 작업 자동 등록 (P02-R06)

MB-01은 A16의 목록 조회가 A16→A13의 읽기 전용 committed Workspace registry 계약을 사용해 안정적 workspace_id 기준으로 projection하는 것으로 구현한다. 별도의 독립 등록 DB/이벤트 역호출 없이 A13 명시 commit 성공본이 권위 목록. 자동저장 초안·실패·미커밋 staging은 제외. 목록 진입/명시 저장 성공 결과 수신/재시작 시 재조회, 기존 workspace_id는 한 건만 반영, 삭제된 프로젝트 제외 및 오류 표시. A13→A16 호출/업무 이벤트 금지, A16 직접 파일 저장 금지. A16이 쓰기를 요청할 때 기존 A13 승인 계약 사용. PLAN06/08; MB-01 재저장/복구/동시성 검증.

관련 완료 집계 H05/06/W23: A17/I09는 최초 성공 Export 이력을 workspace_id 기준 내구성 있는 기록으로 보존. P02가 A13의 현재 프로젝트 registry와 A17의 성공 이력 조회 결과를 조합한다. 결과물 삭제·후속 편집/출력 실패는 완료 이력 삭제가 아니며 프로젝트 삭제 시 집계에서 제외. A17→A13 추가 금지. 저장 형식과 journal 상세 PLAN06/09.

### D04 — 데이터 읽기·검색·파서 경계 (P02-R07)

03-05의 A05→A04 단일 검색 계약 적용. A04가 committed snapshot의 I05 및 I06/I07 결과를 조율한다. 검색에 필요한 Localization은 해당 revision의 정규화/인덱스 결과로 제공; A07의 독립적인 표시 fallback 계약도 동일 source/revision을 사용하며 자동 winner 정책 없음. A03은 I03 파싱 계약, 원문/후보/근거/오류 책임. 전용 LOC/resource adapter는 A04가 호출하며 A03의 A04/I06/I07 역호출 금지. COM-X02 A03, COM-X03 A04. PLAN03/04 세부 시그니처.

### D05 — 원본 열기 및 편집 (P02-R08/R14/R17)

원본 게임·모드·Save·기존 User Custom의 파일은 내부 읽기 전용 viewer 또는 OS 폴더 위치 reveal만. 앱에서 원본을 외부 편집기로 직접 실행하지 않는다. 편집기 실행은 검증된 Workspace 복사본만. 외부 OS에서 사용자가 직접 수행한 조작은 앱 보호 보증 범위가 아님. 실패 시 원본 수정 없이 안내. 공용 Effect/Buff 편집은 현행 V1 지원 공통 편집 기능으로만, 미지원은 문맥 유지 및 안내. API-COM의 과거 독립 도감 설정 라우팅은 이미 RES-01 및 V1 baseline에 의해 대체되어 별도 신규 메뉴 금지. 명시적 Base/mods 읽기 전용 구조적 중첩만 03-01의 ownership/exclusion 적용; 다른 임의 중복/중첩 및 모든 쓰기 영역과 RO 영역 겹침 차단. 기존 Import(IMP-001~005) 첫 보관은 승인된 신규 User Custom 보관본 생성에 한정하는 acquisition 예외: 검증된 분리 목적지에 새 이름으로 생성, 기존 보관/등록 데이터 덮어쓰기 금지, commit 후 RO 등록, 실제 편집은 별도 Workspace Copy. 새 source 생성과 기존 source 수정 권한을 구분한다. PLAN03/05/06/08.

### D06 — 쓰기 보호 계약 및 차단 (P02-R09)

I08/I09/I10/I11/I12/I05 각자의 승인된 분리 쓰기 경계 유지. canonical root와 파일 identity를 검증하고 링크·reparse point·junction·hardlink alias/경로 교체·예약명·case collision·traversal·UNC/device 위험을 판정한다. 등록/preview/commit 직전 동일성을 검사하되 문자열 prefix/exists만으로 안전하다고 판단하지 않는다. 파일과 부모 디렉터리의 검증된 handle/identity를 유지하거나 동등한 안전 기법을 입증해야 한다. 보호 루트로 연결된 hardlink 및 안전 불명 경로는 거부. staging/backup/journal은 분리된 허용 루트와 같은 볼륨의 안전 교체 범위에서 관리; 안전한 원자 교체를 입증할 수 없는 파일시스템에서는 교체 작업 차단. 신규/교체 대상 범위·정규 경로·revision·입력 및 목적지 fingerprint·명시 승인 검증, 최종 실제 효과 경계에서 fail closed. Windows 구체 API, handle/TOCTOU 방어, race 테스트는 PLAN06/09 기술 게이트(실패하면 쓰기 기능 승인 금지). I12 로그 Export(LG16)는 명시 목적지 및 동일 공통 보호 검사, 민감정보 기본 가리기, 원본/Workspace 내부 출력 금지. 기존 SAFE-AC01~10 유지.

### D07 — 동시성·내구성·취소 계약 (P02-R10/R11)

한 resource(workspace_id/canonical destination/index store)에는 한 writer. 앱 내부 직렬화 외 OS 수준 프로세스 간 배타 lock을 적용하고 소유권이 확인되지 않으면 변경 금지; 락 획득 후 revision과 승인 fingerprint 재검증. 읽기는 committed immutable snapshot; reader가 사용 중인 snapshot은 삭제/교체하지 않는다. SQLite와 파일의 하나의 원자 transaction을 가정하지 않는다. durable journal(준비→staging 검증→commit/publish→cleanup, 실패 시 recovery), 확정된 정상 revision 포인터와 재시작 재조정, 멱등 recovery. 이전 정상본 유지; index refresh 실패는 stale로 표시하고 작업본을 취소한 것으로 간주하지 않음. 자동저장은 복구 초안이며 명시 commit과 구분. 실제 세부 저장 형식/OS 락 수단·장애 주입은 PLAN06/09; 03-05 Index reader/writer 정책 유지. I12 worker scheduling, GUI thread 소유, queued result 계약 유지; 스레드 강제 종료 금지.

공통 Result 의미는 OK/PARTIAL/ERROR/CANCELLED로 정합화(구체 타입/표기/직렬화 PLAN04). 작업 수명 QUEUED/RUNNING/CANCEL_REQUESTED→SUCCEEDED/PARTIAL/FAILED/CANCELLED와 결과 의미를 구분, 취소는 안전 지점 전 미커밋 결과에만 CANCELLED; 이미 commit된 변경은 성공 또는 실제 부분 성공과 취소 요청/미수행 항목을 별도 표시, rollback 성공으로 오인 금지. 누락/빈값/미지원/검증 상태는 별도, 재시도는 멱등 읽기 또는 명시 승인 복구만. 모든 ERR/TASK/SAFE-AC는 NOT_RUN.

### D08 — 이관과 외부 소스 (P02-R12/R13/R15/R16/R18)

기존 02-05 이관 순서/패키지 경계 유지. backend/discovery/path_resolver.py는 3개 stub 메서드로 명시 REPLACE; OS 설치·출처 탐색은 I01, 리소스 resolve는 I07/A12, 안전 경계 helper는 02-08 공통 정책. 범용 중복 탐색 서비스 생성 금지. 새 파일/메서드명은 구현 PR에서 확정. I12/X01 논리 복합 역할은 실제 코드 검사 시 worker/logging 및 shared/bootstrap 별도, 신규 클래스 수 강제 없음. 기존 UUID/인코딩 replace/약한 근거/임시 A-D는 PLAN03/07에서 승인된 계약과 fixture로 교체. legacy import 예외 신규 확대 금지. AST/import/SCC/동적 dispatch 실제 검사는 각 이관 PR 및 PLAN10에서 수행.

기존 32행 외부 조사 원본 확보: [PLAN-02-01-REFERENCE-SOURCE-AUDIT.md](PLAN-02-01-REFERENCE-SOURCE-AUDIT.md), 원본 분류 REUSE 0/ADAPT 7/REFERENCE 18/REPLACE 4/HOLD 3 확인. ADAPT도 동작·아이디어 참조 및 독립 구현만; 앱 코드 직접 복사/가져오기/외부 runtime 의존 금지. SP-05/IO-03 설치 폴더 쓰기 방식은 채택하지 않는다. 권리·배포 고지는 별도 검증 전 재사용/배포 승인 불가. 보고서 43개 compile 및 93개 격리 테스트는 당시 Codex 보고 기록, 본 작업의 신규 실행 아님. 두 로컬 절대 경로만 GitHub 사본에서 가림.

## 공통 모듈 및 소유권
MP02 고정 JSON의 V1 module_rows 40개에서 ID/name/responsibility/ownership을 추출. 최대 직접 업무 호출 97 간선은 원본 allowlist만 권위, 전수 코드 AST/DI/dispatch 증명 아님.
| ID | 모듈 | 책임 | 소유권 |
| --- | --- | --- | --- |
| P01 | AppShell / Components | UI 상태·공통 화면 | 일시적 UI 상태 |
| P02 | Viewer / Tool Views | 기능별 화면 | 화면 상태 |
| P03 | Runtime Adapter | 재생·해제 | 재생 세션 |
| A01 | SourceService | 출처 등록·검증 조율 | 등록 정책 |
| A02 | ScannerService | 스캔 요청 조율 | 작업 요청 |
| A03 | ParserService | 파싱 요청 계약 | 파싱 결과 계약 |
| A04 | IndexService | 갱신·정확 조회 | 조회 계약 |
| A05 | SearchService | 범위별 검색 | 검색 정책 |
| A06 | ViewerService / Hero | 목록·상세 projection 및 영웅 기능 조율 | projection |
| A07 | LocalizationService | 문자열 해석·번역 작업 조율 | fallback 정책 |
| A08 | RelationService | 직접·역참조 조회 | 조회 계약 |
| A09 | NavigationService | UI route·복귀 결정 | navigation context |
| A10 | FavoriteService / Pin | 등록·해제·고정 조율 | 즐겨찾기/Pin 정책 |
| A11 | SettingsService | 설정 검증·적용 | 설정 정책 |
| A12 | ResourceService | 리소스 해석 계약 | 리소스 조회 계약 |
| A13 | WorkspaceService | 복사·편집·저장·복구 조율 | 편집 승인 및 revision 계약 |
| A14 | ValidationService | 검증 실행·보고 | 검증 보고 계약 |
| A15 | ModManagementService | 목록·diff·충돌·내부 순서 계획 | 관리 계획 |
| A16 | ModCreationService | 구성·병합 계획·승인 staging | 구성/병합 계획 |
| A17 | ModExportService | 출력 preview·승인 조율 | 출력 승인 계약 |
| A18 | DocumentExportService | 문서 출력 조율 | 문서 요청 |
| A19 | DiagnosticsService | 오류 조회·기록 계약 | 진단 정책 |
| D01 | Entity / Identity | ID·출처·revision 의미 | 모델 불변조건 |
| D02 | Relation / Evidence | 관계 의미·근거 구분 | 관계 규칙 |
| D03 | Game Rules / Validation Policy | 검증된 게임 규칙·검증 판정 | 규칙 |
| I01 | Discovery | 경로 탐색·정규화 | 탐색 결과 |
| I02 | Scanner | 파일 열거·manifest 비교 | 스캔 snapshot |
| I03 | Parser | 형식별 원문 파싱 | 파싱 결과 |
| I04 | Normalization | 후보를 공통 모델로 변환 | 변환 결과 |
| I05 | Index / Relation Store | SQLite 저장·조회·관계 인덱스 | 파생 인덱스 |
| I06 | Localization Adapter | XML/LOC/LOC2 읽기·지원 상태 | 파생 문자열 |
| I07 | Resource Resolver / Runtime Metadata | 리소스 세트 탐색·메타데이터 | 리소스 메타데이터 |
| I08 | Workspace Adapter | 편집 파일·revision 저장·복구 | Workspace 실제 저장 |
| I09 | Mod Export Adapter | 검증된 출력 생성 | 출력 디렉터리 |
| I10 | Document Writer | 지원 형식 직렬화 | 문서 출력 |
| I11 | Settings / Favorite Store | 앱 설정·즐겨찾기 저장 | 앱 전용 설정 |
| I12 | Worker / Logging | 작업 실행·취소·진단 저장 | 작업 수명/로그 |
| I13 | MCP Adapter | 외부 호출 권한·변환 | 연결/권한 상태 |
| S01 | Data Sources | 원본 및 Save 참조 | 외부 원본 |
| X01 | Shared / Bootstrap | 공통 계약 및 구성 연결 | 계약/구성 |

## R3 — Common Detail Design: 데이터·백엔드·서비스·저장 (현행 적용 계약)

2026-12-09 KST. V1 승인 논리 계약/실제 코드/후속 물리 후보를 구분한다. 현행 승인 원문은 [PLAN03](https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f), [PLAN04](https://app.notion.com/p/42cc68f5db4c81fab52dffba322e70a9), [PLAN06](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6), [API-COM-001](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), D01~08/D08-A/B. MP02 40/97, MP05 20서비스, MP03 22 데이터군 유지. 기존 동결/게이트 유지; 아래 통합은 새 승인이나 실제 코드 변경이 아니다. 정확한 스키마·타입·호출자·권한·실패 필드는 해당 owner 원문의 지정 절을 조회한다.

### 데이터 처리 — 승인 원칙 및 실제 소비

| 처리 | 책임 | 입력→출력 및 실패 경계 |
| --- | --- | --- |
| 출처 | A01/I11 | 명시 경로/등록→SourceRef·revision·scope; 원본4종 독립, Save 별도 세션. 출처 탐색 우선순위와 실제 게임 적용/로드 순서는 독립이며 동일 ID의 임의 winner를 선택하지 않는다. 등록 성공 후 호출자가 명시 RefreshSource, 실패 경로 독립 |
| 스캔·파싱 | A02/A03 | exact FileRef·fingerprint→manifest/원문·반복·span·진단; 알 수 없는 형식/필드 보존, 파싱 실패≠빈 데이터 |
| 인덱스 | A04/I05 | 정규화·identity→committed snapshot; source/index/record revision 및 generation 분리; complete authorized generation만 publish, 부분/취소/실패 이전 정상본 유지·stale |
| 검색·조회 | A05→A04-only; A06 | scope 권한 교집합, exact RecordRef/안정 정렬/cursor, 동일 DataID 복수 출처 유지; stale cursor 거부, 없는 값 가짜 0 금지 |
| 관계 | A08 | exact ref/claim/evidence→직접·역참조·파생·추론 구분; 모호/미확인·권한 밖 대상 임의 선택 금지 |
| 자원·번역 | A07/A12 | 형식·키·언어·리소스 세트 및 출처 검증; UI와 게임 언어 독립; LOC2/Spine/native 규칙 실증 전 지원 단정 금지 |
| 연구 | GR/생성 규격 | 설계 02 기존 사전·규격 근거를 사용; 정적 관측/문헌/추론/실제 실행 분리, 미검증 게임 공식·필수 필드 확정 금지 |


main 81e21c07e6b7ed2a9e4f441281ff7e138d186443의 [bootstrap.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/bootstrap.py)는 worker IndexStore, MemoryTransactionStore, SessionRegistrationStorage, SessionPreferencesStorage, SessionDiagnosticStorage를 생성. 현재 영속화 아님. [identity.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/shared/models/identity.py) SourceType.SAVE는 일반 index 우선순위 아님. [read_session.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/shared/contracts/read_session.py) LOC_FILES/LOC_DIAGNOSE, [localization.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/services/common/localization.py) list_diagnostic_files/diagnose_indexed 구현 확인. PR76 병합, CI122 450 PASS는 기존 PR 기록(새 CI 아님); exact FileRef/hash/index revision, 읽기 전용, 파일500·언어128·25k entry/500 issue 임시 제한, LOC2 unsupported 및 편집/변환 미승인 유지.

### DTO·API — V1 호환과 V2/V3 후보
[B02 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B02-V2-V3-PORT-AND-NESTED-DTO-CONSOLIDATION_v0.1.json) base_dtos 15종 논리 필드/제약. 실제 Python signature는 현행 shared 모델/포트 확인; nullable·세부 타입·권한은 원문 우선.

| DTO | 논리 필드 | 불변조건 |
| --- | --- | --- |
| RecordRef | entity_type, record_id, data_id, source, source_id, source_mod_id?, record_revision? | exact identity; no DataID-only selection |
| SourceRef | source_id, source_type, root_ref, mod_id?, source_revision, status | Save separate; no arbitrary path |
| FileRef | source_id, path, absolute_path?, file_type, source, exists?, read_status, fingerprint? | external redaction; unknown distinct |
| Evidence | source_id, file_ref, span, raw_value, evidence_type, verification, parser_version?, confidence? | direct vs inferred; not approval |
| Query | scope, source_filter?, text?, filters, sort, page_request, language | unspecified != empty; scope check |
| Page | items, total?, next_cursor?, index_revision | stable sort and stale cursor |
| Result<T> | status, data?, warnings, errors, evidence, verification, revision?, operation_id? | OK/PARTIAL/ERROR/CANCELLED; verification independent |
| RevisionContext | source_revision?, index_revision?, record_revision?, workspace_revision? | do not substitute revisions |
| ChangePreview | preview_id, workspace_id, base_revision, changes, conflicts, validation, approval_scope | preview is not approval |
| NavigationContext | origin_route, selected_ref?, query/filter/sort/scroll, workspace/build_ref? | UI context only |
| TaskRef | operation_id, state, generation, revision_context | task state != result status |
| RequestContext | caller, capability, scope, operation_id | trusted adapter/bootstrap; no caller authority |
| TaskEvent | sequence, state, progress?, message_key, result_ref? | result delivery, not reverse business call |
| ErrorInfo | code, category, severity, message_key, safe_context, source_ref?, file_ref?, record_ref?, revision?, operation_id?, retryable, cause_ref? | redacted diagnostics |
| ApprovalRef | purpose, caller/session, target, expected revision, plan hash, destination where applicable, operation | candidate binding; final recheck/replay prevention |


B02 125 raw/120 unique 후보(중복5), nested16, 실제 binding OPEN. 대표 소비 포트 아래는 **V2/V3 대상 시그니처 후보**이며 V1 API 자동 변경 아님. 정확한 호출자·targets·guard·failure와 나머지 포트는 base_operations/overlay_operations에서 조회.

| 포트 | 대상 후보 시그니처 |
| --- | --- |
| A04.refresh | refresh(scope: SourceScope, *, expected_revision: int, generation: int, cancelled: CancelCheck) -> Result[IndexRefreshReceipt] |
| A04.query | query(query: Query, *, allowed_sources: tuple[UUID,...], expected_index_revision: int) -> Result[Page[RecordSnapshot]] |
| A05.search | search(query: Query, *, allowed_sources: tuple[UUID,...]) -> Result[Page[RecordSnapshot]] |
| A06.project_domain | project_domain(request: DomainProjectionRequest, context: RequestContext) -> Result[DomainProjection] |
| A07.resolve_indexed | resolve_indexed(source_id: UUID, *, key: str, selected: str, reference: str \| None, data_id: str \| None) -> Result[LocalizedValue] |
| A07.preview_translation | preview_translation(request: TranslationChangeRequest, context: RequestContext) -> Result[ChangePreview] |
| A08.get_relations | get_relations(ref: RecordRef, *, allowed_sources: tuple[UUID,...], direction: RelationDirection, expected_index_revision: int, page: PageRequest) -> Result[Page[RelatedItem]] |
| A09.resolve_record | resolve_record(ref: RecordRef, capability: str) -> RouteResolution |
| A13.preview_edit | preview_edit(intent: EditIntent, context: RequestContext) -> Result[ChangePreview] |
| A13.approve | approve(preview_id: UUID, context: RequestContext) -> Result[ApprovalStatus] |
| A13.apply | apply(preview_id: UUID, context: RequestContext) -> Result[WorkspaceStatus] |
| A14.validate | validate(snapshot: WorkspaceSnapshot, context: ValidationContext) -> Result[ValidationReport] |
| A17.preview_export | preview_export(request: PackageRequest, context: RequestContext) -> Result[PackagePreview] |
| A17.export_package | export_package(preview_id: UUID, context: RequestContext) -> Result[ExportReceipt] |
| A18.preview_document | preview_document(request: DocumentRequest, context: RequestContext) -> Result[DocumentPreview] |
| A18.export_document | export_document(preview_id: UUID, context: RequestContext) -> Result[DocumentReceipt] |

- 우선 규칙: A18.preview_report_dataset(DocumentRequest, InternalResolvedInputs, RequestContext) P04 후보가 이전 ToolResultRef-only 예약보다 우선; A18.export_document 단일 writer 유지. A15 external_manager_operation generic 예약 보류, A15 순수 분석/A11 제한 adapter 별도.
- A19 V1 signature 유지; P08 typed query/receipt는 additive adapter 후보, 암묵 coercion 금지. A09 동일 pure resolve, A13 preview/approve/apply와 A14 recheck 재사용, 신규 batch/issue 전용 writer 금지. A11 typed collection만; I12 broker 신규 handler/edge 미승인.

| nested 후보 | 주요 불변조건 |
| --- | --- |
| ProjectionSection | key must be registered supported domain section; empty complete vs partial distinct; evidence immutable |
| VerifiedTypedEdit | only owner-verified schema fields and explicit Workspace target; typed candidate, no arbitrary path or dynamic expression; TokenEdit remains existing supported variant |
| TypedFieldValue | tag and value exact; bool != int; NULL only schema permits; absence not null; Decimal finite; reference exact source |
| UserCollectionChangePayload | no generic dict; preserve V1 preferences schema; P04 preset, P05 internal profile, P07 registry independently typed, other kinds unsupported until exact schema approved; CAS |
| LoadConstraint | different exact source UUID; both within scope; observed order not game precedence; unknown dependency advisory; cycle is conflict not automatic repair |
| CompositionSelection | replacement iff REPLACE; member exact committed workspace manifest; preview only, no raw arbitrary file |
| DependencyIssue | at least related or error; missing/ambiguous/unsupported distinct; not inferred relation |
| PackageConflict | canonical relative only; decision not approval; exact current destination fingerprint and separate A4 grant; no overwrite protected root |
| ToolArgsEnvelope | I13 OFF; no generic arbitrary JSON-to-command, local host creates RequestContext; reject unknown/extra keys; no Save/Addon/manager effects |
| DocumentRequestTarget | P04 exact trusted handle+scope, required evidence cannot be suppressed; output approval separate; A18 direct viewer adapter may construct trusted input; no PDF/MD, no raw Save |
| SupportDecision | support, evidence and actual execution independent; no new official enum; unknown not supported |
| ResourceLayoutElement | positions and units unknown if not observed; dimensions nonnegative; view transform separate from native coordinates; no game runtime claim |
| NavigationIntentTarget | exact route and required ref capability; target absent only allowed for menu or approved same context; P09 dirty guard; stale requery, no fallback data ID |
| DiagnosticQueryTarget | scope discriminator and exact target consistent; count independent of page; partial aggregate unknown; no raw paths |
| IssueRecheckReceiptTarget | trusted fixed owner only, same exact predicate+scope and current revision vector, complete coverage and accepted watermark; unknown effect keeps OPEN |
| SaveReadScopeBoundary | existing SourceType.SAVE exists at pinned V1 identity code, but not registered SourceScope or index precedence; source_ref session-only, manually selected; no raw external serialization; no actual decoder assumptions |

정확한 nested field/type/nullability는 B02 nested_candidates. preview≠grant≠commit, trusted host 권한, immutable typed DTO, arbitrary dict/command 금지. 결과 OK/PARTIAL/ERROR/CANCELLED와 실제 효과, unknown/empty 분리. 모든 canonical signature/AST/DI/dispatch, per-leaf AC 검수 별도.

### 저장 owner 및 스키마 — 실제 상태와 목표

| Owner | 현재 | 후속 설계/권위 |
| --- | --- | --- |
| I05/A04 | 메모리 SQLite 11테이블 | app index DB, identity·retired 보존/파생 재빌드 가능 |
| I08/A13 | MemoryTransactionStore | Workspace immutable revision, journal/current pointer; commit만 권위 |
| I11/A01/A10/A11 | session 설정/등록 | 앱 typed collection 별도 CAS, 원본·외부 효과 금지 |
| I12/A19 | session 진단 | 별도 진단 DB 후보, 실제 효과 권위 없음 |
| I09/A17 | 출력 제한 | 검증된 committed Workspace의 별도 Mod package·receipt |
| I10/A18 | 출력 제한 | 문서 별도 목적지/receipt, game package 아님 |


[B03 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B03-V2-V3-PERSISTENCE-TRANSACTION-AND-MIGRATION-CONTRACT_v0.1.json) I05 현재 [store.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/index/store.py) :memory: SQLite와 B03 키/권위:

| 테이블 | 키/역할 | 권위 |
| --- | --- | --- |
| source_state | source revision/generation/stale/pending/retired | derived state; never authority for registration |
| retired_sources | source_id | durable identity retirement; do not drop on rebuild |
| identity_map | PK(source_id,data_type,data_id,definition_context); unique record_id | durable identity; record_revision monotonically increasing, tombstone |
| records | record_id→identity_map; source,type,data_id,revision,payload | derived normalization; exact record id |
| files | PK(source_id,path), fingerprint, parse/raw | bounded derived data; no original mutation |
| resource_files | FK files | derived metadata only |
| localization_files | FK files | raw and diagnostics, not edited translation authority |
| localization_entries | PK(source_id,path,language,entry_key,occurrence) | verified known key; never insert fabricated ID for unresolved hash |
| search_values | FK records, ordinal | derived values and spans |
| claim_targets | FK records; typed target claim | candidate relation only, not confirmed effective target |
| index_meta | revision | single published revision; one row, application invariant |

후속 4개: storage_meta, source_publication, localization_occurrence_meta, unresolved_localization_observation. B03 i05.base_ddl 및 corrected_delta_sql만 사용; 이전 permissive SQL 우선 금지. exact source/generation/revision/scope 재검증 후 complete publication 단일 SQL transaction, 부분/실패 rollback, 이전 publication stale, trusted retirement만 tombstone. clear derived/재빌드 시 identity_map·retired_sources 유지. checkpoint v1/v2 독립 trusted digest/안정 ID 유지; FK ON, SQL 함수/버전 registry, single writer/backup, journal mode·실제 Windows 검증 전 확정 금지.

### Workspace·설정·복구
승인 D08-A 앱 자료/내부 계획 A11/I11, D08-B I08 지원 serializer·이미지/GIF PNG 추출만. A13 sole writer, A14 exact validation. [transaction.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/workspace/transaction.py) 현재 memory 기반.
B03 물리 후보:

| 경로 후보 | 권위/제약 |
| --- | --- |
| current.json | only current authority when matching confirmed journal and manifest |
| `revisions/<revision>/manifest.json` | immutable; digest computed excluding own digest field, canonical serialized bytes; origin raw paths internal only |
| `revisions/<revision>/files/<relative_path>` | immutable snapshot; preserve unknown and encoding; no links/reparse |
| `journal/<transaction_id>.json` | write-ahead state; verified before current pointer considered committed |
| `staging/<transaction_id>/` | isolated temp, no registry entry |
| `recovery/<recovery_id>/` | not committed; never output directly |
| `backups/<backup_id>.json` | reference immutable historical revision; user saved backups excluded from automatic cleanup |
| `validation/<report_id>.json` | only bound to exact fingerprint/index/ruleset; not approval |
| `receipts/<operation_id>.json` | replay detection; no secret approval token persisted |

| 상태 | 의미 |
| --- | --- |
| PREPARING | journal with exact previous/proposed pointer, draft and operation fingerprints |
| PREPARED | staged bytes and manifest verified; bound validation and local one-use grant recheck before promotion |
| PROMOTED | immutable revision present, pointer may not yet be confirmed; this is not COMMITTED |
| COMMITTED | pointer readback, matching manifest and confirmed journal; registry may expose |
| INDEX_PENDING | commit stays saved, derived index refresh failed/pending; no rollback |
| COMPLETED | exact refresh receipt, no repeated commit |
| ABORTED | known no effect or old pointer independently verified |
| RECOVERY_REQUIRED | ambiguous pointer/effect/manifest/journal, block affected project |

검증된 stage/manifest/old pointer·draft fingerprint→별도 grant와 lock/recheck→same-volume pointer switch 후보→readback+journal 확인 후 registry-visible→A13→A04 명시 refresh. before switch ABORTED/old normal 유지; 불확실 pointer RECOVERY_REQUIRED; confirmed commit 이후 index 실패 INDEX_PENDING(저장 유지). 동일 operation/digest receipt 재사용, 변경 conflict, unknown blind retry 금지. lease·사용자 backup 보호, restore는 새 draft, autosave는 recovery/dirty. HS18 내부 typed config 및 lineage 유지, 별도 DB/실제 내구 저장 아님. B03 i08 entries/transaction/failure/retention/gates에서 정확 필드·기본값 조회.
I11 [preferences.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/settings/preferences.py) SessionPreferencesStorage. B03:

| Collection | 소유권/제약 |
| --- | --- |
| registration | exact root_ref/source_id/type/mod_id/revision/status/internal canonical path, source identity and retired refs; A01→A11 |
| settings | typed SettingsSnapshot section patches; separate UI/game/reference/document/target language; no token secrets |
| favorites_and_pins | exact FavoriteTarget and Pin; unresolved target retained; no silently rebind by data_id |
| search_history | existing max20 and enabled; duplicate recent first; clear explicit; independent saved query conditions |
| user_libraries | existing build/comic/relation refs; translation glossaries/style/rules/TM/prompts and guide refs; typed scope, version, active pointer; no source duplication |
| mod_profile_internal | ordered exact source refs, profile revision, internal plan only, observed actual state separate; P02 invokes A11 after A15 plan |
| translation_reference_versions | immutable official corpus versions, active pointer, user data independent; update/restore validates and retains prior active on fail |

후속 후보 challenge_preset/extension_registry/modding_technique/localization_reference, exact typed codec 및 per-kind revision; CAS lock→canonical stage→backup·fingerprint 재검사→replace 후보→readback. 실패 old normal, 불확실 recovery required. 등록 원래 codec 유지, unreadable을 empty로 초기화 금지. grant/비밀/Save/result/session handle 영속 금지. I11의 실제 외부 exchange/manager는 별도 권한 후보.

### 이관
B03 migration: owner별 정확 schema/path/identity→명시 승인/lease 및 backup→copy transform→counts/ID/revision/hash/FK/integrity/readback→검증 후 owner별 activation. 미지원 schema 보존/중지; 실패 old normal, 불확실 reconcile; 다른 owner commit 암묵 rollback 금지. I05 durable identities 보존, I08 file_id/origin/manifest/parent revision 보존(초안은 recovery), I11 typed collection/Route tombstone 및 unresolved ref 유지, I12 legacy issue 보존/미분류·unknown count. ledger는 기존 owner namespace, 권한 토큰 영속 금지. 실제 제품 이관 NOT_RUN. 세부 per_owner와 shared_sequence 원문 선택 조회. 

## R3 — Common Detail Design: UI/UX·Route·비동기·언어

V1 [PLAN05](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c) 승인 10/10, [UI/UX 통합 설계](https://app.notion.com/p/430c68f5db4c815c8aded80522af44e0) R01~12 검토 완료, UX10 HOLD. 72개 컴포넌트(필수50/선택15/보류6/제외1), AppShell/Toolbar/Sidebar/content/StatusBar, 공통 Search/Filter/Sort/Related/Raw/LOC/Pin/Favorite 및 필요 화면만 적용. HTML/CSS/JS는 설계용, 제품 Qt 실제 시각/접근성/반응형 검증 별도. 기존 Figma 보류 유지.

현재 main [navigation.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/services/common/navigation.py) RouteRegistry는 resolve_menu(unknown/deferred_v2/not_implemented/ready)와 resolve_record를 구분. hero.viewer/build/codex/skin은 정확 hero_class RecordRef + record_revision 및 READY에서 record 지원, hero.settings는 메뉴와 별개 record_route_not_implemented. 다른 지원되지 않는 exact ref를 첫 번째 record로 대체 금지. [bootstrap.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/bootstrap.py) worker composition, [read_session.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/shared/contracts/read_session.py) ReadCommand typed intent. actual route readiness/physical DI는 B07 기능별 재검증.

[P09](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json) 후속 V2/V3 대상: V1 51, V2 49, V3 55 소분류(9/51, 9/49, 10/55), 104 versioned rows/55 unique target IDs, 45 기존 ID 재사용 후보씩, 10 신규 후보; 130 방향 중 97 static endpoint 후보/25 dynamic 또는 unresolved/8 held. 784 V2 화면×컴포넌트 분류(M397/O342/N17/E28), V3 6 신규 화면 프로파일/13 domain binding. 모든 신규 binding UNBOUND. 46/46 synthetic은 기존 설계 모델 기록, 실제 제품 시험0. P09 상세 route_id/required_context/owner_ports/host_pairs·component contract는 해당 JSON 행으로 조회.
- RouteDescriptor{route_id,group_id,version_range,subview_ids,label_key,required_context,capability,support,reason} (후속 후보)
- NavigationIntent{origin_route,target_route,subview,exact RecordRef/SourceRef/FileRef,workspace/build_ref,revision_vector,request_generation,action_kind} (후속 후보)
- NavigationContext{origin_route,subview,query,filters,sort,view_mode,scroll,selection,source_scope_ref,index_revision,workspace/build_ref,dirty_owner_ref} (후속 후보)
- RouteResolution{supported,reason,target_route,subview,exact_ref,required_requery,restore_plan} (후속 후보)
- A09 resolves only static metadata and trusted capability state, no data validation by DB; UI obtains exact current ref via A05/A06 and validates owner context.
- Ready means implemented and currently supported for exact operation, not permission to edit. Missing/ambiguous/deleted/stale/unsupported distinct; no default first record or same DataID alternative.
- Ordinary navigation preserves dirty Workspace/build; replacement/close/exit requires save/discard/cancel. Failed save/cancel keeps current view and history. Settings unapplied dirty remains explicit. No auto-save/discard from navigation.
- Back history actual visited views up to 100; restore exact query/filter/sort/view/scroll/selection; requery current scope and exact ref if stale; deleted→supported list with reason; scope exclusion preserve ref and hide detail; no forced scope reset. Modal/tab/preview/Back independent unless actual documented route transition.
- Scope staged Apply/Cancel, empty valid; generation changes not index revision or rescanning; async response current route/ref/revision/generation check, stale view result ignored, actual receipt preserved.
- External browser/addon launch separate intent not internal history; MCP no navigation/settings; source and Save RO, actual game export separate.
P01/P02 only allowed paths, no P02→A19; PERF/diagnostics consumed via trusted P01 projection. A09 pure no DB/FS/UI side effect; selection/route != capability/approval. A11/I11 app settings only; P07 broker/launch unbound. Existing P03 ports and P06 read/dry-run only. A13 actual writer, A17 separate Export, A18 document, P05 A5 unbound. Existing graph 40/97 unchanged.

### 버전별 Route 이관 후보 (실제 이관 NOT_RUN)

| 과거 route_id | 대상 | subview | 조건 |
| --- | --- | --- | --- |
| codex.quirk | codex.quirk_disease | quirk | PREVIEW_ONLY_EXACT_SEMANTIC_SCOPE_AND_PERSISTED_ID_REQUIRED |
| codex.disease | codex.quirk_disease | disease | PREVIEW_ONLY_EXACT_SEMANTIC_SCOPE_AND_PERSISTED_ID_REQUIRED |
| codex.skill | codex.raw_data | skills | PREVIEW_ONLY_EXACT_SEMANTIC_SCOPE_AND_PERSISTED_ID_REQUIRED |
| codex.narration | codex.raw_data | narration | PREVIEW_ONLY_EXACT_SEMANTIC_SCOPE_AND_PERSISTED_ID_REQUIRED |
| codex.media | codex.raw_data | 미결정 | AMBIGUOUS_SOUND_OR_VIDEO_PRESERVE_AND_ASK |
| tools.translation | tools.resource_manager | localization_fonts | PREVIEW_ONLY_EXACT_SEMANTIC_SCOPE_AND_PERSISTED_ID_REQUIRED |

CL-06: actual persisted key/source/RecordRef/schema inventory; typed semantic mapping (including exact internal tab); unresolved tombstone, no arbitrary DataID match; user confirmation, backup, separate copy, validate counts/hash/revision and exact refs, activate atomically; failure preserve old. No automatic reverse, no game/Save/Export change. codex.media requires explicit sound/video context; not forced to one. favorite/record pin/sidebar pin independent; old external permissions not inherited.
V3 전투 시뮬레이션 별도 화면은 V1/V2 승인 전투 범위 소급 변경 아님. 모드 분석기는 관리 구조/변경/의존성과 제작 기법/구현 방식 분석의 소유 분리, 모드 생성 내부 가이드/MTL, 자원 관리자 번역/폰트. P09 내부 진입·정확 문맥 및 V2→V3 report.main 후보 유지. 외부 실행·권한 자동 승계 금지.

### 프로그램 언어 및 게임 Localization
[PLAN05-08 Settings](https://app.notion.com/p/42dc68f5db4c81fcb477fa95c7da9738), [언어 고정 인계](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9dd596795d403e9b7a391510f439e83645cdac40/docs/architecture/ui-terminology/UI-LANGUAGE-BASELINE-HANDOFF_v1.0.md). 기본13+ko2 1, 각1189키 정적 기준본 완료; UI JSON UTF-8 Languages/, 선택→영어→내부키, 게임 선택→참조→영어→data_id, 소스 근거 및 해시. 사용자판 ko2 독립 전체 카탈로그; 희소 override 구현 아님. 실제 loader/전환/fallback/font/layout/UAT·동일 빌드 LOC2·권리 검증 별도. V1 PR76 읽기 진단만 실제 병합, LOC2 unsupported/편집 미활성. 새 UI 문자열만 기존 en 기준키/변수/문맥과 대조, 기존 사용자의 번역 보존.

## R3 — Common Detail Design: 신뢰·권한·진단·출력·검증

### I11 외부 연동 — B04 후보
[B04 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B04-V2-V3-I11-EXTERNAL-ADAPTER-AND-EXCHANGE-OWNERSHIP-CONTRACT_v0.1.json). 기존 MP02 I11 app-only가 승인 범위; 외부 manager adapter/typed exchange는 Master owner overlay 승인 및 실제 version/schema/capability 전 UNBOUND. MINT 조건부 요구 승인≠효과 승인. A15 순수 compare/map/order; A11/I11 좁은 adapter 후보만 외부 대상. I12 transport/진단, I08/I09/I10/I13 별도.

| 흐름 | 입력/처리/실패 |
| --- | --- |
| 내부 프로필 | exact immutable profile revision/CAS; 외국 UUID/path는 불신; mapping 미해결 draft, 임의 SourceRef·삭제 금지 |
| 제한 exchange | MOD_PROFILE/CHALLENGE_PRESET만 후보; 선택 regular file, bounded strict decode, unknown schema/duplicate/실행·link 거부; 별도 preview/approval, hash recheck/CAS; export 별도 safe target·backup·readback |
| 외부 manager | OBSERVED→COMPARED→PREVIEW_READY→BACKUP_VERIFIED→APPROVED→PREPARED→APPLYING→READBACK→CONFIG_APPLIED; exact target/fingerprint/backup/grant·lock; 불명확 효과 recovery required; 승인 없는/third-party overwrite 금지 |
| 결과 | source priority/계획/manager config/recognition/actual runtime order/historical Save 관측은 독립, CONFIG_APPLIED≠game success |


B04 15 ports/7 adapter ports/24 DTO/13 states 상세 원문; A01/A05/RIGHTS, schema/owner/실제 storage/transport/UAT OPEN. 31/31 합성은 과거 증거.

### I12 신뢰·Add-on·진단 — B05 후보
[B05 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B05-V2-V3-I12-TRUST-ADDON-DIAGNOSTICS-AND-LOG-WRITER-CONTRACT_v0.1.json). 기존 I12 worker/logging·A19 policy 유지. 후보 5 책임 Worker Runtime/Trusted Result Registry/Add-on Broker/Diagnostics Store/Diagnostic Log Writer, 실제 owner overlay 미승인. [diagnostics.py](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81e21c07e6b7ed2a9e4f441281ff7e138d186443/src/dd_viewer/backend/services/common/diagnostics.py) 및 bootstrap은 현재 session 기반.
ToolResultRef 후보: result_id: UUID; session_id: UUID; operation_id: UUID; generation: int; producer: fixed owner enum; result_kind: fixed discriminator; payload_fingerprint: Fingerprint; scope_fingerprint: Fingerprint; schema_version: str. host fixed producer/typed immutable payload/schema/digest/op/generation/scope 검사 후 OK 또는 사용 가능 PARTIAL만 mint; exact registry/session/consumer allowlist/current permission/revision/expiry 재검사 후 owner private projection. 사용자 제공 ref/hash/TaskEvent alone 불신. session-only·lease·revoke, grant/handle 영속 금지; raw Save/manager/비밀/직접 I12/I13/addon 접근 금지. B05 trust.p04_producer_allowlist/p05_extension_candidates를 사용, P05 확장 kind 미승인.

| 권한 후보 | 조건 | 효과 owner | 금지 |
| --- | --- | --- | --- |
| A0 | approved exact Source/RecordRef and redacted bounded projection | A05/A06/A08 | no raw FS/DB/Save/secret |
| A1 | verified calculation, virtual state only | A06/D03 | no implicit A0 or mutation |
| A2 | typed proposal and nonmutating preview; explicit scopes for any reads | A13/A14 | no staging/commit/export |
| A3 | separate local one-use grant bound to exact approved preview/target/revisions | A13/I08 | only owner performs effect; actual A01 and support required |
| A4 | separate local one-use grant, committed validated snapshot and exact destination | A17/I09 | no automatic install or overwrite |
| A5 | separate local one-use grant, verified protected-root-external interface, backup/readback/restore | P05 A11/I11 | unbound owner overlay and actual external adapter; no direct addon effect |

A0~2 read/virtual/proposal 한정, A3~5는 local UI proposal→별도 one-use owner grant; 실제 IPC/broker/OS sandbox unbound, default deny, LINK ON 나머지 OFF, 등록≠설치/실행, 재시작 자동 launch/grant 복구 금지. revoke 선차단, 실제 commit receipt 유지, unknown recovery. 
B03 I12 진단 SQLite 6테이블 후보:

| 테이블 | 역할 |
| --- | --- |
| diagnostic_meta | schema/snapshot revision, monotonic accepted event watermark, completeness |
| issue_episode | canonical typed cause/target/field tuple, episode/state/severity/classification |
| accepted_event | event ID and producer/op/generation/sequence, payload digest, monotonic accepted watermark |
| log_entry | independent redacted log rows; deletion never cascades to issues |
| task_receipt_projection | redacted owner receipt outcome, not source-of-truth effect |
| issue_resolution_receipt | exact trusted owner predicate/scope/revision/watermark/evidence |

P01→A19→I12 fixed trusted event; event identity/digest/op/generation/sequence 및 monotonic watermark, exact replay no-op/변경 conflict; 동일 transaction accepted_event/episode/log/receipt/revision. resolve는 trusted owner exact predicate+scope+current revision/full coverage/latest watermark/known effect/ABSENT_VERIFIED만 CAS. 삭제/disable/부분 absence는 해결 아님. 재발 새 episode; 8 분류+residual, ERROR global count와 WARNING, incomplete unknown(가짜 0 금지). UI 동일 immutable snapshot, log 삭제/rotation과 issue/ledger 분리. storage failure bounded fallback/이전 정상본/owner receipt 불변. 실제 진단 DB/Windows/replay/restart 미검증.
로그 출력 후보 A19 preview/explicit local approval→I12 constrained TXT/CSV/JSON UTF-8 serializer/writer, I10/A18과 구분. fixed snapshot/filter/digest/field redaction/target fingerprint, CSV formula-safe 후보, raw secret/Save/path default redaction, no-clobber 또는 동일 log 대상 명시 overwrite+backup, stage/reopen/readback, unknown recovery, log 출력≠issue resolve. retention 30d 기본(7/30/90), 10MB/file·100MB total rotation은 후보, DB와 동일시 금지. 세부 B05 log_writer 및 B03 i12 DDL. 합성94/94·B03 18/18·B02 24/24는 이전 설계 모델, 제품 효과0.

### 출력·권한·검증 경계
V1 PLAN09 상세 아래 기존 본문 유지: A17/I09 Custom Mod, A18/I10 PPTX/XLSX/DOCX/TXT, I13 MCP OFF·실제 지원/권한 교집합·local approval. P04 Save manual session-only RO, A06 분석/A18 안전 Report projection; raw Save/manager·임의 명령/비밀 유출 금지. A13/I08와 별도 Export 승인·권리·지원 포맷·Windows 안전 fail closed.

| 기존 AC | 공통 설계 연결 | 검증 경계 |
| --- | --- | --- |
| COM-AC01/02/03/12 | Source/Index/identity/search/LOC 및 오류 | D01/02/04, TV-D, 실제 데이터/LOC2 |
| COM-AC04 | Route/Back/context | 실제 exact binding·회귀 |
| COM-AC05/06/07/08 | A13/I08/A14/A17/I09 | A01/WRITE·A05/PACKAGE·SAFE/TV-W |
| COM-AC09/10 | I13 동일 조회/권한/OFF | MCP·권리·실행 |
| COM-AC11 | A18/I10 4형식 | renderer/권리/readback |


기존 AC 역할 색인이지 새 ID/수락 승인 아님. R3 1차 공통 실제 소비용 본문 통합, 전체 부분 완료. 120 후보 전수 물리 시그니처, 개별 AC/TV·AST/DI/dispatch, 실제 DB·Windows/Save/LOC2/rights, B07~09 및 실제 선행 능력, V4~6 물리 상세 잔여. R1/R2 기존 승인/수치 유지, FULL TASKS NO-GO 유지; 관련 B07 기능별 병행 가능. 신규 제품 시험/CI/코드/main/승인/ID/DB/Tasks/파일 없음.

| 원문 고정 근거 | blob |
| --- | --- |
| [B02-V2-V3-PORT-AND-NESTED-DTO-CONSOLIDATION_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B02-V2-V3-PORT-AND-NESTED-DTO-CONSOLIDATION_v0.1.json) | 384e580dc89c63b58a8bf903f9242a579f80fb7a |
| [B03-V2-V3-PERSISTENCE-TRANSACTION-AND-MIGRATION-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B03-V2-V3-PERSISTENCE-TRANSACTION-AND-MIGRATION-CONTRACT_v0.1.json) | c37e5f5d692742e1e6be597c0f68064da4e86415 |
| [B04-V2-V3-I11-EXTERNAL-ADAPTER-AND-EXCHANGE-OWNERSHIP-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B04-V2-V3-I11-EXTERNAL-ADAPTER-AND-EXCHANGE-OWNERSHIP-CONTRACT_v0.1.json) | 400e1d78cfffc497034edec0916025aa6801b403 |
| [B05-V2-V3-I12-TRUST-ADDON-DIAGNOSTICS-AND-LOG-WRITER-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/B05-V2-V3-I12-TRUST-ADDON-DIAGNOSTICS-AND-LOG-WRITER-CONTRACT_v0.1.json) | 1b931c0959262fabad6dda417e38aed79ae1ec22 |
| [P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json) | 94bce4b0332b25365c6642762cf472fdf98f770f |


조회 방식: 현행 Notion 설계 02(데이터/API/저장), 03(UI/Route/언어), 05(신뢰/권한/검증) 중 대상만 확인. 이 절은 최초 R3 상세 추출본 ed3112e91f23a394281d44e3281e2c18ef1bb8c0의 내용을 압축하여 기존 B02~05/P09 원문 선택 조회로 대체한 현행 작업용 본문이다. 정확한 필드·DDL·전수 후보는 위 pin에 남아 있으며 삭제/승격되지 않았다.

## V1 기능별 설계 — 영웅
### 1. 하위 작업 및 추적성 확인

| 단계 | 결과 및 근거 | 상태 |
| --- | --- | --- |
| 07-01/02 | 현행 Specify 6개/공통·구버전·추적 조사, J01~10 문서 누락 보완, RecordRef/DTO/모듈 경계, HB-U03 DEC01~03 승인 | 설계 검토 수행 |
| 07-03 목록 | HL001~008/HC001~007 고유15, D01~13, V01~10/T01~09 및 X01 승인. [SDD-HERO-LIST-001 — 영웅 목록·영웅 카드 요구사항 — v1.1](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) → FE/API/PLAN/TEST-HERO-LIST, 역방향 기존 V/T ID로 원문 조회 | 상세안/검수 |
| 07-04 뷰어 | [SDD-HERO-001 — Hero Viewer 요구사항 — v1.1](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926) FIN04, HV-MODE001~005/ RANGE001~003/DESC001~008/BUILD001~008/FORMATION001~010/TARGET001~008/PARTY001/RESULT001~011(012~013 후속), 기존 Phase1 33개 조항, HV-NFR001~015/HV-C01~12. FE/API/BE-HERO 및 TEST-001 HV-AC001~036/HV-TECH001~014 연결 | 상세안/검수 |
| 07-05 구성 | [SDD-HERO-BUILD-001 — 영웅 구성 요구사항 정의서 — v1.0](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) HB001~010/U01~05/SM001~012 고유27, CORE/TEST-001, A11/I11 앱 Build DEC01~03, A06/D03 계산, Viewer snapshot | 상세안/검수 |
| 07-06 도감 | [SDD-HERO-CODEX-001 — 영웅 도감 요구사항 정의서 — v1.0](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7) HD001~007/U01~04 고유11, SM010은 구성 공유 참조만, COMMON/TEST 및 HD-U01/U02 A안 승인 | 상세안/검수 |
| 07-07 스킨 | [REQ-HERO-SKIN-001 — 영웅 스킨 요구사항 — v1.0](https://app.notion.com/p/42ac68f5db4c816b8767deef19534586) 원문 상세행 270개/AC77/TV61, 4개 P2 후속, 미승인 preview 제외. FE/API/PLAN-HERO-SKIN 및 07-10 상세 색인 | 상세안/검수 |
| 07-08 설정 | [영웅 설정 — SDD 요구사항 정의서](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) HSET001~014/CORE001~009/SET02-01~10 고유33 표 ID, SET01~10 정책, NEW001~014 체크리스트 별도. COMMON/PLAN04-07/TEST-001 및 07-08 UI | 상세안/검수 |
| 07-09 교차 | X01~08 처분, X01 승인, X02/03 문서 정합화, X04~08 기술·계약·시각 조건 명시 인계 | 검수 수행 |
| 07-10 통합 | 원문 ID 재집계/역색인/잔여 및 승인·다음 단계 인계 | 조건부 종료 검토 |

카운트는 출처별 고유 ID이며 서로 다른 요구/정책/수락 기준/공유 참조를 합산한 신규 분모가 아님. 기존 503/808 등 역사 추적 분모 및 69 overlay/판정 생성기 유지.

현행 명시 우선: X01 A안(게임 선택→참조→영어→data_id, 중복 단계 생략, UI 선택→영어→내부키 별도). 12-07 HD-U01 공식 제작사 배포 만화와 해당 영웅 모드 내부 포함 만화만, 별도 만화 모드/일반 유저 창작 제외. 출처 검증 전 공식 표시·실제 렌더 금지. HB-U03/HD-U01/U02 A11/I11 제한 앱 저장 승인과 실제 물리 저장·계산·Spine·Save 검증 구분. V3 전투 시뮬레이션 개정은 V1 기존 승인 범위 소급 변경 아님.

## V1 기능별 설계 — 도구
### 1. 통합 검수 및 추적 결과

| 단계 | 결과 및 근거 | 처분 |
| --- | --- | --- |
| 08-01/02 | 원문·V1 범위 조사, 기존 모듈 경계 및 D08-A/B 제한 책임 확대 승인, 08-02 결정 기록 | 설계 수행 |
| 08-03/04 번역 | LOC001~027: 26개 V1 적용, LOC014 제외. P0 최소 조회/편집/검증/저장, 기존 고급 우선순위 유지. PLAN03-06/04-03/04-07 및 TEST-001 | 상세안/검수 |
| 08-05 모드 관리 | MODMETA001~002/MOD001~005/ADV001~004: 10개 적용(메타 2개 공동 정의), ADV004 V1 제외. A15 분석, A11/I11 내부 계획, A13 실제 편집 | 상세안/검수 |
| 08-06/07 모드 생성 | MB01~20 및 AC-MB01~20 개별 20/20, 기존 MB-AC01~10 참조. A16 새 Workspace 제작, A13 명시 commit registry, A14 검증, 별도 A17 | 상세안/검수 |
| 08-08 문서 내보내기 | DOC001~007 원문 7개 및 COM-AC11, EXPORT001 공통 참조. A18/A06/I10, 네 출력 형식, 실제 PPT/레이아웃 미확정 | 상세안/검수 |
| 08-09 | 서비스·저장·검증·출력·권한 및 V1/V2/V3 교차 검수, 구현 후보 및 영향 기능별 제한 | 검수 수행 |
| 08-10 | 원문 및 기존 AC/TV 추적표 대조, 범위 보완 2건, 종료 조건과 후속 인계 | 조건부 종료 검토 |

[TEST-001 — 실파일·기술 검증 계획 — v1.0](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13) 08-10 추적 색인에 65개 문서 ID(LOC27/MODMETA2+MOD5+ADV4/MB20/DOC7) 연결. [GitHub 기존 808 추적표](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/docs/plan-01-traceability/docs/architecture/PLAN-01-808-AC-TV-RECONCILIATION.md) blob 734e23cb5cc717d394b01a6d25e6bac58233a98a 에서 LOC/MODMETA/MOD/ADV/MB 정확 ID 행 58/58 확인, DOC7개는 개별 Notion 원문/수락 조건 및 공통 COM-AC11 연결. DOC-\* 정확 ID 행은 808 자료에서 확인되지 않아 새 808 분모로 추가하거나 기존 연결이라고 주장하지 않음. 65/65 문서상 색인, 누락/중복0, V1 적용63/제외2. MODMETA 두 ID의 개별 의미 UNKNOWN, 공동 AC-GROUP-MOD-META. 기존 503/808 분모 및 69 overlay 유지. EXPORT001 별도 공통 참조, EXP-CUR001~010 전용 출력 및 011~014 V2 승인 참조 보존. 기존 AC/TV로 역조회 가능한 설계 색인이지 개별 시험 충족 또는 전체 프로젝트 전수 감사 아님.

### 2. 최종 범위 보완

- ADV004: 기존 원문 목표 보존, GitHub 추적표 V1_EXCLUDED 및 RES02/V1 CSET 제외 우선. 독립 게임 설정 생성기·CSET013 구현 미지원, 기존 지원 편집기 연결/사유 표시만. 08-05/09의 모호한 지원 표현을 확정 구현 범위로 해석하지 않는다. LOC014와 함께 V1 제외 2개.
- LOC002: CFG03 L01~27 및 PLAN05-08의 A11/I11 프로그램 UI 언어 JSON UTF-8 Languages/ 설정 계약 재사용, 기존 .txt는 역사 이력. A07 게임 번역·I08 Workspace serializer와 별개. UI 선택→영어→내부 키, 게임 선택→참조→영어→data_id. 08-03 공통 서비스 범위 정정.
- MB19/AC-MB19는 RES02 최신 지원 담당 설정 및 미지원 사유/문맥 유지. MB-AC10 UI/MCP 동일 권한/revision 및 미구현 미노출, I13 신규 A11 호출 금지. D08-A/B 소유권 승인 및 기존 40/97 유지. 실제 AST/DI/dispatch 시험 미수행.

기존 [PLAN-03-06 — Localization 설계 v1.0](https://app.notion.com/p/42cc68f5db4c8124baa0ce4edddd0ab3), [PLAN-04-08 — 작업 서비스 공통 계약 v1.0](https://app.notion.com/p/42cc68f5db4c811286f6c37d74365ece) 보완 반영, 원문/ID/승인 이력 유지.
상단 최신 정정 우선: PPT 예시 이미 확보, 추가 제공 불필요. V1 공통 PPTX/XLSX/DOCX/TXT, V2 전용 템플릿/Report 소급 금지. actual renderer·권리·수락 검증 OPEN.

## V1 출력·MCP (PLAN09 상세)
## 09-02 Custom Mod 출력

A17→A14/I08/I09, I09→D01. 데이터 파일 > 모드 내보내기, 직접 Export 또는 A16 통합 후 P02 독립 A17 호출, 둘 다 동일 최종 검증. 읽기 전용 committed revision/scope 확정→필수 관계 closure 및 실제 파일·metadata·경로·hash/지원 규칙 검증→PackagePlan 및 목적지 확인→명시 별도 승인→재검사→I09 격리 staging→실제 manifest/bytes 및 필수 규칙 대조→안전 게시→receipt. dirty 상태 저장/취소 또는 명시 이전 저장본 선택; 자동저장/recovery draft 사용 금지. 생성/게임 인식/활성화/실제 적용 분리; 자동 설치·원본 변경 금지. project.xml/modfiles.txt/파일 구성 실제 필수 규칙은 A5 확인 전 단정하지 않음. 기존 H05/06/W23 최초 성공 이력 workspace_id 단위 별도 보존, P02가 A13 registry와 A17 history 조합. A17→A13/A16 금지.

## 09-03 문서 출력

A18→A06/I10. PLAN08-08 frozen DocumentDataset, single/selected/filtered-all/all 및 실제 선택 순서·scope·출처·revision·언어·누락·근거 보존. Type/Format 독립, PPTX/XLSX/DOCX/TXT만 현행, raw/해석/조건부/계산값 구분, 미검증 확률 금지. I10 출력별 직렬화, 재열기·구조/의미/인코딩/실제 파일 검증. PPTX 카드/연속 분할, XLSX typed cells(문자열 수식 실행 금지), DOCX 제목/표/이미지, TXT UTF8 이미지 제외. 권리와 지원 형식 확인, 외부 자동 링크/실행 요소 제외. DOC006 예시는 기존 제공 완료(상단 최신 정정 우선); 실제 template/layout/renderer 검증은 후속. A06 외 Tool dataset은 검증된 backend-issued projection 전달 방식 후보; 안전 검증 불가 시 해당 기능 제한, 전체 출력 요구 유지. V2 전용 템플릿/Report/템플릿 CRUD 소급 금지. A18은 Custom Mod registry/이력/게임 데이터 불변.

## 09-04 보호·승인·복구

PLAN02-08/10, PLAN06-07 공통 경계. ExportPreview, ApprovalRef와 exact workspace/scope/plan hash/ruleset/index/revision/destination fingerprint/operation binding. preview≠commit; 승인 후 경합/alias/reparse/hardlink/경로 교체/권한/공간/파일 손실 위험 재검사, 검증된 동일 볼륨 staging 및 원자 게시/저널 후보. 안전 입증 불가 실패 차단, 이전 정상본 유지. 복원도 명시 승인 및 재검사. 동일 operation/request 중복 실행 금지, 불확실한 crash 결과 reconcile, 사용자에게 실제 상태 표시. A1 Windows 안전 시험 및 A5 package 검증 전 실제 game-ready 출력 금지. 외부 코드 권리/원본/Save RO.

## 09-05 MCP 연결·도구

I13 adapter, 최대 allowlist A01,A02,A04,A05,A06,A07,A08,A12,A13,A14,A15,A16,A17,A18,A19; 공개 목록은 구현+권한+scope 실제 지원의 교집합만. I13→A09/A10/A11/P02 및 직접 DB/파일/셸 금지. 기본 OFF, 활성화 후 사용자 선택 Source/Workspace의 조회만 기본, 변경/삭제/overwrite/Export 개별 승인. 로컬 stdio 우선 후보, 실제 SDK/protocol/client 협상 시험 전 확정 금지. UI와 동일 서비스, UI 독립. exact IDs, 페이지/결과/verification/evidence, schema_version 및 strict argument validation, trusted adapter context, 외부 caller의 권한 위조 차단. 미구현 도구/가짜 결과 없음. 자체 채팅/AI API LOC014 없음.

## 09-06 MCP 승인·보안·실패

Preview, trusted local approval, apply 및 validate 분리, Export 별도 승인. 승인 목적/세션·범위·revision·fingerprint·operation 및 대상 결합, 외부 AI 자체 승인 불가. 정확 local approval 중재 방식 후보, 안전 검증 전 쓰기/Export tool 비활성. 최소 outbound, Save/민감 절대경로/비밀 기본 제외, 사용자 확인, redacted log/operation correlation/A19. OFF/revoke/disconnect 및 stale/중복·다른 payload 거부, 불확실 commit reconcile. Timeout/동시성/페이지/전송량 등 정확 한도 후속 실측. 외부 AI 추론과 실제 계산/관계 구분. MCP 실패 일반 UI 유지.

## R5 — 검증 및 개발 인계: 기능별 증거·출시 조건

2026-12-09 KST. 현행 승인·R1~R4 유지. 제품 시험을 새로 실행하지 않는 실내용 통합. 제작자 현황은 WORK-AREA-001, 구현 기록은 TASKS-001/PR/CI, 기술 검증은 PLAN06-09/독립 증거, 사용자 인수/출시 승인은 별도 권위. 공통 설계는 R3, 버전별 적용은 R4 재사용. 이번 매핑은 신규 AC/TV, 승인, 검증 결과 또는 Tasks 진입 권한이 아니다.

### 증거 판정과 개발 인계

권위: [PLAN10](https://app.notion.com/p/42ec68f5db4c817b8452db66b5c4a160), [TEST-001](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13), [TASKS-001](https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b), [PROJ-001 출시 판단](https://app.notion.com/p/418c68f5db4c810dbca5c3b173f626c7). 기존 PLAN01~10 승인 10/10 및 MP01~12 상위 논리 종료 유지. R2 808 후보/805 활성/2 제외/1 번호 공백, AC anchor757/757, TV 역참조808/808은 구조/선정 원문 검수; 역사 NOT_RUN을 현재 모든 기능 상태로 재기록하지 않는다. 69 overlay 및 BL-R04/05·E04/FAV004/WORKS 예외 보존. 증거 없으면 UNKNOWN/NOT_RUN/BLOCKED_INPUT 등 실제 근거에 맞게 표시.

| 증거 수준 | 판정에 사용할 수 있는 범위 | 승격 금지 |
| --- | --- | --- |
| 승인 설계·정적 원문 | 정확 ID/Revision·소유권·허용 흐름·입력 조건 | 실제 기능 PASS |
| 합성·가상·격리 probe | 해당 fixture와 환경의 관측 결과 | 실게임/실제 파일 쓰기·권리·전체 AC/TV |
| PR/CI | exact checkout·head/base/tree, 실제 로그·job/step·빌드/설치 smoke | 별도 main CI, 독립 QA, 제품 UAT, 출시 |
| 실제 제품 시험 | 특정 빌드·실제 승인된 표본·환경에서 해당 AC/TV의 expected/observed, 오류/복구/원본 불변 | 미시험 기능·다른 버전 자동 승인 |
| 사용자 인수·출시 | 사용자 수락 기록, 지원 범위/잔여 조건 및 별도 배포 승인 | 가상 사용자/개발자 자체 시험으로 대체 |

기능별 인계 시 기존 REQ ID·Revision→해당 AC/TV 역할(직접/조건/회귀/참고)→적용 버전/공통 계약→선행 능력/실제 gate→정확 commit·환경/fixture·기대/관측·pass/fail/blocked·원본 해시·결과/잔여 조건을 기존 Tasks/Verify에 연결한다. 통합 문서에 실행 로그나 전수 등록부를 복제하지 않는다. 신기능·권한·지원 형식은 별도 승인. 계약 변경이 있을 때 영향받는 시험만 무효화/재검증. 승인된 독립 읽기/합성 구현은 해당 쓰기·게임 게이트와 분리; 모든 문서 정리 완료까지 중단하지 않는다.

### Alpha V1 — 구현 증거와 기능별 검증

2026-12-09 조회 main 81e21c07e6b7ed2a9e4f441281ff7e138d186443, [PR76](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/76) merged=true, head 0cec40937cf344193767f75265ee5654a93309e1, main과 PR head tree 571c668260c017c30d74114c89e949abc06a79f3 일치. [CI122](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/actions/runs/48243869556) 실제 Windows job148097380207 로그: a5d0572 merge head into base, 450 passed in 39.77s, dependency/import/compile/Qt smoke/wheel build/install 모두 성공. 별도 main push run 조회 0, merge checkout의 전체 SHA tree는 짧은 ref 조회 실패로 미확인(따라서 exact tested merge tree 동일성까지 주장하지 않음). 기존 TASKS-001/WORK-AREA-001의 PR76 Draft 문구는 당시 이력. R06/R07 읽기 전용 번역 진단 병합 확인, LOC2/쓰기/자동 수정/Export 비활성, 실제 설치 자료/UAT 미검증.
[PR66](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/66) Draft 미병합 head8b315dadd840888312f57fbf6c4bf8bdb5c9eb8c, [CI117](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/actions/runs/48127271694) job147693573088 로그 416 passed in 28.57s, 동일 pipeline 성공; Windows 경로 보호 8개 후보 시험은 별도 PR이며 제품 저장 승인 아님. PR65 10개 NTFS probe 병합 및 B06 당시 17그룹 1/12/3/1 분류는 역사 근거. I05/I08/I11/I12 volatile 확인은 R3 정적 검수, 실제 내구 저장 증거 없음.

| 기존 구현 범위 | 기존 수락·검증 근거(선택 색인) | 인계/완료 조건 |
| --- | --- | --- |
| T01 환경·CI | ENV06~12, H01/H11 | exact commit/build/import/설치 smoke, 환경 및 의존성/라이선스 증거; 설치·업데이트·rollback 별도 |
| T02 데이터/Parser/Index·번역 조회 | PLAN03, TV-D01~10, COM-AC01/02/03/12, LDB-AC01/06 | 실제 source 등록·반복/오류·정확 identity/revision/stale·검색/LOC 한국어·원본 증거; A04 matched LOC2 별도 |
| T03 공통 UI·Route·설정 | PLAN05, COM-AC04, H10/H13 | 실제 Qt/AppShell·검색/필터·Back/dirty/stale·Favorite/Pin·언어/접근성·DPI/IME·취소, UX10 별도 |
| T04 Workspace/Validation | PLAN06, TV-W01~16/SAFE/COM-AC05~08, H09/H14 | A01 보호 inventory/handle identity/권한/경합/lock·journal/pointer/복구·원본 해시; 승인 scope 및 recheck, commit 후 INDEX_PENDING 별도; 실제 쓰기 차단 유지 |
| T05 영웅 6개 | PLAN07, 기존 HS/HB/HV/HD/HSET AC/TV, H12 | 조회 정확 ref·스킬/관계/근거·virtual/actual 구별, 실제 계산/Spine/FX/권리/Save별 검증, 구성/스킨 정상본/복구; T05-05 부분 상태 유지 |
| T06 번역·모드 관리/생성·도구 | PLAN08, LOC/MOD/ADV/MB AC/TV | 실제 format/관측 vs edit·diff/load plan≠실제 적용, 명시 저장·검증/원본 불변, 지원·권리/LOC2/A01/A05; PR76은 읽기 진단만 |
| T07 Export/MCP | PLAN09/TEST-001, W23/24, MB16, HS-AC71~77/TV57~60, DOC001~007/COM-AC08/11, MCP001~015/T01~10 | exact committed revision, 별도 승인, metadata/manifest/bytes/closure, 실제 인식·활성·적용 분리; 네 문서 reopen/값/형식/권리; MCP OFF·same service/권한·취소/재생/비밀 제외 |
| T08 통합 수락 | PLAN10/TEST-001/H34 | 승인된 V1 전체 범위의 실제 제품 AC/TV·Windows/game·회귀/부정/복구·사용자 인수·배포 조건. 미지원/실패 이유와 근거 분리 |

정확 세부 AC/TV는 TEST-001 및 R2 Inventory, 해당 PLAN07~09 원문/기존 TASKS 조회. 위 행은 중복 수락 ID가 아닌 개발 인계 색인. 작업별 상태 변경은 TASKS에서 실제 근거로만 처리, V1 전체 제품 승인·출시 아님.

### 기술 및 권리 — 기존 게이트와 해제 증거

[PLAN06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7) 및 [REV01~05 고정 판정](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81ee7516e9079dc459547370201fa3b86871a6e4/docs/verification/plan-06/2026-12-06-final/results.json)에 근거. 자동화 실행 결과 자체는 이번 호출에서 조회 실패(404), 최신 별도 실행이 있었는지 확정하지 못함. 아래는 확인 가능한 고정 증거와 Notion 최신 기록의 한계; 새 통과/해제 선언 없음.

| 게이트 | 확인된 증거 범위 | 실제 해제에 필요한 기존 조건 |
| --- | --- | --- |
| A01 / WRITE·IDENTITY | DEFERRED, PR65 병합10 probe, PR66 미병합8 후보; 실제 TV-W01~16/SAFE NOT_RUN 기록 | 보호 root 완전성/신뢰, held native identity, 새 대상 생성 및 안전 mutation/ACL/reparse/hardlink/TOCTOU, OS lock/lease, journal/pointer/flush/ENOSPC/중단·재시작·readback·원본 해시. fail closed |
| A02 / RUNTIME | 제한 lifecycle23 PASS, 장기 부하 범위 미정·resource PARTIAL | Windows 실제 Qt/WebEngine 장기/CPU·RAM·VRAM·프로세스·취소/해제·예외, 정량 조건 확정 후 비교 |
| A03 / RUNTIME·RIGHTS | 12/06 정적 Atlas411/region3805 범위, PNG 후보1127 중5 크기 불일치, 실제 render NOT_RUN | Spine/Body/FX 버전·UV/mesh/실제 재생 및 시각 정확성/해제; Leper hew 본체 미확보 유지, 권리 별도 |
| A04 / LOC2 | matched sample intake BLOCKED, Hash53/영어-한국어 mapping/roundtrip 미검증; PR76 XML read-only 진단은 별개 | 동일 빌드 XML/LOC2 provenance·키/occurrence/flags/variant·compiler roundtrip 및 실제 게임 표시, 원본 불변 |
| A05 / LOADORDER·PACKAGE | 정상 package 관측만, NEITHER/A_ONLY/B_ONLY/AB/BA winner UNKNOWN, 실제 package/recognition/activation/application NOT_RUN | 5대조 실험, 정확 manifest·필수 참조 및 4단계 생성/인식/수동 활성/게임 적용, 충돌·실패·보호 검증 |
| A06 / SAVE·IDENTITY | 11+4 합성 역사, 설치본 DSON10 occurrences/9 unique 및 type shape2908 연구 관측은 활성 Save 아님 | 승인된 격리 복사·identity/hash 전후·실제 build/decode/roster/time range·게임 화면 대조, Windows 경합, 수동 RO/최소 데이터 |
| RIGHTS | OPEN, DEC-DIST-001·OSS 등록부 | 정확 버전/전이 의존성/호환·권리 및 SBOM/고지/대응 소스·원본/DLC·타인 모드 제외, 실제 배포 승인 |

7 위험 IDENTITY/WRITE/RUNTIME/SAVE/LOC2/LOADORDER/PACKAGE는 확인된 기존 기록 OPEN. A02 제한 완료≠RUNTIME 전체 해제. 라이선스/권리 및 실증 없이 런타임 도입·실제 출력 금지. OSS R01~08 연구 근거를 실제 제품 승인으로 승격하지 않는다. 독립 기술 검증/기존 자동화 일정 변경 없음.

### Beta V3 — 선행 능력·물리 계약·회귀

[B06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/58b01c0048d75b89b7a59b1cf114651ca1c48ebd/docs/architecture/B06-V2-V3-ACTUAL-PREDECESSOR-CAPABILITY-AUDIT_v0.1.json) · [최종 통합 검수](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/58b01c0048d75b89b7a59b1cf114651ca1c48ebd/docs/architecture/V2-V3-MASTER-FINAL-INTEGRATED-REVIEW_v0.1.json) · R4 Version Plan. V2 7개 계약·V3 13영역의 실제 필요한 선행 능력별로 수락. B06의 V2 actual consumer PASS0, V3 all OPEN은 당시 정적 검수; PR76 부분 증분이 전수 소비 능력 해제를 뜻하지 않는다. FULL TASKS NO-GO, V2 16그룹 및 V3 COM01/02/04/07/12/13·NAV009/011/014는 별도 승인 후 read-only/격리 합성만.
| 기존 조건 | 기능별 종료 증거 |
| --- | --- |
| B01/B02 | 정확 leaf REQ/AC/TV/Revision·예외, 실제 Python/DTO/DI/dispatch/허용 호출·부정 fixture; 120 포트 후보≠실행 API |
| B03/B04/B05 | R3 owner별 실제 persistence/migration/Windows recovery, 제한 외부 adapter 및 broker/IPC/OS 격리·권한, trusted result·진단/로그; 합성 18/31/94 등 역사 증거 별도 |
| B06 | 필요한 V1/V2 실제 predecessor 및 대상 기능 소비 검증, exact scope 및 회귀 |
| B07 | P09 130방향 중25 dynamic/unresolved·8 held, 실제 route/Back/dirty/context, Favorite/Pin/설정 이관·Qt 접근성, UX10 |
| B08 | 위 A01~06/7 risks/RIGHTS의 해당 기능별 실제 실증, PH-TV15 보류 유지 |
| B09 | 실제 승인 범위 AC/TV·V1/V2 상속 및 migration/rollback·UAT·별도 출시 승인 |

V2 중간 이정표(공개 출시 미정). Beta는 V1/V2 계승 및 V3 승인 전체 범위, 265/365/141(1 보류) 원문에 따라 잔여 PH-TV15 처분을 별도로 확인; 미검증 기능을 통과로 간주하거나 요구사항을 몰래 삭제하지 않는다. V4~6은 H22~25 및 G14/D06/D18 독립 연구·Plan/Verify, Alpha/Beta 실제 의존성만 우선. H01~34 원문 유지, R5에서 owner를 변경하지 않는다.

### UAT·QA·출시·운영 인계

[UI/UX 보고서](https://app.notion.com/p/430c68f5db4c814cbd66e34f70d2ee97) R01~12 사용자 설계 검수 완료, UX10 HOLD; HTML 시각화/가상 시나리오 [UX-REFERENCE-001 v0.4](https://app.notion.com/p/42fc68f5db4c81238b3ec9848a6fbfff) A~H는 Reference/Draft/NOT_RUN, 실제 만족도 조사·실사용자 통계 아님. W17 미착수 유지. UAT 준비와 실제 사용자 인수 구별: 기존 목표 VIEW/MANAGE/CREATE/LOCALIZE를 사용하여 지원된 해당 버전 흐름을 실제 설치 후보 빌드에서 시험; 기능별 기대/실측, 오류·중단/복구, 원본 불변·접근성·다국어·지원 제약·수락/보류 이유, 정확 시험 환경과 사용자 결정 기록. Beta에는 분석/자동화, 상속/이관 회귀 추가. 구체적인 시나리오·판정은 기존 AC/TV 원문, 사용자 승인에 따름. 신규 정식 UAT ID 없음. 독립 QA는 구현자 자체 검토·CI·AI 통합 검사와 분리, 실제 독립 검수 및 완결 UAT 보고서 확인되지 않음. 
[DEC-DIST-001](https://app.notion.com/p/42ec68f5db4c81e5be4dfdae46b8289f) 12/09 승인: 전체 무료·자발적 후원·자체 실행 파일 보호·원본 게임/DLC 미포함, 기존 무료 소스/의무 대응 소스·빌드 자료 및 독립 자료 판매 조건 임의 폐기 금지. 현재 최종 라이선스/보호 기술/권리 미확정. 출시 전 package 설치/재설치/업데이트/rollback·설정/Workspace 안전 이관·원본 비포함·SBOM/고지/대응 소스·재현성·권리·제품 수락·사용자 출시 승인. W32 확인 필요 유지. W42 운영/유지보수는 설치/복구·오류 보고·지원 문서·업데이트 정책·실제 지원 책임/기간/방식의 후속 설계 입력으로만 연결(독립 운영 정책 승인 아님). 출시 날짜/정량 KPI/지원 SLA 미정.
R5 전체 부분 완료: 기능별 인계·검증 증거/위험·권리·UAT/출시 기준 1차 본문 통합. 실제 시험/권리 해제·QA/UAT·배포·운영 정책 및 개별 AC/TV 전수 판정은 남음. B07~09 관련 독립 작업은 전체 R1~6 완료를 기다리지 않음. 신규 제품 시험/CI/코드/main/Tasks/승인/ID/DB 없음.

기존 H01~34 선택 조회: [MP12 인계 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json) (34행, 원래 owner/exit 그대로), H01~12 구현·추적·안전/identity, H13~21 UI·이관·버전, H22~25 후속 연구, H26~32 기술/권리, H33 연구·DSL, H34 수락/출시. R6의 범위 검수 및 잔여 판단은 상단 참조.

## 원문 및 관리 연결
- [요구사항 통합 정의서](https://app.notion.com/p/430c68f5db4c81e09590d863c53212b2) / [설계 통합 정의서](https://app.notion.com/p/430c68f5db4c8192a9b6fa280deb5948) / [Master Plan](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709)
- [Tasks](https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b) / [작업 현황](https://app.notion.com/p/430c68f5db4c810b903df98dcce3d0ac)
- [PLAN01 PLAN-001 총괄](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921)
- [PLAN02 원문](https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e)
- [PLAN03 원문](https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f)
- [PLAN04 원문](https://app.notion.com/p/42cc68f5db4c81fab52dffba322e70a9)
- [PLAN05 원문](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c)
- [PLAN06 원문](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6)
- [PLAN07 원문](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [PLAN08 원문](https://app.notion.com/p/42ec68f5db4c81f194bbf180bc5ee91f)
- [PLAN09 원문](https://app.notion.com/p/42ec68f5db4c814f91d7e7786b864249)
- [PLAN10 원문](https://app.notion.com/p/42ec68f5db4c817b8452db66b5c4a160)
- [V2 상세 Plan](https://app.notion.com/p/42fc68f5db4c814aa60ad247386e85f1) / [V3 상세 Plan](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691)
- V1 decisions: [docs/architecture/PLAN-02-10-FINAL-DESIGN-DECISIONS.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-10-FINAL-DESIGN-DECISIONS.md) / blob 67d39685435e45bd623882b2d1af8c32e6731610
- Inventory: [docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md) / blob f8f3c5468b873933217b4d3962dbce31c497e809
- Trace: [docs/architecture/PLAN-01-808-AC-TV-RECONCILIATION.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/PLAN-01-808-AC-TV-RECONCILIATION.md) / blob 734e23cb5cc717d394b01a6d25e6bac58233a98a
- MP02: [docs/architecture/MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6b0c228cbe9bb8a9173f66dcd294f20974d39e93/docs/architecture/MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json) / blob f00f113db3bedf0dfd752c028c677d8bce698ec0
- MP12: [docs/architecture/MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/77cd3048e7cd77cf22e1633544d97a18d6489515/docs/architecture/MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json) / blob 65d737964491395c1462714ccb8147cfd1b7f489
- [산출물 사전 조사](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7e6d15a8122a2c15eb47c2f77eda62a89acc03bb/docs/architecture/MASTER-PLAN-ARTIFACT-OWNERSHIP-AUDIT_v0.1.json) / [출시 우선 운영](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/552b5f7f18d383fc882a11b2b0076e7093ce1d57/docs/architecture/MASTER-PLAN-RELEASE-FIRST-CONSOLIDATION_v0.1.md)

## 완료 범위와 제한

현행 종료 판단은 상단 R6 참조. R1~R5에서 확인된 원문 및 공통·버전·검증 계약의 1차 통합은 유지. 기존 545 후보 경로 전체의 본문 감사, 개별 REQ/AC/TV·Revision 의미/물리 계약, 실제 기술·권리·제품 시험, Notion DB 행 정본 매핑은 미완이며 기존 W14/W43/각 기능 owner의 잔여로 관리한다. 신규 승인 또는 전체 Master Design 완료가 아니다. 기존 원문 보존, 동일 통합본 개정 방식 유지.

## 현행 관리 구조 및 연구·UI 언어 연결 — 2026-12-09 KST

사용자 채택: 제작자는 [WORK-AREA-001 작업 영역 통합 관리표](https://app.notion.com/p/430c68f5db4c810b903df98dcce3d0ac) 한 곳에서 출시 목표, 작업 상태, 결과, 제한, 승인/다음 판단을 관리한다. 기존 [Project Dashboard](https://app.notion.com/p/419c68f5db4c8162a584c90cd63ef75c)는 진입점만 유지. AI는 [요구사항 통합 정의서](https://app.notion.com/p/430c68f5db4c81e09590d863c53212b2) 및 [설계 통합 정의서](https://app.notion.com/p/430c68f5db4c8192a9b6fa280deb5948)에서 관련 절/원문/Revision만 선택 조회한다. [프로젝트 가이드](https://app.notion.com/p/419c68f5db4c811c8e72da2d4eec454d) 운영 규칙 반영. 기존 Registry/Library DB 항목은 속성/이력 보존을 위해 물리 이동/복제하지 않고 직접 참조한다. 새 페이지/DB/세부 작업 ID 없음.

| 설계 영역 | 직접 조회 위치 및 주요 근거 |
| --- | --- |
| 공통 시스템·백엔드·데이터·서비스 | [설계 02](https://app.notion.com/p/431c68f5db4c81778404edba9c9250d3): ENV-05, Python 3.14.10/PySide6 6.11.3/pytest 9.2.0/SQLite, Windows x64 및 GitHub 설정; [GR v1.0](https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1), [생성 규격 v0.3](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12), [공식 문헌](https://app.notion.com/p/430c68f5db4c81c39322ea88209e460a), [OSS 권리](https://app.notion.com/p/431c68f5db4c81b98211cf8ddc44907f). 실제 엔진·권리·지원 형식 검증 별도. |
| 프론트엔드·UI/UX·Route | [설계 03](https://app.notion.com/p/431c68f5db4c8157b5aaee0a1f52b5fd): UI/UX 통합 설계, 제작자 보고서, P09, [Settings 언어 기준본](https://app.notion.com/p/42dc68f5db4c81fcb477fa95c7da9738), [언어 인계 고정본](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9dd596795d403e9b7a391510f439e83645cdac40/docs/architecture/ui-terminology/UI-LANGUAGE-BASELINE-HANDOFF_v1.0.md). 기본 13+ko2 1개, 1,189키/파일, 정적 기준본 완료; 실제 UI 연계·글꼴·폴백·게임 LOC2/UAT 잔여. UX10 HOLD. |
| Version Plan·기능별 상세 설계 | [설계 04](https://app.notion.com/p/431c68f5db4c810b85a1c172cafa5ac0): [BM 표본](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c), [THM R002](https://app.notion.com/p/42ec68f5db4c819c86cdd03a9328f04c); 기존 메뉴/도구 소분류에 연구 근거 연결. V2 제작자 가이드 및 Scene Composer, V3 MTL 모딩 기법 도감/구현 방식 분석은 모드 생성 내부, MA 구성·변경점 분석은 모드 관리 내부 진입(정확 leaf 검토), 자원 관리자 번역/폰트, 일괄 조정 및 분석·연구에 검증된 근거만 사용. V4 테마 창작은 기존 기능 확장, Route 미확정. |
| 검증·위험·호환·개발 인계 | [설계 05](https://app.notion.com/p/431c68f5db4c815fb97fe20b57f0793b): A01~06 계획/고정 증거, GR/생성 규격 실제 게임 시험, OSS/배포 권리, Tasks/CI/제품 UAT 경계. 최신 시험 원문 별도 조회. |

W35~40은 부분 완료(언어 제작·정적 기준판 및 원문 연결 확인, 실제 제품 검증 잔여). W19/W26/W28~30은 검증/Tasks 근거 연결 보완, 실제 상태 유지. W15 사용자 UI/UX 보고서와 AI 상세 설계 분리. W33 단일 관리 구조. 기존 승인 ID·V1 Tasks·기술 게이트·코드/main·제품 시험 변경 없음. 이 개정은 문서 관리와 연구 참조 연결이며 개별 REQ/AC/TV 전수 통합, 실제 서비스 binding, 완결 QA/UAT 보고서 작성 완료가 아니다.

# V3 Beta UI/UX 작업 및 초기 화면 매핑 — v0.1

Draft / 2026-12-09 KST. 공식 요구사항/PLAN/제품 변경 아님.

## 1. 2026-12-09 — Alpha/Beta 병행 작업 경계 및 V3 화면 매핑

사용자 결정: Alpha(V1) 실제 프론트엔드 설계·제작은 별도 대화, 현재 대화는 V3 Beta 전체 화면 요구사항 매핑 및 UI/UX 설계 전용. Alpha 공통 구현 결과를 참조하되 별도 대화의 작업 상태를 임의 변경하지 않음. 14절 사용자 변경 요청 유지. UX-10 HOLD, V2/V3 전체 Tasks NO-GO 및 기존 승인 범위 유지. 실제 Beta 제품 구현/라우트 활성화/병합 승인은 이번 결정에 포함되지 않음.

| 작업 관리 ID(제안) | 작업 | 종료 조건 | 상태 |
|---|---|---|---|
| BUX-01 | V3 기준선·화면 인벤토리 | 55개 route 후보, global/internal 구분, 최신 통합/개별 기준 및 overlay 고정 | 완료 — 기준 입력 고정 |
| BUX-02 | 요구사항 양방향 추적 | 계승 V1/V2 + V3 REQ/AC/TV의 화면·내부 진입·비UI 책임 및 예외 연결, 미연결 명시 | 진행 — V3 자체 추적 초안/계승 일부 |
| BUX-03 | Alpha 공유 계약·V3 차이 | 실제 공유 컴포넌트 ID, props/상태/이벤트, 토큰/아이콘, 공통 변경 영향, 버전별 차이, 고정 증거 | 대기 |
| BUX-04 | V3 AppShell·공통 UX | Data Sources 체크 dropdown, 열린 화살표, hover/pin, 10 아이콘, navigation/Back/권한·상태 | 대기 |
| BUX-05 | 계승 화면 상세 설계 | 49개 계승 화면 기준 확인 및 V3 변경 반영; Alpha 공통 재사용 | 대기 |
| BUX-06 | V3 전문 기능 화면 | 6개 신규 프로파일 및 내부 화면·조건부 진입 설계, 실제 기능 미연동 명시 | 대기 |
| BUX-07 | 다국어 차이표 | 14개 기준 카탈로그와 UI 키 비교, 신규/변경/누락/변수·문맥 확인, 실제 연동은 Alpha 공통 기반과 협의 | 대기 |
| BUX-08 | V3 통합 검토용 HTML | 전체 화면 탐색과 실제 사용자 UI 구조, test harness 분리; 실제 제품 코드와 혼동 금지 | 대기 |
| BUX-09 | 통합 검수/인계 준비 | 사용자 변경 검수, Alpha 차이·UI coverage·잔여 기술 게이트, 사용자 확인 및 별도 승인 | 대기 |

Alpha 결과를 받을 때 공통 변경은 컴포넌트 ID/변경 전후/적용 버전/이벤트·상태 계약/고정 commit/검증 근거/영향 화면을 기록하고 Beta에서 수용 여부 검토. Alpha가 끝날 때까지 Beta 설계를 중단하지 않고 공통 미확정 사항은 후보로 표시. 실제 구현은 제품 Tasks 및 기술 게이트에 따름.

초기 근거: [P09 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json). V3 55 소분류 route 후보(중복 0), V2 component contract 연결 49개/784셀, V3 extension 필드 11개, global 3개, internal_views 전체 계약 30개(버전 적용 여부 개별 확인). 이는 P09 데이터의 구조 추출이며 REQ/AC/TV 전수 검수·실제 라우트 동작·V3 개별 컴포넌트 적용성 검증 아님. P09의 후보 판정 및 open evidence 유지. 다음 BUX-01 최신 원문 기준 고정 및 BUX-02 화면별 추적.

## 2. 초기 55개 화면 인벤토리

P09 V3 행 그대로 추출. route ID와 owner는 계약상의 후보이며 실제 구현 지원 증거 아님. 각 행의 개별 REQ/AC/TV 및 최신 CR 대조는 미수행.

| 대분류 | 화면 | Route 후보 | 프로파일 | 서비스 후보 | 계승 셀 수 | V3 확장 필드 | 상세 요구사항 추적 |
|---|---|---|---|---|---:|---|---|
| 데이터 파일 | 기본 게임 | data.base | source | A05, A06, A08 | 16 | — | PENDING |
| 데이터 파일 | 로컬 모드 | data.local | source | A05, A06, A08 | 16 | — | PENDING |
| 데이터 파일 | Steam Workshop Mods | data.steam | source | A05, A06, A08 | 16 | — | PENDING |
| 데이터 파일 | 사용자 커스텀 모드 | data.custom | source | A05, A06, A08 | 16 | — | PENDING |
| 데이터 파일 | Workspace Copy | data.workspace | workspace | A13, A14 | 16 | — | PENDING |
| 데이터 파일 | 모드 내보내기 | data.export | package | A17 | 16 | — | PENDING |
| 영웅 | 영웅 목록 | hero.list | list | A05, A06 | 16 | — | PENDING |
| 영웅 | 영웅 뷰어 | hero.viewer | viewer | A06, A08, A12 | 16 | 있음 | PENDING |
| 영웅 | 영웅 구성 | hero.build | virtual | A06, A11 | 16 | — | PENDING |
| 영웅 | 영웅 도감 | hero.codex | codex | A06, A08 | 16 | — | PENDING |
| 영웅 | 영웅 스킨 | hero.skin | skin | A12, A13, A14 | 16 | — | PENDING |
| 영웅 | 영웅 설정 | hero.settings | editor | A13, A14 | 16 | — | PENDING |
| 몬스터 | 몬스터 목록 | monster.list | list | A05, A06 | 16 | — | PENDING |
| 몬스터 | 몬스터 뷰어 | monster.viewer | viewer | A06, A08, A12 | 16 | — | PENDING |
| 몬스터 | 몬스터 구성 | monster.build | encounter | A06, A08 | 16 | — | PENDING |
| 몬스터 | 몬스터 도감 | monster.codex | codex | A06, A08 | 16 | — | PENDING |
| 몬스터 | 몬스터 스킨 | monster.skin | skin | A12, A13, A14 | 16 | — | PENDING |
| 몬스터 | 몬스터 설정 | monster.settings | editor | A13, A14 | 16 | — | PENDING |
| 골동품 | 골동품 목록 | curio.list | list | A05, A06 | 16 | — | PENDING |
| 골동품 | 골동품 뷰어 | curio.viewer | viewer | A06, A08, A12 | 16 | — | PENDING |
| 골동품 | 골동품 도감 | curio.codex | codex | A06, A08 | 16 | — | PENDING |
| 골동품 | 골동품 스킨 | curio.skin | skin | A12, A13, A14 | 16 | — | PENDING |
| 골동품 | 골동품 설정 | curio.settings | editor | A13, A14 | 16 | — | PENDING |
| 던전 | 던전 목록 | dungeon.list | list | A05, A06 | 16 | — | PENDING |
| 던전 | 던전 뷰어 | dungeon.viewer | viewer | A06, A08, A12 | 16 | — | PENDING |
| 던전 | 던전 구성 | dungeon.build | layout | A06, A13, A14 | 16 | — | PENDING |
| 던전 | 던전 도감 | dungeon.codex | codex | A06, A08 | 16 | — | PENDING |
| 던전 | 던전 스킨 | dungeon.skin | skin | A12, A13, A14 | 16 | — | PENDING |
| 던전 | 던전 설정 | dungeon.settings | editor | A13, A14 | 16 | — | PENDING |
| 마을 | 마을 모습 | hamlet.list | hamlet | A06, A12 | 16 | — | PENDING |
| 마을 | 마을 뷰어 | hamlet.viewer | viewer | A06, A08, A12 | 16 | — | PENDING |
| 마을 | 마을 구성 | hamlet.build | layout | A06, A13, A14 | 16 | — | PENDING |
| 마을 | 마을 도감 | hamlet.codex | codex | A06, A08 | 16 | — | PENDING |
| 마을 | 마을 스킨 | hamlet.skin | skin | A12, A13, A14 | 16 | — | PENDING |
| 마을 | 마을 설정 | hamlet.settings | editor | A13, A14 | 16 | — | PENDING |
| 도감 | 기벽 / 질병 | codex.quirk_disease | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 버프 / 디버프 | codex.buff | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 장신구 | codex.trinket | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 아이템 / 자원 | codex.item | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 효과 / 효과검색기 | codex.effect | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 영웅의 기상 / 절망 | codex.affliction | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 일지 | codex.journal | codex | A06, A08 | 16 | — | PENDING |
| 도감 | 원본 데이터 조회 | codex.raw_data | raw | A06, A08 | 16 | — | PENDING |
| 도감 | 설정 | codex.settings | editor | A13, A14 | 16 | — | PENDING |
| 분석 및 연구 | 데이터 관계 탐색기 | analysis.relations | relation_path | A08 | 0 | 있음 | PENDING |
| 분석 및 연구 | 게임 시스템 탐색기 | analysis.systems | rule_research | A06 | 0 | 있음 | PENDING |
| 분석 및 연구 | 전투 시뮬레이션 | analysis.combat | combat_virtual | A06 | 0 | 있음 | PENDING |
| 분석 및 연구 | 밸런스 분석 | analysis.balance | analysis_compare | A06 | 0 | 있음 | PENDING |
| 분석 및 연구 | 성능 분석 및 최적화 | analysis.performance | measurement | A19 | 0 | 있음 | PENDING |
| 분석 및 연구 | 리포트 | report.main | rpt | A06, A18 | 16 | 있음 | PENDING |
| 도구 | 모드 관리 | tools.mod_manager | mm | A15, A11 | 16 | 있음 | PENDING |
| 도구 | 모드 생성 | tools.mod_builder | mc | A16, A13, A14 | 16 | 있음 | PENDING |
| 도구 | 일괄 조정 및 자동화 | tools.batch_automation | batch_preview | A13, A14 | 0 | 있음 | PENDING |
| 도구 | 내보내기 | tools.document_export | doc | A18 | 16 | — | PENDING |
| 도구 | 자원 관리자 | tools.resource_manager | resource | A07, A12, A13, A14 | 16 | 있음 | PENDING |

## 3. 별도 화면 및 내부 진입

- home: V1 existing, V2+ errors, V3+ extension
- favorites: exact stored page/ref, unresolved retained
- settings: global toolbar; V3 extensions internal

P09 internal_views 30개는 전체 계약의 항목 수로 V3 전용 개수 아님. BUX-01에서 버전별 적용 및 정확 목적지 확인. 내부 진입을 55개 메뉴에 중복 추가하지 않음.

## 4. 근거 및 제한

- [요구사항 통합 정의서](https://app.notion.com/p/430c68f5db4c81e09590d863c53212b2)
- [V3 기준선](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0)
- [NAV-MATRIX](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb)
- [UI/UX 통합 설계](https://app.notion.com/p/430c68f5db4c815c8aded80522af44e0)
- [P09 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json)

P09 review gaps 원문 요약: V2 행별 REQ/AC/TV 부분 완료, V3 전체 컴포넌트 적용성 미검수, 저장 route 이관·동적 route·지원/Qt·접근성·DI 미검증. 72개 후보와 UX10 HOLD 유지. BUX-01~09는 설계 관리 번호(정식 REQ/AC/TV 아님). 실제 시험 NOT_RUN.

## 5. BUX-01 — 기준 입력 확정 (2026-12-09 KST)

BASELINE_INPUT_PINNED / ROUTE_INVENTORY_COMPLETE / DETAIL_TRACE_PENDING. BUX-01 범위(설계 입력·화면 인벤토리) 완료. 정식 SDD 재동결/요구사항 신규 승인/제품 라우트 활성화/UX-10 승인 아님. 기존 1~4절은 초기 기록. V1 및 착수 범위 동결, 미착수 승인 범위는 변경관리 허용(MP-CR-03 v0.2). V2/V3 전체 Tasks NO-GO 및 별도 제한 승인, 제품 NOT_RUN 유지.

### 적용 원문 및 우선순위

통합 요구사항/설계 AI 허브에서 현행 기준을 확인하고 V1 [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68), V2 [SDD-V2-BASELINE-001](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db), V3 [SDD-V3-BASELINE-001](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0) 원문 확인. 최신 승인된 적용 버전별 Revision/CR/기준선이 우선, P09는 설계 후보, UI/UX 초안은 시각 설계 근거. 신규 연구/PoC/Alpha 화면을 요구사항 승인으로 사용하지 않음. V4~6 신규 기능 제외.

| 원문 | 고정 GitHub | blob |
|---|---|---|
| 통합 요구사항 R2 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8f0174a68e6d8c3fdb0885d8a98e24c1b68732d0/docs/architecture/SDD-MASTER-REQUIREMENTS-AND-DESIGN-CONSOLIDATED.md) | 302d23f195ca6cbc643ffce53c39e1068eb451cc |
| Master Inventory | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a35eff9b3c5c90aeda513ca7e6b8180d6fb2ed64/docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md) | 76833c7c85096092794eee21ad35aa7728c7017a |
| FIX-30 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) | 535fcba5b3465257e40e6d1f83ebd8531e075d26 |
| EXT R002 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa47646840a7a76cf5aca6cbe1a9c87bbec1339b/docs/architecture/INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json) | e3a6a0f9db8ec70f51db1e735fc2c09aecae9c6b |
| CR-V3-NAV R001 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f3d3b1420f40ac32bf49cecd9c3b41463d41b173/docs/architecture/INV-V3-CR-NAV-001_R001_Change_Set.json) | 003ba7ecac108e87bebb8f8ced6839ade87d9358 |
| NAV A~D | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7636e6f17b83a75ea671eaf2348e8ab83b08eb45/docs/architecture/NAV-MATRIX-001_NM-A06_R002_NM-A07_R001.json) | 96e19af7471733e84f19bd2c03f20b810d85dce7 |
| V2 RES R003 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f9c6e08a1dda78ba3da486b8f72fa2cf5c629bc1/docs/architecture/INV-V2-CR-RES-001_R003_Change_Set.json) | c0730d3b7fdbf30542a4838de2c9497eb21e49d1 |
| V2 RES R004 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/583110d195a8d7392ac39fac1fe0cd6093a13b7c/docs/architecture/INV-V2-CR-RES-001_R004_Change_Set.json) | f5e7fb07b1a35089644570be642d340fa43058cf |
| V2 RES R005 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/898059f0e1c1796b676f249f4db68ff648b39e23/docs/architecture/INV-V2-CR-RES-001_R005_Change_Set.json) | b91033d9dfcde024bc7250826ab5e12c85112b74 |
| V2 MEDIA R002 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/de779878dedd3bc019d12a3db78829d468c4dafd/docs/architecture/INV-V2-CR-MEDIA-001_R002_Change_Set.json) | 4eaeb08d737be12ca779765d423f08ab82042616 |
| ERR R001 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/80cc6282d2f513a2fa0e8e2db226565bd4ce0509/docs/architecture/CR-V2-ERR-001_R001_Change_Set.md) | 6a297845e63e585d9adb89509752551a9be1a13a |
| NAV/EXT/ERR 인계 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ba1016ac8a9855f2fabd95acd33e02fb0b86709b/docs/architecture/PLAN-HANDOFF-001_NAV_EXT_ERR_v1.0.md) | 22bfa8247e75af4b0396e91c8711e88d576a3f4f |
| P09 | [원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json) | 94bce4b0332b25365c6642762cf472fdf98f770f |

위 원문 13개 직접 조회한 고정 참조. V3 FIX-30 + EXT R002 배열 ID 대조: REQ 259+6=265, AC 359+6=365, TV 136+5=141, 각 중복 0. TV 활성 140 / PH-TV15 보류 1, 우선순위 P0 121/P1 135/P2 9, NAV 22/32/15. 265는 V3 자체 요구사항이며 계승 기능 포함 총수 아님. V2 93 등록행 부분집합 및 V2 정식 leaf/AC/TV 부분 추적, 82 과거 원문 미확인 및 16 개별 원문 부족 등 기존 예외 유지. BUX-02에서 원문 포인터/의미/양방향 추적 수행; 이번에는 새 ID 없음.

### V3 개별 원문 진입점 13개

FIX-30 domain_documents의 수량을 보존하고 현재 Notion 개별 13개 페이지 재조회(Confirmed). NAV는 EXT delta 적용하여 최신 수량 표시. 다른 개별 REQ/AC/TV 행 전체 의미 검수는 BUX-02. 공통 TV 참조는 해당 도메인 직접 TV 0과 구분.

| 영역 | 현행 개별 문서 | REQ | AC | TV | UI 소유/검토 위치(후보) |
|---|---|---:|---:|---:|---|
| COM | [SDD-V3-COM-001](https://app.notion.com/p/42ec68f5db4c81cf8116de5f2c2e88c0) | 13 | 10 | 0 | 공통 분석·상태·서비스 |
| MA | [SDD-V3-MA-001](https://app.notion.com/p/42ec68f5db4c813a917dea035fba49a6) | 13 | 13 | 0 | 모드 관리/생성 및 리포트 |
| DRE | [SDD-V3-DRE-001](https://app.notion.com/p/42ec68f5db4c8118b294d4214c8bde61) | 15 | 16 | 0 | 데이터 관계 탐색기 |
| GSE | [SDD-V3-GSE-001](https://app.notion.com/p/42ec68f5db4c8123b99fe5fd208c0fe8) | 16 | 18 | 0 | 게임 시스템 탐색기 |
| MTL | [SDD-V3-MTL-001](https://app.notion.com/p/42ec68f5db4c8157b851f650f28d3dea) | 16 | 28 | 10 | 모드 생성 내부 기법 도감 |
| CS | [SDD-V3-CS-001](https://app.notion.com/p/42ec68f5db4c819882f8fa338fd9202c) | 22 | 28 | 14 | 전투 시뮬레이션 |
| BA | [SDD-V3-BA-001](https://app.notion.com/p/42ec68f5db4c81c6abfdf2f2a98b0580) | 22 | 30 | 14 | 밸런스 분석 |
| AMM | [SDD-V3-AMM-001](https://app.notion.com/p/42ec68f5db4c81c0b68ffb20c80eee5e) | 24 | 34 | 16 | 모드 관리 |
| BAA | [SDD-V3-BAA-001](https://app.notion.com/p/42ec68f5db4c8173b0e0d7ee82fd5910) | 26 | 40 | 18 | 일괄 조정 및 자동화 |
| AL | [SDD-V3-AL-001](https://app.notion.com/p/42ec68f5db4c8171b91be37a838de407) | 26 | 42 | 18 | 자원 관리자 > 번역 및 폰트 |
| PH | [SDD-V3-PH-001](https://app.notion.com/p/42ec68f5db4c814c88fed41b7f63c338) | 26 | 38 | 18 | 리포트 > 플레이 이력 |
| PERF | [SDD-V3-PERF-001](https://app.notion.com/p/42ec68f5db4c81b5a049d1cdc8275198) | 24 | 36 | 18 | 프로그램 성능/모드 관리의 모드 성능 |
| NAV | [SDD-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c8129ae7bdd2addd4d5ce) | 22 | 32 | 15 | AppShell·내부 이동·설정 확장 |
| 합계 | | 265 | 365 | 141 | |

### 메뉴 차이 및 경로 계약

FIX-30 역사 57개에서 제거된 독립 메뉴/위치: 분석 및 연구의 모드 분석기·모딩 기법 도감, 도구의 번역 도구·리포트. 현행 추가 위치: 분석 및 연구의 리포트, 도구의 자원 관리자(RES R003). 따라서 57-4+2=55. 기능 폐지 아님: MA 관리 쪽 구성/변경/의존성/충돌과 생성 쪽 구현/특수기능/기법 분석 분리, MTL과 제작자 가이드 별개 내부 진입, 번역/폰트 자원 관리자, 리포트 플레이 이력 계승. CS V3 전투 UI/계산 전담; 영웅 뷰어 정보·시각화 및 NM009 조건부, 구성 입력 NM010/011, 역전파·자동 실행 금지. 프로그램/모드 성능 책임 분리. V2 49 route ID 전부 계승(리포트 위치 변경 포함), 추가 6개: analysis.relations/systems/combat/balance/performance, tools.batch_automation. 기존 5개 확장 대상 hero.viewer/report.main/tools.mod_manager/tools.mod_builder/tools.resource_manager 포함 확장 필드 총 11개. 55 ID/그룹·명칭 조합 중복 0. 기존 V1 registry 재사용 후보 45, 신규 후보 10(P09 기록); 실제 지원/승인 아님. 49×16=784 계승 분류 M397/O342/N17/E28, V3 재분류 필요. 도감 9개 통합 그룹 계승, 14개 역사 표기 보존.

| 대분류 | 수 | 현행 소분류 |
|---|---:|---|
| 데이터 파일 | 6 | 기본 게임 / 로컬 모드 / Steam Workshop Mods / 사용자 커스텀 모드 / Workspace Copy / 모드 내보내기 |
| 즐겨찾기 | 독립 | favorites |
| 영웅 | 6 | 영웅 목록 / 영웅 뷰어 / 영웅 구성 / 영웅 도감 / 영웅 스킨 / 영웅 설정 |
| 몬스터 | 6 | 몬스터 목록 / 몬스터 뷰어 / 몬스터 구성 / 몬스터 도감 / 몬스터 스킨 / 몬스터 설정 |
| 골동품 | 5 | 골동품 목록 / 골동품 뷰어 / 골동품 도감 / 골동품 스킨 / 골동품 설정 |
| 던전 | 6 | 던전 목록 / 던전 뷰어 / 던전 구성 / 던전 도감 / 던전 스킨 / 던전 설정 |
| 마을 | 6 | 마을 모습 / 마을 뷰어 / 마을 구성 / 마을 도감 / 마을 스킨 / 마을 설정 |
| 도감 | 9 | 기벽 / 질병 / 버프 / 디버프 / 장신구 / 아이템 / 자원 / 효과 / 효과검색기 / 영웅의 기상 / 절망 / 일지 / 원본 데이터 조회 / 설정 |
| 분석 및 연구 | 6 | 데이터 관계 탐색기 / 게임 시스템 탐색기 / 전투 시뮬레이션 / 밸런스 분석 / 성능 분석 및 최적화 / 리포트 |
| 도구 | 5 | 모드 관리 / 모드 생성 / 일괄 조정 및 자동화 / 내보내기 / 자원 관리자 |
| 합계 | 55 | 10개 대분류 |

초기 55개 route/owner/profile 상세표는 2절 그대로 사용. global 3개(Home/Favorites/Settings) 별도, Home V2+ 오류 8유형 및 V3 유효+활성 확장, Settings V3 4종 관리(외부 링크 ON, 외부/내부 Add-on·사용자 가이드 OFF), 등록과 실행/권한 분리. P09 30개 내부 후보는 전부 V2+ 또는 V3+이므로 V3 설계 인벤토리에 포함; 30/30 상위 route가 55+global 집합에 존재. 독립 sidebar 미추가, 실제 binding UNBOUND. 전체 내부 기능 분모 아님.

| 상위 route | 내부 선택/진입 | 적용 버전 |
|---|---|---|
| codex.raw_data | 미분류 데이터 (unclassified) | V2+ |
| codex.raw_data | 능력치 (stats) | V2+ |
| codex.raw_data | 스킬 (skills) | V2+ |
| codex.raw_data | 상태 (status) | V2+ |
| codex.raw_data | 보상 테이블 (loot_table) | V2+ |
| codex.raw_data | 대사 (dialogue) | V2+ |
| codex.raw_data | 나레이션 (narration) | V2+ |
| codex.raw_data | 사운드 (sound) | V2+ |
| codex.raw_data | 영상 (video) | V2+ |
| codex.raw_data | 시각효과 (fx) | V2+ |
| codex.raw_data | 게임규칙 (game_rules) | V2+ |
| codex.quirk_disease | 기벽 (quirk) | V2+ |
| codex.quirk_disease | 질병 (disease) | V2+ |
| tools.resource_manager | 번역 및 폰트 (localization_fonts) | V2+ |
| tools.mod_builder | Scene Composer (scene_composer) | V2+ |
| tools.mod_builder | 제작자 가이드 (creator_guide) | V2+ |
| tools.mod_builder | 모딩 기법 도감 (modding_techniques) | V3+ |
| tools.mod_builder | 구현 방식·특수 기능·기법 분석 (implementation_analysis) | V3+ |
| tools.mod_manager | 구성·변경점·의존성·충돌 분석 (mod_difference) | V3+ |
| tools.mod_manager | 모드 성능 분석 (mod_performance) | V3+ |
| report.main | 플레이 이력 (play_history) | V3+ |
| settings | 로그 및 정보 > 미해결 오류 (unresolved_errors) | V2+ |
| settings | 외부 링크 (external_links) | V3+ |
| settings | 외부 Add-on (external_addons) | V3+ |
| settings | 내부 Add-on (internal_addons) | V3+ |
| settings | 사용자 가이드 (user_guides) | V3+ |
| dungeon.build | Encounter (encounter) | V2+ |
| codex.settings | 공용 정의 (shared_definition) | V2+ |
| tools.batch_automation | 검증 결과 (validation_result) | V3+ |
| tools.document_export | 출력 대상 선택 (output_target) | V2+ |

NAV 109 관리 ID/130 방향/6 alias는 전체 버전 계약, V3 고정 버튼 수 아님. 97 정적 후보/25 동적·미해결/8 보류, V2+ 카드 19 + 영웅 기존 5 및 V3 NM009 조건부, 정확 ref/scope/capability/permission/revision/dirty/Back100 보호. NM108 Import 성공 이후 이동 및 NM109 Home 오류를 Export 오류 NM028과 구분. 기존 16개 반복 고정 버튼 억제는 대체 문맥 입증 전 기능 제거 금지. 저장 즐겨찾기/Pin/route 이관 실제 NOT_RUN; 모호한 media는 사운드/영상으로 강제 변환하지 않음.

### 동시 작업 및 최신 보완

별도 V3 Alpha 리뷰 앱 PR79(open draft) [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6e6851a810da3052a8fdf5d0cd77b26e3d8e735b/review/v3-alpha/alpha.html), blob d84f3bfcf3b28be6d6566e195dc17bc6438ddc1f 직접 조회. 기존 제품 V1 Alpha 제작과 다른 V3 검토 환경으로 구분. 해당 문서 보고 기준 10/55, 24 역할 레이아웃, 14 카탈로그/138 표시 키, 실제 브라우저/Qt NOT_RUN. BUX03/04/07/08에서 재사용 검토, 별도 브랜치 수정/제품 연동 없음. BAA 최신 R08 검수(2026-12-09) 기존 26/40/18 및 실제 write/출력 gate 유지, V1 별도 batch backport NO-GO, 연구 후보만 참고. MA/MTL/AMM 최신 GR/BM 참고 연결은 기존 승인 범위를 변경하지 않음. 14절 Data Sources/chevron/10 icons/검토 도구 분리 및 언어 파일 요구 유지.

### 종료 조건 및 다음 작업

- 55개 소분류/10 대분류 + 3 global + 30 내부 후보 구분 및 원문 기준 고정 완료.
- 13개 V3 개별 페이지 조회, FIX30/EXT ID 265/365/141 중복 0, V2 49/784 재사용 및 6 신규 프로파일 식별 완료.
- 개별 원문 행의 REQ↔AC↔TV↔UI/비UI 책임 전수, V1/V2 계승 원문 및 Revision/권한/서비스 계약, 실제 route/Qt/언어/저장 이관은 미완료. BUX-02 진행 가능(전체 Tasks 승인 아님). UX10 HOLD, 사용자 신규 변경분 검수 미완료. 제품/main/기존 요구사항/PLAN/언어/Alpha 브랜치 변경 없음.

## BUX-02-01 — V3 자체 요구사항 추적 및 V2 등록 부분집합 (2026-12-09 KST)

상태: V3_OWN_TRACE_DRAFT_COMPLETE / INHERITED_TRACE_PARTIAL / BUX-02_IN_PROGRESS. 사용자 지시로 Alpha 인계 답변 대기와 독립적으로 진행.

- FIX30 정식 포인터 754개 및 10개 원문 스냅샷 blob 일치, EXT R002 17개 반영. V3 자체 REQ 265/AC 365/TV 141. 원문 REQ↔AC 468, AC↔TV 517(역방향 517, active/conditional/context/deferred 구분), 관계 불일치 0. 공통/상위 gate 참조는 별도, PH-TV15 보류 유지. 이는 문서 관계 확인이지 제품 시험 아님.
- 265개 REQ 각각에 실제 원문 제목·output·source pointer·선행 참조·제약·후보 화면/슬롯/CMP ID·AC/TV를 기록. 후보 37개 CMP 역색인, 화면 역색인. V3-NAV-016은 제품 UI가 아닌 Master 관리로 분리. UI 배치·서비스 연결·컴포넌트 구현 승인 아님. chart 후보 보류 상태 등 기존 CMP 판정 유지. V3-NAV의 역사 10/57 문구는 최신 CR/RES/NAV/EXT 현행 10/55 우선. 확장 4종 비활성화 시 등록 데이터 유지.
- G14/G15 V2 등록 93개 원문 행 및 승인/AC 초안 상태를 유지하고 V3 후보 host를 연결. E04 54개 처분 이력 별도, 중복 가능, 신규 ID 합산 금지. V1 계승 전체/V2 나머지 leaf·현행 CR 상세·784셀 재분류·전문 컴포넌트 및 정확 AC별 UI/서비스 검증은 미완료. 따라서 BUX-02 전체 완료로 표시하지 않음.
- 다음 BUX-02-02: V1 계승 정식 원문 및 V2 잔여 등록/그룹/overlay를 구분하여 실제 UI 적용 범위 검수, 누락·충돌·미확인 근거 명시. 이후 Alpha PR79 인계 결과 기반 공통/전문 CMP props/state/event/DTO 대조(BUX-03 등). 기존 BUX-01 55 route+3 global+30 내부 후보 유지. 제품 Tasks 전체 진입 NO-GO, UX10 HOLD, main/SDD/PLAN/Alpha 및 제품 코드 변경 없음.

[V3 265행 양방향 추적 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d808b255dcf800a2096b29377b1f0c1772f9952d/docs/uiux-lab/BUX-02-V3-OWN-REQUIREMENT-TRACE_v0.1.json) · [V2 93행 계승 후보 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/45fbfe140749b7336f1cf17e41a640707a47077b/docs/uiux-lab/BUX-02-V2-REGISTER-SUBSET_v0.1.json)

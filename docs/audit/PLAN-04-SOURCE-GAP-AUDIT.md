# PLAN-04 SOURCE GAP AUDIT

> GitHub 게시본 · 2026-12-05 KST: 사용자 요청에 따라 검증 보고서 4개만 기존 Draft PR #2 브랜치에 반영한다. 본문의 '게시/commit 없음'은 최초 감사 종료 시점의 기록이다. 원시 로그·Notion 사본·경로 목록·진단 스크립트는 로컬 전용이며 저장소에 포함하지 않는다. 아래 evidence-local 경로는 검증 당시 로컬 증거 위치이며 GitHub 링크가 아니다. 분석 기준 커밋과 이번 문서 게시 커밋을 구분한다. 승인 설계·완료 상태·위험·권리 게이트는 변경하지 않는다.

2026-12-05 KST · 기술 증거 감사 · 승인 설계/제품 구현/독립 시험을 구분한다. PLAN-02/03 완료, PLAN-04-01~09 승인, 04-10 GPT 대기는 변경하지 않았다. 외부 게시·commit·push·merge 없음.

## 범위와 버전
현 작업 폴더는 Git checkout이 아니며 기존 docs/audit 문서 2개가 있었다. 기존 동일 목적 PLAN-04 문서는 이 폴더 및 PR #2 고정 트리에 없다. 따라서 기존 docs/audit 구조에 새 감사 보고서 4개를 저장했다. 로컬 실제 checkout은 별개이며 수정하지 않았다. 허용 쓰기 루트 밖 checkout에 문서를 복사하지 않았다.

| 대상 | 확인 상태 |
| --- | --- |
| GitHub PR #2 | OPEN, draft=true, merged=false; docs/plan-02-architecture-review |
| PR HEAD/고정 분석 Commit | 7ea5a39b345302152e3f16b26334417fc986d012 |
| GitHub main | f690cfc6a140fcba535ce1736ae03bd869b7f49b |
| 로컬 checkout | chore/sdd-v1-environment / c5086a6ff21a96d7f8d4763c77a6007b1b754643, 전후 porcelain 출력 없음 |
| 원격 같은 integration branch | 6ebd0e601f6aa5388a7f2f9f29dd620d5e8f67df; 로컬과 다름, fetch/pull 없음 |
| PR vs main | 30 commits ahead, 변경 8개 모두 PLAN-02 문서; 제품 코드 변경 없음 |
| PLAN-03/04 GitHub | PR 트리에는 관련 파일 없음. 나머지 원격 브랜치 파일 전수 조사 아님 |
| 환경 | Windows 11 build 26300 / Python 3.14.10 / SQLite 3.50.4 / PySide6 6.11.3 / pytest 9.2.0 |

## Evidence Inventory
N 행은 Notion 읽기 원본을 evidence-local/notion/<ID>.json에 보존했다. 문서 상태 속성과 본문 승인 기록을 별개로 읽었다. Library는 공식 확정 사항을 Registry 기준으로 한다고 명시한다. Notion verification=unverified는 본문 사용자 승인 부재를 뜻하지 않는다. API-HERO의 Draft/과거 '코드 없음' 문구는 구현 현황의 근거로 쓰지 않았다. PLAN-02/03 종료 인계의 명시적 대체 설명이 과거 기록보다 우선한다.

| Evidence ID | Source | Document / File | Location | Version | Related PLAN | Requirement / AC / TV | Evidence Type | Availability | Sufficiency | Required Action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N01 | Notion | Darkest Dungeon Mod Tool — Project Home | https://app.notion.com/p/418c68f5db4c80329383d48c465b51e1 | 2026-11-26T00:45:08.702Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N02 | Notion | PLAN-01 — 목표·요구사항 역색인 | https://app.notion.com/p/42cc68f5db4c817c93a5d059298e752d | 2026-12-04T14:49:54.307Z | PLAN-01 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N03 | Notion | PLAN-02 — 공통 아키텍처 설계 작업 계획 | https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e | 2026-12-05T00:47:35.269Z | PLAN-02 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N04 | Notion | PLAN-02-04 — 의존성 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7 | 2026-12-05T00:46:49.094Z | PLAN-02-04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N05 | Notion | PLAN-02-10 — 최종 검증 및 설계 종료 v1.0 | https://app.notion.com/p/42dc68f5db4c8141b90af7b4fec43202 | 2026-12-05T00:46:13.151Z | PLAN-02-10 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N06 | Notion | PLAN-03 — 데이터 기반 설계 작업 계획 | https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f | 2026-12-05T01:07:16.390Z | PLAN-03 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N07 | Notion | PLAN-03-09 — 실파일 검증 및 기술 타당성 검토 v1.0 | https://app.notion.com/p/42cc68f5db4c81c7b579f7003a452a74 | 2026-12-05T00:59:28.103Z | PLAN-03-09 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N08 | Notion | PLAN-03-10 — 통합 검수 및 설계 종료 v1.0 | https://app.notion.com/p/42dc68f5db4c8194a23df9f88a08c729 | 2026-12-05T01:07:15.318Z | PLAN-03-10 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N09 | Notion | PLAN-04-01 — 기존 계약 조사 v1.0 | https://app.notion.com/p/42cc68f5db4c81189361fee3ae2b19e2 | 2026-12-04T23:54:33.114Z | PLAN-04-01 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N10 | Notion | PLAN-04-02 — 공통 DTO / Protocol v1.0 | https://app.notion.com/p/42cc68f5db4c81e484fed9653ab85362 | 2026-12-04T23:54:35.785Z | PLAN-04-02 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N11 | Notion | PLAN-04-03 — 데이터 기반 서비스 v1.0 | https://app.notion.com/p/42cc68f5db4c8116b9adde7c747d3264 | 2026-12-04T23:54:38.766Z | PLAN-04-03 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N12 | Notion | PLAN-04-04 — Search v1.0 | https://app.notion.com/p/42cc68f5db4c81848e9cc4655c2f9c70 | 2026-12-04T23:54:41.176Z | PLAN-04-04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N13 | Notion | PLAN-04-05 — Viewer v1.0 | https://app.notion.com/p/42cc68f5db4c81b98845e839ed564291 | 2026-12-04T23:54:43.855Z | PLAN-04-05 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N14 | Notion | PLAN-04-06 — Navigation v1.0 | https://app.notion.com/p/42cc68f5db4c8135a13bdb214eefc8a8 | 2026-12-04T23:54:46.434Z | PLAN-04-06 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N15 | Notion | PLAN-04-07 — Favorites / Pin / Settings v1.0 | https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23 | 2026-12-04T23:54:49.011Z | PLAN-04-07 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N16 | Notion | PLAN-04-08 — 작업 서비스 공통 계약 v1.0 | https://app.notion.com/p/42cc68f5db4c811286f6c37d74365ece | 2026-12-04T23:54:51.467Z | PLAN-04-08 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N17 | Notion | PLAN-04-09 — 오류·권한·비동기 v1.0 | https://app.notion.com/p/42cc68f5db4c81779e6bc5b9481cbc72 | 2026-12-04T23:54:53.986Z | PLAN-04-09 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N18 | Notion | API-COM-001 — 공통 Viewer Service 계약 — v1.0 | https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def | 2026-12-04T03:37:12.790Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N19 | Notion | API-HERO-001 — Hero Viewer Service 계약 — v1.0 | https://app.notion.com/p/418c68f5db4c81eaa892c43f96bddb39 | 2026-12-02T16:51:28.299Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N20 | Notion | COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0 | https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79 | 2026-12-03T13:15:06.583Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N21 | Notion | UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1 | https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1 | 2026-12-04T03:38:47.827Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N22 | Notion | DATA-001 — 공통 데이터 모델 — v1.0 | https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad | 2026-11-15T01:00:35.282Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N23 | Notion | DATA-002 — 게임 파일 구조 및 Parser 입력 — v1.0 | https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0 | 2026-12-03T13:15:16.727Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N24 | Notion | SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0 | https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d | 2026-12-02T16:37:44.146Z | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N25 | Notion | 문서 관리 데이터베이스 (Document Registry) | https://app.notion.com/p/419c68f5db4c80f889d1f3fc2d6c639d | 조회 원본 metadata 참조 | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N26 | Notion | 프로젝트 설계 자료실 (Design & Development Library) | https://app.notion.com/p/41ac68f5db4c8123be55f7c91432f5b1 | 조회 원본 metadata 참조 | 02/03/04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N27 | Notion | PLAN-03-01 — Source / Discovery 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81368c6df927b04c2124 | 2026-12-04T15:41:49.104Z | PLAN-03-01 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N28 | Notion | PLAN-03-02 — Scanner 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81628763c71a0d8daad9 | 2026-12-04T15:41:51.602Z | PLAN-03-02 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N29 | Notion | PLAN-03-03 — Parser 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81afab56c889dbd8d88a | 2026-12-04T23:35:43.842Z | PLAN-03-03 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N30 | Notion | PLAN-03-04 — Normalization / Identity 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81faa514d56974058420 | 2026-12-04T23:35:46.723Z | PLAN-03-04 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N31 | Notion | PLAN-03-05 — Index 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c81b7a65ec9a0fad8c6c8 | 2026-12-04T23:35:50.013Z | PLAN-03-05 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N32 | Notion | PLAN-03-06 — Localization 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c8124baa0ce4edddd0ab3 | 2026-12-04T23:35:53.293Z | PLAN-03-06 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N33 | Notion | PLAN-03-07 — Relation 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c818481adf62cc9a361ec | 2026-12-04T23:35:56.519Z | PLAN-03-07 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |
| N34 | Notion | PLAN-03-08 — Resource 설계 v1.0 | https://app.notion.com/p/42cc68f5db4c814f95d5e09a49eb70e0 | 2026-12-04T23:35:59.390Z | PLAN-03-08 | 원문 AC/TV 보존 | 설계 | 접근 가능 | 설계 근거 충분 / 실행 근거 별도 | 재사용 |

### GitHub 파일별 근거

| Evidence ID | Source | Document / File | Location | Version | Related PLAN | Requirement / AC / TV | Evidence Type | Availability | Sufficiency | Required Action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G01 | GitHub | AGENTS.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/AGENTS.md | blob c4657efdec9d202ace7226d7fcf36c91876f24a8 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G02 | GitHub | backend/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/__init__.py | blob 0be7eb7a72ab7c8842a6adca4ffdfaccc748dd3b | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G03 | GitHub | backend/discovery/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/discovery/__init__.py | blob 5e3e56ce1556a9ab4e2088ba03959b5e611c17c9 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G04 | GitHub | backend/discovery/path_resolver.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/discovery/path_resolver.py | blob 6d2b7b3bfbc79df4307e654b9391f23247c3e59a | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G05 | GitHub | backend/discovery/source_discovery.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/discovery/source_discovery.py | blob 1d88a112be9f5e56f4b5171fbbbe82c8d09ccaa0 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G06 | GitHub | backend/index/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/index/__init__.py | blob bc3fd79c788b2d664ab7ec36fec7ba210640fba5 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G07 | GitHub | backend/index/store.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/index/store.py | blob 9c51773dc7fb71fa40c1bc74820a38cfa7ffb9b5 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G08 | GitHub | backend/models/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/__init__.py | blob 529146c8e5f3ea2008a95cf74057fcbb78ac6a29 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G09 | GitHub | backend/models/data_record.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/data_record.py | blob 0bdad8957fcdedf4b74d5ed44172a8db237e3c51 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G10 | GitHub | backend/models/file_ref.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/file_ref.py | blob 754a90640470b6b9a81a40d3b0c59b7762510952 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G11 | GitHub | backend/models/hero.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/hero.py | blob c476f053e428833ff76699ec20244153ed1761ed | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G12 | GitHub | backend/models/relation.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/relation.py | blob 4fd26ac382aa585ed3b009f8890acc76c1ba1346 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G13 | GitHub | backend/models/spine.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/models/spine.py | blob 0665f99da8b2314e4c07dfd6321599cdad224a45 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G14 | GitHub | backend/parser/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/parser/__init__.py | blob 988fc8167df76ce8d3e42c39898a6fc9a7a278bc | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G15 | GitHub | backend/parser/darkest_parser.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/parser/darkest_parser.py | blob 00c0f776249ea0553f039d1eaaf096e30941ff3d | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G16 | GitHub | backend/parser/loader.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/parser/loader.py | blob 7f680364f2ae3952d787ff8c3f4ead523c70e06a | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G17 | GitHub | backend/parser/spine_meta.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/parser/spine_meta.py | blob 68398281ac7c05e654e405cf602cab051d815dcb | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G18 | GitHub | backend/processing/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/processing/__init__.py | blob ea9621f7a54a9edad960a1fd50807e189fee743f | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G19 | GitHub | backend/processing/normalizer.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/processing/normalizer.py | blob b184e03d29a5ceab23dfad7b534aac4c2d6b6d7a | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G20 | GitHub | backend/services/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/services/__init__.py | blob 0d569bceb9880ae4a1df6f7a4f1d45b07f113739 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G21 | GitHub | backend/services/hero_service.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/services/hero_service.py | blob a03739c97109511009b11b56ce0a5e0365cba509 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G22 | GitHub | backend/services/workspace_service.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/backend/services/workspace_service.py | blob ad99603389c7bc2e7eff5569e002fba36ab48c78 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G23 | GitHub | docs/HANDOFF.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/HANDOFF.md | blob ecf7365ba7425fa7fd5c5f825cae0664341189b1 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G24 | GitHub | docs/architecture/ENV-06-LAYOUT.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/ENV-06-LAYOUT.md | blob 660112c032fb5aea72ac09295ee190cba38961c5 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G25 | GitHub | docs/architecture/ENV-07-GIT-POLICY.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/ENV-07-GIT-POLICY.md | blob bc398f32cbdc521fb9678d13d931bc7e84c7a148 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G26 | GitHub | docs/architecture/PLAN-02-01-REFERENCE-SOURCE-AUDIT.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-01-REFERENCE-SOURCE-AUDIT.md | blob 2ff1537810ad9e86da8c090e5d2b176215adb890 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G27 | GitHub | docs/architecture/PLAN-02-09-AC-TV-REVIEW.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-09-AC-TV-REVIEW.md | blob 836fd7d28897a94fc6dfbec17a8f3233595c501a | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G28 | GitHub | docs/architecture/PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md | blob 69e82638b41bb743b34e375e392b48cfaccf9d0b | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G29 | GitHub | docs/architecture/PLAN-02-10-FINAL-DESIGN-DECISIONS.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-10-FINAL-DESIGN-DECISIONS.md | blob 67d39685435e45bd623882b2d1af8c32e6731610 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G30 | GitHub | docs/architecture/PLAN-02-CLOSURE-RECORD.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-CLOSURE-RECORD.md | blob 79a020c7e83c0cfc1f78dc9c0aae081c6064e71a | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G31 | GitHub | docs/architecture/PLAN-02-FINAL-REVIEW.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-FINAL-REVIEW.md | blob f57d6b4009e4a048f70a56605bae9b00ddd0499e | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G32 | GitHub | docs/architecture/PLAN-02-REQUIREMENT-TRACEABILITY.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-REQUIREMENT-TRACEABILITY.md | blob 902c166823224d3e1c55cf1c7c3a39db594229eb | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G33 | GitHub | docs/architecture/PLAN-02-REVIEW-SNAPSHOT-2026-12-04.md | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/docs/architecture/PLAN-02-REVIEW-SNAPSHOT-2026-12-04.md | blob 76c87be2980444e7968b348d1a944242a724fb12 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G34 | GitHub | pyproject.toml | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/pyproject.toml | blob 80e87e31809168744f4f4aa4783e03630d0371d1 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G35 | GitHub | requirements-windows.lock | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/requirements-windows.lock | blob 0f0610a2ef24c3a4218e1c172f43e34686f38bac | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G36 | GitHub | requirements.txt | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/requirements.txt | blob 6a24dbf7846afce5798f7388e8df39433533aa35 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 설계/기록 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G37 | GitHub | src/dd_viewer/__init__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/src/dd_viewer/__init__.py | blob 792de7bc9b9b8bd428becc957ee5813a0a6a22cb | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G38 | GitHub | src/dd_viewer/__main__.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/src/dd_viewer/__main__.py | blob 1084e6ab42831a23f02abde355cbfbf0b1ce0bcb | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G39 | GitHub | src/dd_viewer/bootstrap.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/src/dd_viewer/bootstrap.py | blob 6110f7dcc83b278ef483db068f823ad93e3c0cd5 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G40 | GitHub | tests/test_models.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/tests/test_models.py | blob 86a0045a2bbce88447fbf2af14f60dce63f45f79 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |
| G41 | GitHub | tests/test_phase1_not_implemented.py | https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7ea5a39b345302152e3f16b26334417fc986d012/tests/test_phase1_not_implemented.py | blob 004f26a81b0075246a6a8f87965fe5989edcc397 | 02/03/04 | CONTRACT/DEP/COM 및 연결표 | 코드/시험 | 접근 가능 | 부분 충족 | 재사용; Stub은 구현 근거 제외 |

### Local 및 실행 근거

실제 절대 경로는 로컬 전용 evidence-local/LOCAL-PATHS.md에 기록했다. 이 보고서의 GAME/WORKSHOP/REFERENCE/LOCAL_REPO는 해당 파일의 alias다. 원본 데이터/Save/외부 소스는 복사하지 않았다.

| Evidence ID | Source | Document / File | Location | Version | Related PLAN | Requirement / AC / TV | Evidence Type | Availability | Sufficiency | Required Action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L01 | Local | 현재 게임 및 DLC 트리 | GAME | Steam build 27064903; 18,604 파일 | 03/04-03 | DSVC/PAR/RES/TV-D01~08 | 실파일 | 접근 가능 | 부분 충족 | 표본 및 과거 증거 재사용 |
| L02 | Local | Workshop 트리 | WORKSHOP | 26,562 파일 / 직하 90항목 | 03/04 | DSVC/COM-AC01 | 실파일 | 접근 가능 | 부분 충족 | 게임 override 미확정 |
| L03 | Local | DDTools_Source_0.2.0.zip | REFERENCE-DD | 03bbcd90e5cb81ec87df2a84f6c74d7408b566174731e43f96fe3590905771fd | 02/04 | D08 | 실파일/소스 | 접근 가능 | 기존 조사 재사용 충분 | 직접 복사 금지 |
| L04 | Local | SkinPacker-main.zip | REFERENCE-SP | 3258a68552ece1b2449d6d07b205e2d470ccbd7ac11ebd58ef5beccdfa30a2c2 | 02/04 | D08 | 실파일/소스 | 접근 가능 | 기존 조사 재사용 충분 | 독립 구현 |
| L05 | Local | DD1 Mod Manager Desktop.exe | GAME | bbf2963a5b9ef1458e4c9dba5d7e3da1d4a743decbc2d0188c0e4d55276e1c69 | 04/08 | 모드 관리 참고 | 정적 fingerprint | 접근 가능 | 부분 충족 | 실행하지 않음; 소스 미확보 |
| L06 | Local | Local Mods | GAME/mods | preview_icon.png만 확인 | 03/04 | DSVC01~07 | 실파일 | 접근 가능 | 부족 | 빈 컨테이너 관측, 모드 기능 검증 불가 |
| L07 | Local | User Custom 후보 폴더 | REFERENCE 주변 | 실제 폴더 존재; 등록 루트 미확정 | 03/04/06 | DS/ID/WORKS | 실파일 | 부분 접근 | 부족 | 등록 루트 확인 필요, 임의 생성 금지 |
| T01 | Local | plan04-probe-results.json | evidence-local/ | manifest 참조 | 04 | 아래 시험표 | 시험 | 접근 가능 | 부분 충족 | 독립 시험으로만 사용 |
| T02 | Local | pytest.log | evidence-local/ | 9 passed / 0.04s | 04 | legacy characterization | 시험 | 접근 가능 | 부분 충족 | 제품 AC PASS 아님 |

## 기존 증거 재사용
PLAN-02 32행 분류 REUSE 0/ADAPT 7/REFERENCE 18/REPLACE 4/HOLD 3 유지. 과거 43 compile/93 격리 시험과 신규 외부 ZIP 43개 AST 해석은 다른 활동이다. 93개 재실행 안 함. ENV-06 DD-V01~13 및 PLAN-03-09/10의 P01~08/Q01~10/C01~03은 과거 보고 기록으로 재사용했다. 특히 C02 결과의 unicode61 한계를 신규 SQLite 3.50.4에서 재확인했다. 신규 시험을 기존 AC66 또는 TV-D 분모에 합산하지 않는다.

## 부족 자료 및 원인

| Gap | 원인 | 확인 범위 / 필요한 조치 |
| --- | --- | --- |
| P/Q/C 원시 스크립트·JSON·보고서 | INSUFFICIENT_EVIDENCE | Notion에 SHA와 과거 결과 있으나 이 세션에서 원시 파일 미확보. 가짜 http://파일명 링크는 다운로드 경로로 취급하지 않음 |
| Q/A archive inventory 및 원시 결과 | INSUFFICIENT_EVIDENCE | 기존 JSON 해시와 inventory 해시 기록만 확보. 원본 archive 동일성 미대조 |
| heroes.zip / DD_FolderTree.txt | INSUFFICIENT_EVIDENCE | 지정 이름 파일을 확인한 제한 검색에서 미발견. 전체 디스크 부재 판단 아님. 현재 설치 목록으로 대부분 대체, 과거 입력 비교만 불가 |
| 분석 md / Hero Draft 및 회신 | INSUFFICIENT_EVIDENCE | 원본 파일 미확보, API-HERO와 기존 소스 감사로 현행 계약 검토 가능. 즉시 사용자 재제공 불필요 |
| 승인된 Save 복사본 | INSUFFICIENT_EVIDENCE | 활성 profile 폴더는 존재하나 승인된 복사본 식별 불가. 본문 안 읽음. TV-D09 NOT_RUN 유지 |
| 제품 서비스/DTO/DI/worker/MCP | NOT_IMPLEMENTED | 고정 트리의 주요 서비스 Stub/누락, 시험용 구현으로 대체 안 함 |
| 제품 negative/취소/cursor/recovery 시험 | NOT_TESTED / NOT_IMPLEMENTED | 실행 대상 구현 부재. 후속 PLAN에서 실제 구현 후 수행 |
| 파일 DB/WAL 신규 실행 | ENVIRONMENT_LIMITATION | fixture mkdir 및 SQLite 파일 열기 실패, 메모리 검색만 실행. 과거 WAL 결과와 합산 금지 |
| A05 read injection 문구 | DESIGN_CONFLICT | D01/D04와 04-01/03/04 문구 정합화 필요; 승인 원문 미변경 |

접근 실패는 MISSING_SOURCE로 판정하지 않았다. 광범위 로컬 rg 검색 1건은 장시간 응답이 없어 중단했다. 해당 검색의 무출력은 파일 부재 증거가 아니다.

## 사용자 제공이 필요한 최소 자료
1. plan03_probe.py + 결과 JSON, plan03_closure_probe.py + 결과 JSON, Q/A probe 스크립트·JSON·inventory, PLAN-03-09-DATA-VERIFICATION.md 및 v0.2 원본: P/Q/C 과거 결과 재현·fingerprint 검증에 필요(TV-D01~10, 특히 IDX/SCAN). 대체: 기존 실행 보관 위치 또는 원래 채팅/Space 파일 링크. 미제공이면 과거 결과는 보고 수준 재사용만 가능.
2. 승인된 Save 복사본의 기존 위치와 승인 범위: PLAN07 TV-D09/RISK-SAVE 시험 착수 시에만 필요. 대체는 비식별 승인 fixture. 미제공 시 Save 검증 NOT_RUN 유지하며 이번 계약 감사에는 지장 없음.
3. 실제 등록된 User Custom 루트의 기존 위치: DSVC/DS-AC/ID-AC 다중 출처 범위를 확장할 때 필요. 대체는 승인된 synthetic source fixture. 미제공 시 해당 실제 출처 시험만 제한.

heroes.zip/DD_FolderTree는 과거 archive와 비교하려는 경우에만 요청하고 현재 설치 자료를 다시 요청하지 않는다. 권리 문서는 배포 게이트 시 필요하며 본 작업에서 권리 승인을 추정하지 않는다.


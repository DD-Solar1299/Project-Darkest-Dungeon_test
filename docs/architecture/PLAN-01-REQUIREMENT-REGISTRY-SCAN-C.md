# REM-06 pass 3C
Table rows and headings only.
## TEST-001 v1.0
https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13
Body chars 2033; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 테스트 원칙
### 필수 검증 매트릭스
### Hero 런타임의 현재 사실
### QA 완료조건

## PLAN-001 v1.0
https://app.notion.com/p/418c68f5db4c81fe8191d00a828b9a27
Body chars 2455; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 구현 로드맵 (재구성 권장안 — 최종 Phase 재승인 필요)
### 기술적 작업 순서
### 작업 티켓 작성 기준
### 우선순위 A/B/C와 Phase 차이
### 시작할 최소 구현 작업

## FLOW-DATA-001 v1.0
https://app.notion.com/p/418c68f5db4c815e8644fe091b0d4c92
Body chars 1734; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 조회 파이프라인
### 주요 데이터 이동
### 중요한 구분
### 정상/예외 분기
### 수용 기준

## FLOW-WORK-001 v1.0
https://app.notion.com/p/418c68f5db4c8172a244d73bc96d0952
Body chars 1801; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Workspace 복사/Import/Export
### 파일 Drop 경로
### ImportResult
### 충돌 처리 (Phase 1 제안·회신에 따른 기본 계약)
### Export 시 검증해야 할 것
### 경계

## API-COM-001 v1.0
https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def
Body chars 12676; rows 12
## 2026-12-03 — 요구사항 단계 최종 승인 및 Plan 인계
## 2026-12-03 — Mod Builder 연동 상세 논리 계약 (Plan 초안)
### 저장 및 검증 상태
### 설계 수락 기준 (미실행)
## 2026-12-03 — 공통 서비스 논리 계약 v1.1 (검토용 기준안)
### 공통 타입 및 불변 조건
### 서비스 책임 및 입출력
### 오류 및 권한 계약
### 수락 기준 (모두 미실행)
### 근거 및 보류
## 2026-12-03 — 현행 요구사항 정합화 / 설계 보류
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 공통 Viewer Service 인터페이스 (설계 패턴)
### 요청·응답 공통 규칙
### 서비스별 확장
### 미결정
## 2026-12-04 — PLAN-01 승인 방향 정합화
| COM-AC01 | 동일 ID 복수 출처 조회 | 정확 참조 또는 후보 반환, 임의 병합 없음 |
| COM-AC02 | 경로 하나 오류 후 스캔 | 정상 출처 조회 유지, 오류 구분 |
| COM-AC03 | 검색 범위/언어 변경 | 해당 scope 및 출처 유지, fallback 근거 표시 |
| COM-AC04 | 관계 대상 미구현/복귀 | 잘못된 이동 금지, 이전 상태 복원 |
| COM-AC05 | 원본 쓰기/경로 이탈 요청 | 거부 및 원본 해시 불변 |
| COM-AC06 | Drop 충돌/부분 실패 | 기존 파일 보존, 항목별 결과, 정상본 보호 |
| COM-AC07 | 오래된 revision/중복 승인 | 충돌 거부, 중복 적용 없음 |
| COM-AC08 | 필수 검증 실패/미승인 Export | 출력 차단 |
| COM-AC09 | UI와 MCP 동일 조회 | 동일 record\_id/source/value/evidence, 권한 차이만 적용 |
| COM-AC10 | MCP OFF/연결 실패 | 외부 호출 거부, UI 독립 작동 |
| COM-AC11 | 지원 문서 형식 출력 | PPTX/XLSX/DOCX/TXT 일관성, 원본 불변 |
| COM-AC12 | 누락/파싱 실패/미지원 | 별도 상태, 가짜 값 없음 |
## API-HERO-001 v1.0
https://app.notion.com/p/418c68f5db4c81eaa892c43f96bddb39
Body chars 3523; rows 0
## 2026-12-03 — 현행 요구사항 정합화 / 설계 보류
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Hero Service v1 계약 (Frontend Draft + Backend 기술 회신 통합)
### 조회 메서드
### HeroData
### SpineResourceSet
### Skill과 리소스 직접 연결
### UI ↔ Service
### Backend 회신 반영
### 미확정

## BE-HERO-001 v1.0
https://app.notion.com/p/418c68f5db4c816fb83bef27a1c3056d
Body chars 2668; rows 0
## 2026-12-03 — 현행 요구사항 정합화 / 설계 보류
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Hero Service의 책임
### DD1 애니메이션 데이터
### RuntimeAdapter 메서드
### 확정된 기능 제약
### 잔여 위험

## ARCH-001 v1.0
https://app.notion.com/p/418c68f5db4c8100bc38cf24495578e7
Body chars 2247; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 전체 계층과 책임
### 책임 경계
### 설계와 구현 상태
### 시스템의 공통 제약

## BE-DATA-001 v1.0
https://app.notion.com/p/418c68f5db4c8190bae1d6541dae1bd6
Body chars 2075; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Backend 실행 흐름
### 구분해야 하는 작업
### 핵심 예외
### 구현 계획 기준
### 실제 검증

## VIS-001 v1.0
https://app.notion.com/p/418c68f5db4c811bafbbc8d5414feb3e
Body chars 2017; rows 7
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 시각 자료의 공식 관리 방법
### 범주별 화면 자산
### 그림이 없어도 구현 가능한 텍스트 배치 기준
### 현재 자산 상태
### 화면 설계와 데이터 설계 분리
| UI-MASTER-001 | 전체 프로그램 UI Frame | AppShell / Toolbar / Sidebar / Status |
| UI-SIDEBAR-001 | Sidebar 축소·Hover·고정 | Main Navigation |
| UI-HERO-LIST-001 | Hero Grid(가로 6개), 횡스크롤 | Hero 목록 |
| UI-HERO-CARD-001 | Hero Card 큰 상세 팝업, 배경 | Card |
| UI-HERO-VIEWER-001 | Hero Select / Skin / Preview / Action | Hero Viewer |
| UI-MON-001 | Dungeon/Species/Encounter 분류 | Monster Viewer |
| UI-CUR-001 | Dungeon/Item/Type 분류 | Curio Viewer |
## FE-VIEW-001 v1.0
https://app.notion.com/p/418c68f5db4c81fea69cc6d96ea41173
Body chars 1798; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 공통 Viewer 화면 패턴
### Viewer별 사용자 탐색 모드
### 공통 상태와 이동
### UX 원칙

## FE-HERO-001 v1.0
https://app.notion.com/p/418c68f5db4c8190b777d2c58e739f6b
Body chars 3945; rows 0
## 2026-12-03 — 현행 요구사항 정합화 / 설계 보류
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Hero Viewer 화면 구성
### Hero List / Card (Viewer 상세와 구분)
### 주요 컴포넌트 입력·출력
### 빈 값과 장애 상태
## 2026-11-26 확정 — 영웅 소분류 명칭 및 순서
## 영웅 구성 — 게임 세이브 선택 UX

## FE-HERO-002 v1.0
https://app.notion.com/p/418c68f5db4c819bb6aaec59d1df9244
Body chars 2101; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## Preview Canvas — 사용자 입력과 Runtime 명령
### 기술 근거
### UI 상태 모델 예시 (설계용)
### 인터랙션 제약
### 검증 필요

## FE-COM-001 v1.0
https://app.notion.com/p/418c68f5db4c81008de6df630089c114
Body chars 4339; rows 0
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-01/05/07/13)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## AppShell 구조
### 동작 명세
### 하단 StatusBar
### 재사용 원칙
### 추가 공통 설정
## 2026-11-26 확정 보강 — Sidebar 및 Favorites 화면
### Sidebar 표시 순서
### Favorites Main Content
### StatusBar
## 2026-11-26 확정 — 영웅 소분류 명칭 및 순서

## UX-001 v1.0
https://app.notion.com/p/418c68f5db4c81d6954bd0bed12dde61
Body chars 1785; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 주요 사용자 Flow
### Flow A: Hero 선택
### Flow B: Curio↔Quirk 탐색
### Flow C: 수정
### UX 안전 규칙
### 구분

## Pending Registry body scan
- LOC-DATA-001 | 418c68f5db4c812f99cbec146da946c3 | v1.0 | Registry
- REL-002 | 418c68f5db4c81af8dd4f1204b05727e | v1.0 | Registry
- REL-001 | 418c68f5db4c81fab671fd0edbf96145 | v1.0 | Registry
- DATA-001 | 418c68f5db4c8120805ec33a3a862dad | v1.0 | Registry
- DATA-002 | 418c68f5db4c813d9fb7ddcec37d12e0 | v1.0 | Registry
- REQ-EDIT-001 | 418c68f5db4c811cae07d792f293d8c2 | v1.0 | Registry
- REQ-LOC-001 | 418c68f5db4c814c8d44ef3dd9312fad | v1.0 | Registry
- REQ-MOD-001 | 418c68f5db4c81e2bd5df2d5e7bd7cc9 | v1.0 | Registry
- REQ-MON-001 | 418c68f5db4c815cb06af0d142ff1a19 | v1.0 | Registry
- REQ-CUR-001 | 418c68f5db4c81bfbdc3d9ca36b50a1c | v1.0 | Registry
- REQ-WORLD-001 | 418c68f5db4c81d49b6fe6d3dce59b15 | v1.0 | Registry
- REQ-DATA-001 | 418c68f5db4c81d58034f1ba5cfba44f | v1.0 | Registry
- REQ-HERO-001 | 418c68f5db4c81f39f68dbbd195822bd | v1.0 | Registry
- REQ-COM-002 | 418c68f5db4c81368988e0e6378cd8a8 | v1.0 | Registry
- REQ-COM-001 | 418c68f5db4c81b09b91cbb019176dee | v1.0 | Registry
- CHG-001 | 418c68f5db4c81318692dfd661a72ad7 | v1.0 | Registry
- DEC-001 | 418c68f5db4c81c39fe0e476047eb9e8 | v1.0 | Registry
- PROJ-001 | 418c68f5db4c810dbca5c3b173f626c7 | v1.0 | Registry
- DOC-001 | 418c68f5db4c8174a0b2cbd680b617ee | v1.0 | Registry
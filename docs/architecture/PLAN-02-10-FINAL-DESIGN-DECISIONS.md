# PLAN-02-10 — 최종 공통 아키텍처 설계 결정 및 인계

2026-12-05 KST. 사용자의 PLAN-02 완료 지시 및 기존 승인 범위에 따라 설계 단계의 잔여 책임/경계 결정을 정리한다. 이 문서는 기존 최종 검수의 OPEN 항목에 대한 현행 처분이며 구현·수락 시험·라이선스 승인·merge 승인이 아니다. Notion 설계 원본 우선. 기존 승인된 40개 논리 모듈/97개 직접 업무 호출 allowlist, ENV-06 구조, V1 범위, 원본/Save RO 및 Workspace/Export 분리 유지. 새로운 업무 모듈/직접 서비스 간선/외부 의존성 없음. 기존 공통 작업 계약 예외의 구체 사용을 명시한다. 실제 import와 작업 dispatch 그래프는 별도 검사한다.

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

## 2. 종료 판정 및 이슈 처분

| Issue | 설계 단계 처분 | 실제 검증 또는 후속 책임 |
|---|---|---|
| P02-R01 | RESOLVED_LINKAGE: 805개 개별 연결표 및 근거/후속 PLAN 기록 완료 | 개별 AC 충분성·실제 검증은 담당 PLAN, PLAN10 통합 |
| P02-R02 | RESOLVED: primary 누락 0 | 변경 시 추적성 동기화 |
| P02-R03 | RESOLVED_LINKAGE: AC 위치/공유 조건·TV 연결 보강 | 번호 임의 생성 금지, 실행 NOT_RUN |
| P02-R04 | DESIGN_RESOLVED D01 | PLAN04/06/08/09 권한 검증 |
| P02-R05 | DESIGN_RESOLVED D02, 공통 작업 계약 구체화 | PLAN03-09/10 및 04/05 dispatch/회복 검사 |
| P02-R06 | DESIGN_RESOLVED D03, committed registry query | PLAN06/08/09 |
| P02-R07 | DESIGN_RESOLVED D04, 03-05 우선 | PLAN03/04 |
| P02-R08 | DESIGN_RESOLVED D05 | PLAN04/05/06 |
| P02-R09 | DESIGN_RESOLVED D06, fail closed | OPEN_TECH_GATE PLAN06/09, SAFE-AC |
| P02-R10 | DESIGN_RESOLVED D07, durable journal/lock | OPEN_TECH_GATE PLAN06/09, TASK/SAFE-AC |
| P02-R11 | DESIGN_RESOLVED D07 | PLAN04 DTO 및 시험 |
| P02-R12 | DESIGN_RESOLVED D08, explicit migration row | PLAN03/04 |
| P02-R13 | SOURCE_RECOVERED, 권리 미확인 소스 사용 금지 | OPEN_RIGHTS_GATE PLAN05/10 및 해당 구현 단계 |
| P02-R14 | SUPERSEDED 기존 RES-01 | V1 범위 유지 |
| P02-R15 | HANDOFF_IMPLEMENTATION_CHECK | AST/import/dispatch 검사 이관 PR 및 PLAN10 |
| P02-R16 | HANDOFF_IMPLEMENTATION | 승인된 PLAN03/04/07 계약 및 fixture |
| P02-R17 | DESIGN_RESOLVED D05 | PLAN03/06 보호 검사 |
| P02-R18 | DESIGN_RESOLVED D08 | 실제 package/DI PLAN04/05 |
| P02-R19 | RESOLVED_LINKAGE: 33/55/503 및 추가 26개 보존 경로 | 조건별 실증과 상세 검수는 담당 PLAN |
| P02-R20 | RESOLVED_EVIDENCE: 원문 및 고정 커밋 연결, 축약은 원문 대체 아님 | 변경 관리 및 링크 유지 |

## 3. 기존 위험 OPEN 및 검증 책임

RISK-IDENTITY(03/04), RISK-RUNTIME(03/07), RISK-LOC2(03/08), RISK-WRITE(06/09), RISK-PACKAGE(08/09), RISK-LOADORDER(03/08), RISK-SAVE(03/07). 기존 7개 위험 모두 OPEN; 검증되지 않은 실제 적용/권한/게임 동작을 승인하지 않는다. Codex 실파일 03-09와 통합 03-10에 검증 인계, 이후 각 담당 PLAN에서 수행. 03-01~08의 기존 승인 상태와 상세 본문 유지. 설계 변경이 필요한 새 증거 발견 시 변경관리/승인 후 수정.

## 4. 설계 종료 기준

- 02-01 조사 원문/경로/참고·미확인 기록 확보, 02-02~04 구조/역할/허용표 기존 승인 유지.
- 02-05 이관 분류/경계, 02-06 오류, 02-07 작업/취소/동시성, 02-08 보호 경계 설계 확정; 실제 코드 이관과 런타임 시험 별도.
- 02-09 ID 808 = 연결 805 + V1 제외 2 + 번호 공백 1. 805 담당/협력/허용 경로/AC/TV/담당 PLAN/근거 기록. Viewer 33, 추가 55, 역사 503(29 GAP/26 대체·제외), MCP 22, HS P2 4 참조 기록. 독립 조건 의미의 완전성 보증이나 검증 통과가 아닌 연결 범위 완료.
- 02-10 설계 검수 및 의존성 검사, 잔여 조건과 시험·위험 인계. 기존 40/97 논리 그래프의 DAG 검증은 문서 단위. 실제 import/숨은 동적 호출/권한/GUI/게임/파일 쓰기는 NOT_RUN.
- 사용자 완료 지시를 설계 단계 종료 승인으로 적용; 구현/라이선스/기술 게이트 또는 병합 승인으로 확대하지 않는다. 이전 BLOCKED/PARTIAL 역사 기록 보존, 본 문서 현행 우선. 실제 기능별 상세 AC 확정은 해당 PLAN에서 수행.

## 5. 근거

- Notion [PLAN-02](https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e), [02-03](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [02-04](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [02-05](https://app.notion.com/p/42cc68f5db4c81e4b0dbf664f43abd6c), [02-06](https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58), [02-07](https://app.notion.com/p/42cc68f5db4c8154acdaf71c45d6770f), [02-08](https://app.notion.com/p/42cc68f5db4c8121812ec5cb64545cc1), [02-09](https://app.notion.com/p/42cc68f5db4c81059a22d57933b43752).
- [03-01](https://app.notion.com/p/42cc68f5db4c81368c6df927b04c2124), [03-02](https://app.notion.com/p/42cc68f5db4c81628763c71a0d8daad9), [03-05](https://app.notion.com/p/42cc68f5db4c81b7a65ec9a0fad8c6c8), [03-06](https://app.notion.com/p/42cc68f5db4c8124baa0ce4edddd0ab3), [API-COM](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def).
- [매트릭스](PLAN-02-REQUIREMENT-TRACEABILITY.md), [AC/TV](PLAN-02-09-AC-TV-REVIEW.md), [추가 참조](PLAN-02-09-SUPPLEMENTAL-TRACEABILITY.md), [기존 최종검수](PLAN-02-FINAL-REVIEW.md), [외부 조사 원문 사본](PLAN-02-01-REFERENCE-SOURCE-AUDIT.md). Draft PR #2; no main push/merge.

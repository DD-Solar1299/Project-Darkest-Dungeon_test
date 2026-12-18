# PLAN-01 보완 관리대장

2026-12-04 KST. 사용자 추천안 적용 요청에 따라 관리대장을 생성했다. PLAN-01 문서 단계 완료. 각 근거는 기존 판정표와 독립 검토 보고서에서 역추적한다. 담당은 문서 책임 영역이며 개인 배정은 미정이다. 실행 검증은 NOT_RUN이다.

| GAP | 조건 | 역사 ID | 현행 대응 | 책임 영역 | 처분 및 종료 증거 | 상태 |
|---|---|---|---|---|---|---|
| GAP-001 | Revision/change reason | HERO-P016, LOC-P009 | PLAN-001 변경관리; v1.1 변경 이력; PLAN-001 | 변경관리 | [AC-REM-GAP-001](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 임의 버전 승격·이력 삭제 금지; 미실행을 통과로 표시하지 않음 | DOC_CONTRACT |
| GAP-002 | Dropdown roster filename | HERO-P019, VIEW-P040 | HL-002/D-08; REQ-HERO-010~012; REQ-HERO-010~012 roster Portrait | Viewer/Resource | [AC-REM-GAP-002](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 파일 누락·손상은 Placeholder/상태로 표시하며 타 출처 파일을 임의 선택하지 않음 | DOC_RESTORED |
| GAP-003 | Skin roster portrait filenames | VIEW-P063, VIEW-P064, VIEW-P065 | REQ-HERO-030~033 | Viewer/Resource | [AC-REM-GAP-003](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 스킨 변경 후 오래된 초상화 결과 적용 금지; 누락은 명시 대체 표시 | DOC_RESTORED |
| GAP-004 | Top portrait/name/skin selector | HERO-P033 | REQ-HERO-010~012/030~033 | Frontend | [AC-REM-GAP-004](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 없는 영웅/스킨을 가짜 선택지로 생성하지 않음. 최종 좌표·크기는 UI 설계 대상 | DOC_RESTORED |
| GAP-005 | Palette/skin merge | HERO-P040 | HB-003/004/U01/010; HD-001/004/005; HSET-014 | Skin | [AC-REM-GAP-005](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 미확인 슬롯 정책·필수 충돌·참조 오류는 출력 차단. 자동 Spine 변환 제외 | DOC_LINKED_TECH_GATE |
| GAP-006 | Save record links/missing values | HERO-P098, BUILD-P015 | HB-010/006; HB-010/006; §6; HV-RESULT-002 | Build/Save | [AC-REM-GAP-006](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 누락값 임의 생성 금지; 클래스 불명/파서 실패를 미보유로 단정하지 않음; 원본 Save 불변 | DOC_RESTORED_TECH_GATE |
| GAP-007 | Edit/Preview behavior | HERO-P145, SETTING-P040 | SET-09 Edit/Preview; SET-09 | 공통 UI 편집 | [AC-REM-GAP-007](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — Preview 입력이 편집 값을 변경하지 않음; 게임 미지원 이벤트는 지원한다고 표시하지 않음 | DOC_RESTORED |
| GAP-008 | Editor vs game hierarchy | HERO-P146, SETTING-P041 | SET-09 계층; HSET §8; SET-09; §8 | 공통 UI 편집/Export | [AC-REM-GAP-008](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 내부 그룹을 게임 계층으로 가정하지 않음. 매핑 미확인 필수 속성은 출력 차단 | DOC_RESTORED_TECH_GATE |
| GAP-009 | Viewer localization fallback | VIEW-P042 | REQ-HERO-010~012; LOC 기존 기준 | Localization/Viewer | [AC-REM-GAP-009](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — Viewer 요약의 ID fallback을 최종 단계로 해석. 파싱 실패와 실제 누락을 구분하고 레코드 숨김 금지 | DOC_LINKED |
| GAP-010 | Description field contract | BUILD-P010 | HB-008; HB-002/007 | Build/설명 | [AC-REM-GAP-010](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 미존재 필드를 임의 수치로 채우지 않음. Hover OFF에도 클릭 상세/링크, Pin/ESC의 기존 정책 유지 | DOC_RESTORED |
| GAP-011 | Shared vs hero UI scope/conflicts | SETTING-P025, SETTING-P042 | §8; SET-09; SET-04/08/09; §5/8 | UI 편집/Validation | [AC-REM-GAP-011](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 동일 파일명만으로 실제 적용 충돌을 확정하지 않음. 지원 범위 미확인 필수 규칙은 출력 차단 | DOC_RESTORED_TECH_GATE |
| GAP-012 | Editor search/filter specifics | SETTING-P036 | SET-09 | UI 편집 | [AC-REM-GAP-012](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 일치 없음과 탐색 실패를 구분. 숨겨진 요소에 편집 입력을 오적용하지 않음 | DOC_RESTORED |
| GAP-013 | Codex related hero navigation | CODEX-P005 | HD-002/U02/U03; 공통 Viewer | Codex/Navigation | [AC-REM-GAP-013](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 미등록 관계 자동 생성 금지; 미구현 목적지는 안내·문맥 유지; 동일 ID 타 출처 오이동 금지 | DOC_RESTORED |
| GAP-014 | HERO-VIS source and HERO-010 ownership | HERO-P011 | 공통 추적표 HERO-001~010/HERO-VIS | 요구사항/영웅 책임 | [AC-REM-GAP-014](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 원 번호별 기능 추정 배정 금지. 가상 분류 변경이 실제 모드 정의를 수정하지 않음 | USER_DISPOSITION_AND_OWNER_CONTRACT |
| GAP-015 | Source reuse/license/Save parser | HERO-P100, HERO-P122, BUILD-P017, SETTING-P017 | HV-TECH-008; HSET §8; HSET §8; §7 SAVE-01~09; §8 | 참조 소스/Save | [AC-REM-GAP-015](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 제3자 고지 존재를 자체 코드 사용 허가로 추론하지 않음. 코드 이관·배포 전 RIGHTS 게이트, Save 기능 수락 전 SAVE 게이트 | EXPLICIT_PREIMPLEMENTATION_GATE |
| GAP-016 | Localization mapping and generation precedence | LOC-P016, LOC-P017 | LOC-009/010/011/019/020; XML 처리 기준; LOC-004/018/020; 알고리즘 초안 | Localization | [AC-REM-GAP-016](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 후보를 자동 적용하지 않음. 표시 fallback과 생성 후보 결정을 구분하며 UI 수정시각 정책을 게임 번역 충돌에 적용하지 않음 | DOC_CONTRACT_TECH_GATE |
| GAP-017 | Common description component/Rank Indicator | BUILD-P011 | HB-008; HV-DESC-001~008; §6 | 공통 UI | [AC-REM-GAP-017](PLAN-01-PRESERVATION-AC-AMENDMENT.md) — 후보 컴포넌트명을 새 승인 기능으로 승격하지 않음. 상세 타입·구조는 설계, 게임 위치 토큰은 GAME 게이트 | CANDIDATE_SCOPE_AND_GATE |

## 종료 조건 점검

| 조건 | 현재 판정 | 남은 증거 |
|---|---|---|
| 대상 버전·범위 고정 | PARTIAL | 42개 범위 검토, 237개 원문 연결 잔여의 개별 처분 |
| 승인 조건 보존 | PARTIAL | 대체24/제외2, 문구 일치19 및 나머지 조건 전수 의미 검사 |
| AC·TV 양방향 추적 | PARTIAL | 808개 후보의 조항별 AC·TV 및 무번호 조건 검증 |
| 공통 책임 및 쓰기 경계 | PARTIAL | HERO-010, UI 공용 범위, 개별 차단·해제 조건 |
| PLAN-01 최종 검토 | OPEN | 위 항목 완료 후 종료 판정. PLAN-02 착수는 사용자 별도 지시 |

## 적용한 정정

VIEW-P032 원본 보호 근거, HERO-P133/SETTING-P028 SET-10 위임 결정을 판정표에 반영했다. AP-07 문구 정정은 완료했다. AP-01~06은 원문·조항별 전수 확인이 남아 있다.

[독립 검토 및 근거](PLAN-01-CODEX-REVIEW-SUPPLEMENT-2026-12-04.md)

## 2026-12-04 잔여 추적성 재대조 결과

현재 단계 PLAN-01, 종료 판정 OPEN.

- 808개 후보 전부의 행을 생성하고 기존 AC 문서 9개와 재대조했다. 직접 ID 행 736개를 확인했으며 처분별 집계는 직접 행 검토 735, 그룹/언급 16, 개별 AC 연결 미확정 54, v1 제외 2, 번호 공백 1이다. 연결은 후보 근거이며 의미 승인 또는 시험 통과를 뜻하지 않는다.
- 원문 미연결 237개 중 45개 문서 URL을 회수해 인벤토리에 반영했다. 전체 1,392개 중 문서 위치 연결 1,200개, 미연결 192개다. 192개를 ID·유형별로 기록했다.
- 범위 검토 42개를 재처리했다. REPORT 현행 원문에서 RPT26개의 v1 제외/v2 Proposed를 직접 확인했다. EXP-CUR10/QUIRK6은 기준선에 따라 전용 상세 v2, v1 필수 데이터 참조 유지로 기록했다.
- 대체24/제외2 전부의 역사행을 재검사표에 보존했다. Vector, GIF, TXT/JSON, Build 책임, 관계 자동 생성 등의 변경과 유지 조건을 명시했다. 나머지 복합 조건의 개별 AC 의미 대조는 OPEN이다.
- 기술 검증 참조가 없는 행은 적용성 검토 대기다. 실제 실행 상태 NOT_RUN. 조항별 의미 전수 검토, 미연결 원문192개, 개별 AC54개와 TV 적용성 검토가 PLAN-01 종료 전 남아 있다.

[808개 후보 AC·TV 표](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/docs/plan-01-traceability/docs/architecture/PLAN-01-808-AC-TV-RECONCILIATION.md)
[원문 및 범위 처분표](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/docs/plan-01-traceability/docs/architecture/PLAN-01-SOURCE-SCOPE-RECONCILIATION.md)
[대체·제외 26행 재검사](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/docs/plan-01-traceability/docs/architecture/PLAN-01-SUPERSESSION-RECHECK.md)

## 유효 보완 및 종료 근거

2026-12-04 PLAN01-AMD-20261204-01 적용. 위 표의 문서 처분과 기술 게이트를 구별한다. 기술 실행은 NOT_RUN이며 구현·출력 수락 전에 해당 책임에서 증거를 수집한다. 역사 OPEN/부분 완료 집계는 당시 기록이다. 현재 범위·원문·AC·TV 및 고유 추적 단위는 [최신 종료 근거](PLAN-01-REMEDIATION-EXIT-EVIDENCE.md), [1424/808/33/503 고정 검사집합](PLAN-01-SEMANTIC-CONTRACT-BASELINE.md)을 참조한다.

| AP | 문서 보완 근거 |
|---|---|
| AP-01 | VIEW 161행 문서상 Confirmed 근거로 정규화; 비요구17행 개별 대화 승인으로 집계 제외 |
| AP-02 | 직접 대화/문서/위임 범위 분리; HERO-P019 정확 파일명 근거 수정, 192개 출처 계보 |
| AP-03 | Draft 문서의 승인 조항/후보/기술 상태 보존; 새 개정 추적 ID로 변경사유 기록 |
| AP-04 | SET01/02 직접 승인 기록, SET03~10 위임, 목록 D01~13 범위 구분 |
| AP-05 | 그룹7 공동 조건 AC 및 실제 Viewer33개 개별 조항 역연결 |
| AP-06 | PLAN01-AMD-20261204-01, 원문+종류 식별, 문서별 변경 커밋/사유·영향 및 최신 결과표 |
| AP-07 | HERO-P133/SETTING-P028 SET10 위임 범위 및 게임 직접 GIF/자동Spine 제외 통일 |

## PLAN01-GOAL-FLOW-20261204-01 — 최신 종료 검토 기준

사용자의 로드맵 4대 목표 중심 재구성 요청을 적용한다. 현재 상태 IN_PROGRESS_GOAL_FLOW_REVIEW. 기존 문서/ID 정합성 검토는 아래 이력과 상세 근거로 유지한다.

최신 상위 검토는 [목표·작업 흐름 계획](PLAN-01-GOAL-FLOW-TRACEABILITY.md)과 [요구사항 역색인](PLAN-01-GOAL-REQUIREMENT-INDEX.md)이다. 네 목표의 25단계, 공통 지원8개, 목표별 CASE4개, 설계 영향 위험7개 및 GF-EXIT-01~06을 검토한다. 문서 연결 완료를 제품 흐름 실행 통과나 위험 실증 완료로 판정하지 않는다.

기존 후보808개 중 활성 연결805개는 목표와 작업 단계 또는 공통 지원으로 귀속하고 v1제외2개·번호공백1개는 처분을 보존한다. 실제 Viewer33조항 및 추가 공통/비기능/시나리오55개도 연결한다. 이 수들은 겹치는 참조 집합이므로 기능 수로 합산하지 않는다.

현재 문서 재구성 및 정적 연결 검사는 완료했다. 핵심 위험의 실증/보류 처분 및 목표별 통합 시나리오 검토는 남아 있다. GF-EXIT-04/05/06에 따라 PLAN-01 종료 판단을 재평가한다. 현재 작업 단계는 PLAN-01이다.


## 변경 검토의 시작점

새 누락/충돌/GAP은 영향 목표·작업 단계·요구사항·AC·위험ID를 함께 기록한다. 기존 GAP/기술 게이트의 개별 조건은 해당 상세 문서에서 갱신한다. 목표별 진행 상태는 상위 계획에서 검토한다.

## PLAN01-CLOSE-20261204 — 완료

2026-12-04 사용자 지시 ‘특별한 사항 없으면 plan-01은 완료로 기록하자’를 근거로 PLAN-01 요구사항 추적성·목표/작업 흐름 문서 단계를 완료했다. 4대 목표·25단계·공통 지원·기존 요구사항/AC·TV의 연결 및 문서상 위험 처분을 검토했다.

기술 위험7개는 [완료 기록](PLAN-01-CLOSURE-RECORD-2026-12-04.md)의 담당·후속 단계·검증 전 차단 조건으로 관리한다. 제품 실행·게임 실증의 현재 상태는 NOT_RUN 또는 기존 부분 정적 확인이다. PLAN-02 미착수.

[완료 기록](PLAN-01-CLOSURE-RECORD-2026-12-04.md) · [상위 목표·흐름 계획](PLAN-01-GOAL-FLOW-TRACEABILITY.md) · [목표별 요구사항 역색인](PLAN-01-GOAL-REQUIREMENT-INDEX.md)


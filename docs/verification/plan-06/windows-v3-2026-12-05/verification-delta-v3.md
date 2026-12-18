# PLAN-06 3차 변경분

기존 원본 239개 PASS12/PARTIAL11/BLOCKED216 및 v2 신규45개 PASS34/PARTIAL3/BLOCKED8은 보존한다. 전체284개 재실행은 하지 않았다. 이번 판정은 별도 overlay이며 원본 파일을 수정하지 않는다.

## 기존 판정 변경

| 사례 | 이전 | 이번 재평가 | 이유 |
| --- | --- | --- | --- |
| U-13.01 | PASS | BLOCKED | 역사적 관측은 411 집계만 있고 파일별 검사 결과 누락; 신규 V3-RT01과 구분 |
| U-21.04 | BLOCKED | PARTIAL | 27개 실제 LOC/LOC2 무변경 byte-copy SHA256 동등 실측; compiler/선택 수정/game 표시 미실행 |

U-13.01은 과거 관측의 파일별 완전성 판정이다. U-16.01은 원본 asset probe/완료 stdout/빈 stderr/기존 실행 기록 exit0의 지문을 검증해 기존 PASS를 유지했다. 이번 새 측정은 V3-RT01/V3-QT01에 별도 기록하여 과거 로그를 만들어 넣지 않았다. U-21.04의 PARTIAL은 무변경 복사만 의미한다. 역사적 U-28.01의 진단 PASS는 안전 교체/복구/제품 Export PASS를 뜻하지 않는다.

## 신규 실행

신규 사례 11개: {"PARTIAL":5,"PASS":6}. 생성기 시험 57/57 탐지, 정상 대조군12/12. 새 사례는 new-cases-v3.json, 변경2개는 changed-cases-v3.json에서 바로 확인한다.

6개 영역의 상태는 verification-results-v3.json의 domains에 있다. 69개 차단 조건과 V2-B01~08은 blocker-register-v3.json에 분리했다. 7개 위험 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료, 쓰기/Export 게이트 유지.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

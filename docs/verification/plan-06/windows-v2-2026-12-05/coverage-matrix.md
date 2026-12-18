# PLAN-06 TV/AC 추적성

정의는 references/에 저장한 Notion 조회본과 대조했다. 설계 문서의 후보 AC 및 제품 NOT_RUN 상태를 유지한다. 아래 연결은 축소 독립 증거이며 AC 전체 수락이 아니다.

| ID | 원문 정의 요지 | 신규 연결 | 제품 상태 |
| --- | --- | --- | --- |
| TX01 | 정상 commit | V2-TX01, V2-WR02 | NOT_RUN |
| TX02 | stale | V2-AP01 | NOT_RUN |
| TX03 | 단계별 종료 | V2-TX01, V2-TX03, V2-WR02 | NOT_RUN |
| TX04 | disk/permission | V2-TX02, V2-WIN02 | NOT_RUN |
| TX05 | 복수 프로세스 | V2-TX04 | NOT_RUN |
| TX06 | reader lease | V2-TX05, V2-WR01 | NOT_RUN |
| TX07 | index 실패 | V2-TX06 | NOT_RUN |
| REC01 | 주기 | V2-REC02, V2-REC01 | NOT_RUN |
| REC02 | dirty | V2-REC02, V2-REC01 | NOT_RUN |
| REC03 | retention | V2-REC02, V2-REC01 | NOT_RUN |
| REC04 | restore | V2-REC02, V2-REC01 | NOT_RUN |
| REC05 | 강제 종료 | V2-TX03 | NOT_RUN |
| REC06 | 멱등 | V2-TX01, V2-WR02 | NOT_RUN |
| REC07 | 초안 삭제 승인 | V2-REC02, V2-REC01 | NOT_RUN |
| VAL01 | 안전 차단 | V2-VAL01, V2-WIN04, V2-VAL02 | NOT_RUN |
| VAL02 | 문법 | V2-SV03, V2-LOC03 | NOT_RUN |
| VAL03 | 참조 모호 | V2-ID02, V2-PK02 | NOT_RUN |
| VAL04 | unknown | V2-VAL01, V2-VAL02 | NOT_RUN |
| VAL05 | stale | V2-AP01, V2-LOC02, V2-VAL02 | NOT_RUN |
| VAL06 | draft 분리 | V2-VAL01, V2-REC02 | NOT_RUN |
| VAL07 | export 차단 | V2-VAL01, V2-PK02, V2-VAL02 | NOT_RUN |
| CHG01 | raw 보존 | V2-LOC02 | NOT_RUN |
| CHG02 | stale 거부 | V2-AP01 | NOT_RUN |
| CHG03 | 저장 중 추가 변경 | V2-REC02, V2-REC01 | NOT_RUN |
| CHG04 | autosave dirty | V2-REC02, V2-REC01 | NOT_RUN |
| CHG05 | 원본 변경/누락 | 신규 시험 없음 | NOT_RUN |
| CHG06 | 가상 build 불변 | V2-VAL01 | NOT_RUN |
| WM01 | ID/출처 | V2-ID01, V2-ID03 | NOT_RUN |
| WM02 | 기존 선택 | 신규 시험 없음 | NOT_RUN |
| WM03 | 등록 중복 없음 | V2-ID04 | NOT_RUN |
| WM04 | 삭제 격리 | 신규 시험 없음 | NOT_RUN |
| WM05 | 이동 실패 보존 | 신규 시험 없음 | NOT_RUN |
| WM06 | reset 불변 | 신규 시험 없음 | NOT_RUN |
| SAFE-AC01 | 원본/Save 해시 불변 | V2-LOC01, V2-PK01 | NOT_RUN |
| SAFE-AC02 | 중첩/링크/traversal 거부 | V2-WIN01, V2-WIN03, V2-WIN04, V2-WIN05 | NOT_RUN |
| SAFE-AC03 | 승인 없는 덮어쓰기 거부 | V2-AP01, V2-AP02 | NOT_RUN |
| SAFE-AC04 | stale revision 거부 | V2-AP01 | NOT_RUN |
| SAFE-AC05 | 단계별 실패/강제 종료 복구 | V2-TX01, V2-TX03, V2-PK03 | NOT_RUN |
| SAFE-AC06 | 용량/권한 오류 정상본 보호 | V2-TX02, V2-WIN02, V2-PK03 | NOT_RUN |
| SAFE-AC07 | index 실패 복구 | V2-TX06 | NOT_RUN |
| SAFE-AC08 | export 필수 규칙 차단 | V2-VAL01, V2-PK02, V2-PK04 | NOT_RUN |
| SAFE-AC09 | MCP 권한 우회 거부 | 신규 시험 없음 | NOT_RUN |
| SAFE-AC10 | 가상 build 불변 | V2-VAL01 | NOT_RUN |
| TV-W01 | 원본 hash 불변, 보호 경로 | V2-WIN01, V2-WIN04 | NOT_RUN |
| TV-W02 | link/junction/hardlink/race/예약명/경로 이탈 거부 | V2-WIN03, V2-WIN05, V2-WIN01, V2-WIN04 | NOT_RUN |
| TV-W03 | 프로젝트 ID/원본 연결 | V2-ID01, V2-ID03 | NOT_RUN |
| TV-W04 | acquisition/skip/부분 실패 | V2-ID04 | NOT_RUN |
| TV-W05 | stale 거부 | V2-AP01 | NOT_RUN |
| TV-W06 | 다중 파일 snapshot 일관성 | V2-TX01 | NOT_RUN |
| TV-W07 | 각 journal/pointer 단계 강제 종료 | V2-TX03 | NOT_RUN |
| TV-W08 | disk full/권한/lock 실패 정상본 유지 | V2-TX02, V2-WIN02 | NOT_RUN |
| TV-W09 | 복수 프로세스 writer, reader lease | V2-TX04, V2-TX05, V2-WR01 | NOT_RUN |
| TV-W10 | autosave dirty | V2-REC02 | NOT_RUN |
| TV-W11 | retention/restore | V2-REC02 | NOT_RUN |
| TV-W12 | 멱등 recovery | V2-TX01, V2-WR02 | NOT_RUN |
| TV-W13 | commit 후 index 실패 stale/rebuild | V2-TX06 | NOT_RUN |
| TV-W14 | 필수 검증 차단 | V2-VAL01 | NOT_RUN |
| TV-W15 | 승인 revision/fingerprint 재사용 거부 | V2-AP01, V2-AP02 | NOT_RUN |
| TV-W16 | 파일 수/대형 리소스/시간/메모리/디스크/GUI 응답 측정 | V2-RT02 | NOT_RUN |
| COM-AC05 | 원본 쓰기/경로 이탈 요청 → 거부 및 원본 해시 불변 | V2-WIN04 | NOT_RUN |
| COM-AC06 | Drop 충돌/부분 실패 → 기존 파일 보존, 항목별 결과, 정상본 보호 | V2-ID04 | NOT_RUN |
| COM-AC07 | 오래된 revision/중복 승인 → 충돌 거부, 중복 적용 없음 | V2-AP01, V2-AP02 | NOT_RUN |
| COM-AC08 | 필수 검증 실패/미승인 Export → 출력 차단 | V2-VAL01, V2-VAL02 | NOT_RUN |
| COM-AC12 | 누락/파싱 실패/미지원 → 별도 상태, 가짜 값 없음 | V2-SV02, V2-LOC03, V2-SV01, V2-SV03 | NOT_RUN |

## 기존 그룹별 연결 보존

| 그룹 | 기존 TV/AC/요구사항 원문 | 그룹 판정 |
| --- | --- | --- |
| U-01 | COMMON / 환경 및 입력 | PARTIAL |
| U-02 | IDENTITY / ID-A/B/C/E, TV-D04, ID-AC01~07, W03 | BLOCKED |
| U-03 | IDENTITY / ID-D, TV-D04 | BLOCKED |
| U-04 | WRITE/PACKAGE / W01/02, SAFE-AC01/02, HS-20 | BLOCKED |
| U-05 | WRITE/IDENTITY / W03/04, ID-F 일부 | BLOCKED |
| U-06 | WRITE/PACKAGE / W05/15, ID-F, MB-16/20, SAFE-AC03/04/09 | BLOCKED |
| U-07 | WRITE / W06/07/12, SAFE-AC05 | PARTIAL |
| U-08 | WRITE/PACKAGE / W08, SAFE-AC06, HS-20 | PARTIAL |
| U-09 | WRITE / W09 | PARTIAL |
| U-10 | WRITE / W10/11/12 | BLOCKED |
| U-11 | WRITE / W13, SAFE-AC07 | BLOCKED |
| U-12 | WRITE/PACKAGE / W14/15/16, SAFE-AC08/09/10, MB-15/16/20 | PARTIAL |
| U-13 | RUNTIME / RT-01, TV-D08, HS-TV-10 | PARTIAL |
| U-14 | RUNTIME / RT-02/03, HS-TV-13~16 | PARTIAL |
| U-15 | RUNTIME / RT-04, RES-AC08, HS-TV-12~19, REQ-HERO-050~052/060~061 | BLOCKED |
| U-16 | RUNTIME / RT-05, HS-TV-20 | PARTIAL |
| U-17 | SAVE / SV-01, TV-D09/TV-H07, HV-TECH-008 | BLOCKED |
| U-18 | SAVE / SV-02 | BLOCKED |
| U-19 | SAVE / SV-03, HL-007/D-04 | BLOCKED |
| U-20 | SAVE / SV-04 | BLOCKED |
| U-21 | LOC2 / TV-D06, TV-H06, LDB-AC01~05, LOC-005/010/018~020 | PARTIAL |
| U-22 | LOC2 / LDB-AC01/02/03/06/07/08, LOC-009/011/013 | PARTIAL |
| U-23 | LOC2/PACKAGE / TV-D06, LOC-010, P1-TV-PACKAGE | BLOCKED |
| U-24 | LOADORDER / MOD-003~005, AC-G12, P1-TV-GAME | BLOCKED |
| U-25 | LOADORDER / MINT-005/006(V2 후보), AC-G12 | BLOCKED |
| U-26 | PACKAGE/LOADORDER / MB-02/10/12, HS-TV-44/57, P1-TV-PACKAGE | PARTIAL |
| U-27 | PACKAGE / MB-02/05/07/10/15, HS-TV-43, SAFE-AC08 | BLOCKED |
| U-28 | PACKAGE / MB-16/20, SAFE-AC01~08, HS-20 | PARTIAL |
| U-29 | PACKAGE / HS-TV-60, P1-TV-PACKAGE, MB-16 | BLOCKED |

## 누락 및 해석 한계

WORKS01~08 개별 정의는 미확인으로 남기고 추정하지 않았다. CHG05 원본 변경/누락 서비스, WM02 기존 선택, WM04 삭제 격리, WM05 이동 실패, WM06 reset, SAFE-AC09 MCP 우회는 신규 제품 효과 증거가 없다. TV-W16은 기존 I/O 측정만 있고 QWebEngine 반복 자원 측정은 미확보다.

SAFE-AC01의 실제 Save 해시 불변은 주장하지 않는다. TV-W07의 외부 kill은 staging 한 지점이며 6개 os._exit checkpoint 및 실제 전원 장애와 구분한다. TX01의 전체 제품 commit/내구성 수락은 미실행이다. VAL02는 합성 envelope/LOC2 경계만, VAL03은 후보 모호성만 검증했다. WM03은 acquisition operation 중복 miniature만 검증했으며 실제 registry 서비스는 없다.

정확한 출처 및 개별 연결은 traceability.json의 source 필드와 references/{source}.json을 참조한다. TV-W01~04/10~12/14~15의 세부 표현은 PLAN-06-09의 묶음 정의를 풀어 표시했으며 새 규칙을 발급하지 않았다.


## 후속 게시 안내

사용자 요청에 따른 비식별 게시 사본이다. 본문의 GitHub/Notion 변경 없음은 기술 검증 당시 상태이며 이번 후속 게시를 포함하지 않는다. 계정·절대 경로 및 Workshop 루트명은 치환했고 원본은 로컬과 기존 고정 commit에 유지했다. 대용량 JSON은 동명 entry JSON의 parts를 순서대로 연결해서 읽는다. 원본 SHA256와 게시본 SHA256는 구분하며 publication-index.json과 게시본 evidence-sha256.txt를 참조한다. references/ Notion 전체 스냅샷 및 binary fixture DB는 로컬에만 보존하며 source-catalog.json의 Notion URL과 독립 스크립트로 확인한다.

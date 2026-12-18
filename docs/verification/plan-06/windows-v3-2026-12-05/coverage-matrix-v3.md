# PLAN-06 3차 추적성

69개 지정 사례의 독립 시험과 제품 AC 선행조건은 blocker-register-v3.json에 개별 분리했다. 준비 완료는 PASS가 아니다.

| 사례 | 독립 상태 | 실제 선행조건 | 제품 AC |
| --- | --- | --- | --- |
| U-08.03 | ENVIRONMENT_REQUIRED | 이미 승인된 폐기 가능 격리 디렉터리/일반 사용자 ACL 실패 재현 환경 | NOT_RUN; 관련 W08, SAFE-AC06, HS-20 |
| U-08.04 | ENVIRONMENT_REQUIRED | 이미 구성된 제한 NTFS 시험 볼륨과 충분한 host 여유 공간 | NOT_RUN; 관련 W08, SAFE-AC06, HS-20 |
| U-08.05 | EXECUTED_PARTIAL | V3-W03 응답 유실/receipt 조회/재시도 모델 완료; 실제 OS 장애와 분리 | NOT_RUN; 관련 W08, SAFE-AC06, HS-20 |
| U-08.06 | READY_MODEL | V2-TX02 오류 주입 및 V3-W03 재사용; 별도 백업/dirty/불명 RO 상태 모델 | NOT_RUN; 관련 W08, SAFE-AC06, HS-20 |
| U-08.07 | READY_MODEL | V2-TX02 오류 주입 및 V3-W03 재사용; 별도 백업/dirty/불명 RO 상태 모델 | NOT_RUN; 관련 W08, SAFE-AC06, HS-20 |
| U-13.02 | INPUT_RIGHTS_REQUIRED | 버전별 실제 .skel/.atlas/texture 표본, 고정 Runtime commit, 해당 이용 권리 | NOT_RUN; 관련 RT-01, TV-D08, TV-10 |
| U-13.03 | INPUT_RIGHTS_REQUIRED | 버전별 실제 .skel/.atlas/texture 표본, 고정 Runtime commit, 해당 이용 권리 | NOT_RUN; 관련 RT-01, TV-D08, TV-10 |
| U-13.04 | INPUT_RIGHTS_REQUIRED | 버전별 실제 .skel/.atlas/texture 표본, 고정 Runtime commit, 해당 이용 권리 | NOT_RUN; 관련 RT-01, TV-D08, TV-10 |
| U-17.01 | INPUT_REQUIRED | 사용자 지정·승인 테스트 Save 복사본과 실제 문맥; 화면 대조가 필요한 부분만 별도 게임 실행 | NOT_RUN; 관련 SV-01, TV-D09, TV-H07, TECH-008 |
| U-17.02 | INPUT_REQUIRED | 사용자 지정·승인 테스트 Save 복사본과 실제 문맥; 화면 대조가 필요한 부분만 별도 게임 실행 | NOT_RUN; 관련 SV-01, TV-D09, TV-H07, TECH-008 |
| U-17.03 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-01, TV-D09, TV-H07, TECH-008 |
| U-17.04 | RIGHTS_REQUIRED | 실제 DSON decoder 선택 및 라이선스/독립 구현 범위 확인 | NOT_RUN; 관련 SV-01, TV-D09, TV-H07, TECH-008 |
| U-18.01 | INPUT_REQUIRED | 사용자 지정·승인 테스트 Save 복사본과 실제 문맥; 화면 대조가 필요한 부분만 별도 게임 실행 | NOT_RUN; 관련 SV-02 |
| U-18.02 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-02 |
| U-18.03 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-02 |
| U-19.01 | INPUT_REQUIRED | 사용자 지정·승인 테스트 Save 복사본과 실제 문맥; 화면 대조가 필요한 부분만 별도 게임 실행 | NOT_RUN; 관련 SV-03, HL-007, D-04 |
| U-19.02 | INPUT_REQUIRED | 사용자 지정·승인 테스트 Save 복사본과 실제 문맥; 화면 대조가 필요한 부분만 별도 게임 실행 | NOT_RUN; 관련 SV-03, HL-007, D-04 |
| U-19.03 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-03, HL-007, D-04 |
| U-19.04 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-03, HL-007, D-04 |
| U-20.01 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-04 |
| U-20.02 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-04 |
| U-20.03 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-04 |
| U-20.04 | MODEL_EVIDENCE_REUSED | V2-SV01~03 모델 증거 재사용; 실제 판정에는 지정 테스트 Save 복사본/구조 의미 필요 | NOT_RUN; 관련 SV-04 |
| U-23.01 | TOOL_AND_APPROVAL_REQUIRED | 누락된 공식 compiler 실행 파일/버전/의존성, 복사본만 쓰는 입력·출력 계약 | NOT_RUN; 관련 LOC2, TV-D06, LOC-010, P1 |
| U-23.02 | SEMANTICS_AND_APPROVAL_REQUIRED | no-op/선택 수정 왕복을 위한 compiler와 hash/flags/control/raw 보존 의미 | NOT_RUN; 관련 LOC2, TV-D06, LOC-010, P1 |
| U-23.03 | GAME_APPROVAL_REQUIRED | 검증된 출력과 승인된 격리 게임 프로필/표시 대조 | NOT_RUN; 관련 LOC2, TV-D06, LOC-010, P1 |
| U-23.04 | SEMANTICS_AND_APPROVAL_REQUIRED | no-op/선택 수정 왕복을 위한 compiler와 hash/flags/control/raw 보존 의미 | NOT_RUN; 관련 LOC2, TV-D06, LOC-010, P1 |
| U-24.01 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.02 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.03 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.04 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.05 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.06 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.07 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.08 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.09 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.10 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.11 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.12 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.13 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.14 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.15 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.16 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.17 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.18 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.19 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.20 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.21 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.22 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.23 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.24 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.25 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.26 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.27 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.28 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.29 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.30 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.31 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.32 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.33 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.34 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-24.35 | GAME_APPROVAL_REQUIRED | game-ab-plan-v3.json의 유형별 대표 fixture, 동일 build/DLC/언어, 새 프로필과 5 대조군 | NOT_RUN; 관련 MOD-003~005, G12, P1 |
| U-25.01 | PROFILE_AND_APPROVAL_REQUIRED | 사용자 지정 공식 매니저 프로필 복사본 및 저장 형식; 프로필 자동 탐색 금지 | NOT_RUN; 관련 MINT-005, V2, G12 |
| U-25.02 | PROFILE_AND_APPROVAL_REQUIRED | 사용자 지정 공식 매니저 프로필 복사본 및 저장 형식; 프로필 자동 탐색 금지 | NOT_RUN; 관련 MINT-005, V2, G12 |
| U-25.03 | STATIC_PARTIAL | V2 정적 후보/계획 재사용; 실제 활성/순서/winner 대조에는 지정된 프로필 복사본 | NOT_RUN; 관련 MINT-005, V2, G12 |
| U-29.01 | FIXTURE_PREPARED | 최소 합성 패키지 계획 준비; 공식 schema/필수 리소스 확인 후 격리 폴더 파일 생성 가능 | NOT_RUN; 관련 TV-60, P1, MB-16 |
| U-29.02 | GAME_APPROVAL_REQUIRED | 공식 매니저 인식→사용자 수동 활성화→게임 적용 단계별 격리 환경 | NOT_RUN; 관련 TV-60, P1, MB-16 |
| U-29.03 | GAME_APPROVAL_REQUIRED | 공식 매니저 인식→사용자 수동 활성화→게임 적용 단계별 격리 환경 | NOT_RUN; 관련 TV-60, P1, MB-16 |
| U-29.04 | GAME_APPROVAL_REQUIRED | 공식 매니저 인식→사용자 수동 활성화→게임 적용 단계별 격리 환경 | NOT_RUN; 관련 TV-60, P1, MB-16 |

## V2-B01~08 부모 및 관련 TV/AC

| 차단 ID | 부모 사례 | 관련 계약 |
| --- | --- | --- |
| V2-B01 | U-04.10, U-04.11, U-04.13 | TV-W02, SAFE-AC02 |
| V2-B02 | U-08.03, U-08.04 | TV-W08, SAFE-AC06, HS-20 |
| V2-B03 | U-13.02, U-13.03, U-13.04 | TV-D08, RES-AC08 |
| V2-B04 | U-17.01, U-18.01, U-19.01, U-20.01 | TV-D09, TV-H07, HL-007 |
| V2-B05 | U-23.01, U-23.02, U-23.03, U-23.04 | TV-D06, LDB-AC01~08, LOC-010 |
| V2-B06 | U-24.01, U-25.01 | AC-G12, P1-TV-GAME, MOD-003~005 |
| V2-B07 | U-29.01, U-29.02, U-29.03, U-29.04 | HS-TV-60, P1-TV-PACKAGE, MB-16 |
| V2-B08 | U-06.01, U-06.10, U-12.01 | TV-W15, COM-AC07, COM-AC08, SAFE-AC09 |

## TV-W16 분리

Snapshot 성능: 기존 U-12 / V2 I/O 관측 재사용. 파일 수·시간·메모리·디스크·GUI 응답 기준은 별도이며 수락 기준 미확정. QWebEngine host/renderer/GPU 자원: U-16 / RT-05 / HS-TV-20으로 분리. 일반 데스크톱 실행 전 NOT_RUN이며 Snapshot 성능 증거로 대체하지 않는다.

## WORKS01~08

PLAN-04-08 현재 원문을 조회했다. 8개 ID 묶음과 8개 주제의 요약은 있지만 ID별 명시적 정의는 확보하지 못했다. 나열 순서로 추정 매핑하지 않는다. 관련 원문 references/plan0408-current.json.

## 제품/기술 판정 경계

SAFE-AC01~10, TV-W01~16, TV-D08/09, TV-H07, RES-AC08, LDB-AC01~08, AC-G12, P1-TV-GAME/PACKAGE는 관련 계약 연결이다. 모든 제품 AC/TV NOT_RUN 유지. 기존 모델의 부분 근거는 독립 시험의 범위만 나타낸다.

## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

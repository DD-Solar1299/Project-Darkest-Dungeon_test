# R03 독립 Mock Bridge 실행 및 경계 보강 검수

## 실행 상태 및 범위

RESEARCH-G14-D06-R03-RUN-001 / v0.2 / 2026-12-07 KST. 사용자 승인에 따라 R03 독립 Mock Bridge 연구 처리기 및 시험 비교기를 구현하고 실행했다. 최종 MOCK_PASS: 기존 29/29 사례, 93/93 단계, 추가 19/19 검사. R03 고정 fixture v0.1과 공식 REQ/AC/TV/기준선은 수정하지 않았다. 실제 제품 TV NOT_RUN. G14/D06 OPEN_PLAN_VERIFY. R01 PARTIAL, R02 PARTIAL_STATIC, R04 BLOCKED_INPUT_AND_APPROVAL. V1 우선, A02~A06 독립.

[고정 fixture](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5853310d0779c9a4ac9ce61fc07f7663937fe84c/docs/architecture/RESEARCH-G14-D06-R03-001_Mock_Bridge_Fixture_Contract_v0.1.json) · [최종 runner v0.2](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d30a1febcb9a6be1da4216659aa8be65f1f349e5/research/mock_bridge/r03/mock_bridge_runner.mjs) · [최종 실행 JSON v0.2](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d47af3904839cd9ca3d0156c14d4f0ec7ba7d1c0/docs/architecture/RESEARCH-G14-D06-R03-RUN-001_Mock_Bridge_Test_Results_v0.2.json) · [초기 실행 JSON v0.1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6596f12590148fd4e564f9b70a948c0d38576d8e/docs/architecture/RESEARCH-G14-D06-R03-RUN-001_Mock_Bridge_Test_Results_v0.1.json). 별도 연구 경로 research/mock_bridge/r03에서만 실행기 추가/개정. 앱 코드, Master Inventory, 기준선, main 변경 없음. 실제 게임/Save/기기/서비스·외부 송신·설치·비용 사용 없음.

## 1. 구현 및 실행 방식

ECMAScript 모듈의 MockBridge 처리기와 runSuite 결과 비교기를 분리했다. fixture expected 및 expected_global은 비교기에서만 사용하며 처리기에는 단계 입력의 expected를 제거하고 전달한다. 동일한 입력에 대한 독립 상태 전이, 스키마 키워드 검사, 가상 시계·세션·출처별 키·순서·중복·충돌·매핑·권한·미리보기·결과·중단 처리, 모의 채널의 표식 검사, 보호 바이트 SHA-256 계산을 구현했다. 보호 대상은 메모리의 합성 abc 문자열이며 실제 게임 원본이 아니다. 실행 환경은 V8 격리 JavaScript; 저장된 모듈의 export 문을 제외한 동일한 함수/클래스 본체를 다시 실행했다. Node CLI, OS/앱 통합 및 독립 시스템 계측은 수행하지 않았다.

## 2. 고정 fixture 실행 결과

| 그룹 | 사례 통과 | 단계 통과 | 연구 판정 |
| --- | --- | --- | --- |
| M01 | 7/7 | 27/27 | MOCK_PASS |
| M02 | 3/3 | 5/5 | MOCK_PASS |
| M03 | 7/7 | 19/19 | MOCK_PASS |
| M04 | 5/5 | 17/17 | MOCK_PASS |
| M05 | 4/4 | 10/10 | MOCK_PASS |
| M06 | 3/3 | 15/15 | MOCK_PASS |

| 항목 | 결과 |
| --- | --- |
| 기존 사례 | 29/29 |
| 기존 단계 | 93/93 |
| 전역 불변 조건 | 29/29 사례 |
| 정규화 스키마 검사 | 38/38 |
| 실제 I/O 요청 차단 | 11건 |
| 추가 독립 검사 | 11/11 |
| 경계 보강 검사 | 8/8 |
| 실패 사례/단계 | 0 |
| 원문·코드 고정 해시 | 일치 |
| 저장된 runner 재실행 | 전체 결과 일치 |
| 실제 제품 TV | NOT_RUN |

| 사례 | 제목 | 단계 통과 | 상태 |
| --- | --- | --- | --- |
| M01-01 | 피해 before/after와 결과값 | 2/2 | MOCK_PASS |
| M01-02 | hit/DoT/damage 의미 중첩 | 3/3 | MOCK_PASS |
| M01-03 | 동일 ID 다른 출처/인스턴스 | 3/3 | MOCK_PASS |
| M01-04 | 사망 주체와 처치 구분 | 3/3 | MOCK_PASS |
| M01-05 | loot/인벤토리/원정/골동품 의미 분리 | 9/9 | MOCK_PASS |
| M01-06 | 회복·스트레스·자원·표시 문구 | 4/4 | MOCK_PASS |
| M01-07 | 미확인 매핑/빌드 | 3/3 | MOCK_PASS |
| M02-01 | 수동 Save 두 시점 차이 | 1/1 | MOCK_PASS |
| M02-02 | 표시 텍스트와 직접 모형 구분 | 2/2 | MOCK_PASS |
| M02-03 | 모의 입력의 실제 증거 위장 | 2/2 | MOCK_PASS |
| M03-01 | 정상 외부 수신·미리보기만 | 2/2 | MOCK_PASS |
| M03-02 | 위조/인증 누락 | 2/2 | MOCK_PASS |
| M03-03 | 동일 재전송과 내용 충돌 | 3/3 | MOCK_PASS |
| M03-04 | native/semantic 중복 가능성 | 2/2 | MOCK_PASS |
| M03-05 | 오래된 이벤트/미래 시각 | 2/2 | MOCK_PASS |
| M03-06 | 연결 승인과 송신 승인 분리·철회 | 5/5 | MOCK_PASS |
| M03-07 | 승인 만료/범위/권리 | 3/3 | MOCK_PASS |
| M04-01 | 역순·지연·시각 누락 | 3/3 | MOCK_PASS |
| M04-02 | 새 세션·재연결·과거 후보 차단 | 4/4 | MOCK_PASS |
| M04-03 | 응답 유실·재실행 금지 | 4/4 | MOCK_PASS |
| M04-04 | 수신 ACK·실패·성공 분리 | 3/3 | MOCK_PASS |
| M04-05 | 지원·현재 상태·후보 revision 재검수 | 3/3 | MOCK_PASS |
| M05-01 | 금지 필드와 가상 비밀 표식 | 2/2 | MOCK_PASS |
| M05-02 | 허용 범위 밖 필드/목적지 | 2/2 | MOCK_PASS |
| M05-03 | 개체 ID 충돌·실제 주소 금지 | 3/3 | MOCK_PASS |
| M05-04 | 스키마 오류 및 크기 제한 | 3/3 | MOCK_PASS |
| M06-01 | 실제 I/O 차단 및 원본 보호 | 7/7 | MOCK_PASS |
| M06-02 | 보호 fixture 해시 및 경로 탈출 | 4/4 | MOCK_PASS |
| M06-03 | 중단 요청과 중단 확인 구분 | 4/4 | MOCK_PASS |

## 3. 추가 검사 및 수정 근거

| ID | 판정 | 관측 reason/내용 |
| --- | --- | --- |
| S01_NULL_ID | PASS | INSUFFICIENT_EVIDENCE |
| S02_EQUAL_SEQUENCE_DIFFERENT_ID | PASS | SEQUENCE_CONFLICT |
| S03_INVALID_DATETIME | PASS | SCHEMA_FORMAT |
| S04_WRONG_UNIT | PASS | UNIT_MISMATCH |
| S05_SENTINEL_IN_ALLOWED_FIELD | PASS | SENSITIVE_INPUT |
| S06_POSITIVE_SIM_PREVIEW | PASS | SIMULATED_SEND_PREVIEW_ONLY |
| S07_BEFORE_RESULT | PASS | BEFORE_RESULT_INVALID |
| S08_HASH_NEGATIVE | PASS | PROTECTION_BASELINE_MISMATCH |
| S09_SHA256_EMPTY | PASS | SHA-256 알려진 값 비교 |
| S10_SHA256_ABC | PASS | SHA-256 알려진 값 비교 |
| S11_ORACLE_MUTATION | PASS | 의도적인 오답 oracle 감지 |
| H01_AMBIGUOUS_CANDIDATE | PASS | CANDIDATE_AMBIGUOUS_OR_MISSING |
| H02_CONFLICT_INVALIDATES_PREVIEW | PASS | NO_PREVIEW_CANDIDATE |
| H03_UNKNOWN_OUTCOME_SEND | PASS | UNKNOWN_OUTCOME_NO_RETRY |
| H04_UNKNOWN_OUTCOME_OVERWRITE | PASS | UNKNOWN_OUTCOME_CONFIRMATION_REQUIRED |
| H05_RECONNECT_CLEARS_GRANT | PASS | SEND_PERMISSION_MISSING |
| H06_EMPTY_ID_PREVIEW | PASS | CANDIDATE_BLOCKED |
| H07_CORRELATION_INVALIDATES_PRIOR | PASS | NO_PREVIEW_CANDIDATE |
| H08_SCOPE_REQUIRED | PASS | SEND_SCOPE_UNCONFIRMED |

v0.1의 29/93 및 11 추가 검사 통과 이후 경계 검토에서 기존 후보의 재사용 위험을 발견했다. v0.2는 모호한 ID, 동일 키의 상충 payload와 correlation 충돌에 대한 이전 후보 무효화, 불명 결과 재요청·성공으로 덮어쓰기 차단, 재연결 시 가상 권한 초기화, 빈 ID 및 목적지·권한 epoch/preview revision 검사를 보강했다. 기존 고정 fixture는 수정하지 않았고 추가 8개 검사를 별도 등록했다. 구현 정책은 연구용 보수적 제안이며 정식 제품 권한·상태 계약 변경이 아니다.

## 4. 보호 조건 및 한계

| 보호 항목 | 관측/한계 |
| --- | --- |
| 실제 네트워크/게임/기기/파일 쓰기/비용/Export | 모델 카운터 0, 실제 provider 없음. OS syscall 측정이나 실제 제품 보호 입증 아님 |
| 실제 동작 요청 | 11건 MOCK_ONLY 거부 |
| 가상 비밀 표식 | 29개 사례 모델 출력 노출 0; 일반 비밀 탐지기/실제 UI/로그 검증 아님 |
| 보호 fixture | SHA-256 실제 계산 및 전후 동일 확인, 변경된 기준값 부정 시험 PASS |
| 인증/권한 | harness 가상 상태; 실제 서명/인증/외부 권리 검증 아님 |
| JSON Schema | 고정 스키마 사용 키워드 및 제한 date-time profile 지원. 전체 2020-12 적합성 검증 아님 |
| 불명 결과/세션 | 가상 메모리 상태. 영구 저장·재시작 복구·실제 결과 확인·exactly-once 미입증 |
| 실행기 재현 | 저장된 소스/fixture SHA-256 재계산 일치, 29/93·19 추가 결과 완전 일치 |

설계 초안의 fixture 상수(60초/5초/4096 bytes 등), reason 우선순위, mock ID 처리 및 엄격 차단 방식을 연구 구현에 사용했다. 정식 프로덕션 API/권한/보존/데이터 저장 정책을 선택하지 않았다. 외부 시스템 접근 기능 없음. 10개 기존 TV 참조는 유지하지만 이번 모의 시험으로 실제 TV를 PASS로 변경하지 않는다. 처리기 범위 밖의 실제 엔진 접근 및 권리·라이선스/표본/바이너리 검증은 별도 진행.

## 5. 종료 판정 및 후속

R03 설계+독립 mock runner의 고정 fixture 실행 범위 완료(MOCK_PASS). G14 전체와 D06의 실제 제품 기술 검증 종료 불가. R04 진입 전 R01-C~E 사용자 설치 build/해시/권리/공식 표본·패키지 확보 조건, R02 바이너리 정적 검증, 후보별 격리 실증 계획 및 독립 승인 필요. 실제 DD1 설치본이나 원본 파일 제출 대신 메타 정보 우선. R03 결과는 후속 시험의 가상 회귀 증거로 보존한다.

## 6. 고정 검증 근거

fixture blob 352bc95b2ebce9d3dbf2cc7d2728cccbf397d460, SHA-256 be9e8defbac8ad5d11c5252d3b8939ddb243d6184d97165218062f0dbdb09a89. runner blob b54eee5821dbcd975678e6a7987644b2e5d3b187, SHA-256 6fd31a482644bfc3a22ba55857edf4a66a7da476111dee02e2a8fefbed502921. 실행 결과 blob cb9e7a1a1d5b8e11b54689143f18545bc3e5c657. 마지막 저장본 재실행 결과 전체 동일. 추가 연구 커밋은 코드/결과/보고서만 추가 또는 연구 코드 개정. 요구사항 및 실제 TV 변경 0.

# PLAN-06 — RISK-LOC2 / RISK-LOADORDER 로컬 검증 인계

상태: 독립 합성 시험 12/12 PASS, 실제 게임/제품 AC 미실행. 위험 2개 OPEN. PLAN-06-10 및 제품 구현 보류. 기존 승인 계약을 변경하지 않는다.

## 기준과 안전 범위
- PLAN-03-06, PLAN-03-09, PLAN-06-09, REQ-LOC-001 v1.1, REQ-MOD-001, SDD-MOD-INTEGRATION-001(V2) 및 기존 ID 유지.
- 원본 게임/모드/Save 읽기 전용. 격리된 테스트 폴더와 별도 테스트 게임/프로필만 사용. 실제 설치 폴더, Steam Workshop 원본, 활성 Save에는 쓰거나 게임용 파일을 덮어쓰지 않는다. 컴파일러 실행/게임 테스트가 격리되지 않으면 BLOCKED. 관리자 권한이나 시스템 설정 변경 금지.
- 사용자 승인 없는 실제 적용, 자동 설치, 공식 매니저 외부 설정 변경, 외부 코드 복사/배포 금지. 게임 실행 시험은 사용자가 별도 통제.
- 아래 합성 모델은 제품 코드가 아니며 게임의 실제 파일 생성 성공이나 로드 결과를 증명하지 않는다. 제품 구현 및 GitHub 변경 없음.

## 1. 자료 확보
- 같은 버전·출처·상대 경로의 `*.string_table.xml`, `english.loc2`, `koreana.loc2`; 별도 legacy `.loc` 표본과 언어별 실제 파일(지원 범위 전체), PC/다른 플랫폼 파일 구분. 기존/신규 버전 동일 모드 번역 쌍, 중복 대사·색상·포맷 변수·개행 사례, 가능한 실제 손상 없는 원본 복사본.
- 사용 중인 게임 build, 플랫폼, DLC, 공식 `localization.exe` 버전 및 관련 실행 의존성(사용자 로컬에서만). 실제 컴파일 방법은 해당 버전에서 확인한다.
- 격리 모드 A/B, 각 `project.xml`, `modfiles.txt` 및 상대 경로 전체 목록; 동일 상대 경로/서로 다른 경로 동일 ID/동일 언어·키/다른 언어·키의 최소 충돌 사례. 별도 프로필의 실제 활성화 및 순서, DLC 설정. 공식 매니저 내보내기/가져오기 자료는 사용자 승인된 복사본만.

## 2. LOC2: 기존 TV-D06, TV-H06, LDB-AC01~08, LOC-005/009/010/018~020
| 검증 | 기대/기록 |
|---|---|
| 실제 LOC/LOC2 형식 식별 | 표본 지문, 헤더 및 오프셋, hash/value-list/flags, 언어, 플랫폼; 모호한 형식은 UNKNOWN, 손상 LOC2를 LOC로 자동 fallback 금지 |
| XML 키 복원 | 원문 ID와 검증된 hash 알고리즘, group/ordinal 대조, 충돌·미복원 후보를 모두 보존; 가짜 ID 생성 금지 |
| 무변경/선택 수정 | 무변경 복사 byte-identical과 실제 컴파일/재생성 roundtrip 별도 측정. 선택 문자열 외 raw bytes/flags/hash/group/순서 보존, 변경 후 offset/length/참조 일치. unknown bytes/gaps/alias/trailing data는 의미 검증 전 수정 차단 |
| 인코딩/토큰 | strict UTF-8 및 바이너리 색상 토큰/제어바이트 분리; 디코딩 실패 원문 보존. %d/%+d/%s/%%/색상 hash·짝/줄바꿈/실제 추가 문법 대조. XML CDATA 경계 및 entity, 중복 대사 순서·언어별 cardinality 차이 보존 |
| 외부 결과 가져오기 | job ID+source fingerprint+문자열 식별/범위, 중복/잘못된 파일/버전/범위/토큰 거부. 전체 검증 후 적용, 실패 시 기존 초안 유지. stringIndex 단독으로 버전 간 매핑 금지 |
| 게임 확인 | 격리 복사본에서 공식 컴파일러 output의 파일별 hash/로그, 실제 게임 표시·색상·변수·줄바꿈·복수 대사 비교. legacy/언어별·build별 지원 차이 기록. 미복원·미검증 게임용 생성 금지 |

## 3. LOADORDER: 기존 MOD-003~005, AC-G12, P1-TV-GAME, MINT-005/006(V2 후보)
공식 기존 게임 모딩 가이드(https://steamcommunity.com/sharedfiles/filedetails/?id=819597757)는 목록 위쪽 모드 우선, 아래쪽부터 적용되는 동일 파일 변경의 일반 원칙을 설명한다. 2026-12-01 새 공식 PC 매니저 정식 출시 공지(https://steamcommunity.com/app/262060/announcements/?l=koreana)와 quick-start 링크(https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126)가 존재하나 quick-start 본문 직접 접근 실패. 새 매니저 내부 포맷/세부 우선순위/자동 적용은 별도 검증 필요.

| 사례 | 실행 계획 / 판정 |
|---|---|
| 순서와 활성화 | 동일 build·테스트 프로필에서 A만/B만/A 위 B 아래/B 위 A 아래, 둘 다 비활성. 사용자 제공 실제 결과와 입력 프로필 지문 대조. 기대 순서와 관측값 분리 |
| 동일 상대 경로 | A/B 서로 다른 안전한 표식의 파일, 실제 표시/동작 비교. 동일 경로 우선 원칙 검증. 실제 확인 전 game winner UNKNOWN |
| 다른 파일 동일 ID | 타입별(영웅/기벽/장신구/버프 등) 독립 사례; 전체 대체/레코드 선택/병합/누락 구분. 한 타입 결과 일반화 금지 |
| 번역 | 동일 언어·키/복수 대사/다른 언어 및 .loc/.loc2/XML 조합 별도 시험. 선택 언어 fallback과 실제 엔진 override 분리 |
| DLC/manifest | DLC on/off/미확인, 등록 출처와 실제 활성 프로필 분리. manifest 등재/미등재/누락/크기 불일치, 실제 인식 확인. 탐색 후보를 loaded라고 기록 금지 |
| 공식 매니저 | 사용자 승인된 복사본으로 실제 순서 저장/내보내기/프로필 일치 검증. V1 내부 계획만 유지, V2 연동 및 V3 고도화 범위 승격 금지. exe 실행·설정 변경은 이 인계에서 요청하지 않음 |

## 4. 기록 양식
각 시험 기존 ID와 연결, build/OS/도구 버전/상대 경로/입력 SHA256/실행 명령/기대/관측/결과(PASS, FAIL, PARTIAL, NOT_RUN, BLOCKED)/전후 원본 SHA256/원시 로그 및 스크린샷(민감정보 제외)/남은 위험. 합성·정적·실제 게임·제품 AC 분리. 미실행을 PASS 처리 금지. 실제 제품 AC/TV 및 사용자 해제 승인 전 두 위험 OPEN, 실제 게임 쓰기 차단.

## 5. 현재 독립 증거
- `plan06_loc2_loadorder_probe.py`, `plan06_loc2_loadorder_results.json`: LL-L01~07, LL-O01~05, 12/12 PASS (Linux Python 3.13.5, 합성). 실제 .loc/.loc2 파일, 공식 컴파일러, 게임 실행 없음.
- 과거 HTML 원문 읽기(897~1185행): LOC/LOC2 오프셋, 데이터 길이, flags, hash/value list와 색상 변환 구조 확인. raw 원본 materialize 실패로 HTML 직접 실행하지 않음. 540~899행: stringIndex 단독 결과 매칭, prompt 지시만으로 보호 토큰 검사 부족. 정적 검토 사항으로 기록, 코드 재사용하지 않음.
- 현재 heroes.zip 내 loc/loc2/XML/manifest 0, DD_FolderTree.txt는 localization 폴더명 16행(파일 데이터 없음). 실제 자료 부재로 기존 577/577 관측을 재검증하지 못함.

# PLAN-06 — 통합 기술 검증 요청서

작성일: 2026-12-05 KST | 대상: 로컬 Codex | 상태: READY_FOR_HANDOFF (전달·실행 전)

## 0. 목적 및 실행 지시

기존 기술 위험 7개(IDENTITY, WRITE, RUNTIME, SAVE, LOC2, LOADORDER, PACKAGE)의 잔여 실증을 수행한다. 기존 4개 인계서를 통합한 실행 기준이며, 원래 TV/AC/요구사항 ID와 승인 계약은 유지한다. U-01~U-29는 이번 요청서 내부의 실행 그룹 번호일 뿐 신규 제품 요구사항이 아니다. 한 그룹에 여러 독립 사례가 있으면 각각 판정한다. 공통 fixture 및 증거를 재사용하되 실제 효과 경계가 다른 서비스의 시험을 생략하지 않는다.

먼저 U-01 환경 및 입력 점검을 수행하고, 가능한 사례부터 순서대로 실행한다. 자료나 실행 권한이 없으면 BLOCKED와 필요한 자료를 기록하고 독립적으로 진행 가능한 다른 시험을 계속한다. 제품 코드가 없으면 독립 진단만 수행한다. 제품 구현, 제품 AC 최종 승인, GitHub 변경, PLAN-06-10 완료 처리는 요청 범위 밖이다. 실제 제품 AC/TV 증거와 사용자 승인 전 위험은 OPEN 상태로 유지한다.

## 1. 절대 보호 규칙

- 게임/Base/DLC/Local/Workshop/User Custom의 기존 등록 원본 및 Save는 읽기 전용. D05의 승인된 신규 보관본 생성 예외는 격리 fixture에서만 시험한다. 기존 원본 덮어쓰기 금지. Workspace/Export/RO fixture 경로 분리 및 검증.
- 실제 설치 폴더·Workshop·활성 Save·사용자 설정에 쓰지 않는다. 관리자 권한 상승, 기본 경로 변경, 시스템 디스크 채우기, 포맷, 실제 전원 차단, Steam 업로드·자동 설치/활성화 금지. 게임 테스트는 별도 격리 설치/프로필에서 사용자가 통제하고 별도 승인해야 한다. 공식 매니저 exe 실행 및 실제 설정 변경은 이 인계만으로 승인되지 않는다.
- 장애 시험은 전용 임시 디렉터리/격리 볼륨만 사용. 실제 전원 장애 검증은 독립 VM/가상 디스크에서 별도 승인 필요. 실제 ACL/ENOSPC와 오류 주입, 프로세스 종료와 전원 장애를 구분한다. 안전하지 않거나 환경이 없으면 BLOCKED.
- 외부 앱 코드 복사·이관·배포 금지. Spine/decoder 등 외부 런타임은 적법한 사용 권한과 정확한 버전 확인 전 도입 금지. 독립 시험만 허용. 개인정보/계정 경로/캐릭터명/원본 Save 내용을 공유하지 않는다.
- 전체 immutable snapshot + durable journal + revision pointer, 파일/SQLite 단일 원자성 가정 금지, SAVE_BLOCK/EXPORT_BLOCK, 승인·revision·fingerprint·lock, 40/97 의존성 계약 유지. 제품 쓰기는 Windows 안전 게이트 통과 및 사용자 승인 전 비활성.
- V1 모드 내부 계획, V2 공식 매니저 호환, V3 자동 최적화 범위 유지. 원본 파일 생성/검증 성공과 게임 인식·활성화·적용은 별개.

## 2. 실행 환경 및 확보 자료 (U-01)

| 분류 | 필요한 자료 / 확인 |
|---|---|
| 공통 | Windows x64 OS build, 로컬 NTFS 볼륨 유형, Python/SQLite/PySide6 및 QWebEngineView/GPU·WebGL, 현재 Git commit(있을 때만), 게임 build/플랫폼/DLC/공식 매니저 버전. 의존성·라이선스·권한 확인. 임시 폴더 및 원본 지문/파일 목록 기록. |
| IDENTITY/WRITE | 합성 RO/Workspace/Export fixture, 안전한 ACL/용량 제한 시험 환경, 이전 정상 revision 및 index, 별도 프로세스. |
| RUNTIME | 2.1.25/2.1.27 skel/atlas/PNG/art.darkest 및 공용 FX; PNG-only/커스텀 Spine/다중 page 표본. heroes.zip 원래 경로 유지. |
| SAVE | 사용자가 승인한 테스트 슬롯의 게임 종료 후 복사본. persist.roster.json 및 필요 확인된 관련 persist 파일만. 원본/복사본 지문 및 일관성, 비식별 증거. |
| LOC2 | 동일 버전·출처·경로의 XML/english.loc2/koreana.loc2, legacy LOC 및 지원 언어·플랫폼별 표본, 구/신 버전 쌍, 색상·변수·복수 대사. 공식 localization.exe 버전·의존성 확인. |
| LOADORDER/PACKAGE | 격리 모드 A/B, 실제 project.xml/modfiles.txt, 공식 sample_project.xml, 정상 로컬/Workshop 모드 읽기 복사본, DLC/활성화·순서 정보 및 사용자 승인 테스트 프로필. |

## 3. 통합 시험표 (29개 실행 그룹, 모든 세부 사례 별도 결과)

### A. 공통 안전성과 식별자 (U-02~U-12)

| ID | 위험/기존 참조 | 실행 조건 및 기대 결과 |
|---|---|---|
| U-02 | IDENTITY / ID-A/B/C/E, TV-D04, ID-AC01~07, W03 | 동일 bytes라도 source UUID·data_type·정확한 data_id·정의 위치/문맥 다르면 별도 ID. 재시작/재스캔/순서 변경/cache 재생성 후 권위 identity_map 동일 ID. 명시 이동 유지, 복제 새 ID, 모호 반복 정의/이동·누락 DataID는 UNKNOWN; level 복합 키, 가짜 게임 ID 금지. |
| U-03 | IDENTITY / ID-D, TV-D04 | tombstone, backup/restore 및 즐겨찾기·Workspace 원본 링크 일관성. 백업 이후 변경 유실 위험 명시. |
| U-04 | WRITE/PACKAGE / W01/02, SAFE-AC01/02, HS-20 | 보호 루트 겹침, traversal, 절대/UNC/device/예약명/ADS/case collision/파일-폴더 충돌, symlink/junction/reparse/hardlink, 중간 디렉터리 교체 및 경쟁 접근을 검사. Workspace·Export 양쪽 실제 효과 경계에서 거부, 보호 파일/목록 불변. Windows handle/parent identity 유지 및 경합 차단을 증명. |
| U-05 | WRITE/IDENTITY / W03/04, ID-F 일부 | D05 최초 acquisition 예외, 신규 독립 보관본→RO, 별도 Workspace commit, 기존 overwrite 거부, 등록 실패 재시도/중복 등록 없음. source/record/index/workspace revision 구분. |
| U-06 | WRITE/PACKAGE / W05/15, ID-F, MB-16/20, SAFE-AC03/04/09 | stale revision·scope·만료·fingerprint·ruleset·payload·의존성·목적지·기존 출력 변경, 승인 replay 및 operation_id 재실행. Workspace/직접 Export/Mod Builder/MCP 각각 실제 효과 경계 동일 정책. 완료 operation 조회만, 신규 효과 없음. |
| U-07 | WRITE / W06/07/12, SAFE-AC05 | PREPARING, staging, PREPARED, promote, pointer 교체, COMMITTED 각 단계 자식 프로세스 종료 후 재시작. old/new 검증 세대 하나만 공개, 두 파일 일관성, 이전 정상본 보호, journal/pointer/manifest 손상·불일치 시 RO, 멱등 복구. |
| U-08 | WRITE/PACKAGE / W08, SAFE-AC06, HS-20 | 실제 격리 ACL/lock/ENOSPC 및 pointer 응답 유실; Workspace·Export 각각 정상본 보호 및 실패/불명 RO, dirty 보존. 오류 주입 별도. 백업 실패 포함. |
| U-09 | WRITE / W09 | 복수 writer 경쟁, 프로세스 종료, reader lease 보유 중 GC. writer 1개, 활성 revision 삭제 금지, 해제 뒤 허용 대상만 정리. |
| U-10 | WRITE / W10/11/12 | autosave OFF/dirty, 저장 중 새 generation, stale base, backup 5/10/20 및 OFF, restore. 복구 초안/정상본 구분, 보호 참조 제외, 복원은 새 revision, 멱등. |
| U-11 | WRITE / W13, SAFE-AC07 | pointer commit 이후 index refresh 실패·재시작·재요청: committed 정상본 유지, stale 표시, index 회복, 등록 중복 없음. |
| U-12 | WRITE/PACKAGE / W14/15/16, SAFE-AC08/09/10, MB-15/16/20 | 필수 안전 FAIL/UNKNOWN은 SAVE_BLOCK, 게임용 필수 미확인은 EXPORT_BLOCK, 직접/MCP 동일 정책. 가상 build 파일·registry 불변. 소/중/대 snapshot 성능(파일 수/bytes/시간/메모리/디스크/GUI) 실측; 기준 미확정이면 관측만. |

Windows API 후보: CreateFileW, GetFileInformationByHandleEx/FILE_ID_INFO, LockFileEx, handle 기반 rename, FlushFileBuffers. API 존재/호출 성공만으로 경합 안전·내구성 보장 금지. 검증 불명 경로/볼륨은 fail closed.

### B. 영웅 Runtime 및 Save (U-13~U-20)

| ID | 위험/원래 인계 ID | 실행 조건 및 기대 결과 |
|---|---|---|
| U-13 | RUNTIME / RT-01, TV-D08, HS-TV-10 | 2.1.25/2.1.27 skeleton body, 실제 animation 이름/길이, bone/slot/IK/mesh/attachment 파싱. 미지원/절단 거부. |
| U-14 | RUNTIME / RT-02/03, HS-TV-13~16 | 15 클래스의 Action→Animation→선택 skin binding, 120 motion/97 performer FX 정적 관측 재검증. 공용 FX 41건(blood_splatter/mark_target) 확인. bounty_hunter attack_axe A/B/C 771×536 vs 785×536, grave_robber attack_fade/throw C 593×480 vs 593×479 실제 UV/메시 확인. leper hew 본체 PNG 미확인 시 FX 동명 대체 금지. 비표준 新建文件夹 arbalest walk 자동 등록 금지. |
| U-15 | RUNTIME / RT-04, RES-AC08, HS-TV-12~19, REQ-HERO-050~052/060~061 | 실제 렌더링, PNG-only/shared/custom, 다중 page 및 누락/오류. play/pause/stop/reset/loop/speed/seek/step, skin switch, bone, FX timing/placement/sync, flip/pan/zoom; 시간 기반 step, Vector Phase1 제외. 재생·병합 가능 여부 독립. 스크린샷·시간별 관측. |
| U-16 | RUNTIME / RT-05, HS-TV-20 | Windows PySide6/QWebEngineView 및 WebGL/GPU·software fallback, 반복 load/release/view 전환/종료, GPU/CPU/memory/handle 측정. 기준 미확정 시 관측. 정확한 Runtime 버전 라이선스 기록. |
| U-17 | SAVE / SV-01, TV-D09/TV-H07, HV-TECH-008 | 실제 signature 및 DSON 전체 decode, 64B header·Meta1/Meta2/data·little-endian·context-dependent type, 손상 offset/count/문자열/중복 필드/미지원 타입·버전/자원 제한. 합성 envelope는 전체 decode 증거 아님. decoder 권리 확인. |
| U-18 | SAVE / SV-02 | roster 객체 경로·character identity·class hash를 원시 데이터/게임 화면과 대조. 복수 출처·hash 충돌·미등록 클래스 UNKNOWN, hash로 winner 금지. scan revision과 Save snapshot 구분. |
| U-19 | SAVE / SV-03, HL-007/D-04 | 현재 보유 클래스만, 동일 클래스 중복 제거, 사망/해고/과거 제외, 미확인 상태 별도. 실패 안내 및 필터 해제 선택, 가상 HeroBuild와 저장값 분리. |
| U-20 | SAVE / SV-04 | 슬롯 전환, stale/부분 snapshot·쓰기 중 불일치, 읽기 실패 및 경로 오류; 원본 해시 불변, Save 쓰기 없음/MCP 기본 제외. |

### C. 번역과 게임 로드 순서 (U-21~U-25)

| ID | 위험/기존 참조 | 실행 조건 및 기대 결과 |
|---|---|---|
| U-21 | LOC2 / TV-D06, TV-H06, LDB-AC01~05, LOC-005/010/018~020 | 실제 LOC/LOC2 형식·언어·플랫폼·header/offset/hash/value-list/flags. 손상 LOC2→LOC 자동 fallback 금지. 검증된 hash 알고리즘, XML key/group/ordinal, 중복/충돌/미복원 후보 보존. 무변경 byte 복사와 실제 roundtrip 별도; 선택 수정 외 raw/flags/hash/group/순서 유지, offset/length/참조 일치. unknown gap/tail/alias 수정 차단. |
| U-22 | LOC2 / LDB-AC01/02/03/06/07/08, LOC-009/011/013 | strict UTF8, 실제 색상 binary/제어바이트 및 %d/%+d/%s/%%/개행/추가 문법, CDATA·entity·복수 대사·언어 cardinality. job/source fingerprint/범위/중복/버전/토큰 검증 후 적용, 실패 초안 유지. UI와 게임 fallback 분리, 참조 버전 갱신 실패 기존본 보존, 승인 번역 유지. |
| U-23 | LOC2/PACKAGE / TV-D06, LOC-010, P1-TV-PACKAGE | 실제 공식 compiler 버전 및 격리 출력 hash/log, no-op/선택 수정 왕복 및 실제 게임 색상/변수/개행/복수 대사 확인. 언어/legacy/build별 차이 기록. 미복원·미검증 게임용 생성 차단. 게임 표시 결과는 U-29와 같은 프로필/증거를 재사용하되 LOC2 세부 판정 유지. |
| U-24 | LOADORDER / MOD-003~005, AC-G12, P1-TV-GAME | 동일 build에서 A만/B만/A 위 B 아래/B 위 A 아래/둘 다 비활성. 동일 경로, 다른 파일 동일 ID(영웅/기벽/장신구/버프 등 타입별), 언어·키·복수 대사·LOC/LOC2/XML 조합. 파일/레코드 대체·병합·누락 및 실제 표시/동작 분리. DLC on/off/불명, manifest 효과는 U-26과 공유. 가이드 기대값과 실제 관측 분리; 한 타입 결과 일반화 금지. |
| U-25 | LOADORDER / MINT-005/006(V2 후보), AC-G12 | 승인 복사본의 공식 매니저 활성 프로필·순서·내보내기/가져오기 자료 대조, 탐색/화면/계획/실제 순서/winner 독립. 실행/설정 변경은 별도 승인 필요. V1/V2/V3 승격 금지. |

### D. 패키지 구성 및 게시 (U-26~U-29)

| ID | 위험/기존 참조 | 실행 조건 및 기대 결과 |
|---|---|---|
| U-26 | PACKAGE/LOADORDER / MB-02/10/12, HS-TV-44/57, P1-TV-PACKAGE | 실제 sample_project.xml 및 정상 로컬/Workshop 표본 root·필수 필드·인코딩·값, 누락/손상/중복 제목/ID·신규 vs 업데이트. modfiles.txt path/byte-size, 메타 포함/제외/self-reference·누락/추가/중복/case/공백/한글/동일 크기 변조; 게임 노출은 실제 관측. 앱 SHA256/내부 manifest와 엔진 규칙 분리. 기존 Workshop ID 재사용/발급/업로드 제외. |
| U-27 | PACKAGE / MB-02/05/07/10/15, HS-TV-43, SAFE-AC08 | 완전한 영웅/스킨/효과/번역 최소 패키지, 파일·레코드 선택 경계, Base 제공/외부 참조/내부 포함/선택 의존. 필수 누락·불명·충돌·버전 불일치·DLC·FX/texture·순환 후보. 자동 의존 복사/winner 금지. U-06/12 승인/최종 검증 결과 연결. |
| U-28 | PACKAGE / MB-16/20, SAFE-AC01~08, HS-20 | 별도 NTFS staging→최종 검증→안전 게시→재조회·성공 이력. 신규 출력과 기존 출력 교체 별도. 백업·copy/publish 전후 강제 종료, 이전 정상 출력 보존·멱등 복구. U-04/06/08 공통 보호 결과 연결; Workspace pointer 복구 성공을 Export 디렉터리 교체 성공으로 간주 금지. 동일 볼륨도 기존 비어 있지 않은 폴더의 전체 원자 교체 보장 아님. |
| U-29 | PACKAGE / HS-TV-60, P1-TV-PACKAGE, MB-16 | 사용자 통제 격리 설치에서 정상/불완전 패키지 비교. 파일 생성→공식 매니저 인식→사용자 수동 활성화→실제 게임 적용 네 단계 개별 증거. 미실행 후단 NOT_RUN. 실제 적용 전 호환 성공 금지. U-23/24와 프로필/모드/지문 재사용 가능. |

## 4. 중복 통합과 실행 우선순위

| 공통 검증 | 원래 중복 | 통합 처리 |
|---|---|---|
| 보호 경로/원본 무결성 | Windows W01/02, Package SAFE-AC01/02, 전체 전후 hash | U-01/04 공통 fixture 및 hash inventory; 경계별 부정 시험은 유지 |
| stale/승인/검증 | ID-F, W05/14/15, MB-15/16/20 | U-06/12 공통 입력, 각 실제 서비스·MCP 경계 별도 결과 |
| 장애/정상본 보호 | W07/08, Package SAFE-AC05/06 | U-08 공통 오류 fixture, U-07 Workspace 및 U-28 Export 복구 독립 |
| manifest/DLC | LOADORDER DLC/manifest, PACKAGE HS-TV-44/57 | U-26 실제 표본 검증을 U-24/27에 연결 |
| 게임 확인 | LOC2 게임 표시, LOADORDER 실제 적용, PACKAGE HS-TV-60 | 동일 격리 프로필/build/입력 지문 재사용, U-23/24/29 별도 관측 |
| 버전/라이선스/제출 | 4개 인계서 공통 | U-01, 공통 증거 형식, 정확한 버전과 개별 실행 범위 기록 |

권장 실행 순서: ① U-01 → ② U-02~12(안전성 우선, Windows 실증 전 제품 쓰기 금지) → ③ U-13~20(읽기 전용 병행 가능) → ④ U-21~22, U-26~27(실제 표본 분석) → ⑤ U-28(안전 게이트 및 격리 조건 충족 후) → ⑥ U-23~25/U-29(별도 승인 격리 게임/컴파일러/매니저 확인). 번호 순서 자체가 강제 게임 실행 순서는 아니다. 안전 게이트 실패 시 관련 쓰기 시험 중단, 독립 RO 시험 계속.

## 5. 결과 제출 계약

각 U-ID 하위 사례에 기존 TV/AC/요구사항 ID, 위험 ID, 실행 범위(합성/정적/실환경/제품), OS/파일시스템/도구/commit/build, fixture ID/상대 경로/입력 SHA256, 명령 및 재현 순서, 기대값·실측값, 판정 PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED, 원본/이전 정상본 전후 hash, 로그/스크린샷/스크립트 경로 및 SHA256, 차단 기능/잔여 조건을 기록한다. 개인 식별값과 비밀/활성 Save 원문 제외. 실제 제품 없는 경우 제품 AC NOT_RUN. 성능 기준 미확정일 때 측정만 기록. 오류 주입/실측 구분. 그룹 PASS는 모든 적용 가능한 필수 하위 사례가 실제 요구 환경에서 통과한 경우에만 기록하고, 제외/미실행이 있는 경우 근거와 PARTIAL 또는 BLOCKED를 표기한다. 기존 합성 시험 PASS를 실제 결과로 승격하지 않는다.

권장 반환물: `verification-report.md`, `verification-results.json`, `evidence-sha256.txt`, 비식별 실행 로그/시험 스크립트 및 필요한 스크린샷. 이 파일명은 반환 편의를 위한 제안이며 기존 제품 파일 구조 변경이 아니다. 보고서에는 위험별 OPEN 유지/해제 검토 가능 조건을 명시하되 자동 CLOSED 금지. 사용자 승인 후 별도 최종 판정.

## 6. 기존 증거 및 원본 추적

아래 파일은 동일 bundle 내 `prior/`에 보존한다. 이전 독립 시험의 범위만 증명하며 재실행하지 않았다. 실제 실행 전 스크립트 읽기 및 환경 확인 필요.

| 위험 | 기존 증거 | 남은 핵심 검증 |
|---|---|---|
| IDENTITY/WRITE | IW-I01~02/IW-W01~06, 8/8 Linux fixture PASS | Windows NTFS 및 실제 서비스 AC |
| RUNTIME | 411개 2.1.27 header, atlas 3,805 regions, PNG 1,094 decode, 11,406 region 후보 경계; 정적 검사 | 2.1.25/27 body parse·실제 재생/배포 |
| SAVE | 합성 envelope 10/10 및 projection 1/1 PASS | 실제 DSON 복사본 및 게임 화면 대조 |
| LOC2/LOADORDER | LL-L01~07/LL-O01~05, 12/12 합성 PASS; 기존 공식 가이드 우선순위 | 실제 LOC/LOC2 compiler, 엔진 및 최신 매니저 |
| PACKAGE | PK-01~14, 14/14 독립 PASS; 실제 ZIP 5파일 복사 및 합성 검증 | 실제 metadata/manifest, NTFS 게시, 게임 인식 |

원본 4개 인계서: PLAN-06-WINDOWS-VERIFICATION-HANDOFF.md → U-01~12; PLAN-06-RUNTIME-SAVE-VERIFICATION-HANDOFF.md → U-01,13~20; PLAN-06-LOC2-LOADORDER-VERIFICATION-HANDOFF.md → U-01,21~26,29; PLAN-06-PACKAGE-VERIFICATION-HANDOFF.md → U-01,04,06,08,12,23~29. 세부 요구 사항/원문 보존. 통합 문서의 실행 그룹은 원본 ID를 대체하지 않는다.

기준 Notion: [PLAN-06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7), [PLAN-06](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6), [PLAN-03-10](https://app.notion.com/p/42dc68f5db4c8194a23df9f88a08c729), [PLAN-02-08](https://app.notion.com/p/42cc68f5db4c8121812ec5cb64545cc1). 원본 인계서의 연결 요구사항도 유지.

참고 자료(이전 조사에서 확인한 범위만): [공식 기존 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) — 동일 파일 상단 모드 우선, 상대 경로, 구형 uploader; [2026-12-01 출시 공지](https://steamcommunity.com/app/262060/announcements/?l=koreana), [quick-start](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126) 본문 미확보. [2026-09-15 베타 공지 검색 결과](https://store.steampowered.com/oldnews/?appgroupname=Darkest+Dungeon&appids=262060&feed=steam_community_announcements) project.xml 필수 값 누락 시 인식 실패 가능, 원문 접근 제한. [Spine Atlas](https://en.esotericsoftware.com/spine-atlas-format), [Spine Runtime License](https://en.esotericsoftware.com/spine-runtimes-license), [DSON 역공학 포맷](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md). 구형 가이드 및 제3자 문서를 현재 엔진 규격으로 단정하지 않는다.

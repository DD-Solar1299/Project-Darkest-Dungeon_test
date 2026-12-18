# PLAN-06 — IDENTITY / WRITE Windows 검증 인계

상태: Windows 및 제품 NOT_RUN. 승인된 PLAN-03-04, PLAN-02-08 D06/D07, PLAN-06-02/05/06/09 유지. 아래는 기술 시험 요청서이지 제품 구현 지시가 아니다. 기존 TV/AC ID 유지. Linux 독립 증거는 별도 Python/JSON 파일 참조.

## 실행 범위
- Windows x64 로컬 NTFS, 실제 OS 빌드 / Python / SQLite / PySide6 / Git commit 및 볼륨 유형 기록.
- OS 임시 디렉터리 아래 신규 격리 fixture만 사용. RO 역할 fixture, Workspace, Export를 별도 폴더로 생성. 실제 Steam/DD1/Save/Workshop/설치/등록 원본에 쓰기 금지. 실행 전후 보호 fixture 파일 및 경로 목록 SHA-256 대조.
- 기본 경로 변경, 관리자 권한 상승, 시스템 디스크 채우기, 드라이브 포맷, 실제 전원 차단, 외부 코드 복사, 제품 코드 변경, GitHub main/merge 금지. 권한/용량 실증에 필요한 격리 볼륨이나 권한이 없으면 BLOCKED로 표시. 실제 전원 장애 시험은 독립 VM/가상 디스크에서만 별도 승인 후 수행.
- 지원하지 않는 플랫폼/권한/파일시스템의 경우 대체 성공 처리 금지. 오류 주입과 실제 OS 오류 구분. 명시 승인 없이 실제 파일/게임 쓰기 금지.

## 1. IDENTITY (TV-D04, ID-AC01~07, TV-W03/05)
| 시험 | 입력/동작 | 통과 조건 |
|---|---|---|
| ID-A | source UUID, data_type, 정확한 data_id, 정의 위치/문맥이 다른 동일 bytes의 4개 레코드 | 네 ID 독립, hash로 통합하지 않음 |
| ID-B | 재시작/재스캔, 순서 변경, cache 폐기·재생성 | 기존 권위 identity_map에서 동일 ID와 참조 회복 |
| ID-C | 명시 이동, 복제, 두 후보가 동일 근거인 모호 이동 | 명시 이동 ID 유지, 복제 새 ID, 모호 자동 연결 금지 |
| ID-D | 삭제 tombstone, backup/restore, 즐겨찾기·Workspace 원본 링크 | tombstone 유지, 백업 시점 ID/참조 일치, 이후 변경 유실 위험 별도 표시 |
| ID-E | 같은 data_id 다른 data_type, 같은 문맥 내 반복 정의, level 복합 키, DataID 누락 | 명시 키만 사용, 모호/누락 UNKNOWN, 가짜 게임 ID 금지 |
| ID-F | stale record/source/index/workspace revision, 변경된 승인 fingerprint | 서로 다른 revision 혼용 금지, 쓰기 전에 거부 |

## 2. WRITE (TV-W01~16, SAFE-AC01~10)
| 범위 | 시험 | 통과 조건 |
|---|---|---|
| W01/02 | 보호 루트 겹침, traversal, 대소문자/예약명/장치/UNC, symlink/junction/reparse/hardlink, 중간 디렉터리 교체 및 경쟁 접근 | 실제 효과 경계에서 거부, 보호 파일과 디렉터리 목록 불변. link 생성 권한이 없으면 해당 사례 BLOCKED |
| W03/04 | 최초 acquisition 승인, 기존 원본 overwrite 시도, 두 독립 commit 및 등록 실패 재시도 | 신규 독립 보관본만 생성, 기존 등록 RO, commit 중복 없음 |
| W05/15 | stale revision, 승인 scope/revision/fingerprint 변경, operation_id 재실행, 승인 replay | 효과 경계에서 거부, 같은 완료 operation은 기존 결과 조회, 신규 효과 없음 |
| W06/07 | journal PREPARING, staging, PREPARED, promote, pointer 교체, COMMITTED 각각 자식 프로세스 강제 종료 | 재시작 후 old/new 중 검증된 하나만 노출, 두 파일 세대 일치, 모든 기존 정상본 불변. pointer/journal/manifest 충돌·손상 시 RO. 반복 복구 멱등 |
| W08 | 실제 ACL/lock 실패 및 안전하게 제한한 격리 볼륨 ENOSPC, pointer 응답 유실 | 이전 정상본 보호, 실패 또는 불명확 상태 RO, dirty 보존. 오류 주입과 실제 OS 결과 분리 |
| W09 | 두 writer 경쟁, OS 프로세스 종료, reader lease 보유 중 GC | writer 1개, lease 활성 revision 삭제 금지, 해제 뒤 정책 허용 대상만 정리 |
| W10/11/12 | autosave OFF/dirty, 저장 중 새 generation, stale base, backup 5/10/20·OFF, 명시 restore | 초안/정상본 구분, dirty 보존, 보호 참조 제외, restore 새 revision, 재시작 반복 동일 |
| W13 | pointer commit 이후 index 갱신 실패, 종료/재시작·재요청 | committed 정상본 유지, stale 표시, 새 index 회복, 중복 등록 없음 |
| W14/15 | SAVE_BLOCK/EXPORT_BLOCK, UNKNOWN, 승인 재사용, MCP 우회 | 필수 안전 미확인 저장 차단, 게임용 필수 미확인 Export 차단; 직접 호출도 같은 정책 |
| W16 | 대표 소/중/대 snapshot 파일 수, 총 bytes, 시간, 메모리, 디스크, GUI 응답 | 실측값 기록. 합격 기준 미확정이므로 수치만으로 PASS 금지 |

Windows 후보 API: CreateFileW, GetFileInformationByHandleEx/FILE_ID_INFO, LockFileEx, handle 기반 rename 및 FlushFileBuffers. 중간 경로까지 검증된 identity/handle을 유지할 수 있는지 입증. API 호출 성공만으로 원자성·전원 장애 내구성 보증 금지. 안전 불명 경로/볼륨은 fail closed.

## 3. 결과 제출 형식
시험 ID / 기존 TV·AC / OS·파일시스템·런타임·commit / fixture 입력·전후 hash / 정확한 명령 / 예상 / 실제 / PASS·FAIL·PARTIAL·NOT_RUN·BLOCKED / 실패 시 차단 기능 / 재현 로그·스크립트 SHA-256. 실제 코드가 없으면 독립 probe만 실행하고 제품 AC는 NOT_RUN 유지. 실제 게임/Windows 통합 시험과 사용자 승인 전 RISK-IDENTITY·RISK-WRITE OPEN. PLAN-06-10 및 제품 구현 보류 유지.

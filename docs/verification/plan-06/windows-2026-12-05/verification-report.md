# PLAN-06 통합 기술 검증 보고서

2026-12-05 KST. 기술 검증 수행 범위의 반환 보고서. **7개 위험 모두 OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 보류.**

## 판정과 환경

U-01~29: {'PARTIAL': 12, 'BLOCKED': 17}. 독립 하위 사례 239개: {'PARTIAL': 9, 'PASS': 14, 'BLOCKED': 216}. 그룹 PASS 0이며 독립 진단 PASS를 제품 통과로 승격하지 않았다.

Windows 11 10.0.26300 AMD64, NTFS, Python 3.14.10, SQLite 3.50.4, PySide6 6.11.3, pytest 9.2.0. 게임 Steam buildid 27064903. 로컬 branch chore/sdd-v1-environment, HEAD c5086a6ff21a96d7f8d4763c77a6007b1b754643. 전후 HEAD/status 동일. Manager Desktop 파일 버전 0.9.22.0; launcher 버전 리소스 없음. 실행하지 않았다. DLC 설치 경로 존재와 실제 활성 상태는 구분했다.

## 기준·승인 계약 확인

현재 GitHub AGENTS.md, 로컬 checkout AGENTS.md, ENV-06/07, Notion baseline·PLAN-06·PLAN-06-09·PLAN-02-08·PLAN-03-10을 확인했다. 로컬 AGENTS와 GitHub는 환경 진행 상태 문구가 다르나 본 시험은 최신 Notion/실행 요청서 및 원본 RO 규칙을 적용한다. 설계 보완은 검토 대기이며 승인 상태를 변경하지 않았다. 참조 GitHub commit 409907c871ab31c83f9f4fb6dc8794089aef8bf4 텍스트 14개 Git blob 해시 14/14 일치. 기존 Linux/합성 결과는 이력이다. 기존 스크립트는 실행하지 않았다.

## IDENTITY 및 WRITE 공통 안전성

로컬 checkout에서 identity_map·승인 경계·journal 복구·Export/Mod Builder/MCP 서비스가 실행 가능하게 구현되어 있지 않다. 기존 stub을 제품 시험으로 사용하지 않았다. 6 checkpoint 자식 프로세스 os._exit(17) 독립 시험에서 pointer 공개값과 두 파일 세대가 일치했고 이전 old 지문이 유지됐다. 정상 pointer를 두 번 읽은 것으로 멱등 recovery를 주장하지 않는다. 외부 kill·전원 장애·journal 손상 복구는 미실행이다.

실제 Windows byte-range 잠금은 경쟁 자식 획득을 차단하고 정상 해제 후 획득을 허용했다. Workspace/Export 역할 fixture 각각 CreateFileW handle 유지 중 교체는 WinError 5였고 last-good hash는 불변이었다. ACL/ENOSPC 시험과 구분한다. hardlink 생성은 WinError 5로 BLOCKED. 중간 경로 race·handle identity·junction 등의 효과 경계는 검증되지 않았다. 비어 있지 않은 폴더 전체 os.replace도 WinError 5였다. sandbox 영향이 있을 수 있어 Windows 일반 보장으로 확대하지 않는다.

## RUNTIME 및 SAVE

실제 설치 heroes에서 skeleton 411개 2.1.27 헤더, 15 클래스 motion 120/performer FX 97의 이름 기반 쌍을 재확인했다. 실제 animation 이름·길이/body/UV/mesh/재생은 미검증이다. 공용 blood_splatter/mark_target 각각 fx 하위 실제 skel/atlas/PNG가 발견되어 이전 41개 비로컬 참조의 리소스 후보를 보강했다. 엔진 binding/동기화는 UNKNOWN이다.

Qt로 PNG 1,443개 decode 성공, 오류 0. atlas 411개/region 3,805개, 후보 1,127쌍/사각형 11,452회 검사. bounty_hunter attack_axe A/B/C 771×536 선언 대 785×536 및 grave_robber fade/throw C 593×480 대 593×479 불일치 5건 재현, 해당 사각형 이탈 0. leper hew 본체 역할 PNG 후보 미발견. FX 대체 및 자동 수정 안 함. ZIP과 설치본의 표본 범위 차이로 총건수가 다르며 회귀로 단정하지 않는다. QWebEngineView import 성공만 확인했으며 GPU/WebGL/fallback/실제 렌더는 미실행이다.

승인된 게임 종료 후 테스트 Save 복사본이 없어 U-17~20 BLOCKED. 활성 Save 본문·캐릭터명·계정 값 수집/복사/해시/외부 저장 없음. 합성 DSON을 실제 decode로 대체하지 않았다.

## LOC2 및 LOADORDER

실제 LOC/LOC2 27개 header 지문과 XML 10개 UTF8·언어별 entry/중복 ID/토큰·개행·CDATA/entity 통계를 기록했다. binary 구조/offset/hash/flags 의미, 색상, 선택 수정 roundtrip, 구·신버전 대응과 import gate는 미검증이다. 탐색 범위 내 localization.exe 미발견. 공식 compiler는 실행하지 않았다. 사용자 통제 격리 게임/프로필이 없어 U-23~25의 게임·매니저 동작은 BLOCKED이며 guide 기대값을 winner로 기록하지 않았다.

## PACKAGE

공식 sample_project.xml 및 Workshop metadata 표본을 읽어 root/필드 이름만 기록했다. 필수 field나 최신 manager schema로 확정하지 않는다. 로컬 mods에서는 project/modfiles 표본을 찾지 못했다. Workshop 표본은 정상 게임 인식이 확인되지 않은 로컬 읽기 표본이다.

4개 modfiles.txt의 path+decimal-size 가설 검사에서 크기 불일치가 각각 1/47/1/0건, 셋째 표본에 누락 파일 2개가 있었다. 셋째와 넷째 표본은 modfiles self-reference를 포함한다. 수정된 로컬 상태/manifest 자체 포함/엔진 무시 여부를 구분할 자료가 없으므로 게임 오류나 모드 인식 실패로 확정하지 않는다. 공개 게시/안전 교체·필수 의존성/실제 인식·활성화·적용은 BLOCKED다.

## 오류·무결성·실행 한계

원본 읽기 집합: 기본 probe 497회 파일 항목, asset probe 1864회(중복 포함). 두 집합 모두 before/after SHA256 동일. 전체 게임은 path/size inventory 동일. 전체 게임·Workshop 콘텐츠 전수 SHA나 활성 Save 지문을 확보했다는 주장은 하지 않는다. 합성 RO fixture 및 기존 정상 snapshot 지문 불변. Git 변경 없음.

Python의 workspace 신규 폴더 생성은 WinError 2로 실패했고 검토된 sandbox escalation 실행에서도 동일했다. 자동 승인 거절은 없었다. 시스템 설정/관리자 권한을 변경하지 않고 계약이 허용한 OS sandbox temp로 fixture를 옮겼다. PowerShell로 로컬 결과를 저장했다. 첫 재시도는 hardlink WinError 5에서 중단되어 최종 재실행에 예외 기록을 추가했다. 실패 로그는 보존했다. Get-Volume CIM 접근 불가로 GetVolumeInformationW에서 NTFS를 확인했다. PATH git 부재로 설치된 절대 경로 git을 사용했다.

소/중/대 bounded 합성 I/O 수치는 performance-observations.json에 있다. probe가 선택한 10/100/1000개 파일로 대표 workload·제품 성능 기준이 아니다. tracemalloc은 RSS가 아니며 GUI·CPU·GPU·handle은 미측정이다. 실제 화면을 재생하지 않아 screenshot 증거는 생성하지 않았다.

## 재현

검증된 기존 venv 사용, 신규 의존성 설치 없음. 각 실행은 새 OS temp fixture를 사용하고 원본 경로는 읽기만 한다. 실행 전 로컬 경로 상수를 확인하며 산출물은 새 목적지에 저장한다. 결과는 실행 시점의 파일 상태에 의존한다.

```powershell
<VERIFIED_VENV_PYTHON> -B probe.py | Out-File -Encoding utf8 observations.json
<VERIFIED_VENV_PYTHON> -B asset_probe.py | Out-File -Encoding utf8 asset-observations.json
<VERIFIED_VENV_PYTHON> -B performance_probe.py | Out-File -Encoding utf8 performance-observations.json
<VERIFIED_VENV_PYTHON> -B finalize.py -> JSON report envelope; PowerShell writes new report/results files
```

## U-01~29 결과

| 그룹 | 상태 | 기존 연결 |
|---|---|---|
| U-01 | PARTIAL | COMMON / 환경 및 입력 |
| U-02 | BLOCKED | IDENTITY / ID-A/B/C/E, TV-D04, ID-AC01~07, W03 |
| U-03 | BLOCKED | IDENTITY / ID-D, TV-D04 |
| U-04 | BLOCKED | WRITE/PACKAGE / W01/02, SAFE-AC01/02, HS-20 |
| U-05 | BLOCKED | WRITE/IDENTITY / W03/04, ID-F 일부 |
| U-06 | BLOCKED | WRITE/PACKAGE / W05/15, ID-F, MB-16/20, SAFE-AC03/04/09 |
| U-07 | PARTIAL | WRITE / W06/07/12, SAFE-AC05 |
| U-08 | PARTIAL | WRITE/PACKAGE / W08, SAFE-AC06, HS-20 |
| U-09 | PARTIAL | WRITE / W09 |
| U-10 | BLOCKED | WRITE / W10/11/12 |
| U-11 | BLOCKED | WRITE / W13, SAFE-AC07 |
| U-12 | PARTIAL | WRITE/PACKAGE / W14/15/16, SAFE-AC08/09/10, MB-15/16/20 |
| U-13 | PARTIAL | RUNTIME / RT-01, TV-D08, HS-TV-10 |
| U-14 | PARTIAL | RUNTIME / RT-02/03, HS-TV-13~16 |
| U-15 | BLOCKED | RUNTIME / RT-04, RES-AC08, HS-TV-12~19, REQ-HERO-050~052/060~061 |
| U-16 | PARTIAL | RUNTIME / RT-05, HS-TV-20 |
| U-17 | BLOCKED | SAVE / SV-01, TV-D09/TV-H07, HV-TECH-008 |
| U-18 | BLOCKED | SAVE / SV-02 |
| U-19 | BLOCKED | SAVE / SV-03, HL-007/D-04 |
| U-20 | BLOCKED | SAVE / SV-04 |
| U-21 | PARTIAL | LOC2 / TV-D06, TV-H06, LDB-AC01~05, LOC-005/010/018~020 |
| U-22 | PARTIAL | LOC2 / LDB-AC01/02/03/06/07/08, LOC-009/011/013 |
| U-23 | BLOCKED | LOC2/PACKAGE / TV-D06, LOC-010, P1-TV-PACKAGE |
| U-24 | BLOCKED | LOADORDER / MOD-003~005, AC-G12, P1-TV-GAME |
| U-25 | BLOCKED | LOADORDER / MINT-005/006(V2 후보), AC-G12 |
| U-26 | PARTIAL | PACKAGE/LOADORDER / MB-02/10/12, HS-TV-44/57, P1-TV-PACKAGE |
| U-27 | BLOCKED | PACKAGE / MB-02/05/07/10/15, HS-TV-43, SAFE-AC08 |
| U-28 | PARTIAL | PACKAGE / MB-16/20, SAFE-AC01~08, HS-20 |
| U-29 | BLOCKED | PACKAGE / HS-TV-60, P1-TV-PACKAGE, MB-16 |

각 하위 사례의 위험/TV/AC/요구사항, 원문 기대값, 관측, 실행 범위, 재현 참조, 무결성, 오류·한계 및 추가 조건은 verification-results.json cases에 있다. 원시 입력 지문은 observations.json과 asset-observations.json에 있다. evidence-sha256.txt는 산출물 지문이며 게임 원문을 포함하지 않는다.

## 재검토 및 설계 보완 필요 사항

- IDENTITY: 권위 identity_map·tombstone·move/clone·backup reference를 실제 서비스에서 입증해야 한다. bytes hash는 identity로 충분하지 않다.
- WRITE: Windows 경로/handle race·독립 승인 경계·손상 복구·ACL/제한 볼륨·reader lease/GC·autosave/index/retention은 미해결. pointer 교체와 directory 게시, 파일과 SQLite commit을 구분하는 기존 계약을 유지한다.
- RUNTIME: 후보 이름 검색 관례가 공용 FX에 적용되지 않는 사례를 확인했다. 실제 body parse/skin binding/UV/mesh/render·정확 runtime 권리가 필요하다.
- SAVE: 명시 선택된 일관 복사본과 게임 화면 대조·권리 확인된 decoder가 필요하다.
- LOC2: 원본 보존·hash/group/ordinal·unknown 영역 의미와 실제 compiler roundtrip/게임 표시가 필요하다.
- LOADORDER: 타입/언어/경로별 A/B 활성화 매트릭스·DLC·실제 profile 증거가 필요하다.
- PACKAGE: sample과 최신 schema를 구분하고 self-reference·stale size·누락의 엔진 정책을 실증해야 한다. 안전 게시와 실제 네 단계 인식 결과를 별도로 검증해야 한다.

새 요구사항/설계 변경은 확정하지 않았다. 위험별 OPEN 유지, 해제 0/7. 실제 제품 코드 구현, 기존 원본·설정 수정, manager/compiler/게임 실행, commit/push/merge, PLAN-06-10 완료 처리를 하지 않았다.


## 게시본 안내

이 자료는 후속 사용자 요청에 따라 GitHub에 게시한 비식별 사본이다. 위의 Git 변경 없음/commit·push 미수행은 기술 검증 실행 당시 범위다. 이번 게시 작업은 증거 전용 문서 commit이며 제품 구현·main 변경·merge를 승인하거나 수행한 것이 아니다. 원문 local 경로와 Workshop 폴더명은 제거했다. JSON 반복 문장은 text_dictionary 및 groups에서 해석한다. 원래 before/after 해시는 동일성을 확인한 뒤 input-fingerprints/에 SHA256와 before_after_equal로 합쳤다. 원본 전체 로그·전체 설치 목록·Notion 스냅샷은 게시하지 않았다. 검증 결과는 재실행/상향 판정하지 않았다. 실행 방법 및 산출물 지문은 execution-log.md와 evidence-sha256.txt를 참조한다.

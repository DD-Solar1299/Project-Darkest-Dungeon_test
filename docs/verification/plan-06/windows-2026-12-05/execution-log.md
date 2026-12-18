# 비식별 실행 로그 및 재현

2026-12-05 KST. 로컬 기술 검증 실행 기록을 비식별 사건 로그로 옮겼다. raw stderr 사본이 아니며 원본은 로컬 보존한다. 오류 코드/실행 순서/종료 상태는 원래 로그·관측과 동일하다.

| 순서 | 실행 | 종료/관측 |
|---|---|---|
| 1 | probe workspace fixture mkdir | exit 1, FileNotFoundError WinError 2; 실제 게임 읽기 전 중단 |
| 2 | PowerShell mkdir / Python mkdir / sandbox escalation diagnostic | PowerShell 성공, Python WinError 2 반복; 설정·관리자 권한 변경 없음 |
| 3 | OS sandbox temp mkdir | 성공; 이후 모든 쓰기 fixture는 신규 temp 내부 |
| 4 | probe 첫 temp 실행 | exit 1, hardlink PermissionError WinError 5 |
| 5 | probe 최종 실행 | exit 0, stderr empty; hardlink BLOCKED 기록 |
| 6 | asset_probe | exit 0, stderr empty |
| 7 | performance_probe | exit 0, stderr empty |
| 8 | finalize | exit 0, 원본 로컬 보고서/JSON 생성 |
| 9 | 산출물 검증 | 29 groups/239 cases; 기존 SHA256 13/13, Git blobs 14/14; 읽은 입력 해시 동일 |

## 재현 계약

기존 확인 venv(Python 3.14.10/PySide6 6.11.3) 사용. 설치/게임/Workshop 읽기 전용, active Save 접근 금지. 새 결과 폴더를 사용하고 기존 산출물 덮어쓰기 금지. scripts/는 실제 실행 스크립트의 비식별 archival copy이며 경로 상수를 로컬에서 설정해야 한다. 해당 사본을 그대로 재실행했다고 주장하지 않는다. 입력·환경이 달라지면 결과도 달라질 수 있다. fingerprint 부품은 로컬 실제 파일을 검증할 때 사용하며 게임 원문은 포함하지 않는다.

```powershell
& <VERIFIED_VENV_PYTHON> -B probe.py 2> probe-final-stderr.log | Out-File -Encoding utf8 observations-final.json
& <VERIFIED_VENV_PYTHON> -B asset_probe.py 2> asset-stderr.log | Out-File -Encoding utf8 asset-observations.json
& <VERIFIED_VENV_PYTHON> -B performance_probe.py 2> performance-stderr.log | Out-File -Encoding utf8 performance-observations.json
& <VERIFIED_VENV_PYTHON> -B finalize.py
```

위는 경로를 치환한 원래 실행 명령이다. 원래 finalize.py는 원본 로컬 JSON schema와 references/bundle을 읽는다. 게시 JSON은 비식별 정규화본이므로 최종 보고서 재생성에는 원본 schema의 새 probe 출력과 기존 pinned reference bundle이 필요하다. 로컬 결과는 변경하지 않았다.

Get-Volume: CIM access unavailable. GetVolumeInformationW: NTFS. PATH git unavailable, <GIT_EXE> 절대 경로 사용. Manager/compiler/game exe 미실행. 실제 ACL/ENOSPC/전원 장애·외부 kill·제품 recovery 미실행. os._exit checkpoint는 전원 장애가 아니다.

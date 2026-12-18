# 사용자 입력·승인 통합 목록

이번 요청으로 허용된 독립 진단·정적 분석·준비는 수행했다. 아래 실제 실행은 사용자가 이번 요청에서 명시한 별도 승인 조건 때문에 수행하지 않았다. 같은 범위 승인을 반복 요청하지 않도록 A1~A6으로 통합한다. 승인 전에 필요한 환경/파일/범위가 구체화되어야 하며, 단순한 포괄 승인을 실행 권한으로 확대하지 않는다.

| ID | 필요한 입력 또는 결정 | 승인 경계와 재개 조건 |
| --- | --- | --- |
| A1 Windows 격리 환경 | 이미 준비된 폐기 VM/격리 NTFS 경로, 일반 사용자 계정, 링크 생성 가능 여부, 제한 볼륨 용량/여유 공간, ACL 시험 대상 | environment-readiness.md 및 blocker-register-v3.json의 미완료 항목 확인 후 격리 fixture의 ACL/제한 볼륨/안전한 VM 장애 모사만 범위 승인. 관리자 상승·정책 변경·host 디스크 고갈·실제 전원 차단은 제외. 새 환경 자동 설치/생성 없음 |
| A2 일반 데스크톱 QWebEngine | 아래 정상 GPU 진단을 사용자 일반 데스크톱에서 실행한 결과 폴더 | 현재 input desktop 접근5 및 오류 이벤트 읽기 거부. 정상 GPU 로그부터 확보. software rendering은 결과를 본 후 별도 결정하며 --software --software-approved를 같이 지정해야 실행됨. Chromium sandbox 해제 금지 |
| A3 Spine 권리 및 버전 입력 | 보유 Spine Editor 라이선스의 적용 범위, 2.1.25 실제 표본 지문, 후보 commit의 개인 실행/adapter 개발/통합/배포 허용 조건 | runtime-license-research.md 확인. 과거 v2.3 및 현행 조건의 적용 미확정이면 공급자 확인. 구매/조건 동의는 사용자 결정. 확인 전 외부 Runtime 도입·통합 없음 |
| A4 Compiler | 정확한 공식 compiler 파일/출처/지문 또는 설치된 공식 uploader의 격리 compile 계약, 새 입력/출력 경로 | localization-compiler-plan.md 확인 후 경로·CWD·부수효과가 확정된 별도 실행 승인. no-op/선택 수정/게임 표시 별도. 누락 compiler 자동 설치 없음 |
| A5 게임·매니저·프로필 | 사용자가 지정한 격리 설치·새 프로필/복사본·rollback 기준·시험 언어/DLC 및 대표 행 | game-package-test-plan.md와 game-ab-plan-v3.json 확인 후 매니저 실행·설정 변경·모드 수동 활성화·게임 실행의 허용 단계를 명시. Package4단계 및5개 대조군을 구분. 활성 Save/원본 수정 금지 |
| A6 Save 복사본 및 WORKS 정의 | save-copy-guide.md에 따라 사용자 지정 테스트 복사본/manifest와 읽기 승인. WORKS01~08의 명시적 개별 원문 | 실제 Save는 제공·승인한 파일만 읽음. 화면 대조는 A5의 게임 실행 범위 필요. WORKS 묶음 요약을 나열 순서로 추정하지 않음 |

## A2 정확한 실행 방법

설치·업데이트 없이 기존 검증 venv를 사용한다. 일반 사용자 PowerShell에서 아래 명령을 실행한다. 새 output 폴더 이름을 사용해야 하며 기존 폴더는 덮어쓰지 않는다.

```powershell
$py = '<VERIFIED_VENV_PYTHON>'
$diag = '<LOCAL_V3_ROOT>\desktop_qt_diagnostic.py'
$out = Join-Path $env:TEMP ('plan06-qt-desktop-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& $py -X utf8 $diag --out $out --iterations 5
Write-Output $out
```

Widget, 빈 View, HTML, JS, WebGL, close/deleteLater, 반복 수명주기, host/renderer/GPU 자원 순으로 별도 프로세스 로그를 만든다. stage-*.jsonl, stderr 및 supervisor.json을 함께 보관한다. 관련 Windows 오류는 이벤트 뷰어 → Windows 로그 → 응용 프로그램에서 해당 실행 시각의 Application Error/Windows Error Reporting(1000/1001)을 확인하되 권한을 올리거나 정책을 변경하지 않는다. 파일명/오류 모듈/예외 코드/시각이 필요하며 다른 사용자 이벤트는 제외한다.

GPU가 원인이라고 미리 가정하지 않는다. 정상 설정 결과와 software 결과를 혼합하지 않는다. software 경로는 별도 승인 뒤 새 --out 경로로 --software --software-approved를 추가한 경우에만 수행한다.

이 목록은 게시 승인을 요청하지 않는다. GitHub/Notion 수정·commit/push/merge는 현재 미승인 상태이며 이번 산출물은 로컬에만 보관한다. 모든7개 위험 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

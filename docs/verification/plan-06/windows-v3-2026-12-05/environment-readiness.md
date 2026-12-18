# TV3-01 Windows 격리 환경

실측 OS Windows-11-10.0.26300-SP0, Python3.14.10, fixture 볼륨 <FIXTURE_VOLUME_ROOT> NTFS, 관리자 아님, 프로세스 Session 1. 일반 input desktop 접근 false, 오류 5. VMware Workstation 실행 파일 존재를 확인했으나 승인된 기존 폐기 VM은 식별하지 못했다. VirtualBox/WindowsSandbox 후보 실행 파일은 없고 VM 명령도 발견되지 않았다. CIM 조회는 거부됐다. registry DisplayVersion26H2/Build26300/UBR10075이며 ProductName은 Windows10Home으로 남아 있어 platform Windows11 표기와 원시 값 모두 보존했다(windows-isolation-inventory.json). VM을 만들거나 실행하지 않았다.

Symlink1314, Junction access denied, Hardlink5로 생성 대조군 확보 실패. 파일 handle identity 읽기는 성공했지만 share-delete를 요청한 교체도 WinError5였으므로 교체 성공·실패의 원인을 분리하지 못했다. V3-W02 PARTIAL. V2-WIN05 중간 부모 경로 교체의 제한 증거 재사용.

V3-W05는 외부 kill6개 checkpoint 모두에서 기대 pointer/파일 세대와 기존 정상본 보존을 확인했다. pointer를2회 읽은 결과는 실제 recovery 서비스 재실행 증명이 아니다. V3-W03 응답 유실 모델은 실제 ACL/ENOSPC와 분리하여 완료했다. V3-W04는 journal/pointer/manifest 누락·손상·중복 키·집합 불일치10개를 보수적으로 거부하고 재검사2회에서 정상본을 보존한 독립 모델이다. 실제 복구 서비스·GC·내구성 PASS가 아니다. 기존 checkpoint6종/lock/lease/외부 staging kill 및 신규 V3-W05 kill6종/신규 게시·교체 복구 모델은 재사용한다.

미완료: 링크 존재 상태 안전 경로 검사, 파일/부모 handle identity와 중간 교체, 실제 open 전후 경합, Reader lease/GC 배타 유지 및 unlock-delete 경합, 실제 복구 후 재실행, 제품 복구를 포함한 외부 종료 후 처리, 신규 게시와 기존 출력 교체 내구성. 승인된 폐기 NTFS 환경이 있어야 진행한다. 호스트 전원 차단/시스템 디스크 고갈은 금지하며 요청하지 않는다. ACL/제한 볼륨/VM 장애 모사는 user-action-required.md의 A1 범위로만 향후 결정한다.

## TV3-02 일반 데스크톱

기존 0x80000003/0회 완료 재사용, 원인 UNKNOWN. 현재 import 직전/직후 로그와 exit0은 qt-import-execution.json에 새로 확보. Qt/Chromium 버전과 Widget→blank view→HTML→JS→WebGL→close/deleteLater→5회 반복→host/renderer/GPU 자원은 desktop_qt_diagnostic.py가 단계별 별도 프로세스/로그로 수집한다. 일반 데스크톱 접근 거부로 여기서는 실행하지 않았다. Windows Application 이벤트 조회도 unauthorized로 BLOCKED(windows-error-events.json). GPU 원인으로 단정하지 않는다. software rendering은 A2 별도 승인 후 --software --software-approved로만 구분한다. 보안 sandbox 해제는 거부한다.

## TV3-05/06 설치 도구

정적 조사: Darkest.exe, uploader 및 매니저2개 SHA256/직접 PE imports 기록. Desktop manager FileVersion/ProductVersion0.9.22.0. 나머지 version resource 없음. 서명 조회 모듈 접근 실패는 서명 없음/위조로 단정하지 않는다. 14개 localization.bat 참조 경로 및 파일 존재는 static-local-analysis-v3.json 참조. compiler 실행 파일은 설치 트리에서 발견하지 못했다. 어떤 도구도 실행하지 않았다. 기존 Steam build27064903은 재사용 값이며 모든 신규 입력은 지문으로 구분한다.

현재 새 import/API 확인 버전: PySide6/Qt/QtWebEngine6.11.3, Chromium140.0.7339.264(validation-v3.json). 일반 desktop lifecycle 실행 결과는 아니다.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

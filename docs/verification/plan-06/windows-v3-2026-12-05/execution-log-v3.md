# 실행 기록

검증 Python: <VERIFIED_VENV_PYTHON>, Python3.14.10. 설치/업데이트 없음.

실행 명령(각각 -X utf8): prepare_v3.py; run_v3.py; inspect_local_v3.py. 실행 출력은 Windows 관리 sandbox 임시 폴더에 생성하고 승인된 Node 파일 도구로 이 폴더에 보관했다. shell의 작업 폴더 신규 쓰기는 FileNotFoundError였으므로 shell sandbox 제한을 변경하지 않았다. 일반 사용자 환경 및 기존 제한 유지.

prepare_v3.py: pinned Git bundle14개, Skeleton411개, Action120행, 입력426개 모두 과거 fingerprint 일치. run_v3.py: 부정57/57, 정상12/12, native/model5개. inspect_local_v3.py: 실행 파일4개, batch14개, LOC/LOC2 copy27개, XML10개 지문 대조, invalid62, hash 후보3종 일치0. Windows 이벤트 조회 BLOCKED unauthorized.

생성기·독립 측정은 필요한 수정 이후 재실행했으며 전체284개 시험은 반복하지 않았다. 상세 관측 JSON은 원시 실행 결과를 보관한다. 스크립트 자체 문법/결과 연결 검사는 validation-v3.json. 일반 desktop_qt_diagnostic.py는 준비·문법검사만 하고 일반 데스크톱에서 실행하지 않았다.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

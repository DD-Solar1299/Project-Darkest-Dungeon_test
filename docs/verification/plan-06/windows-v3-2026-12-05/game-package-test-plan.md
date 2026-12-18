# TV3-06 격리 게임·공식 매니저·패키지 시험 준비

설치 게임·매니저 실행은 하지 않았다. Desktop executable 버전0.9.22.0, launcher 및 게임/uploader의 SHA256과 PE 직접 imports는 static-local-analysis-v3.json에 있다. 기존 Steam build27064903을 재사용하며 실제 실행 시 build/DLC/언어/실행 파일 지문을 다시 묶는다. version resource가 없거나 서명 조회가 실패한 파일을 정상/비정상으로 단정하지 않는다.

공식 공지는 2026-12-01 PC retail 매니저 출시를 안내한다. 공식 quick-start는 Profile과 활성 Load Order 구성을 설명하지만 물리적 프로필 파일 schema/경로를 확정하지 않는다. 읽을 위치는 사용자가 지정한 프로필 복사본이어야 한다. 매니저 실행으로 자동 생성/동기화되는 파일, Steam userdata 또는 활성 Save를 자동 탐색하지 않는다. [공식 공지](https://steamcommunity.com/app/262060/announcements/), [공식 Quick-start](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126).

## 격리 실행 절차

1. 사용자 제공 새 격리 설치/프로필과 보호 원본·Save·Workshop·모드 경로가 분리되었는지 확인한다. 원래 설정·프로필 hash와 rollback 방법을 사용자가 검토한다. Cloud 설정은 변경하지 않는다.
2. fixtures/A와 B는 합성 text/XML 입력만 제공한다. 아직 정상 게임 패키지가 아니며 설치하지 않는다. fixture-spec-v3.json에 누락된 project.xml 및 유형별 최소 유효 정의를 명시했다. 원본 game assets를 산출물에 복사하지 않았다. 공식 schema·필수 파일을 확보하면 새 격리 폴더에서만 정상/불완전 패키지 파일 생성 대조를 준비한다.
3. 최초 대표2종은 동일 상대 경로 text와 Localization Key XML이다. A_ONLY, B_ONLY, AB, BA, NEITHER의5개 대조군을 고정한다. 각 행마다 동일 build/언어/DLC, 원시 파일 지문, 매니저 표시 순서, 실제 활성 순서, 게임 표시 값을 기록한다. expected winner는 실제 관측 전 UNKNOWN이며 discovery 순서와 분리한다.
4. game-ab-plan-v3.json의10개 유형에 따라 다른 파일 동일 ID의 Hero/Quirk/Trinket/Buff, 복수 대사, LOC/LOC2/XML, DLC 조건, Manifest 포함·제외·정합성을 나눠 확장한다. 기존240개 계획을 모두 실행하지 않고 대표 결과와 목적에 따라 선택한다. 한 유형의 결과로 다른 유형의 merge/override 규칙을 확정하지 않는다.
5. 매니저 실행·설정 변경·모드 활성화·게임 실행은 user-action-required.md A5의 범위 승인 뒤에만 수행한다. 활성화는 사용자 수동 단계로 기록한다. compiler가 필요한 행은 A4의 별도 선행조건도 적용한다. 설정/배포 범위가 변경되면 기존 승인을 재사용하지 않는다.

## PACKAGE 효과 경계

| 단계 | 성공 증거 | 현재 상태 |
| --- | --- | --- |
| 1 정상 패키지 생성 | schema/필수 파일/상대 경로/manifest inventory와 SHA256 | 합성 입력 준비; 정상 게임 패키지 생성 NOT_RUN |
| 2 공식 매니저 인식 | 목록 표시 및 오류 로그, 해당 패키지 fingerprint | NOT_RUN |
| 3 사용자 수동 활성화 | 선택 프로필/순서/수동 동작 시각과 승인 범위 | NOT_RUN |
| 4 실제 게임 적용 | build·DLC·언어 및 marker 표시/동작 | NOT_RUN |

기존 Metadata/Manifest 관측과 V2-PK01~03의 합성 게시/교체/복구를 재사용한다. 내부 SHA256 manifest와 게임용 modfiles.txt/project.xml을 혼동하지 않는다. 파일 생성·매니저 인식·활성화·실제 적용은 각각 다른 결과이며 준비 완료를 PASS로 세지 않는다. AC-G12/P1-TV-GAME/P1-TV-PACKAGE 제품 NOT_RUN, RISK-LOADORDER/PACKAGE OPEN.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.

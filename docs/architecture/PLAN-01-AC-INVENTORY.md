# PLAN-01-08 — AC inventory / preliminary mapping (Draft)

Pinned source commit b7f693129c45ec131dbdfa2daea9bc85ac81ee4f. Five trace files read. This is a reproducible lexical inventory, NOT a verified semantic unique requirement count. Exact row IDs and leading grouped ranges only; references, unnumbered contracts, missing original rows, decision IDs, historical/child overlap and approval status require manual reconciliation. No automatic expansion of ambiguous shorthand. Explicit = MB per-ID AC or MCP embedded output/AC only; other existing Hero AC prose not yet mapped, so candidate is not proof of missing AC. No tests executed.

Counts: {"COMMON":{"total":270,"explicit":0,"candidate":270},"HERO":{"total":490,"explicit":0,"candidate":490},"TOOLS":{"total":64,"explicit":20,"candidate":44},"MCP":{"total":15,"explicit":15,"candidate":0}}. Total 839; repeated keys 201; explicit 35; candidate review 804. Excluded observed keys: HV-RESULT-012, HV-RESULT-013, LOC-014, ADV-004. ADV-003 retained as cross-owner reference, not independent implementation. All other scope/parent-child overlaps pending.

## Per-key trace inventory
| ID | Source area | AC classification | Source row(s) | Source condition (verbatim first occurrence; grouped rows require split) |
|---|---|---|---|---|
| T-01 | COMMON | review / candidate needed | COMMON:7 |  /  UI-MASTER-001  /  T-01  /  검색 대상 / 이름, ID, 설명, 데이터 값, 파일명. 데이터 유형별 검색 필드를 정의한다. Raw Data 전체 문자열 및 번역 도구의 독립 번역 검색은 제외한다.  /  PLAN-04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-02 | COMMON | review / candidate needed | COMMON:8 |  /  UI-MASTER-001  /  T-02  /  정렬 / 이름·ID 완전 일치 → 시작 부분 일치 → 일부 일치 → 설명 → 데이터 값·파일명 일치. 동일 순위는 이름순, 출처 별도 표시.  /  PLAN-04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-03 | COMMON | review / candidate needed | COMMON:9 |  /  UI-MASTER-001  /  T-03  /  그룹화 / 동일 레코드의 여러 일치 필드를 하나의 결과로 그룹화. 서로 다른 모드의 동일 ID는 별도 레코드로 표시.  /  PLAN-04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-04 | COMMON | review / candidate needed | COMMON:10 |  /  UI-MASTER-001  /  T-04  /  이동·강조 / 결과 클릭 시 해당 Viewer 레코드 및 가능한 경우 해당 탭·필드로 이동. 검색어 강조 유지, 검색 해제 또는 새 검색 시 초기화.  /  PLAN-04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-05 | COMMON | review / candidate needed | COMMON:11 |  /  UI-MASTER-001  /  T-05  /  인덱스 / 변경 레코드 증분 갱신. 최초 실행 및 손상 시 전체 생성, 일반 실행 시 검증·재사용.  /  PLAN-04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-06 | COMMON | review / candidate needed | COMMON:12 |  /  UI-MASTER-001  /  T-06  /  언어 충돌 / 동일 내용은 중복 차단, 동일 언어·역할의 다른 내용은 최신 수정 시각 우선. 수정 시각 동률이면 기존 유지/신규 적용/취소 선택.  /  PLAN-03/04/05  /  AC-G06 (UI 언어; 개별 AC 필요)  /  개별 AC 검토 필요  /  |
| T-07 | COMMON | review / candidate needed | COMMON:13 |  /  UI-MASTER-001  /  T-07  /  대체 언어 / 영어를 기본 언어로 지정. 선택 언어에 키가 없으면 영어, 영어에도 없으면 내부 번역 키 표시. 누락 키는 중복 없이 로그 기록.  /  PLAN-03/04/05  /  AC-G06 (UI 언어; 개별 AC 필요)  /  개별 AC 검토 필요  /  |
| T-08 | COMMON | review / candidate needed | COMMON:14 |  /  UI-MASTER-001  /  T-08  /  언어 유지 / 최초 실행 시 OS 언어 감지, 미지원 시 영어. 변경 즉시 적용·저장, 재시작 시 마지막 선택 유지. 선택 언어 파일 삭제 시 영어 적용 및 알림.  /  PLAN-03/04/05  /  AC-G06 (UI 언어; 개별 AC 필요)  /  개별 AC 검토 필요  /  |
| T-09 | COMMON | review / candidate needed | COMMON:15 |  /  UI-MASTER-001  /  T-09  /  페이지 즐겨찾기 / Toolbar 아이콘 클릭으로 현재 페이지 등록, 재클릭으로 해제.  /  PLAN-04/05  /  AC-G04 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-10 | COMMON | review / candidate needed | COMMON:16 |  /  UI-MASTER-001  /  T-10  /  데이터 즐겨찾기 / 목록 및 Viewer 상세 화면에 개별 레코드 즐겨찾기 버튼 배치.  /  PLAN-04/05  /  AC-G04 (관련 조건만)  /  개별 AC 검토 필요  /  |
| T-11 | COMMON | review / candidate needed | COMMON:17 |  /  UI-MASTER-001  /  T-11  /  종료 / 미저장 변경 확인, 진행 중인 저장·Export 완료 대기 또는 안전한 취소. 실패 시 오류 표시 및 종료 중단.  /  PLAN-05/06/09  /  AC-G06 / G11  /  개별 AC 검토 필요  /  |
| S-01 | COMMON | review / candidate needed | COMMON:18 |  /  UI-MASTER-001  /  S-01  /  반응형 / 창 너비 부족 시 아이콘 전용 자동 축소, 공간 확보 시 이전 상태 복원. 수동 접힘과 자동 축소 상태 분리.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-02 | COMMON | review / candidate needed | COMMON:19 |  /  UI-MASTER-001  /  S-02  /  최소 창 크기 / 와이어프레임 제작 및 주요 Viewer 검증 후 결정. 수치는 미확정.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-03 | COMMON | review / candidate needed | COMMON:20 |  /  UI-MASTER-001  /  S-03  /  메뉴 확장 / 화면 이동 후 고정 상태 유지. 사이드바 접기/펼치기 시 고정 상태 보존.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-04 | COMMON | review / candidate needed | COMMON:21 |  /  UI-MASTER-001  /  S-04  /  재시작 / 모든 소분류 접힘 및 고정 초기화.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-05 | COMMON | review / candidate needed | COMMON:22 |  /  UI-MASTER-001  /  S-05  /  Hover / 고정 상태 우선. 임시 확장은 최대 한 개, 동시 고정 메뉴 수 제한 없음.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-06 | COMMON | review / candidate needed | COMMON:23 |  /  UI-MASTER-001  /  S-06  /  최소화 / 화면 렌더링, 애니메이션, 소리, 영상 즉시 중지 또는 일시 정지.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-07 | COMMON | review / candidate needed | COMMON:24 |  /  UI-MASTER-001  /  S-07  /  데이터 작업 / 저장, Export, 검색 인덱스 갱신, 파일 스캔은 최소화 중에도 계속 실행.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-08 | COMMON | review / candidate needed | COMMON:25 |  /  UI-MASTER-001  /  S-08  /  복원 / 최소화 이전 재생 위치 및 재생/정지 상태 복원. 일회성 효과음은 재생하지 않음.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-09 | COMMON | review / candidate needed | COMMON:26 |  /  UI-MASTER-001  /  S-09  /  단축키 / 충돌 대상 표시 및 중복 등록 차단. OS 예약 키 제한.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-10 | COMMON | review / candidate needed | COMMON:27 |  /  UI-MASTER-001  /  S-10  /  초기화 / 확인 후 전체 사용자 지정 단축키 미지정 상태로 복원. 개별 초기화 지원.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-11 | COMMON | review / candidate needed | COMMON:28 |  /  UI-MASTER-001  /  S-11  /  현재 메뉴 / Toolbar 프로그램 이름과 통합검색 사이에 대분류 : 소분류 표시. 홈 및 대분류 목록은 해당 이름만 표시.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| S-12 | COMMON | review / candidate needed | COMMON:29 |  /  UI-MASTER-001  /  S-12  /  공간 부족 / 말줄임 및 전체 메뉴 경로 Tooltip. 개별 데이터 이름과 ID는 Viewer 내부 제목에 표시.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-01 | COMMON | review / candidate needed | COMMON:30 |  /  UI-MASTER-001  /  H-01  /  메인 이미지 / 사용자 제공 야영지 이미지, 영웅 캐릭터 제외. PNG/JPG/WebP 지원, 내부 이미지 리소스에서 교체 가능, 기본 정적 이미지. 누락·로드 실패 시 기본 배경, 실패 로그 기록. 실제 파일 제공 대기.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-02 | COMMON | review / candidate needed | COMMON:31 |  /  UI-MASTER-001  /  H-02  /  이미지 비율 / Contain 방식, 원본 비율 유지, 잘림·강제 변형 금지, 남는 공간은 배경색 처리. 최대 높이는 와이어프레임에서 결정.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-03 | COMMON | review / candidate needed | COMMON:32 |  /  UI-MASTER-001  /  H-03  /  게임 버전 / 등록 게임 경로와 실제 설치 파일 검증 기반 검출. 프로그램 버전 및 Steam Build ID와 구분. 실제 검출 파일·파싱 방식은 분석 후 확정.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-04 | COMMON | review / candidate needed | COMMON:33 |  /  UI-MASTER-001  /  H-04  /  모드 식별 / 출처와 고유 ID 기준 식별. Local Mods 내부 ID, Steam Workshop ID, User Custom Mod ID, Workspace Project ID 사용 방향. 동일 실제 경로 중복 등록은 1회 집계. 구체적 ID 구조 검증 필요.  /  PLAN-03/05  /  AC-G02 / G03  /  개별 AC 검토 필요  /  |
| H-05 | COMMON | review / candidate needed | COMMON:34 |  /  UI-MASTER-001  /  H-05  /  완료 집계 / 프로젝트별 최초 성공 Export 기준 1회 집계. 재Export 성공·실패로 완료 수 증가하지 않음.  /  PLAN-05/06/09  /  AC-G06 / G11  /  개별 AC 검토 필요  /  |
| H-06 | COMMON | review / candidate needed | COMMON:35 |  /  UI-MASTER-001  /  H-06  /  완료 유지 / 결과물 삭제 및 후속 수정에도 완료 상태 유지. 프로젝트 자체 삭제 시 완료 집계 제외. 결과물 존재 여부 별도 관리.  /  PLAN-05/06/09  /  AC-G06 / G11  /  개별 AC 검토 필요  /  |
| H-07 | COMMON | review / candidate needed | COMMON:36 |  /  UI-MASTER-001  /  H-07  /  외부 링크 / 사용자 제공 기본 URL 및 사용자 추가·수정·삭제, 활성화, 표시 순서 변경 지원. HTTP/HTTPS 검증, OS 기본 브라우저 실행, 미등록 URL 숨김.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-08 | COMMON | review / candidate needed | COMMON:37 |  /  UI-MASTER-001  /  H-08  /  언어별 링크 / 프로그램 언어 파일에서 언어별 기본 링크 관리, 사용자 변경·추가 링크는 별도 사용자 설정에 보존. 사용자 설정 → 현재 언어 → 기본 영어 → 유효 링크 없으면 숨김.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| H-09 | COMMON | review / candidate needed | COMMON:38 |  /  UI-MASTER-001  /  H-09  /  화면 배치 / 컴포넌트 및 정보 우선순위 정의, 실제 이미지·카드·경로 위치는 와이어프레임 단계에서 확정.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-01 | COMMON | review / candidate needed | COMMON:39 |  /  UI-MASTER-001  /  B-01  /  Data Sources / 최초 실행 시 네 가지 데이터 출처 전체 선택.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-02 | COMMON | review / candidate needed | COMMON:40 |  /  UI-MASTER-001  /  B-02  /  Data Sources / 마지막 적용 선택값 저장 및 재시작 시 복원.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-03 | COMMON | review / candidate needed | COMMON:41 |  /  UI-MASTER-001  /  B-03  /  Data Sources / 전체 해제 허용. 빈 결과 및 출처 선택 안내 표시.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-04 | COMMON | review / candidate needed | COMMON:42 |  /  UI-MASTER-001  /  B-04  /  Data Sources / 완료 버튼 클릭 시 일괄 적용. 취소 시 기존 적용값 유지.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-05 | COMMON | review / candidate needed | COMMON:43 |  /  UI-MASTER-001  /  B-05  /  Workspace / 대표 상태 표시 우선순위: 오류 → 작업 진행 → 저장 필요 → 완료 → 대기.  /  PLAN-05/06/09  /  AC-G06 / G11  /  개별 AC 검토 필요  /  |
| B-06 | COMMON | review / candidate needed | COMMON:44 |  /  UI-MASTER-001  /  B-06  /  Error / 동일 오류 원인이 재검사 또는 관련 작업 성공으로 해소되었을 때 해결 처리.  /  PLAN-04/05  /  AC-G06  /  개별 AC 검토 필요  /  |
| B-07 | COMMON | review / candidate needed | COMMON:45 |  /  UI-MASTER-001  /  B-07  /  Error / 로그 삭제와 오류 해결 상태 분리. 로그 삭제만으로 미해결 오류 개수 감소하지 않음.  /  PLAN-04/05  /  AC-G06  /  개별 AC 검토 필요  /  |
| B-08 | COMMON | review / candidate needed | COMMON:46 |  /  UI-MASTER-001  /  B-08  /  Back / 최근 방문 기록 최대 100개, 초과 시 가장 오래된 기록 제거.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| B-09 | COMMON | review / candidate needed | COMMON:47 |  /  UI-MASTER-001  /  B-09  /  Back / 삭제된 데이터 상세 화면 대신 해당 목록 화면으로 이동.  /  PLAN-05  /  AC-G06 / G05 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-01 | COMMON | review / candidate needed | COMMON:48, WORKSPACE:350 |  /  UI-MASTER-001  /  P-01  /  최초 실행 시 자동 탐색  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-02 | COMMON | review / candidate needed | COMMON:49, WORKSPACE:351 |  /  UI-MASTER-001  /  P-02  /  Steam/GOG/수동 설치 지원 방향  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-03 | COMMON | review / candidate needed | COMMON:50, WORKSPACE:352 |  /  UI-MASTER-001  /  P-03  /  레지스트리, Steam 라이브러리, 기본 설치 경로 중심 탐색  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-04 | COMMON | review / candidate needed | COMMON:51, WORKSPACE:353 |  /  UI-MASTER-001  /  P-04  /  복수 게임 설치 후보 발견 시 사용자 선택  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-05 | COMMON | review / candidate needed | COMMON:52, WORKSPACE:354 |  /  UI-MASTER-001  /  P-05  /  탐색 실패 시 수동 등록 안내  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-06 | COMMON | review / candidate needed | COMMON:53, WORKSPACE:355 |  /  UI-MASTER-001  /  P-06  /  직접 입력, 폴더 선택, Drag & Drop  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-07 | COMMON | review / candidate needed | COMMON:54, WORKSPACE:356 |  /  UI-MASTER-001  /  P-07  /  Base Game/Workspace/Export 각 단일, Local Mods/Workshop/User Custom Mods 복수 등록  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-08 | COMMON | review / candidate needed | COMMON:55, WORKSPACE:357 |  /  UI-MASTER-001  /  P-08  /  사용자 요청 시 자동 탐색 재실행  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-09 | COMMON | review / candidate needed | COMMON:56, WORKSPACE:358 |  /  UI-MASTER-001  /  P-09  /  검증 후 적용 버튼으로 저장  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-10 | COMMON | review / candidate needed | COMMON:57, WORKSPACE:359 |  /  UI-MASTER-001  /  P-10  /  필수 폴더 및 실행 파일 기반 설치 검증  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-11 | COMMON | review / candidate needed | COMMON:58, WORKSPACE:360 |  /  UI-MASTER-001  /  P-11  /  모드 파일 및 디렉터리 구조 검증  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-12 | COMMON | review / candidate needed | COMMON:59, WORKSPACE:361 |  /  UI-MASTER-001  /  P-12  /  동일 실제 경로 중복 등록 차단  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-13 | COMMON | review / candidate needed | COMMON:60, WORKSPACE:362 |  /  UI-MASTER-001  /  P-13  /  상하위 중첩 충돌 검사 및 중복 탐색 방지  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-14 | COMMON | review / candidate needed | COMMON:61, WORKSPACE:363 |  /  UI-MASTER-001  /  P-14  /  경로별 필요 읽기/쓰기 권한 검사  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-15 | COMMON | review / candidate needed | COMMON:62, WORKSPACE:364 |  /  UI-MASTER-001  /  P-15  /  폴더 소실 시 등록값 유지 및 오류 표시  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-16 | COMMON | review / candidate needed | COMMON:63, WORKSPACE:365 |  /  UI-MASTER-001  /  P-16  /  재검사 성공 시 정상 상태 복원  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-17 | COMMON | review / candidate needed | COMMON:64, WORKSPACE:366 |  /  UI-MASTER-001  /  P-17  /  빈 모드 폴더 등록 허용, 0개 표시  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-18 | COMMON | review / candidate needed | COMMON:65, WORKSPACE:367 |  /  UI-MASTER-001  /  P-18  /  미존재 Workspace/Export 폴더는 사용자 확인 후 생성  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-19 | COMMON | review / candidate needed | COMMON:66, WORKSPACE:368 |  /  UI-MASTER-001  /  P-19  /  Symlink/Junction 실제 경로 검증 및 허용 범위 탈출 차단  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-20 | COMMON | review / candidate needed | COMMON:67, WORKSPACE:369 |  /  UI-MASTER-001  /  P-20  /  변경 출처만 재탐색 및 인덱스 갱신  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-21 | COMMON | review / candidate needed | COMMON:68, WORKSPACE:370 |  /  UI-MASTER-001  /  P-21  /  경로 삭제는 등록 정보만 제거  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-22 | COMMON | review / candidate needed | COMMON:69, WORKSPACE:371 |  /  UI-MASTER-001  /  P-22  /  게임 경로 변경 시 기존 Workspace 유지  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-23 | COMMON | review / candidate needed | COMMON:70, WORKSPACE:372 |  /  UI-MASTER-001  /  P-23  /  Workspace 변경 시 기존 파일 유지/이동/취소 선택  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-24 | COMMON | review / candidate needed | COMMON:71, WORKSPACE:373 |  /  UI-MASTER-001  /  P-24  /  Export 변경 시 기존 결과물 유지, 이후 새 경로 사용  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-25 | COMMON | review / candidate needed | COMMON:72, WORKSPACE:374 |  /  UI-MASTER-001  /  P-25  /  저장/Export 진행 중 관련 경로 변경 제한  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-26 | COMMON | review / candidate needed | COMMON:73, WORKSPACE:375 |  /  UI-MASTER-001  /  P-26  /  확인 후 기본 경로 복원, 실제 파일 유지  /  PLAN-03/05/06/09  /  AC-G01 / G02 / G11 (관련 조건만)  /  개별 AC 검토 필요  /  |
| P-27 | COMMON | review / candidate needed | COMMON:74, WORKSPACE:376 |  /  UI-MASTER-001  /  P-27  /  OS 파일 탐색기로 경로 열기  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-28 | COMMON | review / candidate needed | COMMON:75, WORKSPACE:377 |  /  UI-MASTER-001  /  P-28  /  DDTools 및 SkinPacker 실제 소스의 경로 탐색 알고리즘 분석 후 재사용  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-29 | COMMON | review / candidate needed | COMMON:76, WORKSPACE:378 |  /  UI-MASTER-001  /  P-29  /  게임/모드 경로 미등록·오류에도 프로그램 실행 및 접근 보장  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-30 | COMMON | review / candidate needed | COMMON:77, WORKSPACE:379 |  /  UI-MASTER-001  /  P-30  /  오류 경로에 의존하는 기능만 제한, 정상 출처 및 독립 기능 유지  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-31 | COMMON | review / candidate needed | COMMON:78, WORKSPACE:380 |  /  UI-MASTER-001  /  P-31  /  사용 중 자동 재탐색 및 수동 등록으로 복구 가능  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| P-32 | COMMON | review / candidate needed | COMMON:79, WORKSPACE:381 |  /  UI-MASTER-001  /  P-32  /  공통 경로 탐색 서비스로 통합, Viewer별 중복 탐색 금지  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| Q-01 | COMMON | review / candidate needed | COMMON:80 |  /  UI-MASTER-001  /  Q-01  /  자동 검색/Enter 검색 선택  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-02 | COMMON | review / candidate needed | COMMON:81 |  /  UI-MASTER-001  /  Q-02  /  기본 자동 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-03 | COMMON | review / candidate needed | COMMON:82 |  /  UI-MASTER-001  /  Q-03  /  마지막 입력 후 300ms 지연  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-04 | COMMON | review / candidate needed | COMMON:83 |  /  UI-MASTER-001  /  Q-04  /  최소 1글자  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-05 | COMMON | review / candidate needed | COMMON:84 |  /  UI-MASTER-001  /  Q-05  /  대소문자 구분 옵션, 기본 미구분  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-06 | COMMON | review / candidate needed | COMMON:85 |  /  UI-MASTER-001  /  Q-06  /  앞뒤 공백 제거  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-07 | COMMON | review / candidate needed | COMMON:86 |  /  UI-MASTER-001  /  Q-07  /  AND/OR 지원, 기본 AND  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-08 | COMMON | review / candidate needed | COMMON:87 |  /  UI-MASTER-001  /  Q-08  /  큰따옴표 정확한 문구 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-09 | COMMON | review / candidate needed | COMMON:88 |  /  UI-MASTER-001  /  Q-09  /  X 및 Esc 검색어 초기화  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-10 | COMMON | review / candidate needed | COMMON:89 |  /  UI-MASTER-001  /  Q-10  /  이전 검색 취소, 최신 검색 우선  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-11 | COMMON | review / candidate needed | COMMON:90 |  /  UI-MASTER-001  /  Q-11  /  한글 조합 완료 후 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-12 | COMMON | review / candidate needed | COMMON:91 |  /  UI-MASTER-001  /  Q-12  /  전체/시작/부분 일치  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-13 | COMMON | review / candidate needed | COMMON:92 |  /  UI-MASTER-001  /  Q-13  /  기본 부분 일치  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-14 | COMMON | review / candidate needed | COMMON:93 |  /  UI-MASTER-001  /  Q-14  /  이름/ID/설명/값/파일명 필드 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-15 | COMMON | review / candidate needed | COMMON:94 |  /  UI-MASTER-001  /  Q-15  /  데이터 유형 복수 선택  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-16 | COMMON | review / candidate needed | COMMON:95 |  /  UI-MASTER-001  /  Q-16  /  공통 출처 범위 내 모드 추가 필터  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-17 | COMMON | review / candidate needed | COMMON:96 |  /  UI-MASTER-001  /  Q-17  /  현재 표시/참조/전체 언어 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-18 | COMMON | review / candidate needed | COMMON:97 |  /  UI-MASTER-001  /  Q-18  /  제외 단어 검색  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-19 | COMMON | review / candidate needed | COMMON:98 |  /  UI-MASTER-001  /  Q-19  /  Regex 옵션, 기본 비활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-20 | COMMON | review / candidate needed | COMMON:99 |  /  UI-MASTER-001  /  Q-20  /  유사 검색 옵션, 기본 비활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-21 | COMMON | review / candidate needed | COMMON:100 |  /  UI-MASTER-001  /  Q-21  /  검색 옵션 기본값 복원  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-22 | COMMON | review / candidate needed | COMMON:101 |  /  UI-MASTER-001  /  Q-22  /  이름/ID/유형/출처/일치 문장 표시  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-23 | COMMON | review / candidate needed | COMMON:102 |  /  UI-MASTER-001  /  Q-23  /  검색어 강조 옵션, 기본 활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-24 | COMMON | review / candidate needed | COMMON:103 |  /  UI-MASTER-001  /  Q-24  /  관련도/이름/ID/유형/출처 정렬, 기본 관련도  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-25 | COMMON | review / candidate needed | COMMON:104 |  /  UI-MASTER-001  /  Q-25  /  유형별 그룹화 선택, 통합검색 기본 활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-26 | COMMON | review / candidate needed | COMMON:105 |  /  UI-MASTER-001  /  Q-26  /  그룹별 결과 수  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-27 | COMMON | review / candidate needed | COMMON:106 |  /  UI-MASTER-001  /  Q-27  /  간단한 결과 미리보기  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-28 | COMMON | review / candidate needed | COMMON:107 |  /  UI-MASTER-001  /  Q-28  /  결과 없음 시 검색어/필터 확인 안내  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-29 | COMMON | review / candidate needed | COMMON:108 |  /  UI-MASTER-001  /  Q-29  /  가상 스크롤 또는 페이지 로딩  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-30 | COMMON | review / candidate needed | COMMON:109 |  /  UI-MASTER-001  /  Q-30  /  Back 정책에 따라 검색 조건 복원  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-31 | COMMON | review / candidate needed | COMMON:110 |  /  UI-MASTER-001  /  Q-31  /  삭제된 결과는 해당 목록 이동 및 안내  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-32 | COMMON | review / candidate needed | COMMON:111 |  /  UI-MASTER-001  /  Q-32  /  최근 검색어 20개  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-33 | COMMON | review / candidate needed | COMMON:112 |  /  UI-MASTER-001  /  Q-33  /  중복 검색어 최신 위치 이동  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-34 | COMMON | review / candidate needed | COMMON:113 |  /  UI-MASTER-001  /  Q-34  /  재시작 후 기록 유지  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-35 | COMMON | review / candidate needed | COMMON:114 |  /  UI-MASTER-001  /  Q-35  /  개별/전체 기록 삭제  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-36 | COMMON | review / candidate needed | COMMON:115 |  /  UI-MASTER-001  /  Q-36  /  기록 저장 기본 활성, 비활성 가능  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-37 | COMMON | review / candidate needed | COMMON:116 |  /  UI-MASTER-001  /  Q-37  /  이름/ID 자동완성 옵션, 기본 활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-38 | COMMON | review / candidate needed | COMMON:117 |  /  UI-MASTER-001  /  Q-38  /  자동완성 최대 10개  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-39 | COMMON | review / candidate needed | COMMON:118 |  /  UI-MASTER-001  /  Q-39  /  검색 및 필터 조건 저장, 데이터 즐겨찾기와 분리  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-40 | COMMON | review / candidate needed | COMMON:119 |  /  UI-MASTER-001  /  Q-40  /  인덱스 디스크 저장 및 재사용  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-41 | COMMON | review / candidate needed | COMMON:120 |  /  UI-MASTER-001  /  Q-41  /  수정 시간/크기 확인, 필요 시 해시  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-42 | COMMON | review / candidate needed | COMMON:121 |  /  UI-MASTER-001  /  Q-42  /  변경 데이터 자동 백그라운드 증분 갱신, 기본 활성  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-43 | COMMON | review / candidate needed | COMMON:122 |  /  UI-MASTER-001  /  Q-43  /  수동 변경 검사 및 갱신  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-44 | COMMON | review / candidate needed | COMMON:123 |  /  UI-MASTER-001  /  Q-44  /  확인 후 전체 재구축  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-45 | COMMON | review / candidate needed | COMMON:124 |  /  UI-MASTER-001  /  Q-45  /  정상/갱신 중/오류/미생성 상태  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-46 | COMMON | review / candidate needed | COMMON:125 |  /  UI-MASTER-001  /  Q-46  /  마지막 갱신/레코드 수/용량  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-47 | COMMON | review / candidate needed | COMMON:126 |  /  UI-MASTER-001  /  Q-47  /  갱신 중 기존 정상 인덱스 사용  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-48 | COMMON | review / candidate needed | COMMON:127 |  /  UI-MASTER-001  /  Q-48  /  오류 데이터만 제외, 정상 데이터 유지  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-49 | COMMON | review / candidate needed | COMMON:128 |  /  UI-MASTER-001  /  Q-49  /  안전 시점 취소 및 기존 인덱스 유지  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-50 | COMMON | review / candidate needed | COMMON:129 |  /  UI-MASTER-001  /  Q-50  /  백그라운드 처리, UI 응답 유지  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-51 | COMMON | review / candidate needed | COMMON:130 |  /  UI-MASTER-001  /  Q-51  /  업데이트 시 인덱스 호환성 검사 및 필요 시 재구축  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| Q-52 | COMMON | review / candidate needed | COMMON:131 |  /  UI-MASTER-001  /  Q-52  /  DDTools 효과 검색기 [indexer.py](http://indexer.py) 파싱/검색/요약 로직 분석 및 재사용  /  PLAN-03/04/05  /  AC-G04 / G05 / G06 (관련 조건만)  /  개별 AC 검토 필요  /  |
| SRC-001 | COMMON | review / candidate needed | COMMON:132 |  /  REQ-COM-001  /  SRC-001  /  게임 설치 폴더 / 게임 파일 스캔, 유형 분류, Index 구성 / Base Game 데이터  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| SRC-002 | COMMON | review / candidate needed | COMMON:133 |  /  REQ-COM-001  /  SRC-002  /  로컬 Mod 폴더 / 모드 파일 재귀 탐색 및 구분 / Local Mod 데이터  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| SRC-003 | COMMON | review / candidate needed | COMMON:134 |  /  REQ-COM-001  /  SRC-003  /  Steam Workshop 경로 / Workshop 모드 구조 분석 / Steam Mod 데이터  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| SRC-004 | COMMON | review / candidate needed | COMMON:135 |  /  REQ-COM-001  /  SRC-004  /  사용자 지정 파일/폴더 / 지정 리소스 분석 / User Custom Mod 데이터  /  PLAN-03/05  /  AC-G02 / G01  /  개별 AC 검토 필요  /  |
| G-01 | COMMON | review / candidate needed | COMMON:144 |  /  UI-MASTER-001  /  G-01  /  테마 / 밝은 테마 / 어두운 테마 / 시스템 선택  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-02 | COMMON | review / candidate needed | COMMON:145 |  /  UI-MASTER-001  /  G-02  /  기본 테마 / 어두운 테마  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-03 | COMMON | review / candidate needed | COMMON:146 |  /  UI-MASTER-001  /  G-03  /  테마 적용 / 변경 즉시 화면 반영, 적용 버튼으로 영구 저장  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-04 | COMMON | review / candidate needed | COMMON:147 |  /  UI-MASTER-001  /  G-04  /  시작 화면 / 기본 홈, 설정에서 홈 / 마지막 화면 선택  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-05 | COMMON | review / candidate needed | COMMON:148 |  /  UI-MASTER-001  /  G-05  /  창 상태 / 마지막 창 크기 및 위치 유지, 기억 기본 활성화  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-06 | COMMON | review / candidate needed | COMMON:149 |  /  UI-MASTER-001  /  G-06  /  최대화 / 마지막 최대화 상태 유지, 기억 기본 활성화  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-07 | COMMON | review / candidate needed | COMMON:150 |  /  UI-MASTER-001  /  G-07  /  화면 변경 / 모니터 및 해상도 변경 시 화면 영역에 맞춰 자동 보정  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-08 | COMMON | review / candidate needed | COMMON:151 |  /  UI-MASTER-001  /  G-08  /  UI 배율 / 80\~150%, 10% 단위 선택  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-09 | COMMON | review / candidate needed | COMMON:152 |  /  UI-MASTER-001  /  G-09  /  기본 배율 / 100%  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-10 | COMMON | review / candidate needed | COMMON:153 |  /  UI-MASTER-001  /  G-10  /  UI 애니메이션 / 메뉴 전환 애니메이션 활성화/비활성화 선택, 기본 활성화  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-11 | COMMON | review / candidate needed | COMMON:154 |  /  UI-MASTER-001  /  G-11  /  효과음 / 프로그램 효과음 활성화/비활성화 선택, 기본 비활성화. 게임 사운드 및 영상 재생 설정과 분리  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-12 | COMMON | review / candidate needed | COMMON:155 |  /  UI-MASTER-001  /  G-12  /  설정 저장 / 적용 버튼 클릭 시 영구 저장  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-13 | COMMON | review / candidate needed | COMMON:156 |  /  UI-MASTER-001  /  G-13  /  초기화 / 현재 설정 분류 또는 전체 설정 기본값 복원  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| G-14 | COMMON | review / candidate needed | COMMON:157 |  /  UI-MASTER-001  /  G-14  /  설정 손상 / 정상 백업 복원, 불가능하면 기본값 적용  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-01 | COMMON | review / candidate needed | COMMON:158 |  /  UI-MASTER-001  /  L-01  /  기본 제공 UI 언어 한국어/영어  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-02 | COMMON | review / candidate needed | COMMON:159 |  /  UI-MASTER-001  /  L-02  /  사용자 언어 파일 등록으로 확장  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-03 | COMMON | review / candidate needed | COMMON:160 |  /  UI-MASTER-001  /  L-03  /  UI 언어 파일 JSON UTF-8  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-04 | COMMON | review / candidate needed | COMMON:161 |  /  UI-MASTER-001  /  L-04  /  언어 ID, 표시 이름, 버전, 작성자, 번역 키  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-05 | COMMON | review / candidate needed | COMMON:162 |  /  UI-MASTER-001  /  L-05  /  프로그램 폴더 Languages/ 기본 위치  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-06 | COMMON | review / candidate needed | COMMON:163 |  /  UI-MASTER-001  /  L-06  /  파일 선택/Drag & Drop/폴더 스캔  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-07 | COMMON | review / candidate needed | COMMON:164 |  /  UI-MASTER-001  /  L-07  /  사용자 추가 언어만 삭제 가능  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-08 | COMMON | review / candidate needed | COMMON:165 |  /  UI-MASTER-001  /  L-08  /  기본 제공 언어 삭제 및 직접 수정 방지  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-09 | COMMON | review / candidate needed | COMMON:166 |  /  UI-MASTER-001  /  L-09  /  시작 시 자동 검사 및 수동 새로고침  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-10 | COMMON | review / candidate needed | COMMON:167 |  /  UI-MASTER-001  /  L-10  /  누락 키 대체 언어 사용, 미사용 키 무시  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-11 | COMMON | review / candidate needed | COMMON:168 |  /  UI-MASTER-001  /  L-11  /  잘못된 형식/인코딩 등록 차단, 기존 정상 언어 유지  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-12 | COMMON | review / candidate needed | COMMON:169 |  /  UI-MASTER-001  /  L-12  /  언어 목록은 해당 언어 고유 표기  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-13 | COMMON | review / candidate needed | COMMON:170 |  /  UI-MASTER-001  /  L-13  /  최초 게임 언어는 최초 UI 언어 기준, 미지원 시 영어  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-14 | COMMON | review / candidate needed | COMMON:171 |  /  UI-MASTER-001  /  L-14  /  등록 게임 및 모드에서 지원 언어 자동 탐색  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-15 | COMMON | review / candidate needed | COMMON:172 |  /  UI-MASTER-001  /  L-15  /  Viewer 표시 언어 즉시 변경 및 선택값 유지  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-16 | COMMON | review / candidate needed | COMMON:173 |  /  UI-MASTER-001  /  L-16  /  별도 참조 언어 선택 및 동시 조회  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-17 | COMMON | review / candidate needed | COMMON:174 |  /  UI-MASTER-001  /  L-17  /  참조 언어 기본 영어  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-18 | COMMON | review / candidate needed | COMMON:175 |  /  UI-MASTER-001  /  L-18  /  번역 누락 시 참조 언어 → 영어 → 내부 ID  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-19 | COMMON | review / candidate needed | COMMON:176 |  /  UI-MASTER-001  /  L-19  /  번역 출처 원본/모드/Workspace 구분 표시  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-20 | COMMON | review / candidate needed | COMMON:177 |  /  UI-MASTER-001  /  L-20  /  동일 Localization Key 출처별 값 보존, 적용값 별도 표시  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-21 | COMMON | review / candidate needed | COMMON:178 |  /  UI-MASTER-001  /  L-21  /  대체 언어 사용 시 Tooltip 및 상태 표시  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-22 | COMMON | review / candidate needed | COMMON:179 |  /  UI-MASTER-001  /  L-22  /  손상/파싱 오류 파일만 제외, 정상 데이터 유지  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-23 | COMMON | review / candidate needed | COMMON:180 |  /  UI-MASTER-001  /  L-23  /  파일 추가/변경/삭제 시 해당 파일 및 관련 데이터만 갱신  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-24 | COMMON | review / candidate needed | COMMON:181 |  /  UI-MASTER-001  /  L-24  /  선택 언어 기본 검색, 참조 언어 및 내부 ID 검색 지원  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-25 | COMMON | review / candidate needed | COMMON:182 |  /  UI-MASTER-001  /  L-25  /  번역 수정은 Workspace Copy에서만  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-26 | COMMON | review / candidate needed | COMMON:183 |  /  UI-MASTER-001  /  L-26  /  번역 파일 미존재 시 번역 도구에서 신규 생성 지원  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| L-27 | COMMON | review / candidate needed | COMMON:184 |  /  UI-MASTER-001  /  L-27  /  LOC2/Localization XML 지원  /  PLAN-03/04/05/08  /  G10 / COM-AC03 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-01 | COMMON | review / candidate needed | COMMON:185 |  /  UI-MASTER-001  /  K-01  /  구현된 지원 기능을 단축키 등록 대상으로 제공  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-02 | COMMON | review / candidate needed | COMMON:186 |  /  UI-MASTER-001  /  K-02  /  실제 키 조합 입력 감지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-03 | COMMON | review / candidate needed | COMMON:187 |  /  UI-MASTER-001  /  K-03  /  Ctrl/Alt/Shift/일반 키/기능 키 지원  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-04 | COMMON | review / candidate needed | COMMON:188 |  /  UI-MASTER-001  /  K-04  /  단일 키 허용, 입력 충돌 방지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-05 | COMMON | review / candidate needed | COMMON:189 |  /  UI-MASTER-001  /  K-05  /  기능별 최대 2개 등록  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-06 | COMMON | review / candidate needed | COMMON:190 |  /  UI-MASTER-001  /  K-06  /  신규 조합으로 기존 키 변경  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-07 | COMMON | review / candidate needed | COMMON:191 |  /  UI-MASTER-001  /  K-07  /  개별 삭제  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-08 | COMMON | review / candidate needed | COMMON:192 |  /  UI-MASTER-001  /  K-08  /  기능명/키 조합 검색  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-09 | COMMON | review / candidate needed | COMMON:193 |  /  UI-MASTER-001  /  K-09  /  기능 분류 필터  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-10 | COMMON | review / candidate needed | COMMON:194 |  /  UI-MASTER-001  /  K-10  /  전체/지정/미지정 필터  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-11 | COMMON | review / candidate needed | COMMON:195 |  /  UI-MASTER-001  /  K-11  /  Global/Screen/Component 실행 범위  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-12 | COMMON | review / candidate needed | COMMON:196 |  /  UI-MASTER-001  /  K-12  /  실행 범위가 겹치는 동일 조합 차단  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-13 | COMMON | review / candidate needed | COMMON:197 |  /  UI-MASTER-001  /  K-13  /  겹치지 않는 범위의 동일 조합 허용  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-14 | COMMON | review / candidate needed | COMMON:198 |  /  UI-MASTER-001  /  K-14  /  충돌 기능 및 범위 표시  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-15 | COMMON | review / candidate needed | COMMON:199 |  /  UI-MASTER-001  /  K-15  /  기존 등록 해제 후 신규 등록 또는 취소를 명시적으로 선택  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-16 | COMMON | review / candidate needed | COMMON:200 |  /  UI-MASTER-001  /  K-16  /  OS 예약 키 및 기본 편집 키 보호  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-17 | COMMON | review / candidate needed | COMMON:201 |  /  UI-MASTER-001  /  K-17  /  텍스트 입력 및 IME 조합 중 일반 단축키 제한  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-18 | COMMON | review / candidate needed | COMMON:202 |  /  UI-MASTER-001  /  K-18  /  Modal/Dialog 내부 입력 우선, 외부 명령 제한  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-19 | COMMON | review / candidate needed | COMMON:203 |  /  UI-MASTER-001  /  K-19  /  현재 실행 불가 기능 차단  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-20 | COMMON | review / candidate needed | COMMON:204 |  /  UI-MASTER-001  /  K-20  /  안전한 이동 기능만 키 반복 허용  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-21 | COMMON | review / candidate needed | COMMON:205 |  /  UI-MASTER-001  /  K-21  /  Tooltip에 등록 키 표시  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-22 | COMMON | review / candidate needed | COMMON:206 |  /  UI-MASTER-001  /  K-22  /  메뉴 우측에 등록 키 표시  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-23 | COMMON | review / candidate needed | COMMON:207 |  /  UI-MASTER-001  /  K-23  /  미등록은 미지정 표시  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-24 | COMMON | review / candidate needed | COMMON:208 |  /  UI-MASTER-001  /  K-24  /  키 등록 모드 중 다른 프로그램 단축키 차단  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-25 | COMMON | review / candidate needed | COMMON:209 |  /  UI-MASTER-001  /  K-25  /  Esc/취소 버튼으로 등록 취소  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-26 | COMMON | review / candidate needed | COMMON:210 |  /  UI-MASTER-001  /  K-26  /  Ctrl + Shift + S 형태 표기 통일  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-27 | COMMON | review / candidate needed | COMMON:211 |  /  UI-MASTER-001  /  K-27  /  현재 화면 사용 가능 단축키 안내 팝업  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-28 | COMMON | review / candidate needed | COMMON:212 |  /  UI-MASTER-001  /  K-28  /  적용 버튼으로 저장  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-29 | COMMON | review / candidate needed | COMMON:213 |  /  UI-MASTER-001  /  K-29  /  적용 전 취소 시 기존 설정 복원  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-30 | COMMON | review / candidate needed | COMMON:214 |  /  UI-MASTER-001  /  K-30  /  개별 초기화 시 미지정  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-31 | COMMON | review / candidate needed | COMMON:215 |  /  UI-MASTER-001  /  K-31  /  확인 후 전체 사용자 단축키 미지정  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-32 | COMMON | review / candidate needed | COMMON:216 |  /  UI-MASTER-001  /  K-32  /  재시작 시 마지막 저장값 유지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-33 | COMMON | review / candidate needed | COMMON:217 |  /  UI-MASTER-001  /  K-33  /  단축키 설정 JSON UTF-8 백업 내보내기  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-34 | COMMON | review / candidate needed | COMMON:218 |  /  UI-MASTER-001  /  K-34  /  가져오기 시 형식/충돌 검사 및 확인 후 적용  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-35 | COMMON | review / candidate needed | COMMON:219 |  /  UI-MASTER-001  /  K-35  /  설정 손상 시 정상 백업, 실패 시 미지정 복원  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-36 | COMMON | review / candidate needed | COMMON:220 |  /  UI-MASTER-001  /  K-36  /  제거/미지원 기능의 등록값 비활성화 및 안내  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| K-37 | COMMON | review / candidate needed | COMMON:221 |  /  UI-MASTER-001  /  K-37  /  삭제/종료/Export 등 기존 확인 및 검증 절차 우회 금지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-01 | COMMON | review / candidate needed | COMMON:222, WORKSPACE:382 |  /  UI-MASTER-001  /  W-01  /  Workspace 경로는 CFG-02 단일 설정 참조, 기본 프로그램 폴더 Workspace/. 이 화면에서 경로 확인 및 경로 설정 이동  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-02 | COMMON | review / candidate needed | COMMON:223, WORKSPACE:383 |  /  UI-MASTER-001  /  W-02  /  원본은 읽기 전용. 모든 편집은 작업 복사본 또는 Workspace 신규 데이터에서만  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-03 | COMMON | review / candidate needed | COMMON:224, WORKSPACE:384 |  /  UI-MASTER-001  /  W-03  /  프로젝트별 독립 작업 디렉터리 및 고유 ID, 원본 출처/ID/파일 상대경로 연결 보존  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-04 | COMMON | review / candidate needed | COMMON:225, WORKSPACE:385 |  /  UI-MASTER-001  /  W-04  /  기존 복사본 발견 시 기존 열기/별도 작업 복사본 생성/취소. 묵시적 덮어쓰기 금지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-05 | COMMON | review / candidate needed | COMMON:226, WORKSPACE:386 |  /  UI-MASTER-001  /  W-05  /  자동 저장 활성 기본. 기본 주기 5분, 선택 1/3/5/10/15분 및 비활성  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-06 | COMMON | review / candidate needed | COMMON:227, WORKSPACE:387 |  /  UI-MASTER-001  /  W-06  /  자동 저장 대상은 변경된 작업 데이터의 별도 복구 초안. 명시적 저장본 및 Export 결과에 덮어쓰지 않음  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-07 | COMMON | review / candidate needed | COMMON:228, WORKSPACE:388 |  /  UI-MASTER-001  /  W-07  /  자동 저장과 수동 저장 구분 표시. 복구 초안 존재만으로 저장 필요 상태 해제 금지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-08 | COMMON | review / candidate needed | COMMON:229, WORKSPACE:389 |  /  UI-MASTER-001  /  W-08  /  수동 저장은 검증 후 작업본에 반영, 성공한 경우에만 해당 변경의 dirty 상태 해제  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-09 | COMMON | review / candidate needed | COMMON:230, WORKSPACE:390 |  /  UI-MASTER-001  /  W-09  /  저장 실패 시 미저장 변경 유지, 재시도/경로 확인 안내, 마지막 정상 저장본 보호  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-10 | COMMON | review / candidate needed | COMMON:231, WORKSPACE:391 |  /  UI-MASTER-001  /  W-10  /  작업 파일 저장 전 임시 파일/검증/안전 교체. 여러 파일 작업 중 실패 시 복구 가능한 상태 보존  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-11 | COMMON | review / candidate needed | COMMON:232, WORKSPACE:392 |  /  UI-MASTER-001  /  W-11  /  저장 중 동시 쓰기 충돌 차단, 프로젝트 단위 작업 잠금. 다른 프로젝트 읽기 및 독립 작업 허용  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-12 | COMMON | review / candidate needed | COMMON:233, WORKSPACE:393 |  /  UI-MASTER-001  /  W-12  /  비정상 종료 후 복구 초안 감지, 복구/기존 저장본 열기/나중에 선택. 묵시적 덮어쓰기 금지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-13 | COMMON | review / candidate needed | COMMON:234, WORKSPACE:394 |  /  UI-MASTER-001  /  W-13  /  복구 초안 삭제는 명시적 확인. 정상 저장 성공 시 해당 변경을 포함하는 오래된 초안만 안전 정리  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-14 | COMMON | review / candidate needed | COMMON:235, WORKSPACE:395 |  /  UI-MASTER-001  /  W-14  /  자동 백업 기본 활성, 성공적인 명시 저장 전 이전 정상본 보존  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-15 | COMMON | review / candidate needed | COMMON:236, WORKSPACE:396 |  /  UI-MASTER-001  /  W-15  /  자동 백업 프로젝트별 최근 10개 기본, 5/10/20 선택. 정상 저장본 및 사용자가 별도 보관한 백업 제외  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-16 | COMMON | review / candidate needed | COMMON:237, WORKSPACE:397 |  /  UI-MASTER-001  /  W-16  /  백업 복원 전 현재 작업본 보호, 미저장 변경 확인. 복원 결과를 새 작업 상태로 표시  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-17 | COMMON | review / candidate needed | COMMON:238, WORKSPACE:398 |  /  UI-MASTER-001  /  W-17  /  원본 변경 감지 시 알림 및 비교 제공, 작업본 자동 덮어쓰기/자동 재병합 금지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-18 | COMMON | review / candidate needed | COMMON:239, WORKSPACE:399 |  /  UI-MASTER-001  /  W-18  /  원본 사라져도 작업본 유지. 원본 연결 누락 표시, 가능한 편집/저장 유지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-19 | COMMON | review / candidate needed | COMMON:240, WORKSPACE:400 |  /  UI-MASTER-001  /  W-19  /  프로젝트 변경·닫기 시 미저장 변경 저장/폐기/취소, 일반 Viewer 이동은 미저장 상태 보존  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-20 | COMMON | review / candidate needed | COMMON:241, WORKSPACE:401 |  /  UI-MASTER-001  /  W-20  /  프로그램 종료는 T-11 준수. 저장/Export 실패 시 종료 중단, 안전한 취소만 허용  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-21 | COMMON | review / candidate needed | COMMON:242, WORKSPACE:402 |  /  UI-MASTER-001  /  W-21  /  Workspace 삭제는 프로젝트 이름/대상/영향 확인 후 해당 작업 데이터만 처리. 원본 및 Export 결과는 삭제하지 않음  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-22 | COMMON | review / candidate needed | COMMON:243, WORKSPACE:403 |  /  UI-MASTER-001  /  W-22  /  Workspace 경로 변경 시 P-23 유지/이동/취소. 이동은 대상 권한·용량·충돌 검증 및 복사 검증 후 전환, 실패 시 기존 경로 유지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-23 | COMMON | review / candidate needed | COMMON:244, WORKSPACE:404 |  /  UI-MASTER-001  /  W-23  /  Workspace 저장 및 모드 Export는 독립. 최초 성공 Export만 완료 집계, 후속 수정/실패/결과 삭제에도 완료 상태 유지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-24 | COMMON | review / candidate needed | COMMON:245, WORKSPACE:405 |  /  UI-MASTER-001  /  W-24  /  Export 대상은 명시적으로 저장 및 검증된 작업 상태. 미저장 변경이 있으면 저장 후 진행/취소 선택  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-25 | COMMON | review / candidate needed | COMMON:246, WORKSPACE:406 |  /  UI-MASTER-001  /  W-25  /  Workspace 오류는 해당 작업만 제한, 홈/설정/다른 정상 데이터 조회 유지  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| W-26 | COMMON | review / candidate needed | COMMON:247, WORKSPACE:407 |  /  UI-MASTER-001  /  W-26  /  설정 적용/초기화는 사용자 작업본·백업·Export 결과 삭제를 유발하지 않음. 경로 기본값 변경은 P-23/26 준수  /  PLAN-06/09  /  G01/G11 / COM-AC05/07 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-01 | COMMON | review / candidate needed | COMMON:248 |  /  UI-MASTER-001  /  LG-01  /  설정 내 프로그램 정보/로그/미해결 오류 관리 영역 구분  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-02 | COMMON | review / candidate needed | COMMON:249 |  /  UI-MASTER-001  /  LG-02  /  프로그램 이름, 실제 버전, 빌드 정보, 실행 환경, 라이선스/고지 표시. 게임 버전과 구분  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-03 | COMMON | review / candidate needed | COMMON:250 |  /  UI-MASTER-001  /  LG-03  /  게임 버전·경로 상태·등록 출처 현황 및 인덱스 상태는 해당 공통 서비스 값 참조  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-04 | COMMON | review / candidate needed | COMMON:251 |  /  UI-MASTER-001  /  LG-04  /  로그는 내부 코드와 사용자 표시 메시지 분리, 현재 UI 언어로 메시지 표시 가능  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-05 | COMMON | review / candidate needed | COMMON:252 |  /  UI-MASTER-001  /  LG-05  /  발생 시각, 심각도, 코드, 분류, 메시지, 화면/기능, 출처, 관련 파일/레코드, 작업 ID(해당 시) 기록  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-06 | COMMON | review / candidate needed | COMMON:253 |  /  UI-MASTER-001  /  LG-06  /  DEBUG/INFO/WARN/ERROR 레벨 지원, 기본 INFO 이상 저장. 오류 상태는 로그 레벨과 무관하게 유지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-07 | COMMON | review / candidate needed | COMMON:254 |  /  UI-MASTER-001  /  LG-07  /  경로/로드/모드/스킨/번역/검색/Workspace/Export/설정 등 기능 분류 지원  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-08 | COMMON | review / candidate needed | COMMON:255 |  /  UI-MASTER-001  /  LG-08  /  로그 검색, 기간/레벨/분류/출처/해결 여부 필터, 최신순 기본  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-09 | COMMON | review / candidate needed | COMMON:256 |  /  UI-MASTER-001  /  LG-09  /  상세 보기, 오류 코드/메시지 복사, 관련 화면 및 경로 열기. 대상이 없으면 안내  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-10 | COMMON | review / candidate needed | COMMON:257 |  /  UI-MASTER-001  /  LG-10  /  동일 미해결 오류는 원인·대상 식별 기준으로 1건 집계, 최초/최근 발생 및 반복 횟수 기록  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-11 | COMMON | review / candidate needed | COMMON:258 |  /  UI-MASTER-001  /  LG-11  /  관련 재검사/작업 성공 등 원인 해소가 확인된 경우에만 해결 처리  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-12 | COMMON | review / candidate needed | COMMON:259 |  /  UI-MASTER-001  /  LG-12  /  로그 삭제/보존기간 만료와 미해결 오류 상태 분리, 오류 개수 임의 감소 금지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-13 | COMMON | review / candidate needed | COMMON:260 |  /  UI-MASTER-001  /  LG-13  /  로그 보존 기본 30일, 선택 7/30/90일. 만료 로그만 정리, 작업 데이터와 미해결 오류 상태 유지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-14 | COMMON | review / candidate needed | COMMON:261 |  /  UI-MASTER-001  /  LG-14  /  파일 로그 순환 저장. 파일당 10MB, 총 100MB 초기 상한 후보; 초과 시 오래된 로그부터 정리, 미해결 오류 정보 별도 유지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-15 | COMMON | review / candidate needed | COMMON:262 |  /  UI-MASTER-001  /  LG-15  /  개별/선택/전체 로그 삭제 확인. 해결 여부 및 작업 파일은 변경하지 않음  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-16 | COMMON | review / candidate needed | COMMON:263 |  /  UI-MASTER-001  /  LG-16  /  필터 결과/전체 로그 내보내기 TXT/CSV/JSON UTF-8, CFG-02 Export 경로 사용  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-17 | COMMON | review / candidate needed | COMMON:264 |  /  UI-MASTER-001  /  LG-17  /  내보내기 전 경로 등 민감 정보 가리기 기본 활성, 포함 범위 사용자 확인  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-18 | COMMON | review / candidate needed | COMMON:265 |  /  UI-MASTER-001  /  LG-18  /  로그 파일 위치 열기, 초기 경로는 앱 사용자 데이터 Logs/ 제안. 원본 및 Workspace 내부에 로그 기록하지 않음  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-19 | COMMON | review / candidate needed | COMMON:266 |  /  UI-MASTER-001  /  LG-19  /  로그에 비밀번호/토큰/불필요한 번역 원문·전체 파일 내용 저장 금지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-20 | COMMON | review / candidate needed | COMMON:267 |  /  UI-MASTER-001  /  LG-20  /  진단 정보 복사/내보내기 수동 실행, 자동 외부 전송하지 않음  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-21 | COMMON | review / candidate needed | COMMON:268 |  /  UI-MASTER-001  /  LG-21  /  로그 저장 실패 시 메모리 범위 내 오류 안내 유지, 프로그램 전체 차단 금지  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| LG-22 | COMMON | review / candidate needed | COMMON:269 |  /  UI-MASTER-001  /  LG-22  /  하단 Error 클릭은 미해결 오류 목록, Version 클릭은 프로그램 정보. 로그 화면 및 상태 동기화  /  PLAN-04/05  /  G06/G15 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-01 | COMMON | review / candidate needed | COMMON:270 |  /  UI-MASTER-001  /  EL-01  /  홈의 커뮤니티/모드/Patreon 그룹 및 사용자 정의 링크 지원  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-02 | COMMON | review / candidate needed | COMMON:271 |  /  UI-MASTER-001  /  EL-02  /  링크 고유 ID, 표시 이름, URL, 그룹, 활성 여부, 표시 순서, 기본/사용자 출처 관리  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-03 | COMMON | review / candidate needed | COMMON:272 |  /  UI-MASTER-001  /  EL-03  /  추가/수정/삭제/활성화/비활성화 및 순서 변경  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-04 | COMMON | review / candidate needed | COMMON:273 |  /  UI-MASTER-001  /  EL-04  /  기본 링크는 사용자 변경값 또는 숨김 상태로 관리, 배포 기본 리소스를 직접 수정하지 않음  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-05 | COMMON | review / candidate needed | COMMON:274 |  /  UI-MASTER-001  /  EL-05  /  언어별 기본 표시 이름/URL은 UI 언어 리소스에서 제공  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-06 | COMMON | review / candidate needed | COMMON:275 |  /  UI-MASTER-001  /  EL-06  /  사용자 재정의 > 현재 UI 언어 기본값 > 영어 기본값. 사용자 비활성/숨김은 최우선으로 유지하여 대체 링크가 다시 표시되지 않음  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-07 | COMMON | review / candidate needed | COMMON:276 |  /  UI-MASTER-001  /  EL-07  /  기본 URL은 사용자 제공 전까지 미등록, 유효 URL 없는 항목 홈에서 숨김  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-08 | COMMON | review / candidate needed | COMMON:277 |  /  UI-MASTER-001  /  EL-08  /  신규/변경 URL은 HTTP/HTTPS만 허용, 정상 URL 구조 검사. 파일/스크립트 등 다른 스킴 차단  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-09 | COMMON | review / candidate needed | COMMON:278 |  /  UI-MASTER-001  /  EL-09  /  사용자가 클릭할 때만 OS 기본 브라우저로 실행, 앱 실행 시 자동 접속하지 않음  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-10 | COMMON | review / candidate needed | COMMON:279 |  /  UI-MASTER-001  /  EL-10  /  링크 이름과 도메인/URL을 설정 및 Tooltip에서 확인 가능  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-11 | COMMON | review / candidate needed | COMMON:280 |  /  UI-MASTER-001  /  EL-11  /  연결 상태 확인은 선택적 수동 브라우저 열기로 수행, 네트워크 불통만으로 등록 차단하지 않음  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-12 | COMMON | review / candidate needed | COMMON:281 |  /  UI-MASTER-001  /  EL-12  /  브라우저 열기 실패 시 오류 안내, URL 복사 지원, 다른 기능 사용 유지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-13 | COMMON | review / candidate needed | COMMON:282 |  /  UI-MASTER-001  /  EL-13  /  UI 언어 변경 및 언어 리소스 갱신에도 사용자 추가/변경/숨김/순서 유지  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-14 | COMMON | review / candidate needed | COMMON:283 |  /  UI-MASTER-001  /  EL-14  /  개별 기본 링크 재정의 초기화 또는 전체 기본값 복원. 사용자 링크 삭제 여부 별도 확인  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| EL-15 | COMMON | review / candidate needed | COMMON:284 |  /  UI-MASTER-001  /  EL-15  /  적용 버튼으로 저장, 적용 전 취소 시 기존값 복원. 게임/모드 파일 변경 없음  /  PLAN-05  /  G06 (관련 조건만)  /  개별 AC 후보: 해당 원문 동작·기본값·제약 확인; 미실행  /  |
| HERO-001 | HERO | review / candidate needed | HERO:9, HERO:255 | - HERO-001 — 기본정보 — 뷰어 REQ-HERO-020, 구성 HB-001, 카드 HC-004\~005 — 대응 |
| HERO-002 | HERO | review / candidate needed | HERO:10, HERO:256 | - HERO-002 — Skill — 구성 HB-002, 뷰어 REQ-HERO-040\~043/HV-RANGE-001\~003 — 대응 |
| HERO-003 | HERO | review / candidate needed | HERO:11, HERO:257 | - HERO-003 — 전용 장신구 — 구성 HB-003 — 대응 |
| HERO-004 | HERO | review / candidate needed | HERO:12, HERO:258 | - HERO-004 — 세트 — 구성 HB-004 — 대응 |
| HERO-005 | HERO | review / candidate needed | HERO:13, HERO:291 | - HERO-005 — 이벤트 — 도감 HD-004\~005, 설정 HSET-CORE-004 — 대응 |
| HERO-006 | HERO | review / candidate needed | HERO:14, HERO:292 | - HERO-006 — 대사 — 도감 HD-001, 설정 HSET-009 후보 — 대응 |
| HERO-007 | HERO | review / candidate needed | HERO:15 | - HERO-007 — Skin — 스킨 HS-01, 뷰어 REQ-HERO-030\~033 — 대응 |
| HERO-008 | HERO | review / candidate needed | HERO:16 | - HERO-008 — Skin 적용 — 스킨 HS-06\~07/20, 뷰어 REQ-HERO-031/050 — 대응 |
| HERO-009 | HERO | review / candidate needed | HERO:17, HERO:293 | - HERO-009 — 전용 몬스터 — 도감 HD-007 — 대응 |
| HERO-010 | HERO | review / candidate needed | HERO:18, HERO:259 | - HERO-010 — 역할군 메타 — 구성 HB-011 후보, 설정 HSET-001 후보 — 담당 미확정 |
| HERO-VIS-001 | HERO | review / candidate needed | HERO:19 | - HERO-VIS-001\~005 — 이미지/애니메이션 표시 — 뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보 — 그룹 대응, 개별 원문 미확보 |
| HERO-VIS-002 | HERO | review / candidate needed | HERO:19 | - HERO-VIS-001\~005 — 이미지/애니메이션 표시 — 뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보 — 그룹 대응, 개별 원문 미확보 |
| HERO-VIS-003 | HERO | review / candidate needed | HERO:19 | - HERO-VIS-001\~005 — 이미지/애니메이션 표시 — 뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보 — 그룹 대응, 개별 원문 미확보 |
| HERO-VIS-004 | HERO | review / candidate needed | HERO:19 | - HERO-VIS-001\~005 — 이미지/애니메이션 표시 — 뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보 — 그룹 대응, 개별 원문 미확보 |
| HERO-VIS-005 | HERO | review / candidate needed | HERO:19 | - HERO-VIS-001\~005 — 이미지/애니메이션 표시 — 뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보 — 그룹 대응, 개별 원문 미확보 |
| HERO-NAME-001 | HERO | review / candidate needed | HERO:20 | - HERO-NAME-001\~004 — 원문 이름·언어 설정 — 표시·검색·표기 변경 — 원문과 표시값 분리, 양쪽 검색, 원본 불변 — 미검증 |
| HERO-NAME-002 | HERO | review / candidate needed | HERO:20 | - HERO-NAME-001\~004 — 원문 이름·언어 설정 — 표시·검색·표기 변경 — 원문과 표시값 분리, 양쪽 검색, 원본 불변 — 미검증 |
| HERO-NAME-003 | HERO | review / candidate needed | HERO:20 | - HERO-NAME-001\~004 — 원문 이름·언어 설정 — 표시·검색·표기 변경 — 원문과 표시값 분리, 양쪽 검색, 원본 불변 — 미검증 |
| HERO-NAME-004 | HERO | review / candidate needed | HERO:20 | - HERO-NAME-001\~004 — 원문 이름·언어 설정 — 표시·검색·표기 변경 — 원문과 표시값 분리, 양쪽 검색, 원본 불변 — 미검증 |
| HERO-LINK-01 | HERO | review / candidate needed | HERO:48 | - HERO-LINK-01 — 몬스터 — Viewer의 실제 적 대상 선택, 점유·스탯·저항·리소스 참조, 상세 이동 |
| HERO-LINK-02 | HERO | review / candidate needed | HERO:49 | - HERO-LINK-02 — 장신구/세트 — 구성 장착 조건·효과 조회, 전용 장신구 도감 및 상세 이동 |
| HERO-LINK-03 | HERO | review / candidate needed | HERO:50 | - HERO-LINK-03 — Effect/Buff — 스킬·장비·상태 효과 정의 참조, 현재/가능 효과 구분, 역참조 |
| HERO-LINK-04 | HERO | review / candidate needed | HERO:51 | - HERO-LINK-04 — 기벽/질병/성향/미덕 — 영웅 상태·스탯 영향·조건 참조, 검증된 관계 조회 |
| HERO-LINK-05 | HERO | review / candidate needed | HERO:52 | - HERO-LINK-05 — 마을/건물/이벤트 — 강화·이용 조건·비용·회복·전용 이벤트 및 대사 참조 |
| HERO-LINK-06 | HERO | review / candidate needed | HERO:53 | - HERO-LINK-06 — 던전/퀘스트/Encounter — 영웅 관련 콘텐츠의 직접 근거 조회 및 이동 |
| HERO-LINK-07 | HERO | review / candidate needed | HERO:54 | - HERO-LINK-07 — 골동품/아이템 — 영웅 기벽·효과·상호작용 조건을 근거로 간접 연동 후보; 실제 관계 미검증 |
| HERO-LINK-08 | HERO | review / candidate needed | HERO:55 | - HERO-LINK-08 — Localization/리소스 — 공통 번역·이미지·애니메이션 참조 |
| HERO-LINK-09 | HERO | review / candidate needed | HERO:56 | - HERO-LINK-09 — 모드 생성/내보내기 — 검증 Workspace 및 의존성 전달, 최종 출력 분리 |
| HL-001 | HERO | review / candidate needed | HERO:96, HERO:105, HERO:120, HERO:864 | - HL-001 — 기본 6열, 좁은 화면 열 축소, 횡스크롤 전환 및 복귀 상태 유지 |
| HL-002 | HERO | review / candidate needed | HERO:97, HERO:106, HERO:120 | - HL-002\~004 — 이미지 3단계 fallback, 우측 하단 이름/ID, 선택 출처의 카드 호출 |
| HL-003 | HERO | review / candidate needed | HERO:97, HERO:107, HERO:120 | - HL-002\~004 — 이미지 3단계 fallback, 우측 하단 이름/ID, 선택 출처의 카드 호출 |
| HL-004 | HERO | review / candidate needed | HERO:97, HERO:108, HERO:120 | - HL-002\~004 — 이미지 3단계 fallback, 우측 하단 이름/ID, 선택 출처의 카드 호출 |
| HL-005 | HERO | review / candidate needed | HERO:98, HERO:109, HERO:121 | - HL-005\~006 — 지정 검색 대상 일치, 정렬 집계 중복 제외, 역순·동률·누락값 규칙 적용 |
| HL-006 | HERO | review / candidate needed | HERO:98, HERO:110, HERO:121 | - HL-005\~006 — 지정 검색 대상 일치, 정렬 집계 중복 제외, 역순·동률·누락값 규칙 적용 |
| HL-007 | HERO | review / candidate needed | HERO:99, HERO:111, HERO:121, HERO:867 | - HL-007 — 4개 출처 및 전체 필터, Save 슬롯별 현재 보유 클래스 조회, 실패·출처 불명 안내 |
| HL-008 | HERO | review / candidate needed | HERO:100, HERO:112, HERO:121, HERO:868 | - HL-008 — Pin 상단·재실행 유지, 즐겨찾기 독립 등록 및 공통 화면 동기화 |
| HC-001 | HERO | review / candidate needed | HERO:101, HERO:113, HERO:122 | - HC-001\~003 — 현재 카드 한정 강조, 배경 fallback 및 독립 표시 토글 |
| HC-002 | HERO | review / candidate needed | HERO:101, HERO:114, HERO:122 | - HC-001\~003 — 현재 카드 한정 강조, 배경 fallback 및 독립 표시 토글 |
| HC-003 | HERO | review / candidate needed | HERO:101, HERO:115, HERO:122 | - HC-001\~003 — 현재 카드 한정 강조, 배경 fallback 및 독립 표시 토글 |
| HC-004 | HERO | review / candidate needed | HERO:102, HERO:116, HERO:122 | - HC-004\~005 — 기존 능력치 8종 및 저항력 8종 아이콘 4×2, 누락값은 미확인 표시 |
| HC-005 | HERO | review / candidate needed | HERO:102, HERO:117, HERO:122 | - HC-004\~005 — 기존 능력치 8종 및 저항력 8종 아이콘 4×2, 누락값은 미확인 표시 |
| HC-006 | HERO | review / candidate needed | HERO:103, HERO:118, HERO:123, HERO:871, HERO:905 | - HC-006 — 5개 목적지의 선택 레코드·출처 유지, 미구현 안내, 이전 상태 복원 |
| HC-007 | HERO | review / candidate needed | HERO:104, HERO:119, HERO:124, HERO:872, HERO:906 | - HC-007 — 복사 범위 미리보기, 기본 Skip, 결과 보고, 설정 연동, 원본 불변 |
| HV-MODE-001 | HERO | review / candidate needed | HERO:146 | - HV-MODE-001\~003 — 공통 — 최초 기본 진입, 버튼으로 독립 확장 화면 전환 및 복귀 — 사용자 결정 |
| HV-MODE-002 | HERO | review / candidate needed | HERO:146 | - HV-MODE-001\~003 — 공통 — 최초 기본 진입, 버튼으로 독립 확장 화면 전환 및 복귀 — 사용자 결정 |
| HV-MODE-003 | HERO | review / candidate needed | HERO:146 | - HV-MODE-001\~003 — 공통 — 최초 기본 진입, 버튼으로 독립 확장 화면 전환 및 복귀 — 사용자 결정 |
| HV-MODE-004 | HERO | review / candidate needed | HERO:147 | - HV-MODE-004\~005 — 공통 — 유효 영웅·스킨·스킬 및 속도·반복·표시 설정 유지, 전환 시 재생 정지, 확장 데이터 지연 로드 — 추천 |
| HV-MODE-005 | HERO | review / candidate needed | HERO:147 | - HV-MODE-004\~005 — 공통 — 유효 영웅·스킨·스킬 및 속도·반복·표시 설정 유지, 전환 시 재생 정지, 확장 데이터 지연 로드 — 추천 |
| REQ-HERO-010 | HERO | review / candidate needed | HERO:148 | - REQ-HERO-010\~012 — 공통 — 실제 Hero 목록, 이름·ID·Localization 검색 Dropdown, roster Portrait 및 언어 이름, ID fallback — 기존 |
| REQ-HERO-011 | HERO | review / candidate needed | HERO:148 | - REQ-HERO-010\~012 — 공통 — 실제 Hero 목록, 이름·ID·Localization 검색 Dropdown, roster Portrait 및 언어 이름, ID fallback — 기존 |
| REQ-HERO-012 | HERO | review / candidate needed | HERO:148 | - REQ-HERO-010\~012 — 공통 — 실제 Hero 목록, 이름·ID·Localization 검색 Dropdown, roster Portrait 및 언어 이름, ID fallback — 기존 |
| REQ-HERO-020 | HERO | review / candidate needed | HERO:149 | - REQ-HERO-020 — 기본 — Data ID, Source, Localization, Skin, Combat Skill, Action/Animation, Weapon/Armour, Art Resource, Related Files; Basic/Source/Raw/Localization/User Changes/Related 조회 — 기존 |
| REQ-HERO-030 | HERO | review / candidate needed | HERO:150 | - REQ-HERO-030\~033 — 공통 — 실제 Skin 목록·Portrait, Backend default\_skin\_id: 사용자 변경 > 명시 메타 > ID 정렬 첫 항목 — 기존 |
| REQ-HERO-031 | HERO | review / candidate needed | HERO:150 | - REQ-HERO-030\~033 — 공통 — 실제 Skin 목록·Portrait, Backend default\_skin\_id: 사용자 변경 > 명시 메타 > ID 정렬 첫 항목 — 기존 |
| REQ-HERO-032 | HERO | review / candidate needed | HERO:150 | - REQ-HERO-030\~033 — 공통 — 실제 Skin 목록·Portrait, Backend default\_skin\_id: 사용자 변경 > 명시 메타 > ID 정렬 첫 항목 — 기존 |
| REQ-HERO-033 | HERO | review / candidate needed | HERO:150 | - REQ-HERO-030\~033 — 공통 — 실제 Skin 목록·Portrait, Backend default\_skin\_id: 사용자 변경 > 명시 메타 > ID 정렬 첫 항목 — 기존 |
| REQ-HERO-040 | HERO | review / candidate needed | HERO:151 | - REQ-HERO-040\~043 — 기본/확장 — 실제 Skill/Action 목록, 직접 선택, 근거 있는 action/fx 연동 — 기존 |
| REQ-HERO-041 | HERO | review / candidate needed | HERO:151 | - REQ-HERO-040\~043 — 기본/확장 — 실제 Skill/Action 목록, 직접 선택, 근거 있는 action/fx 연동 — 기존 |
| REQ-HERO-042 | HERO | review / candidate needed | HERO:151 | - REQ-HERO-040\~043 — 기본/확장 — 실제 Skill/Action 목록, 직접 선택, 근거 있는 action/fx 연동 — 기존 |
| REQ-HERO-043 | HERO | review / candidate needed | HERO:151 | - REQ-HERO-040\~043 — 기본/확장 — 실제 Skill/Action 목록, 직접 선택, 근거 있는 action/fx 연동 — 기존 |
| REQ-HERO-050 | HERO | review / candidate needed | HERO:152 | - REQ-HERO-050\~052 — 기본/확장 — SKEL/Atlas/PNG/FX 로드, 실제 animation 이름, Spine Preview — 기존 |
| REQ-HERO-051 | HERO | review / candidate needed | HERO:152 | - REQ-HERO-050\~052 — 기본/확장 — SKEL/Atlas/PNG/FX 로드, 실제 animation 이름, Spine Preview — 기존 |
| REQ-HERO-052 | HERO | review / candidate needed | HERO:152 | - REQ-HERO-050\~052 — 기본/확장 — SKEL/Atlas/PNG/FX 로드, 실제 animation 이름, Spine Preview — 기존 |
| REQ-HERO-060 | HERO | review / candidate needed | HERO:153 | - REQ-HERO-060\~061 — 기본/확장 — Play/Pause/Stop/Reset/Loop/Speed/Seek, 시간 기반 Δt 또는 확인된 keyframe; 원본 frame index API 가정 금지 — 기존 |
| REQ-HERO-061 | HERO | review / candidate needed | HERO:153 | - REQ-HERO-060\~061 — 기본/확장 — Play/Pause/Stop/Reset/Loop/Speed/Seek, 시간 기반 Δt 또는 확인된 keyframe; 원본 frame index API 가정 금지 — 기존 |
| REQ-HERO-070 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-071 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-072 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-073 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-074 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-075 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-076 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-077 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-078 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-079 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-080 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-081 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| REQ-HERO-082 | HERO | review / candidate needed | HERO:154 | - REQ-HERO-070\~082 — 기본/확장 — Horizontal Flip, 실제 Bone, Background, Pan/Zoom, Keyboard Focus; Vector Phase 1 제외 — 기존 |
| HV-RANGE-001 | HERO | review / candidate needed | HERO:155 | - HV-RANGE-001 — 기본/확장 — 선택 스킬 사용 가능 아군 1\~4열 표시 — 기존 |
| HV-RANGE-002 | HERO | review / candidate needed | HERO:156 | - HV-RANGE-002 — 기본/확장 — 공격·회복·지원 대상 위치, 단일/다중, 자신/아군/적군/무작위 유형 표시 — 기존 |
| REQ-HERO-090 | HERO | review / candidate needed | HERO:157 | - REQ-HERO-090\~092 — 기본 — FileRef Path/Absolute Path(가능 시)/Type/Source/Exists, 읽기 전용 내부 Viewer·OS 탐색기 열기 — 기존 |
| REQ-HERO-091 | HERO | review / candidate needed | HERO:157 | - REQ-HERO-090\~092 — 기본 — FileRef Path/Absolute Path(가능 시)/Type/Source/Exists, 읽기 전용 내부 Viewer·OS 탐색기 열기 — 기존 |
| REQ-HERO-092 | HERO | review / candidate needed | HERO:157 | - REQ-HERO-090\~092 — 기본 — FileRef Path/Absolute Path(가능 시)/Type/Source/Exists, 읽기 전용 내부 Viewer·OS 탐색기 열기 — 기존 |
| REQ-HERO-100 | HERO | review / candidate needed | HERO:158 | - REQ-HERO-100\~102 — 기본 — Drop → WorkspaceService Import, 충돌 기본 Skip·알림, 명시 덮어쓰기는 별도 검토 — 기존 |
| REQ-HERO-101 | HERO | review / candidate needed | HERO:158 | - REQ-HERO-100\~102 — 기본 — Drop → WorkspaceService Import, 충돌 기본 Skip·알림, 명시 덮어쓰기는 별도 검토 — 기존 |
| REQ-HERO-102 | HERO | review / candidate needed | HERO:158 | - REQ-HERO-100\~102 — 기본 — Drop → WorkspaceService Import, 충돌 기본 Skip·알림, 명시 덮어쓰기는 별도 검토 — 기존 |
| HV-DESC-001 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-002 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-003 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-004 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-005 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-006 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-007 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-DESC-008 | HERO | review / candidate needed | HERO:159 | - HV-DESC-001\~008 — 공통 — Hover Toggle, Tooltip/Rich Tooltip, 클릭 Popover 또는 상세 패널, 이탈 닫기, Pin, ESC, Hover OFF에서도 클릭 가능 — 기존 |
| HV-BUILD-001 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-002 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-003 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-004 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-005 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-006 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-007 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-BUILD-008 | HERO | review / candidate needed | HERO:160 | - HV-BUILD-001\~008 — 확장 — Hero Build 기본/사용자/세이브 구성, 최종 능력치·스킬 레벨·장비·장신구·기벽·질병·효과 참조 — 기존 연동 |
| HV-FORMATION-001 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-002 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-003 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-004 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-005 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-006 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-007 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-008 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-009 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-FORMATION-010 | HERO | review / candidate needed | HERO:161 | - HV-FORMATION-001\~010 — 확장 — 아군/적군 최대 4열, 슬롯 선택·Drag & Drop, 실제 점유 크기, 중복 클래스·개체 ID, 빈 슬롯, 초기화, 유효성 검사, 행동 영웅 선택 — 추천 |
| HV-TARGET-001 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-002 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-003 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-004 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-005 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-006 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-007 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-TARGET-008 | HERO | review / candidate needed | HERO:162 | - HV-TARGET-001\~008 — 확장 — 실제 몬스터 선택, HP/PROT, Dodge/저항/효과 조회, 확인된 대기·피격·사망 애니메이션/FX, 관련 링크 — 기존 HP/PROT·링크; 나머지 추천 |
| HV-RANGE-003 | HERO | review / candidate needed | HERO:163 | - HV-RANGE-003 — 확장 — 현재 배치 기반 스킬 사용 가능 여부 및 유효 대상 판별 — 기존 |
| HV-PARTY-001 | HERO | review / candidate needed | HERO:164 | - HV-PARTY-001 — 확장 — 원본 규칙 일치 시 파티 이름 표시 — 기존 |
| HV-RESULT-001 | HERO | review / candidate needed | HERO:165 | - HV-RESULT-001 — 확장 — 구성 최종 능력치·선택 스킬·대상 방어력/HP 기반 피해량 및 잔여 HP — 기존 |
| HV-RESULT-002 | HERO | review / candidate needed | HERO:166 | - HV-RESULT-002 — 확장 — Skill/Effect/Monster 바로가기 및 기존 애니메이션 유지 — 기존 |
| HV-RESULT-003 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-004 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-005 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-006 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-007 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-008 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-009 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-010 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HV-RESULT-011 | HERO | review / candidate needed | HERO:167 | - HV-RESULT-003\~011 — 확장 — 명중/회피, 치명타, HP·스트레스 회복, 버프, 디버프, 상태 이상, 이동, 저항, 다중 대상 및 조건부 효과 결과 — 추천, 기술 검증 필요 |
| HB-001 | HERO | review / candidate needed | HERO:216, HERO:914 | - HB-001 — 영웅 ID·출처·레벨·장비 — 기본 스탯 조회 및 레벨·무기·방어구 단계 가상 변경 — Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance 및 Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap 저항력 표시; 레벨·무기·방어구 단계 구분 — P0 |
| HB-002 | HERO | review / candidate needed | HERO:217, HERO:915 | - HB-002 — 전투·야영 스킬 및 레벨 — 스킬 선택·레벨 가상 변경 및 조건 조회 — 전투 스킬 사용 가능 아군 1\~4열, 아군/적군 대상 위치, 단일·다중·자신·무작위 등 실제 대상 유형과 레벨 표시; 야영 스킬은 별도 실제 사용 조건 표시 — P0 |
| HB-003 | HERO | review / candidate needed | HERO:218, HERO:916 | - HB-003 — 장신구 및 클래스 조건 — 일반·전용 장신구 가상 장착 — 전용 조건·효과·관련 링크 표시 — P0 |
| HB-004 | HERO | review / candidate needed | HERO:219, HERO:917 | - HB-004 — 장신구 세트 — 세트 조건 판정 — 세트 충족 여부 및 효과 표시 — P0 |
| HB-005 | HERO | review / candidate needed | HERO:220, HERO:918 | - HB-005 — 기벽·질병·효과·스킬 — 가상 적용 및 효과 구분 — 현재 적용 효과와 부여 가능 효과 분리; 기절·출혈·중독·표식·이동 등 표시 — P0 |
| HB-006 | HERO | review / candidate needed | HERO:221, HERO:919 | - HB-006 — 기본 스탯 및 가상 구성 — 검증된 조건·효과 기반 계산 — 기본값·최종값 구분, 영웅 뷰어에 최종값·스킬 범위·대상 유형 전달; 미검증 값 명시 — P0 |
| HB-007 | HERO | review / candidate needed | HERO:222, HERO:920 | - HB-007 — 건물·영웅·기벽·효과 — 관련 건물 조회 — 장비/스킬 강화·치료·스트레스 해소, 이용 제한·비용·회복량·조건 중 근거 있는 값 및 링크 — P1 |
| HB-008 | HERO | review / candidate needed | HERO:223, HERO:921 | - HB-008 — 전역/화면별 설정·Hover·클릭 — 설명 토글·짧은/상세 설명·Pin·ESC — 화면별 설정 우선; Hover 이탈 닫힘, Pin 유지, ESC 닫힘, OFF에서도 클릭 상세 및 관련 링크; 존재하는 수치·조건·지속·범위·출처 표시 — P1 |
| HB-009 | HERO | review / candidate needed | HERO:224, HERO:922 | - HB-009 — 기본/사용자/세이브 모드 — 모드 선택 및 슬롯→클래스→캐릭터 선택 — 동일 클래스 복수 캐릭터 Dropdown, 이름·레벨 및 고유 ID 구분; 별도 사이드바 없음 — P0 |
| HB-010 | HERO | review / candidate needed | HERO:225, HERO:923 | - HB-010 — 세이브 및 게임/모드 정의 — 읽기 전용 조회·가상 복사 — 이름·ID·클래스·레벨·XP·HP·스트레스·장비·스킬·장신구·기벽·질병·효과·스킨·특수 상태 중 추출 가능한 값; 저장값/계산값 구분, 원본 불변, 뷰어 전달 — P1 |
| SM-001 | HERO | review / candidate needed | HERO:231, HERO:243 | - SM-001 — 고유 규칙 및 관련 데이터 탐색 |
| SM-002 | HERO | review / candidate needed | HERO:232, HERO:244 | - SM-002 — 존재하는 영웅만 표시 |
| SM-003 | HERO | review / candidate needed | HERO:233, HERO:245 | - SM-003 — 복수 메커니즘 지원 |
| SM-004 | HERO | review / candidate needed | HERO:234, HERO:246 | - SM-004 — 형태·태세·자원·단계 상태 표시 |
| SM-005 | HERO | review / candidate needed | HERO:235, HERO:247 | - SM-005 — 발동 조건·사용 제한 표시 |
| SM-006 | HERO | review / candidate needed | HERO:236, HERO:248 | - SM-006 — 지원 가능한 가상 상태 변경 |
| SM-007 | HERO | review / candidate needed | HERO:237, HERO:249 | - SM-007 — 최종 능력치 연동 |
| SM-008 | HERO | review / candidate needed | HERO:238, HERO:250 | - SM-008 — 사용 가능 스킬 연동 |
| SM-009 | HERO | review / candidate needed | HERO:239, HERO:251 | - SM-009 — 뷰어에 상태 및 관련 데이터 전달 |
| SM-010 | HERO | review / candidate needed | HERO:240, HERO:252, HERO:290, HERO:947 | - SM-010 — 도감 배경·스토리·전용 콘텐츠 연결 |
| SM-011 | HERO | review / candidate needed | HERO:241, HERO:253 | - SM-011 — 원본·모드 동일 기준 |
| SM-012 | HERO | review / candidate needed | HERO:242, HERO:254 | - SM-012 — 분석 불가·미지원 구분 |
| HD-001 | HERO | review / candidate needed | HERO:279, HERO:936 | - HD-001 — 상황별 대사·언어·기본 이름 — 전투·야영·상호작용·이동·소개·강화 대사 조회·검색 — 기본 이름(클래스) 표시, 두 이름 별도 데이터 및 현재 언어 적용; 작성·번역·수정은 설정 — P0 |
| HD-002 | HERO | review / candidate needed | HERO:280, HERO:937 | - HD-002 — 스토리·일지·배경 자료 — 근거 있는 배경 및 일지 조회 — 관련 콘텐츠 설명 및 링크; 영웅 간 기본 관계 생성 없음 — P0 |
| HD-003 | HERO | review / candidate needed | HERO:281, HERO:938 | - HD-003 — 파티 정의·영웅 ID — 해당 영웅 포함 파티 조회 — 실제 파티 이름 및 구성원, 뷰어 매칭/설정 편집 연동 — P1 |
| HD-004 | HERO | review / candidate needed | HERO:282, HERO:939 | - HD-004 — 전용 마을 이벤트·건물 — 영입 등 마을 이벤트 및 관련 건물 조회 — 이벤트 이름·설명·발동·진행·결과·보상 중 근거 있는 값, 건물 설명과 링크, 구성과 동일 원본 참조 — P1 |
| HD-005 | HERO | review / candidate needed | HERO:283, HERO:940 | - HD-005 — 전용 특수 이벤트 — 야영·전투·던전 이벤트를 별도 영역으로 조회 — 이름·설명·발동·진행·결과·보상 중 근거 있는 값 및 관련 링크; 특수 메커니즘과 구분 — P1 |
| HD-006 | HERO | review / candidate needed | HERO:284, HERO:941 | - HD-006 — 이벤트 탐색 결과 — 존재·미존재·실패 구분 — 미존재 영역 숨김, 탐색 실패 별도 표시; 원본·모드 동일 기준 — P0 |
| HD-007 | HERO | review / candidate needed | HERO:285, HERO:942 | - HD-007 — 전용/관련 데이터 참조 — 더보기 유형별 요약 — 몬스터·보스·인카운터·일지·퀘스트·버프/디버프·효과·아이템·장신구·기벽·질병 등 이름·짧은 요약·링크; 상세 편집 없음 — P1 |
| HS-15 | HERO | review / candidate needed | HERO:318, HERO:320, HERO:331, HERO:342 | - HS-15 — 낮은 숫자 FX 우선, 동순위 충돌은 사용자 해결. 게임 로드 순서와 별개 |
| HS-20 | HERO | review / candidate needed | HERO:319, HERO:338, HERO:348 | - HS-20 — Workspace 검증 후 사용자 지정 경로 Export. 기존 생성 팩 교체 확인 및 백업 필수 |
| HS-12 | HERO | review / candidate needed | HERO:320, HERO:330, HERO:341 | - HS-12\~16 — 필수 병합 호환성 미확인 시 출력 차단. 재생 상태와 병합 상태 독립. 강제 포함으로 안전 검사 우회 금지 |
| HS-13 | HERO | review / candidate needed | HERO:320, HERO:330, HERO:341 | - HS-12\~16 — 필수 병합 호환성 미확인 시 출력 차단. 재생 상태와 병합 상태 독립. 강제 포함으로 안전 검사 우회 금지 |
| HS-14 | HERO | review / candidate needed | HERO:320, HERO:331, HERO:342 | - HS-12\~16 — 필수 병합 호환성 미확인 시 출력 차단. 재생 상태와 병합 상태 독립. 강제 포함으로 안전 검사 우회 금지 |
| HS-16 | HERO | review / candidate needed | HERO:320, HERO:332, HERO:343 | - HS-12\~16 — 필수 병합 호환성 미확인 시 출력 차단. 재생 상태와 병합 상태 독립. 강제 포함으로 안전 검사 우회 금지 |
| HS-03 | HERO | review / candidate needed | HERO:328, HERO:347 | - HS-03 — 스킨 미리보기 및 공통 Runtime 연동 — 승인 — 검증 필요 |
| HS-08 | HERO | review / candidate needed | HERO:329, HERO:339 | - HS-08\~10 — 팔레트 자동·수동 배정 및 잠금 — 승인 — 검증 필요 |
| HS-09 | HERO | review / candidate needed | HERO:329, HERO:339 | - HS-08\~10 — 팔레트 자동·수동 배정 및 잠금 — 승인 — 검증 필요 |
| HS-10 | HERO | review / candidate needed | HERO:329, HERO:339 | - HS-08\~10 — 팔레트 자동·수동 배정 및 잠금 — 승인 — 검증 필요 |
| HS-18 | HERO | review / candidate needed | HERO:333, HERO:345 | - HS-18 — 스킨 구성 저장·복원 — 승인 — 검증 필요 |
| HS-19 | HERO | review / candidate needed | HERO:334, HERO:346 | - HS-19 — 스킨 팩 생성 및 백업·복구 — 승인 — 검증 필요 |
| HS-01 | HERO | review / candidate needed | HERO:335 | - HS-01 — 스킨 탐색 및 선택 — Hero ID, Source — 실제 스킨 목록, 출처, 경로, Portrait 및 선택 상태 표시 |
| HS-06 | HERO | review / candidate needed | HERO:336 | - HS-06 — 팔레트 배열 — 선택 스킨 — 영웅별 팔레트 구성 및 배열 설정, 변경 결과 표시 |
| HS-07 | HERO | review / candidate needed | HERO:337 | - HS-07 — 스킨 병합 — 복수 스킨 — 동일 영웅의 스킨을 하나의 구성으로 병합하고 Workspace에 저장 |
| HS-11 | HERO | review / candidate needed | HERO:340 | - HS-11 — 선택 관리 — 스킨 포함·제외, 검색·정렬·출처 및 호환성 필터 |
| HS-17 | HERO | review / candidate needed | HERO:344 | - HS-17 — 가져오기 — 외부 파일·폴더를 공통 WorkspaceService로 가져오기 |
| HS-01-01 | HERO | review / candidate needed | HERO:349 | - HS-01-01 — 영웅 선택 — 기본·모드 영웅 선택 |
| HS-01-02 | HERO | review / candidate needed | HERO:350 | - HS-01-02 — 전체 탐색 — 등록된 데이터 소스에서 스킨 탐색 |
| HS-01-03 | HERO | review / candidate needed | HERO:351 | - HS-01-03 — 개별 탐색 — 특정 데이터 소스 또는 모드 탐색 |
| HS-01-04 | HERO | review / candidate needed | HERO:352 | - HS-01-04 — 스킨 식별 — 영웅 ID, 스킨 폴더, 원본 팔레트 식별 |
| HS-01-05 | HERO | review / candidate needed | HERO:353 | - HS-01-05 — 리소스 식별 — 스킨 관련 이미지·Spine·FX 파일 연결 |
| HS-01-06 | HERO | review / candidate needed | HERO:354 | - HS-01-06 — 출처 식별 — 원본 모드 및 파일 경로 확인 |
| HS-01-07 | HERO | review / candidate needed | HERO:355 | - HS-01-07 — 목록 갱신 — 재탐색을 통한 변경사항 반영 |
| HS-01-08 | HERO | review / candidate needed | HERO:356 | - HS-01-08 — 기본 스킨 — 영웅 뷰어와 동일한 기본 스킨 규칙 적용 |
| HS-01-09 | HERO | review / candidate needed | HERO:357 | - HS-01-09 — 탐색 상태 — 진행 상태, 발견 수, 오류 표시 |
| HS-01-10 | HERO | review / candidate needed | HERO:358 | - HS-01-10 — 중복 후보 — 동일 팔레트라도 출처별 개별 후보 유지 |
| HS-11-01 | HERO | review / candidate needed | HERO:359 | - HS-11-01 — 검색 — 영웅명, 영웅 ID, 스킨명, 모드명, Workshop ID, 폴더명 |
| HS-11-02 | HERO | review / candidate needed | HERO:360 | - HS-11-02 — 정렬 — 이름, 영웅, 출처, 원본 슬롯, 호환성 |
| HS-11-03 | HERO | review / candidate needed | HERO:361 | - HS-11-03 — 영웅 필터 — 전체·특정 영웅 |
| HS-11-04 | HERO | review / candidate needed | HERO:362 | - HS-11-04 — 출처 필터 — 데이터 소스 및 모드 |
| HS-11-05 | HERO | review / candidate needed | HERO:363 | - HS-11-05 — 호환성 필터 — 호환성 분류별 조회 |
| HS-11-06 | HERO | review / candidate needed | HERO:364 | - HS-11-06 — 선택 필터 — 전체·선택·미선택 |
| HS-11-07 | HERO | review / candidate needed | HERO:365 | - HS-11-07 — 오류 필터 — 정상·경고·오류·미확인 |
| HS-11-08 | HERO | review / candidate needed | HERO:366 | - HS-11-08 — 조건 초기화 — 검색·필터 초기화 |
| HS-11-09 | HERO | review / candidate needed | HERO:367 | - HS-11-09 — 결과 수 — 전체·검색 결과·선택 수 표시 |
| HS-11-10 | HERO | review / candidate needed | HERO:368 | - HS-11-10 — 개별 선택 — 스킨 병합 대상 포함·제외 |
| HS-11-11 | HERO | review / candidate needed | HERO:369 | - HS-11-11 — 다중 선택 — 복수 스킨 선택 |
| HS-11-12 | HERO | review / candidate needed | HERO:370 | - HS-11-12 — 일괄 선택 — 현재 검색·필터 결과 전체 선택 |
| HS-11-13 | HERO | review / candidate needed | HERO:371 | - HS-11-13 — 선택 해제 — 개별·일괄 선택 해제 |
| HS-11-14 | HERO | review / candidate needed | HERO:372 | - HS-11-14 — 선택 유지 — 검색·필터·정렬 변경 시 선택 상태 유지 |
| HS-11-15 | HERO | review / candidate needed | HERO:373 | - HS-11-15 — 상세 정보 — 선택한 스킨의 정보 및 리소스 확인 |
| HS-11-16 | HERO | review / candidate needed | HERO:374 | - HS-11-16 — 경로 열기 — 원본 스킨 폴더 위치 확인 |
| HS-11-17 | HERO | review / candidate needed | HERO:375 | - HS-11-17 — 미리보기 연동 — 선택한 스킨을 공통 Runtime에 전달 |
| HS-17-01 | HERO | review / candidate needed | HERO:376 | - HS-17-01 — 파일 가져오기 — 외부 스킨 관련 파일 선택 |
| HS-17-02 | HERO | review / candidate needed | HERO:377 | - HS-17-02 — 폴더 가져오기 — 외부 스킨 폴더 선택 |
| HS-17-03 | HERO | review / candidate needed | HERO:378 | - HS-17-03 — Drag & Drop — 파일·폴더 드래그 앤 드롭 |
| HS-17-04 | HERO | review / candidate needed | HERO:379 | - HS-17-04 — 대상 영웅 식별 — 스킨의 대상 영웅 확인 |
| HS-17-05 | HERO | review / candidate needed | HERO:380 | - HS-17-05 — 수동 지정 — 자동 식별 실패 시 대상 영웅 지정 |
| HS-17-06 | HERO | review / candidate needed | HERO:381 | - HS-17-06 — 유효성 검사 — 파일 구조 및 필수 리소스 검사 |
| HS-17-07 | HERO | review / candidate needed | HERO:382 | - HS-17-07 — Workspace 복사 — 검증된 외부 리소스 복사 |
| HS-17-08 | HERO | review / candidate needed | HERO:383 | - HS-17-08 — 목록 반영 — 가져온 스킨을 후보 목록에 추가 |
| HS-17-09 | HERO | review / candidate needed | HERO:384 | - HS-17-09 — 실패 처리 — 오류 원인 표시 및 불완전한 가져오기 방지 |
| HS-03-01 | HERO | review / candidate needed | HERO:385 | - HS-03-01 — Portrait — 선택한 스킨의 실제 초상화 표시 |
| HS-03-02 | HERO | review / candidate needed | HERO:386 | - HS-03-02 — 기본 이미지 — 실제 스킨의 기본 이미지 표시 |
| HS-03-03 | HERO | review / candidate needed | HERO:387 | - HS-03-03 — 이미지 선택 — 스킨에 존재하는 이미지 목록 및 개별 조회 |
| HS-03-04 | HERO | review / candidate needed | HERO:388 | - HS-03-04 — 원본 Texture — 원본 PNG 및 Atlas 이미지 확인 |
| HS-03-05 | HERO | review / candidate needed | HERO:389 | - HS-03-05 — 스킨 변경 — 선택한 스킨에 맞춰 이미지 갱신 |
| HS-03-06 | HERO | review / candidate needed | HERO:390 | - HS-03-06 — 리소스 정보 — 이미지 출처, 파일명, 경로 확인 |
| HS-03-07 | HERO | review / candidate needed | HERO:391 | - HS-03-07 — Spine 로드 — Spine 2.1.25 / 2.1.27 지원 목표 |
| HS-03-08 | HERO | review / candidate needed | HERO:392 | - HS-03-08 — 리소스 연결 — Skeleton·Atlas·Texture 연결 |
| HS-03-09 | HERO | review / candidate needed | HERO:393 | - HS-03-09 — 공용 리소스 — Shared Animation과 스킨별 Texture 연결 |
| HS-03-10 | HERO | review / candidate needed | HERO:394 | - HS-03-10 — 커스텀 Spine — 스킨이 제공하는 별도 Spine 리소스 조회 및 재생 |
| HS-03-11 | HERO | review / candidate needed | HERO:395 | - HS-03-11 — PNG 전용 스킨 — 연결 가능한 공용 Spine을 사용하여 재생 |
| HS-03-12 | HERO | review / candidate needed | HERO:396 | - HS-03-12 — Animation 목록 — 실제 리소스에 존재하는 애니메이션 표시 |
| HS-03-13 | HERO | review / candidate needed | HERO:397 | - HS-03-13 — Animation 선택 — 선택한 애니메이션 재생 |
| HS-03-14 | HERO | review / candidate needed | HERO:398 | - HS-03-14 — 스킨 전환 — 변경된 스킨 리소스로 재생 화면 갱신 |
| HS-03-15 | HERO | review / candidate needed | HERO:399 | - HS-03-15 — 버전 확인 — Spine 버전 및 지원 여부 표시 |
| HS-03-16 | HERO | review / candidate needed | HERO:400 | - HS-03-16 — Action 선택 — 실제 존재하는 Action 목록 표시 |
| HS-03-17 | HERO | review / candidate needed | HERO:401 | - HS-03-17 — Skill 선택 — 영웅의 실제 스킬 목록 표시 |
| HS-03-18 | HERO | review / candidate needed | HERO:402 | - HS-03-18 — 스킬 모션 — 선택한 스킬에 연결된 애니메이션 재생 |
| HS-03-19 | HERO | review / candidate needed | HERO:403 | - HS-03-19 — FX 재생 — 스킬에 연결된 FX 재생 |
| HS-03-20 | HERO | review / candidate needed | HERO:404 | - HS-03-20 — FX 개별 조회 — 실제 FX 애니메이션 선택 및 재생 |
| HS-03-21 | HERO | review / candidate needed | HERO:405 | - HS-03-21 — FX 표시 전환 — FX 표시·숨김 |
| HS-03-22 | HERO | review / candidate needed | HERO:406 | - HS-03-22 — 커스텀 FX — 스킨 모드가 제공하는 FX 미리보기 |
| HS-03-23 | HERO | review / candidate needed | HERO:407 | - HS-03-23 — FX 연결 정보 — FX 출처, 연결 대상, 누락 정보 표시 |
| HS-03-24 | HERO | review / candidate needed | HERO:408 | - HS-03-24 — 자세 전환 — 실제 데이터에 정의된 자세 및 변신 동작 반영 |
| HS-03-25 | HERO | review / candidate needed | HERO:409 | - HS-03-25 — 지속 FX — 실제 리소스에 존재하는 지속형 FX 표시 |
| HS-03-26 | HERO | review / candidate needed | HERO:410 | - HS-03-26 — Play — 애니메이션 재생 |
| HS-03-27 | HERO | review / candidate needed | HERO:411 | - HS-03-27 — Pause — 현재 위치에서 일시 정지 |
| HS-03-28 | HERO | review / candidate needed | HERO:412 | - HS-03-28 — Stop — 재생 정지 및 시작 위치 복귀 |
| HS-03-29 | HERO | review / candidate needed | HERO:413 | - HS-03-29 — Reset — 재생 상태 초기화 |
| HS-03-30 | HERO | review / candidate needed | HERO:414 | - HS-03-30 — Loop — 반복 재생 설정 |
| HS-03-31 | HERO | review / candidate needed | HERO:415 | - HS-03-31 — Speed — 재생 속도 조절 |
| HS-03-32 | HERO | review / candidate needed | HERO:416 | - HS-03-32 — Seek — 타임라인을 통한 재생 위치 이동 |
| HS-03-33 | HERO | review / candidate needed | HERO:417 | - HS-03-33 — Step — 이전·다음 시간 단위 이동 |
| HS-03-34 | HERO | review / candidate needed | HERO:418 | - HS-03-34 — Time — 현재 재생 시간 및 전체 길이 표시 |
| HS-03-35 | HERO | review / candidate needed | HERO:419 | - HS-03-35 — Zoom — 확대·축소 |
| HS-03-36 | HERO | review / candidate needed | HERO:420 | - HS-03-36 — Pan — 미리보기 화면 이동 |
| HS-03-37 | HERO | review / candidate needed | HERO:421 | - HS-03-37 — Focus / Fit — 영웅 중심으로 화면 맞춤 |
| HS-03-38 | HERO | review / candidate needed | HERO:422 | - HS-03-38 — Flip — 좌우 반전 |
| HS-03-39 | HERO | review / candidate needed | HERO:423 | - HS-03-39 — Bone — 실제 Runtime Bone 표시·숨김 |
| HS-03-40 | HERO | review / candidate needed | HERO:424 | - HS-03-40 — Background — 미리보기 배경 변경 |
| HS-03-41 | HERO | review / candidate needed | HERO:425 | - HS-03-41 — View Reset — 확대·이동 등 화면 상태 초기화 |
| HS-03-42 | HERO | review / candidate needed | HERO:426 | - HS-03-42 — Mouse Control — 마우스를 통한 화면 조작 |
| HS-03-43 | HERO | review / candidate needed | HERO:427 | - HS-03-43 — Keyboard Control — 키보드 조작 및 Focus 이동 |
| HS-03-44 | HERO | review / candidate needed | HERO:428 | - HS-03-44 — Candidate Preview — 원본 스킨 후보의 리소스 미리보기 |
| HS-03-45 | HERO | review / candidate needed | HERO:429 | - HS-03-45 — Planned Preview — 팔레트·FX 구성에 따라 결정된 예정 리소스 미리보기 |
| HS-03-46 | HERO | review / candidate needed | HERO:430 | - HS-03-46 — Preview Source — 현재 재생 중인 리소스 출처 표시 |
| HS-03-47 | HERO | review / candidate needed | HERO:431 | - HS-03-47 — Preview State — 원본·작업 구성 미리보기 구분 |
| HS-03-48 | HERO | review / candidate needed | HERO:432 | - HS-03-48 — Selection Link — 스킨 탐색 및 선택 기능과 연동 |
| HS-03-49 | HERO | review / candidate needed | HERO:433 | - HS-03-49 — Read Only — 미리보기 과정에서 원본 수정 금지 |
| HS-06-01 | HERO | review / candidate needed | HERO:434 | - HS-06-01 — 영웅별 배열 — 영웅별 독립적인 팔레트 구성 관리 |
| HS-06-02 | HERO | review / candidate needed | HERO:435 | - HS-06-02 — 원본 슬롯 — 스킨의 실제 원본 팔레트 표시 |
| HS-06-03 | HERO | review / candidate needed | HERO:436 | - HS-06-03 — 배정 슬롯 — 작업 구성에서 사용할 팔레트 표시 |
| HS-06-04 | HERO | review / candidate needed | HERO:437 | - HS-06-04 — 팔레트 이미지 — 슬롯별 스킨 Portrait 표시 |
| HS-06-05 | HERO | review / candidate needed | HERO:438 | - HS-06-05 — 배열 변경 — 스킨의 배정 슬롯 및 순서 변경 |
| HS-06-06 | HERO | review / candidate needed | HERO:439 | - HS-06-06 — 슬롯 교환 — 두 스킨의 배정 슬롯 교환 |
| HS-06-07 | HERO | review / candidate needed | HERO:440 | - HS-06-07 — 기본 팔레트 — 실제 영웅의 기본 팔레트 식별 |
| HS-06-08 | HERO | review / candidate needed | HERO:441 | - HS-06-08 — 보호 슬롯 — 기본 및 보호 대상 팔레트 구분 |
| HS-06-09 | HERO | review / candidate needed | HERO:442 | - HS-06-09 — 배열 미리보기 — 변경 예정 팔레트 구성 확인 |
| HS-06-10 | HERO | review / candidate needed | HERO:443 | - HS-06-10 — 변경 정보 — 원본 슬롯과 배정 슬롯의 변경 내역 표시 |
| HS-08-01 | HERO | review / candidate needed | HERO:444 | - HS-08-01 — 슬롯 정책 — 영웅별 사용 가능 슬롯 정책 적용 |
| HS-08-02 | HERO | review / candidate needed | HERO:445 | - HS-08-02 — 자동 배정 — 선택된 스킨을 빈 슬롯에 자동 배정 |
| HS-08-03 | HERO | review / candidate needed | HERO:446 | - HS-08-03 — 선택 우선 — 선택된 스킨에 슬롯 우선 배정 |
| HS-08-04 | HERO | review / candidate needed | HERO:447 | - HS-08-04 — 잠금 우선 — 잠긴 슬롯을 먼저 확보 |
| HS-08-05 | HERO | review / candidate needed | HERO:448 | - HS-08-05 — 기존 배정 유지 — 유효한 이전 배정값 우선 유지 |
| HS-08-06 | HERO | review / candidate needed | HERO:449 | - HS-08-06 — 빈 슬롯 탐색 — 사용 가능한 슬롯 식별 |
| HS-08-07 | HERO | review / candidate needed | HERO:450 | - HS-08-07 — 일관된 배정 — 동일 입력과 정책에서 동일한 결과 제공 |
| HS-08-08 | HERO | review / candidate needed | HERO:451 | - HS-08-08 — 미선택 스킨 — 잔여 슬롯에 임시 배정 표시 |
| HS-08-09 | HERO | review / candidate needed | HERO:452 | - HS-08-09 — 배정 갱신 — 선택·해제 및 슬롯 변경 시 배정 상태 갱신 |
| HS-08-10 | HERO | review / candidate needed | HERO:453 | - HS-08-10 — 영웅별 독립 배정 — 다른 영웅의 슬롯 사용량과 분리 |
| HS-08-11 | HERO | review / candidate needed | HERO:454 | - HS-08-11 — 슬롯 부족 — 배정 불가능한 스킨 및 부족 수 표시 |
| HS-08-12 | HERO | review / candidate needed | HERO:455 | - HS-08-12 — 자동 배정 결과 — 배정·유지·변경·미배정 결과 표시 |
| HS-09-01 | HERO | review / candidate needed | HERO:456 | - HS-09-01 — 수동 배정 — 사용자가 특정 슬롯 직접 지정 |
| HS-09-02 | HERO | review / candidate needed | HERO:457 | - HS-09-02 — 슬롯 선택 목록 — 사용 가능·사용 중·보호 슬롯 구분 |
| HS-09-03 | HERO | review / candidate needed | HERO:458 | - HS-09-03 — 슬롯 잠금 — 지정된 배정값 고정 |
| HS-09-04 | HERO | review / candidate needed | HERO:459 | - HS-09-04 — 잠금 해제 — 자동 배정 가능한 상태로 변경 |
| HS-09-05 | HERO | review / candidate needed | HERO:460 | - HS-09-05 — 자동 배정 보호 — 자동 배정 시 잠긴 값 유지 |
| HS-09-06 | HERO | review / candidate needed | HERO:461 | - HS-09-06 — 개별 초기화 — 특정 스킨의 배정 및 잠금 초기화 |
| HS-09-07 | HERO | review / candidate needed | HERO:462 | - HS-09-07 — 일괄 초기화 — 현재 영웅의 배정 구성 초기화 |
| HS-09-08 | HERO | review / candidate needed | HERO:463 | - HS-09-08 — 초기화 확인 — 잠금 포함 초기화 전 사용자 확인 |
| HS-09-09 | HERO | review / candidate needed | HERO:464 | - HS-09-09 — 수동 변경 확인 — 기존 잠금 슬롯 변경 시 사용자 확인 |
| HS-09-10 | HERO | review / candidate needed | HERO:465 | - HS-09-10 — 변경 취소 — 적용 전 수동 배정 변경 취소 |
| HS-09-11 | HERO | review / candidate needed | HERO:466 | - HS-09-11 — 배정 상태 보존 — Workspace 저장·복원 기능 연동 |
| HS-10-01 | HERO | review / candidate needed | HERO:467 | - HS-10-01 — 중복 검사 — 동일 영웅의 배정 슬롯 중복 검사 |
| HS-10-02 | HERO | review / candidate needed | HERO:468 | - HS-10-02 — 보호 슬롯 검사 — 보호 슬롯과의 충돌 검사 |
| HS-10-03 | HERO | review / candidate needed | HERO:469 | - HS-10-03 — 범위 검사 — 허용되지 않은 슬롯 배정 검사 |
| HS-10-04 | HERO | review / candidate needed | HERO:470 | - HS-10-04 — 충돌 대상 — 충돌 스킨, 출처 및 슬롯 표시 |
| HS-10-05 | HERO | review / candidate needed | HERO:471 | - HS-10-05 — 사용량 표시 — 사용 가능·사용 중·잔여 슬롯 수 |
| HS-10-06 | HERO | review / candidate needed | HERO:472 | - HS-10-06 — 잠금 현황 — 잠긴 슬롯 수 및 대상 표시 |
| HS-10-07 | HERO | review / candidate needed | HERO:473 | - HS-10-07 — 미배정 현황 — 선택됐지만 배정되지 않은 스킨 표시 |
| HS-10-08 | HERO | review / candidate needed | HERO:474 | - HS-10-08 — 충돌 해결 — 수동 재배정·교환·선택 해제 지원 |
| HS-10-09 | HERO | review / candidate needed | HERO:475 | - HS-10-09 — 재검사 — 배정 변경 후 충돌 상태 갱신 |
| HS-10-10 | HERO | review / candidate needed | HERO:476 | - HS-10-10 — 출력 차단 — 미해결 충돌 및 미배정 상태에서 Export 차단 |
| HS-10-11 | HERO | review / candidate needed | HERO:477 | - HS-10-11 — 검사 범위 — 선택 스킨과 실제 적용 예정 구성 검사 |
| HS-10-12 | HERO | review / candidate needed | HERO:478 | - HS-10-12 — 정책 미확인 — 슬롯 정책 검증 불가 시 정상 판정 금지 |
| HS-12-01 | HERO | review / candidate needed | HERO:479 | - HS-12-01 — Skeleton 식별 |
| HS-12-02 | HERO | review / candidate needed | HERO:480 | - HS-12-02 — Atlas 식별 |
| HS-12-03 | HERO | review / candidate needed | HERO:481 | - HS-12-03 — Texture 식별 |
| HS-12-04 | HERO | review / candidate needed | HERO:482 | - HS-12-04 — 공용 anim 식별 |
| HS-12-05 | HERO | review / candidate needed | HERO:483 | - HS-12-05 — 슬롯 내부 리소스 식별 |
| HS-12-06 | HERO | review / candidate needed | HERO:484 | - HS-12-06 — 커스텀 Skeleton 식별 |
| HS-12-07 | HERO | review / candidate needed | HERO:485 | - HS-12-07 — PNG 전용 스킨 식별 |
| HS-12-08 | HERO | review / candidate needed | HERO:486 | - HS-12-08 — 버전 및 파서 지원 확인 |
| HS-12-09 | HERO | review / candidate needed | HERO:487 | - HS-12-09 — Bone·IK·Slot 검사 |
| HS-12-10 | HERO | review / candidate needed | HERO:488 | - HS-12-10 — Attachment 검사 |
| HS-12-11 | HERO | review / candidate needed | HERO:489 | - HS-12-11 — Mesh·Weighted Mesh 검사 |
| HS-12-12 | HERO | review / candidate needed | HERO:490 | - HS-12-12 — Animation·Timeline·Event 검사 |
| HS-12-13 | HERO | review / candidate needed | HERO:491 | - HS-12-13 — Atlas Page·Region 검사 |
| HS-12-14 | HERO | review / candidate needed | HERO:492 | - HS-12-14 — 리소스 참조 연결 검사 |
| HS-12-15 | HERO | review / candidate needed | HERO:493 | - HS-12-15 — 파싱 상태 구분 |
| HS-12-16 | HERO | review / candidate needed | HERO:494 | - HS-12-16 — Base Game·DLC 기준 식별 |
| HS-12-17 | HERO | review / candidate needed | HERO:495 | - HS-12-17 — 모드 영웅 기준 모드 식별 |
| HS-12-18 | HERO | review / candidate needed | HERO:496 | - HS-12-18 — 기준 출처 표시 |
| HS-12-19 | HERO | review / candidate needed | HERO:497 | - HS-12-19 — modfiles.txt 적용 파일 확인 |
| HS-12-20 | HERO | review / candidate needed | HERO:498 | - HS-12-20 — 동일 상대경로 SHA256 비교 |
| HS-12-21 | HERO | review / candidate needed | HERO:499 | - HS-12-21 — 동일 파일 식별 |
| HS-12-22 | HERO | review / candidate needed | HERO:500 | - HS-12-22 — 변경 파일 식별 |
| HS-12-23 | HERO | review / candidate needed | HERO:501 | - HS-12-23 — 신규 파일 식별 |
| HS-12-24 | HERO | review / candidate needed | HERO:502 | - HS-12-24 — 필수 누락 파일 식별 |
| HS-12-25 | HERO | review / candidate needed | HERO:503 | - HS-12-25 — 비교 불가 표시 |
| HS-12-26 | HERO | review / candidate needed | HERO:504 | - HS-12-26 — 경로·출처·해시·결과 표시 |
| HS-12-27 | HERO | review / candidate needed | HERO:505 | - HS-12-27 — 기존 4개 분류 활용 |
| HS-12-28 | HERO | review / candidate needed | HERO:506 | - HS-12-28 — SAFE 공용 변경 없음 |
| HS-12-29 | HERO | review / candidate needed | HERO:507 | - HS-12-29 — SAFE\_CUSTOM\_FX 공용 FX 변경 |
| HS-12-30 | HERO | review / candidate needed | HERO:508 | - HS-12-30 — WARNING 추가 검사 필요 |
| HS-12-31 | HERO | review / candidate needed | HERO:509 | - HS-12-31 — CUSTOM\_SPINE 공용 Skeleton 변경 |
| HS-12-32 | HERO | review / candidate needed | HERO:510 | - HS-12-32 — UNKNOWN 정보 부족 |
| HS-12-33 | HERO | review / candidate needed | HERO:511 | - HS-12-33 — 분류 우선순위 적용 |
| HS-12-34 | HERO | review / candidate needed | HERO:512 | - HS-12-34 — 분류 사유 및 파일 표시 |
| HS-12-35 | HERO | review / candidate needed | HERO:513 | - HS-12-35 — 원본 변경 시 재분류 |
| HS-12-36 | HERO | review / candidate needed | HERO:514 | - HS-12-36 — 분류·재생·병합 독립 판정 |
| HS-13-01 | HERO | review / candidate needed | HERO:515 | - HS-13-01 — 공용 Skeleton 충돌 |
| HS-13-02 | HERO | review / candidate needed | HERO:516 | - HS-13-02 — 공용 Atlas 충돌 |
| HS-13-03 | HERO | review / candidate needed | HERO:517 | - HS-13-03 — 공용 Texture 충돌 |
| HS-13-04 | HERO | review / candidate needed | HERO:518 | - HS-13-04 — 동일 경로·내용 식별 |
| HS-13-05 | HERO | review / candidate needed | HERO:519 | - HS-13-05 — Attachment-Region 연결 |
| HS-13-06 | HERO | review / candidate needed | HERO:520 | - HS-13-06 — Page-Texture 연결 |
| HS-13-07 | HERO | review / candidate needed | HERO:521 | - HS-13-07 — Region 이미지 범위 |
| HS-13-08 | HERO | review / candidate needed | HERO:522 | - HS-13-08 — Animation 의존성 |
| HS-13-09 | HERO | review / candidate needed | HERO:523 | - HS-13-09 — 공용 리소스 의존성 |
| HS-13-10 | HERO | review / candidate needed | HERO:524 | - HS-13-10 — 외부 모드 의존성 |
| HS-13-11 | HERO | review / candidate needed | HERO:525 | - HS-13-11 — 원본 슬롯명 참조 |
| HS-13-12 | HERO | review / candidate needed | HERO:526 | - HS-13-12 — 재배정 경로 참조 |
| HS-13-13 | HERO | review / candidate needed | HERO:527 | - HS-13-13 — 전체 예정 구성 검사 |
| HS-13-14 | HERO | review / candidate needed | HERO:528 | - HS-13-14 — 충돌 경로·출처·근거 |
| HS-13-15 | HERO | review / candidate needed | HERO:529 | - HS-13-15 — 변경 시 재검사 |
| HS-13-16 | HERO | review / candidate needed | HERO:530 | - HS-13-16 — 자동 병합 후보 식별 |
| HS-13-17 | HERO | review / candidate needed | HERO:531 | - HS-13-17 — 미확인·충돌 자동 제외 |
| HS-13-18 | HERO | review / candidate needed | HERO:532 | - HS-13-18 — 수동 제외 |
| HS-13-19 | HERO | review / candidate needed | HERO:533 | - HS-13-19 — 슬롯 파일 강제 포함 요청 |
| HS-13-20 | HERO | review / candidate needed | HERO:534 | - HS-13-20 — 공용 Spine 덮어쓰기 금지 |
| HS-13-21 | HERO | review / candidate needed | HERO:535 | - HS-13-21 — 위험 확인 |
| HS-13-22 | HERO | review / candidate needed | HERO:536 | - HS-13-22 — 필수 참조·경로 오류 우회 금지 |
| HS-13-23 | HERO | review / candidate needed | HERO:537 | - HS-13-23 — 허용·경고·차단·미확인 표시 |
| HS-13-24 | HERO | review / candidate needed | HERO:538 | - HS-13-24 — 미해결 필수 오류 Export 차단 |
| HS-13-25 | HERO | review / candidate needed | HERO:539 | - HS-13-25 — 검사 및 선택 기록 |
| HS-14-01 | HERO | review / candidate needed | HERO:540 | - HS-14-01 — 영웅별 FX 제공자 탐색 |
| HS-14-02 | HERO | review / candidate needed | HERO:541 | - HS-14-02 — 실제 적용 파일 및 출처 표시 |
| HS-14-03 | HERO | review / candidate needed | HERO:542 | - HS-14-03 — 기본·커스텀 FX 구분 |
| HS-14-04 | HERO | review / candidate needed | HERO:543 | - HS-14-04 — Skill·Action 연결 근거 표시 |
| HS-14-05 | HERO | review / candidate needed | HERO:544 | - HS-14-05 — 공용 Runtime 미리보기 |
| HS-14-06 | HERO | review / candidate needed | HERO:545 | - HS-14-06 — 제공자 활성화·비활성화 |
| HS-14-07 | HERO | review / candidate needed | HERO:546 | - HS-14-07 — 선택 스킨과 FX 선택 독립 관리 |
| HS-14-08 | HERO | review / candidate needed | HERO:547 | - HS-14-08 — 필수 FX 의존성 표시 |
| HS-14-09 | HERO | review / candidate needed | HERO:548 | - HS-14-09 — 누락·미지원 상태 표시 |
| HS-15-01 | HERO | review / candidate needed | HERO:549 | - HS-15-01 — 동일 출력 상대경로 충돌 탐지 |
| HS-15-02 | HERO | review / candidate needed | HERO:550 | - HS-15-02 — 동일 내용 중복 식별 |
| HS-15-03 | HERO | review / candidate needed | HERO:551 | - HS-15-03 — 제공자 우선순위 수동 변경 |
| HS-15-04 | HERO | review / candidate needed | HERO:552 | - HS-15-04 — 최종 승자 및 제외 파일 표시 |
| HS-15-05 | HERO | review / candidate needed | HERO:553 | - HS-15-05 — 동순위 충돌 해결 요청 |
| HS-15-06 | HERO | review / candidate needed | HERO:554 | - HS-15-06 — Skeleton·Atlas·Texture 세트 참조 일관성 검사 |
| HS-15-07 | HERO | review / candidate needed | HERO:555 | - HS-15-07 — 선택 변경 시 재계산 |
| HS-15-08 | HERO | review / candidate needed | HERO:556 | - HS-15-08 — Planned Preview 연동 |
| HS-15-09 | HERO | review / candidate needed | HERO:557 | - HS-15-09 — 우선순위 저장·복원 |
| HS-15-10 | HERO | review / candidate needed | HERO:558 | - HS-15-10 — 미해결 필수 충돌 출력 차단 |
| HS-07-01 | HERO | review / candidate needed | HERO:559 | - HS-07-01 — 동일 영웅 선택 스킨 병합 계획 생성 |
| HS-07-02 | HERO | review / candidate needed | HERO:560 | - HS-07-02 — 복수 영웅은 독립 계획으로 구성 |
| HS-07-03 | HERO | review / candidate needed | HERO:561 | - HS-07-03 — 배정 슬롯 기준 목적 경로 표시 |
| HS-07-04 | HERO | review / candidate needed | HERO:562 | - HS-07-04 — 공용 리소스 및 FX 적용 계획 표시 |
| HS-07-05 | HERO | review / candidate needed | HERO:563 | - HS-07-05 — 동일 파일 중복 제거 후보 식별 |
| HS-07-06 | HERO | review / candidate needed | HERO:564 | - HS-07-06 — 다른 내용 동일 경로 충돌 차단 |
| HS-07-07 | HERO | review / candidate needed | HERO:565 | - HS-07-07 — 참조 변경 필요 파일 표시 |
| HS-07-08 | HERO | review / candidate needed | HERO:566 | - HS-07-08 — 자동 Skeleton 변환 제외 |
| HS-07-09 | HERO | review / candidate needed | HERO:567 | - HS-07-09 — 검증된 계획만 Workspace에 복사 |
| HS-07-10 | HERO | review / candidate needed | HERO:568 | - HS-07-10 — 실패 시 부분 결과 폐기 또는 격리 |
| HS-07-11 | HERO | review / candidate needed | HERO:569 | - HS-07-11 — 원본 불변 |
| HS-07-12 | HERO | review / candidate needed | HERO:570 | - HS-07-12 — 계획과 실제 결과 차이 표시 |
| HS-16-01 | HERO | review / candidate needed | HERO:571 | - HS-16-01 — 필수 파일 존재 검사 |
| HS-16-02 | HERO | review / candidate needed | HERO:572 | - HS-16-02 — 파일 읽기 가능 여부 |
| HS-16-03 | HERO | review / candidate needed | HERO:573 | - HS-16-03 — SHA256 변경 검사 |
| HS-16-04 | HERO | review / candidate needed | HERO:574 | - HS-16-04 — Skeleton·Atlas·Texture 참조 검사 공유 |
| HS-16-05 | HERO | review / candidate needed | HERO:575 | - HS-16-05 — 목적 경로 충돌 검사 |
| HS-16-06 | HERO | review / candidate needed | HERO:576 | - HS-16-06 — 절대 경로 및 경로 탈출 차단 |
| HS-16-07 | HERO | review / candidate needed | HERO:577 | - HS-16-07 — symlink·junction 등 우회 경로 차단 |
| HS-16-08 | HERO | review / candidate needed | HERO:578 | - HS-16-08 — Windows 대소문자 및 예약명 충돌 검사 |
| HS-16-09 | HERO | review / candidate needed | HERO:579 | - HS-16-09 — 허용 Workspace 경계 확인 |
| HS-16-10 | HERO | review / candidate needed | HERO:580 | - HS-16-10 — 원본 변경 시 검증 무효화 |
| HS-16-11 | HERO | review / candidate needed | HERO:581 | - HS-16-11 — 출력 직전 재검사 |
| HS-16-12 | HERO | review / candidate needed | HERO:582 | - HS-16-12 — 오류·경고·미확인 근거 표시 |
| HS-16-13 | HERO | review / candidate needed | HERO:583 | - HS-16-13 — 강제 포함으로 안전 검사 우회 금지 |
| HS-18-01 | HERO | review / candidate needed | HERO:584 | - HS-18-01 — Workspace별 구성 저장 |
| HS-18-02 | HERO | review / candidate needed | HERO:585 | - HS-18-02 — 팩 이름 및 구성 식별자 저장 |
| HS-18-03 | HERO | review / candidate needed | HERO:586 | - HS-18-03 — 영웅·후보·출처 식별 정보 저장 |
| HS-18-04 | HERO | review / candidate needed | HERO:587 | - HS-18-04 — 선택·배정·잠금·수동 제외 저장 |
| HS-18-05 | HERO | review / candidate needed | HERO:588 | - HS-18-05 — FX 제공자 및 우선순위 저장 |
| HS-18-06 | HERO | review / candidate needed | HERO:589 | - HS-18-06 — 구성 형식 버전 기록 |
| HS-18-07 | HERO | review / candidate needed | HERO:590 | - HS-18-07 — 저장되지 않은 변경 표시 |
| HS-18-08 | HERO | review / candidate needed | HERO:591 | - HS-18-08 — 불러오기 전 변경 확인 |
| HS-18-09 | HERO | review / candidate needed | HERO:592 | - HS-18-09 — 누락·변경된 원본 표시 |
| HS-18-10 | HERO | review / candidate needed | HERO:593 | - HS-18-10 — 복원 후 재검사 |
| HS-18-11 | HERO | review / candidate needed | HERO:594 | - HS-18-11 — 이전 형식 호환 여부 표시 |
| HS-18-12 | HERO | review / candidate needed | HERO:595 | - HS-18-12 — 저장 실패 시 이전 정상 구성 보호 |
| HS-19-01 | HERO | review / candidate needed | HERO:596 | - HS-19-01 — 팩 이름 입력 및 검증 |
| HS-19-02 | HERO | review / candidate needed | HERO:597 | - HS-19-02 — 영웅별 포함 스킨 요약 |
| HS-19-03 | HERO | review / candidate needed | HERO:598 | - HS-19-03 — 최종 팔레트·FX·공용 리소스 목록 |
| HS-19-04 | HERO | review / candidate needed | HERO:599 | - HS-19-04 — 필요 모드 의존성 표시 |
| HS-19-05 | HERO | review / candidate needed | HERO:600 | - HS-19-05 — 파일 작업 계획 확인 |
| HS-19-06 | HERO | review / candidate needed | HERO:601 | - HS-19-06 — 검증 결과 표시 |
| HS-19-07 | HERO | review / candidate needed | HERO:602 | - HS-19-07 — Custom Mod 메타데이터 생성 요구 |
| HS-19-08 | HERO | review / candidate needed | HERO:603 | - HS-19-08 — manifest 및 작업 로그 생성 |
| HS-19-09 | HERO | review / candidate needed | HERO:604 | - HS-19-09 — Workspace staging 생성 |
| HS-19-10 | HERO | review / candidate needed | HERO:605 | - HS-19-10 — 미해결 오류 시 제작 차단 |
| HS-19-11 | HERO | review / candidate needed | HERO:606 | - HS-19-11 — 기존 팩과 변경 내역 표시 |
| HS-20-01 | HERO | review / candidate needed | HERO:607 | - HS-20-01 — 공통 Export 호출 |
| HS-20-02 | HERO | review / candidate needed | HERO:608 | - HS-20-02 — 출력 경로 사용자 확인 |
| HS-20-03 | HERO | review / candidate needed | HERO:609 | - HS-20-03 — 원본 및 기존 모드 직접 수정 금지 |
| HS-20-04 | HERO | review / candidate needed | HERO:610 | - HS-20-04 — 기존 생성 팩 교체 전 확인 |
| HS-20-05 | HERO | review / candidate needed | HERO:611 | - HS-20-05 — 교체 전 백업 생성 및 검증 |
| HS-20-06 | HERO | review / candidate needed | HERO:612 | - HS-20-06 — 임시 출력 검증 후 반영 |
| HS-20-07 | HERO | review / candidate needed | HERO:613 | - HS-20-07 — 실패 시 이전 정상 출력 복원 |
| HS-20-08 | HERO | review / candidate needed | HERO:614 | - HS-20-08 — 복구 실패 시 백업 보존 및 경로 표시 |
| HS-20-09 | HERO | review / candidate needed | HERO:615 | - HS-20-09 — 출력 결과·파일 수·오류 로그 표시 |
| HS-20-10 | HERO | review / candidate needed | HERO:616 | - HS-20-10 — 실제 게임 인식 검증 상태 별도 기록 |
| HS-20-11 | HERO | review / candidate needed | HERO:617 | - HS-20-11 — 백업 복구 요청 시 대상 및 덮어쓰기 확인 |
| HS-20-12 | HERO | review / candidate needed | HERO:618 | - HS-20-12 — 동시 출력 충돌 방지 |
| HSET-001 | HERO | review / candidate needed | HERO:787, HERO:820, HERO:957 | - HSET-001 — 기본 정보 — Hero ID/클래스명/기본 이름/태그/역할군/설명/제작 메타데이터; 게임 태그와 프로그램 분류 구분 — P0 |
| HSET-002 | HERO | review / candidate needed | HERO:788, HERO:820, HERO:958 | - HSET-002 — 능력치 — HP/ACC/DMG 최소·최대/CRIT/DODGE/PROT/SPD, 기절·중독·출혈·이동·질병·약화·죽음의 일격·함정 저항, 성장 및 지원 특수 능력치; 실제 원본 필드와 계산값 구분 — P0 |
| HSET-003 | HERO | review / candidate needed | HERO:789, HERO:820, HERO:959 | - HSET-003 — 전투 스킬 — ID/이름/설명/아이콘, 공격 유형, 사용 위치 1\~4, 아군·적군·자신 및 단일/복수/무작위 대상, 명중/피해/치명타, 이동, 제한/조건, 효과, 강화, Animation/FX/Sound, 지원 특수 메커니즘 — P0 |
| HSET-004 | HERO | review / candidate needed | HERO:790, HERO:820, HERO:960 | - HSET-004 — 야영 스킬 — ID/이름/설명/아이콘, 시간 비용, 대상, HP/스트레스 회복, 효과, 조건, 제한, 대사 — P0 |
| HSET-005 | HERO | review / candidate needed | HERO:791, HERO:820, HERO:961 | - HSET-005 — 효과 — Effect ID 생성/수정/참조, 발동 조건/대상/확률/지속/중첩, Buff/Debuff/상태 변화 및 관련 데이터 연결 — P0 |
| HSET-006 | HERO | review / candidate needed | HERO:792, HERO:820, HERO:962 | - HSET-006 — 장비 — 무기/방어구 이름·설명·이미지·수치, 강화 단계·비용·조건·리소스 — P0 |
| HSET-007 | HERO | review / candidate needed | HERO:793, HERO:820, HERO:963 | - HSET-007 — 전용 콘텐츠 — 장신구/세트/기벽/질병/아이템, 마을/특수 이벤트, 몬스터/보스/인카운터/퀘스트, 특수 메커니즘 구성·연결 — P1 |
| HSET-008 | HERO | review / candidate needed | HERO:794, HERO:820, HERO:964 | - HSET-008 — 마을 건물 — 영웅별 이용 가능 여부/제한/비용/회복/효과/대사; 공용 건물 설정 구분 — P1 |
| HSET-009 | HERO | review / candidate needed | HERO:795, HERO:820, HERO:965 | - HSET-009 — 대사·스토리 — 전투/야영/탐험/마을/특수 대사, 만화 등록·교체·순서, 일지, 파티 이름·구성·배치, 번역 — P1 |
| HSET-010 | HERO | review / candidate needed | HERO:796, HERO:820, HERO:966 | - HSET-010 — 리소스 — Skill/Action/Animation/Spine Skeleton·Atlas·Texture/FX/Icon/Portrait/Background/Sound 등록·참조·연결 — P1 |
| HSET-011 | HERO | review / candidate needed | HERO:797, HERO:820, HERO:967 | - HSET-011 — Localization — 문자열 ID, 언어별 편집, 누락 생성, 타 언어 참조, 검색, 중복 검사, 변경 비교, 지원 형식 출력용 데이터 — P0 |
| HSET-012 | HERO | review / candidate needed | HERO:798, HERO:820, HERO:968 | - HSET-012 — 변경 관리 — Raw Data/User Changes, 비교, 이력, Undo/Redo, Reset, 검증 — P0 |
| HSET-013 | HERO | review / candidate needed | HERO:799, HERO:820, HERO:969 | - HSET-013 — 파일 관리 — 전체/선택 복사, Import, Workspace 파일 생성/수정/삭제, 경로·의존성·충돌 검사 — P0 |
| HSET-014 | HERO | review / candidate needed | HERO:800, HERO:820, HERO:970 | - HSET-014 — 스킨 연동 — 등록/선택/팔레트/병합/기본 스킨/호환성/미리보기 공통 기능 재사용 — P1 |
| HSET-CORE-001 | HERO | review / candidate needed | HERO:801, HERO:977 | - HSET-CORE-001 — 기존 영웅 — 수정 — Workspace 변경 데이터 — P0 |
| HSET-CORE-002 | HERO | review / candidate needed | HERO:802, HERO:978 | - HSET-CORE-002 — 신규 정보 — 생성 — 검증된 기본 구조·데이터·가이드 (SET-02) — P0 |
| HSET-CORE-003 | HERO | review / candidate needed | HERO:803, HERO:979 | - HSET-CORE-003 — 문자열·리소스 — 번역·등록 — Localization 및 참조 구성 — P0/P1 |
| HSET-CORE-004 | HERO | review / candidate needed | HERO:804, HERO:980 | - HSET-CORE-004 — 전용 콘텐츠 — 생성·수정 — 마을/특수 이벤트 구분, 근거 있는 조건·결과·관계 — P1 |
| HSET-CORE-005 | HERO | review / candidate needed | HERO:805, HERO:981 | - HSET-CORE-005 — 파티 이름·구성원 — 생성·수정 — 원본 ID/조합/배치/Localization 규칙 준용 — P1 |
| HSET-CORE-006 | HERO | review / candidate needed | HERO:806, HERO:982 | - HSET-CORE-006 — 영웅 Workspace — 충돌 검사 — 영웅 단위 데이터·참조 충돌 결과 및 해결 — P0 |
| HSET-CORE-007 | HERO | review / candidate needed | HERO:807, HERO:983 | - HSET-CORE-007 — UI 대상 — 공통 편집기 호출 — 지원 속성 편집 및 미리보기 — P1 |
| HSET-CORE-008 | HERO | review / candidate needed | HERO:808, HERO:984 | - HSET-CORE-008 — 이미지 대상 — 공통 편집기 호출 — 규격에 맞는 Workspace 결과, Atlas 보호 — P1 |
| HSET-CORE-009 | HERO | review / candidate needed | HERO:809, HERO:985 | - HSET-CORE-009 — 검증 Workspace — 제작 완료 — 기본 모드 내보내기 전달, 추가 통합 시 모드 생성 경유 — P0 |
| SET-02-01 | HERO | review / candidate needed | HERO:810, HERO:821 | - SET-02-01 — 기본/참조/빈 템플릿 선택 — 검증된 기본 구조/참조 기반/최소 Workspace |
| SET-02-02 | HERO | review / candidate needed | HERO:811, HERO:821 | - SET-02-02 — 단계별 제작 마법사 — 방식→정보→Workspace→데이터→리소스→추가 콘텐츠→편집→검증 |
| SET-02-03 | HERO | review / candidate needed | HERO:812, HERO:821 | - SET-02-03 — Hero ID 입력·검사 — 유효 ID 또는 중복/오류 안내 |
| SET-02-04 | HERO | review / candidate needed | HERO:813, HERO:821 | - SET-02-04 — 템플릿별 자동 생성 — 검증된 폴더·데이터; 빈 템플릿 최소 구조 |
| SET-02-05 | HERO | review / candidate needed | HERO:814, HERO:822 | - SET-02-05 — 참조 영웅 항목 선택 — 선택 복사 또는 지원되는 참조 |
| SET-02-06 | HERO | review / candidate needed | HERO:815, HERO:822 | - SET-02-06 — ID 변경 — 소유 데이터/공용 참조 구분 및 내부 참조 검사; 일괄 치환 금지 |
| SET-02-07 | HERO | review / candidate needed | HERO:816, HERO:822 | - SET-02-07 — 기존/사용자 리소스 — 등록·연결 |
| SET-02-08 | HERO | review / candidate needed | HERO:817, HERO:822 | - SET-02-08 — 언어/문자열 — Localization 초기 구조 |
| SET-02-09 | HERO | review / candidate needed | HERO:818, HERO:823 | - SET-02-09 — 작업 중 저장·재개 — Created/Editing/Incomplete/Invalid/Ready/Transferred 상태(명칭 설계용) |
| SET-02-10 | HERO | review / candidate needed | HERO:819, HERO:823 | - SET-02-10 — 필수 파일/ID/참조 검증 — 누락 안내, 미완성 저장 허용, 오류 전달 차단 |
| SET-03 | HERO | review / candidate needed | HERO:824, HERO:996 | - SET-03 — 선택 콘텐츠 — 추가/제거 — 선택 범위 및 의존성, 근거 있는 관계 |
| SET-04 | HERO | review / candidate needed | HERO:825, HERO:997 | - SET-04 — 충돌 데이터 — 검사·해결 — 출처/근거/해결 결과, 무단 덮어쓰기 없음 |
| SET-05 | HERO | review / candidate needed | HERO:826, HERO:998 | - SET-05 — 리소스 — 등록·검증 — 의존성/누락/경로 오류, 원본 불변 |
| SET-06 | HERO | review / candidate needed | HERO:827, HERO:999 | - SET-06 — 필드/누락 — 도움말 — 근거 있는 규격/예시/제작법 및 미검증 표시 |
| SET-07 | HERO | review / candidate needed | HERO:828, HERO:1000 | - SET-07 — 목적/검증 결과 — 전달 — 담당 도구 전달, 직접 패키징 없음 |
| SET-08 | HERO | review / candidate needed | HERO:829, HERO:1001 | - SET-08 — Workspace — 편집·저장·검증 — 중간 복구/오류 복귀/재검증/기본 내보내기 경로 |
| SET-09 | HERO | review / candidate needed | HERO:830, HERO:1002 | - SET-09 — UI/이미지 — 공통 엔진 호출 — 지원 편집/미리보기/Workspace 결과, Atlas 보호 |
| SET-10 | HERO | review / candidate needed | HERO:831, HERO:1003 | - SET-10 — GIF — 미리보기·추출 — 선택/전체 PNG, 원본 불변, 직접 게임 적용 제외 |
| LOC-005 | TOOLS | review / candidate needed | TOOLS:31 |  /  LOC-005  /  파일 읽기·생성  /  LOC/LOC2/string\_table.xml  /  파싱, 편집, 재생성  /  게임 번역 파일  /  P1  /  |
| LOC-006 | TOOLS | review / candidate needed | TOOLS:32 |  /  LOC-006  /  번역 편집  /  원문·기존 번역  /  비교·직접 수정  /  Workspace 변경  /  P1  /  |
| LOC-007 | TOOLS | review / candidate needed | TOOLS:33 |  /  LOC-007  /  사용자 번역 자료  /  단어장·어투집·규칙  /  등록·수정·작업별 선택  /  참조 자료  /  P1  /  |
| LOC-008 | TOOLS | review / candidate needed | TOOLS:34 |  /  LOC-008  /  외부 AI 번역  /  문자열·참조 자료  /  JSONL 및 프롬프트 생성, 결과 가져오기  /  번역 후보  /  P1  /  |
| LOC-009 | TOOLS | review / candidate needed | TOOLS:35 |  /  LOC-009  /  검증  /  원문·번역 후보  /  ID·Hash·태그·변수·누락·중복 검사  /  오류 목록·검수 결과  /  P1  /  |
| LOC-010 | TOOLS | review / candidate needed | TOOLS:36 |  /  LOC-010  /  파일 변환  /  XML/LOC2  /  키·Hash 매핑 검증 및 변환  /  대상 형식  /  P2  /  |
| LOC-011 | TOOLS | review / candidate needed | TOOLS:37 |  /  LOC-011  /  버전 비교·동기화  /  기존/최신 번역  /  신규·변경·동일 분류, 기존 번역 유지  /  최신 번역 후보  /  P2  /  |
| LOC-012 | TOOLS | review / candidate needed | TOOLS:38 |  /  LOC-012  /  번역 메모리  /  승인된 번역  /  검색·재사용  /  참조 후보  /  P2  /  |
| LOC-013 | TOOLS | review / candidate needed | TOOLS:39 |  /  LOC-013  /  작업 관리·Export  /  Workspace  /  저장·이력·승인·출력  /  LOC/LOC2/XML/Custom Mod  /  P1  /  |
| LOC-015 | TOOLS | review / candidate needed | TOOLS:75 |  /  LOC-015  /  외부 참조 자료 관리  /  공식 XML 및 사용자 자료  /  독립 경로 등록, 버전별 보관, 활성 버전 선택  /  참조 데이터  /  P1  /  |
| LOC-016 | TOOLS | review / candidate needed | TOOLS:76 |  /  LOC-016  /  공식 자료 갱신  /  신규 게임 번역 파일  /  가져오기, 검증, 신규·변경·삭제 비교, 인덱스 재생성  /  최신 참조 버전  /  P1  /  |
| LOC-017 | TOOLS | review / candidate needed | TOOLS:77 |  /  LOC-017  /  백업 및 복구  /  기존 참조 버전  /  이전 버전 보존 및 복원, 실패 시 기존 활성 버전 유지  /  복구된 참조 데이터  /  P1  /  |
| LOC-018 | TOOLS | review / candidate needed | TOOLS:114 |  /  LOC-018  /  XML 자동 생성  /  LOC2·언어 정보  /  XML 헤더, 언어 블록, Entry 및 CDATA 생성  /  Workspace XML  /  P1  /  |
| LOC-019 | TOOLS | review / candidate needed | TOOLS:115 |  /  LOC-019  /  XML·LOC2 양방향 매핑  /  XML·LOC2  /  ID/Hash/문자열 그룹 매핑, 불일치 비교  /  연동 데이터  /  P1  /  |
| LOC-020 | TOOLS | review / candidate needed | TOOLS:116 |  /  LOC-020  /  ID·Hash 복원  /  Hash·게임 데이터·참조 XML  /  후보 ID 검색 및 검증  /  확인된 ID·미복원 목록  /  P1  /  |
| LOC-021 | TOOLS | review / candidate needed | TOOLS:117 |  /  LOC-021  /  통합 번역 검색  /  작업 범위 전체 파일  /  ID·원문·부분 용어·유사 문자열 검색  /  파일별 검색 결과  /  P1  /  |
| LOC-022 | TOOLS | review / candidate needed | TOOLS:118 |  /  LOC-022  /  일관성 검사  /  단어장·번역·어투집  /  파일 간 용어 및 문체 충돌 탐지  /  검토 목록  /  P1  /  |
| LOC-023 | TOOLS | review / candidate needed | TOOLS:119 |  /  LOC-023  /  동일 용어 그룹·일괄 수정  /  검색 결과·승인 번역  /  변경 미리보기·선택 적용·예외 관리  /  Workspace 변경  /  P1  /  |
| LOC-024 | TOOLS | review / candidate needed | TOOLS:120 |  /  LOC-024  /  ID 구조 분석  /  Localization ID  /  명명 규칙 및 대상 분류  /  ID 구성 설명  /  P1  /  |
| LOC-025 | TOOLS | review / candidate needed | TOOLS:121 |  /  LOC-025  /  게임 데이터 문맥 분석  /  ID·관련 데이터  /  참조 관계 및 사용 조건 분석  /  상황 설명·근거·신뢰도  /  P1  /  |
| LOC-026 | TOOLS | review / candidate needed | TOOLS:122 |  /  LOC-026  /  관련 Viewer 연결  /  관련 데이터 ID  /  공통 인덱스로 탐색  /  Viewer 상세 연결  /  P2  /  |
| LOC-027 | TOOLS | review / candidate needed | TOOLS:123 |  /  LOC-027  /  AI 문맥 자동 전달  /  문맥·용어 그룹·참조 자료  /  관련 정보만 프롬프트에 포함  /  AI 번역 입력  /  P2  /  |
| LOC-001 | TOOLS | review / candidate needed | TOOLS:205 |  /  LOC-001  /  게임·모드 Localization  /  한국어/영어 및 확장 언어 문자열 표시  /  현지화 이름·문장  /  |
| LOC-002 | TOOLS | review / candidate needed | TOOLS:206 |  /  LOC-002  /  프로그램 UI 언어 파일  /  UI 자체의 다국어 선택, 별도 번역 파일 확장  /  UI 텍스트  /  |
| LOC-003 | TOOLS | review / candidate needed | TOOLS:207 |  /  LOC-003  /  실제 Data ID  /  Localization 키/값 누락 탐지  /  Missing 목록  /  |
| LOC-004 | TOOLS | review / candidate needed | TOOLS:208 |  /  LOC-004  /  게임 설정·기존/타 언어 loc2·다른 Source  /  Localization 생성 후보 및 사용자 검토  /  사용자 변경/Export  /  |
| MOD-001 | TOOLS | review / candidate needed | TOOLS:364 |  /  MOD-001  /  이름/Title/Version/Language/Tags/Source 목록  /  원본 메타 존재 여부 확인  /  |
| MOD-002 | TOOLS | review / candidate needed | TOOLS:365 |  /  MOD-002  /  Local/Steam 등 Source 구분  /  Source Manager 연동  /  |
| MOD-003 | TOOLS | review / candidate needed | TOOLS:366 |  /  MOD-003  /  Mod 활성화 관리  /  프로그램 내부 상태와 실제 게임 적용 분리  /  |
| MOD-004 | TOOLS | review / candidate needed | TOOLS:367 |  /  MOD-004  /  Mod 적용 순서 관리  /  게임의 실제 Load/Override 규칙 조사 필요  /  |
| MOD-005 | TOOLS | review / candidate needed | TOOLS:368 |  /  MOD-005  /  동일 Data ID/Resource 변경으로 충돌 후보 탐지  /  동일 ID ≠ 실제 충돌, 유형별 분석 규칙 필요  /  |
| ADV-001 | TOOLS | review / candidate needed | TOOLS:372 | - ADV-001: Mod Load Order. |
| ADV-002 | TOOLS | review / candidate needed | TOOLS:373 | - ADV-002: Conflict Analyzer(동일 ID·동일 파일·동일 리소스·Override 가능성). |
| ADV-003 | TOOLS | review / candidate needed | TOOLS:374 | - ADV-003: Skin / Palette 선택·병합·Export(파일 복사·파일명 충돌 규칙 필요). |
| MB-01 | TOOLS | existing explicit | TOOLS:396, TOOLS:439 |  /  MB-01  /  AC-MB-01  /  명시 저장된 작업 자동 등록  /  저장 후 목록에 한 건 표시; 재저장/재시작 중복 없음  /  자동저장·저장 실패는 신규 등록하지 않음  /  01  /  |
| MB-02 | TOOLS | existing explicit | TOOLS:397, TOOLS:440 |  /  MB-02  /  AC-MB-02  /  구성 포함/제외  /  선택 변경 및 출처가 구성 명세에 반영  /  필수 참조 제외 시 영향 표시, 원본 불변  /  02,05  /  |
| MB-03 | TOOLS | existing explicit | TOOLS:398, TOOLS:441 |  /  MB-03  /  AC-MB-03  /  복수 모드 병합  /  비교 및 승인 후 새 Workspace 생성  /  취소/실패 시 입력과 정상본 불변; 스킨 전문 기능 재사용  /  03,06  /  |
| MB-04 | TOOLS | existing explicit | TOOLS:399, TOOLS:442 |  /  MB-04  /  AC-MB-04  /  구성 분리  /  선택 항목으로 새 Workspace 생성  /  필수 참조 누락 표시; 실패 시 입력 불변  /  03,05  /  |
| MB-05 | TOOLS | existing explicit | TOOLS:400, TOOLS:443 |  /  MB-05  /  AC-MB-05  /  누락 확인  /  누락 항목과 근거 및 담당 설정 표시  /  탐색 실패와 실제 누락 구분  /  04  /  |
| MB-06 | TOOLS | existing explicit | TOOLS:401, TOOLS:444 |  /  MB-06  /  AC-MB-06  /  관계 조회  /  직접/역참조와 근거 표시  /  미확인 관계를 확정하지 않음  /  02,04  /  |
| MB-07 | TOOLS | existing explicit | TOOLS:402, TOOLS:445 |  /  MB-07  /  AC-MB-07  /  의존성  /  필수/선택/외부 및 버전 조건 표시  /  필수 누락·순환 후보 표시, 필수 오류 출력 차단  /  05  /  |
| MB-08 | TOOLS | existing explicit | TOOLS:403, TOOLS:446 |  /  MB-08  /  AC-MB-08  /  상하위 관계  /  부모/자식 관계 별도 기록  /  상하위 관계만으로 필수 의존성 단정 금지  /  05,07  /  |
| MB-09 | TOOLS | existing explicit | TOOLS:404, TOOLS:447 |  /  MB-09  /  AC-MB-09  /  호환 패치  /  대상 버전과 변경 근거 비교 후 새 패치 Workspace  /  대상 변경 시 재검증; 미확인 호환성 표시  /  03,07  /  |
| MB-10 | TOOLS | existing explicit | TOOLS:405, TOOLS:448 |  /  MB-10  /  AC-MB-10  /  충돌  /  ID/경로/언어 키 비교 및 사용자 해결 이력  /  동일 ID만으로 확정 금지; 승인 없는 덮어쓰기 금지  /  02,03  /  |
| MB-11 | TOOLS | existing explicit | TOOLS:406, TOOLS:449 |  /  MB-11  /  AC-MB-11  /  권장 순서  /  근거와 제약을 포함한 권장 순서 표시  /  순환/미확인 규칙 표시; 실제 적용 금지  /  05,09  /  |
| MB-12 | TOOLS | existing explicit | TOOLS:407, TOOLS:450 |  /  MB-12  /  AC-MB-12  /  메타데이터  /  편집된 최종 정보가 출력 대상에 반영  /  내부 메타와 게임 메타 구분; 필수 누락 표시  /  08  /  |
| MB-13 | TOOLS | existing explicit | TOOLS:408, TOOLS:451 |  /  MB-13  /  AC-MB-13  /  버전  /  저장 이력 조회 및 승인 복원  /  복원 실패 시 정상본 보존; 복원 후 재검증  /  03,07  /  |
| MB-14 | TOOLS | existing explicit | TOOLS:409, TOOLS:452 |  /  MB-14  /  AC-MB-14  /  관계 시각화  /  관계 목록과 일치하는 그래프 표시  /  근거와 추정 구분; 미확인 관계 표시  /  04,05  /  |
| MB-15 | TOOLS | existing explicit | TOOLS:410, TOOLS:453 |  /  MB-15  /  AC-MB-15  /  완성도 검증  /  오류/경고/미확인 및 근거 표시  /  필수 오류 및 미확인 필수 규칙 출력 차단  /  05  /  |
| MB-16 | TOOLS | existing explicit | TOOLS:411, TOOLS:454 |  /  MB-16  /  AC-MB-16  /  Export 전달  /  선택 저장본과 검증 결과를 모드 내보내기로 전달  /  직접/통합 경로 동일 최종 검증; 실패 기존 결과 보호  /  08,09  /  |
| MB-17 | TOOLS | existing explicit | TOOLS:412, TOOLS:455 |  /  MB-17  /  AC-MB-17  /  유형별 구성  /  유형별 개수·ID·출처·포함 상태 표시  /  미분류 항목 Custom/Unknown 표시; 중복 집계 금지  /  02  /  |
| MB-18 | TOOLS | existing explicit | TOOLS:413, TOOLS:456 |  /  MB-18  /  AC-MB-18  /  다중 조회  /  출처/상태/관계/파일 전환 시 동일 구성 및 선택 유지  /  전환으로 구성 변경·중복 집계 금지  /  02  /  |
| MB-19 | TOOLS | existing explicit | TOOLS:414, TOOLS:457 |  /  MB-19  /  AC-MB-19  /  설정 연동  /  전문 설정 우선, 없으면 도감 설정으로 이슈 문맥 전달  /  미지원 편집을 성공으로 표시하지 않음  /  04  /  |
| MB-20 | TOOLS | existing explicit | TOOLS:415, TOOLS:458 |  /  MB-20  /  AC-MB-20  /  재검증  /  수정 후 영향 참조·상하위·패치 상태 갱신  /  이전 검증 무효화; 최신 검증 전 출력 차단  /  07,08  /  |
| READ-001 | TOOLS | review / candidate needed | TOOLS:589, WORKSPACE:123, WORKSPACE:412 |  /  READ-001  /  Base/Local/Steam/User Custom 파일  /  읽기 전용 조회  /  원본 Record  /  |
| WRITE-001 | TOOLS | review / candidate needed | TOOLS:590, WORKSPACE:124 |  /  WRITE-001  /  편집 대상  /  원본 복사 → Workspace 변경값 별도 저장  /  User Changes  /  |
| EXPORT-001 | TOOLS | review / candidate needed | TOOLS:591, WORKSPACE:125 |  /  EXPORT-001  /  Workspace 변경 데이터  /  개별 데이터, Localization, 사용자 모드, Excel, PowerPoint Export  /  별도 결과 파일  /  |
| IMP-001 | TOOLS | review / candidate needed | TOOLS:616 | - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-002 | TOOLS | review / candidate needed | TOOLS:616 | - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-003 | TOOLS | review / candidate needed | TOOLS:616 | - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-004 | TOOLS | review / candidate needed | TOOLS:616 | - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-005 | TOOLS | review / candidate needed | TOOLS:616 | - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-006 | TOOLS | review / candidate needed | TOOLS:618 | - IMP-006: Import 후 검색 Index 및 Viewer 갱신. |
| IMP-007 | TOOLS | review / candidate needed | TOOLS:619 | - IMP-007: 동일 경로/파일 충돌 시 기존 파일 유지·새 파일 Skip·사용자 알림(기존 기본 정책 유지). |
| MCP-001 | MCP | existing explicit | MCP:20, MCP:211 |  /  MCP-001  /  설정 ON/OFF  /  외부 연결 허용 상태 관리, 기본 OFF  /  비활성 상태 호출 거부, 일반 UI 유지  /  P0  /  |
| MCP-002 | MCP | existing explicit | MCP:21, MCP:212 |  /  MCP-002  /  외부 클라이언트 연결  /  MCP 초기화·기능 협상·연결 확인  /  연결 상태, 실패 사유, 재연결 가능  /  P1  /  |
| MCP-003 | MCP | existing explicit | MCP:22, MCP:213 |  /  MCP-003  /  도구 목록 요청  /  구현 및 권한 확인된 서비스만 등록  /  도구 이름·설명·입력 규격, 미구현 도구 미노출  /  P1  /  |
| MCP-004 | MCP | existing explicit | MCP:23, MCP:214 |  /  MCP-004  /  검색어·필터·Source  /  기존 Search/Data Index 조회  /  페이지 단위 결과, record\_id·data\_id·Source 보존  /  P1  /  |
| MCP-005 | MCP | existing explicit | MCP:24, MCP:215 |  /  MCP-005  /  record\_id·언어  /  기존 Viewer/Localization 서비스 호출  /  정규화 값·원본 근거·누락 상태, ID fallback 유지  /  P1  /  |
| MCP-006 | MCP | existing explicit | MCP:25, MCP:216 |  /  MCP-006  /  record\_id·관계 범위  /  기존 Relation Index 정방향/역방향 조회  /  근거 있는 연결, 추론은 별도 제안으로만 표시  /  P1  /  |
| MCP-007 | MCP | existing explicit | MCP:26, MCP:217 |  /  MCP-007  /  분석 대상·비교 기준  /  검증된 스탯·스킬·효과·전투/던전 데이터 제공  /  외부 AI 분석에 필요한 수치·조건·출처·미지원 상태  /  P1  /  |
| MCP-008 | MCP | existing explicit | MCP:27, MCP:218 |  /  MCP-008  /  Workspace 대상·변경 요청  /  기존 편집 서비스로 변경안 미리보기  /  변경 전후·영향 범위·충돌·검증 결과; 아직 저장 안 함  /  P1  /  |
| MCP-009 | MCP | existing explicit | MCP:28, MCP:219 |  /  MCP-009  /  승인된 변경안·revision  /  승인과 현재 상태 재확인 후 Workspace에만 적용  /  성공/Skip/실패 구분, 변경 이력, 원본 불변  /  P0  /  |
| MCP-010 | MCP | existing explicit | MCP:29, MCP:220 |  /  MCP-010  /  Workspace·검증 요청  /  기존 Validation 서비스 호출  /  오류·경고·미검증 구분, 오류 시 Export 차단  /  P1  /  |
| MCP-011 | MCP | existing explicit | MCP:30, MCP:221 |  /  MCP-011  /  검증된 Workspace·출력 요청  /  별도 승인 후 기존 Custom Mod Export  /  출력 경로·결과·실패 원인; 원본 덮어쓰기 금지  /  P1  /  |
| MCP-012 | MCP | existing explicit | MCP:31, MCP:222 |  /  MCP-012  /  접근 정책·도구 호출  /  최소 권한·등록 경로·대상 검사  /  범위 밖/원본 쓰기/임의 명령 거부  /  P0  /  |
| MCP-013 | MCP | existing explicit | MCP:32, MCP:223 |  /  MCP-013  /  요청 및 결과  /  작업 이력·오류 기록, 민감정보 제외  /  시각·도구·대상·승인·결과 추적  /  P0  /  |
| MCP-014 | MCP | existing explicit | MCP:33, MCP:224 |  /  MCP-014  /  실패·중단·동시 변경  /  중복 적용 방지, 저장 충돌 검출, 기존 저장본 보호  /  안전 실패 및 재시도 가능, 부분 성공 명시  /  P0  /  |
| MCP-015 | MCP | existing explicit | MCP:34, MCP:225 |  /  MCP-015  /  지원 기능 요청  /  기존 모드/스킨/번역/설명집 서비스 재사용  /  기존 기능의 범위 내 결과; 미구현은 미지원  /  P2  /  |

## Existing AC index (source text)
| COM-AC01 | 동일 ID 복수 출처 조회 | 정확 참조 또는 후보 반환, 임의 병합 없음 |
| COM-AC02 | 경로 하나 오류 후 스캔 | 정상 출처 조회 유지, 오류 구분 |
| COM-AC03 | 검색 범위/언어 변경 | 해당 scope 및 출처 유지, fallback 근거 표시 |
| COM-AC04 | 관계 대상 미구현/복귀 | 잘못된 이동 금지, 이전 상태 복원 |
| COM-AC05 | 원본 쓰기/경로 이탈 요청 | 거부 및 원본 해시 불변 |
| COM-AC06 | Drop 충돌/부분 실패 | 기존 파일 보존, 항목별 결과, 정상본 보호 |
| COM-AC07 | 오래된 revision/중복 승인 | 충돌 거부, 중복 적용 없음 |
| COM-AC08 | 필수 검증 실패/미승인 Export | 출력 차단 |
| COM-AC09 | UI와 MCP 동일 조회 | 동일 record\_id/source/value/evidence, 권한 차이만 적용 |
| COM-AC10 | MCP OFF/연결 실패 | 외부 호출 거부, UI 독립 작동 |
| COM-AC11 | 지원 문서 형식 출력 | PPTX/XLSX/DOCX/TXT 일관성, 원본 불변 |
| COM-AC12 | 누락/파싱 실패/미지원 | 별도 상태, 가짜 값 없음 |
| MB-01 | AC-MB-01 | 명시 저장된 작업 자동 등록 | 저장 후 목록에 한 건 표시; 재저장/재시작 중복 없음 | 자동저장·저장 실패는 신규 등록하지 않음 | 01 |
| MB-02 | AC-MB-02 | 구성 포함/제외 | 선택 변경 및 출처가 구성 명세에 반영 | 필수 참조 제외 시 영향 표시, 원본 불변 | 02,05 |
| MB-03 | AC-MB-03 | 복수 모드 병합 | 비교 및 승인 후 새 Workspace 생성 | 취소/실패 시 입력과 정상본 불변; 스킨 전문 기능 재사용 | 03,06 |
| MB-04 | AC-MB-04 | 구성 분리 | 선택 항목으로 새 Workspace 생성 | 필수 참조 누락 표시; 실패 시 입력 불변 | 03,05 |
| MB-05 | AC-MB-05 | 누락 확인 | 누락 항목과 근거 및 담당 설정 표시 | 탐색 실패와 실제 누락 구분 | 04 |
| MB-06 | AC-MB-06 | 관계 조회 | 직접/역참조와 근거 표시 | 미확인 관계를 확정하지 않음 | 02,04 |
| MB-07 | AC-MB-07 | 의존성 | 필수/선택/외부 및 버전 조건 표시 | 필수 누락·순환 후보 표시, 필수 오류 출력 차단 | 05 |
| MB-08 | AC-MB-08 | 상하위 관계 | 부모/자식 관계 별도 기록 | 상하위 관계만으로 필수 의존성 단정 금지 | 05,07 |
| MB-09 | AC-MB-09 | 호환 패치 | 대상 버전과 변경 근거 비교 후 새 패치 Workspace | 대상 변경 시 재검증; 미확인 호환성 표시 | 03,07 |
| MB-10 | AC-MB-10 | 충돌 | ID/경로/언어 키 비교 및 사용자 해결 이력 | 동일 ID만으로 확정 금지; 승인 없는 덮어쓰기 금지 | 02,03 |
| MB-11 | AC-MB-11 | 권장 순서 | 근거와 제약을 포함한 권장 순서 표시 | 순환/미확인 규칙 표시; 실제 적용 금지 | 05,09 |
| MB-12 | AC-MB-12 | 메타데이터 | 편집된 최종 정보가 출력 대상에 반영 | 내부 메타와 게임 메타 구분; 필수 누락 표시 | 08 |
| MB-13 | AC-MB-13 | 버전 | 저장 이력 조회 및 승인 복원 | 복원 실패 시 정상본 보존; 복원 후 재검증 | 03,07 |
| MB-14 | AC-MB-14 | 관계 시각화 | 관계 목록과 일치하는 그래프 표시 | 근거와 추정 구분; 미확인 관계 표시 | 04,05 |
| MB-15 | AC-MB-15 | 완성도 검증 | 오류/경고/미확인 및 근거 표시 | 필수 오류 및 미확인 필수 규칙 출력 차단 | 05 |
| MB-16 | AC-MB-16 | Export 전달 | 선택 저장본과 검증 결과를 모드 내보내기로 전달 | 직접/통합 경로 동일 최종 검증; 실패 기존 결과 보호 | 08,09 |
| MB-17 | AC-MB-17 | 유형별 구성 | 유형별 개수·ID·출처·포함 상태 표시 | 미분류 항목 Custom/Unknown 표시; 중복 집계 금지 | 02 |
| MB-18 | AC-MB-18 | 다중 조회 | 출처/상태/관계/파일 전환 시 동일 구성 및 선택 유지 | 전환으로 구성 변경·중복 집계 금지 | 02 |
| MB-19 | AC-MB-19 | 설정 연동 | 전문 설정 우선, 없으면 도감 설정으로 이슈 문맥 전달 | 미지원 편집을 성공으로 표시하지 않음 | 04 |
| MB-20 | AC-MB-20 | 재검증 | 수정 후 영향 참조·상하위·패치 상태 갱신 | 이전 검증 무효화; 최신 검증 전 출력 차단 | 07,08 |
| AC-G01 | CORE/COM-X09 | 원본 조회·편집·출력 | 원본 및 Save 불변, Workspace만 변경 |
| AC-G02 | DS/COM-X01/11 | 복수 출처 및 삭제·실패 | 정상 출처 유지, 오래된 결과·오류 구분 |
| AC-G03 | DATA/COM-X02/03 | 동일 ID·미지원 필드 | 출처별 후보 유지, 원문 보존 |
| AC-G04 | VIEW-COM/COM-X06 | 검색·정렬·Pin | 선택 출처 유지 및 재조회 |
| AC-G05 | NAV/COM-X04/07 | 관계 이동·복귀 | 근거 있는 대상만 이동, 미구현 안내, 이전 상태 복원 |
| AC-G06 | UI | 로딩·빈 결과·오류·종료 | 상태 구분, 미저장 확인, 저장 실패 종료 보류 |
| AC-G07 | HL/HV/HB/HD/HS/HSET | 영웅 6개 소분류 | 원문 AC 적용, 스킬 범위·가상 변경·전용 편집 분리 |
| AC-G08 | CV-01\~15 | 도감 조회 | 실제 필드·출처·관계, 누락/실패 구분 |
| AC-G09 | CSET-001\~024 | 범용 편집 | 전문 설정 중복 없음, 미확인 필수 규칙 출력 차단 |
| AC-G10 | LOC/COM-X05 | 번역 생성·수정 | 보호 토큰·정상 복수 대사 보존, 후보 자동 적용 금지 |
| AC-G11 | WORK/MB-01\~20 | 저장·병합·재검증 | 입력 불변, 정상본 보호, 중복 등록 방지, 변경 후 재검증 |
| AC-G12 | MOD | 설치 모드 관리 | 내부 계획과 실제 적용 구분, 충돌 근거 |
| AC-G13 | DOC-001\~007 | 문서 출력 | PPTX/XLSX/DOCX/TXT, 내용 일관성·한글·누락 표시·실패 보호 |
| AC-G14 | MCP/COM-X10 | 외부 AI | 기본 OFF, 권한 없는 변경 거부, 승인 및 revision 충돌 처리 |
| AC-G15 | COM-X12/TEST | 검증 기록 | ID·입력·기대·실제·증거·결과 기록, 미실행 통과 금지 |
| MCP-T01 | 실제 서버/클라이언트 연결 | initialize, 기능 협상, tools/list | 미실행 |
| MCP-T02 | 실제 읽기 도구 호출 | UI와 동일 Source/record\_id/값 | 미실행 |
| MCP-T03 | OFF/권한 없음/미등록 경로 | 접근 거부 | 미실행 |
| MCP-T04 | 원본 쓰기/경로 이탈 요청 | 거부, 전후 파일 해시 동일 | 미실행 |
| MCP-T05 | 변경안 생성/승인/적용 | 승인 전 불변, 승인 범위만 Workspace 수정 | 미실행 |
| MCP-T06 | 오래된 revision/중복 요청/동시 수정 | 충돌 거부, 중복 적용 없음 | 미실행 |
| MCP-T07 | 오류 Workspace/Export 요청 | 오류 시 차단, 승인된 정상 출력만 생성 | 미실행 |
| MCP-T08 | 서버 종료/클라이언트 실패 | UI 정상, 오류 기록 | 미실행 |
| MCP-T09 | 미검증 계산/추론 관계 | 미지원/제안 표시, 확정값 생성 금지 | 미실행 |
| MCP-T10 | 대량 조회/로그/민감 데이터 | 페이지 처리, 범위 제한, 비밀정보 미기록 | 미실행 |

## Technical evidence references (not tests passed)
HERO:755 - TV-16, 48\~50. [builder.py](http://builder.py) priority 0 highest 및 파일별 overlay 테스트 통과. 중요 불일치: 기존 동순위는 source\_mod\_title/provider\_id 정렬 후 나중 제공자 승리(동순위 테스트 통과). 신규 확정 정책은 동순위 충돌 사용자 해결 전 차단. 기존 tie-breaker 제거/수정 필요. 파일별 승자가 서로 다른 제공자의 필수 Skeleton/Atlas/Texture 세트를 깨뜨리는 경우 차단. 실제 FX 위치·타이밍·지속형 재생 및 게임 적용 순서 미검증.
HERO:756 - TV-42, 51\~54. [builder.py](http://builder.py) 목적 폴더 Prefix 재배정, effective files 복사, 원본 보존, stale FX snapshot 차단, 경로 탈출 및 Windows 예약명 테스트 통과. [safety.py](http://safety.py) is\_linklike/is\_within/safe\_relative\_path 확인. Windows junction/reparse 실제 실행 미검증; safe\_relative\_path의 colon 검사 OS 조건부, is\_linklike OSError 시 False 반환이므로 신규 공통 안전 검사는 실패 시 차단 및 대상 플랫폼 경로 규칙을 명시적으로 적용하도록 보강 권장. 원본 참조 자동 변경 범위 및 경쟁 조건/동시 작업 검증 필요.
HERO:757 - TV-09, 20\~21, 61. SkinPacker THIRD\_PARTY\_[NOTICES.md](http://NOTICES.md)와 DDTools README\_소스.txt는 제3자 고지가 앱 자체 공개 라이선스를 부여하지 않는다고 명시. 첨부에서 앱 자체 재사용 허가를 확인하지 못함. 직접 코드 복사·배포는 권리 확인 전 보류하고 독립 구현 및 동작 요구사항 참고를 기본 권장. Hero Viewer Backend Confirmation Response의 QWebEngineView 권장안과 RuntimeAdapter는 계약/기술 후보이며 실제 통합 성공 증거 아님. 공통 Data Sources/Workspace/Validation/Export/Runtime 계약 재사용, GUI/HTTP 서버 중복 금지. Windows 성능 및 배포 환경 미검증.
MCP:87 | MCP-T01 | 실제 서버/클라이언트 연결 | initialize, 기능 협상, tools/list | 미실행 |
MCP:88 | MCP-T02 | 실제 읽기 도구 호출 | UI와 동일 Source/record\_id/값 | 미실행 |
MCP:89 | MCP-T03 | OFF/권한 없음/미등록 경로 | 접근 거부 | 미실행 |
MCP:90 | MCP-T04 | 원본 쓰기/경로 이탈 요청 | 거부, 전후 파일 해시 동일 | 미실행 |
MCP:91 | MCP-T05 | 변경안 생성/승인/적용 | 승인 전 불변, 승인 범위만 Workspace 수정 | 미실행 |
MCP:92 | MCP-T06 | 오래된 revision/중복 요청/동시 수정 | 충돌 거부, 중복 적용 없음 | 미실행 |
MCP:93 | MCP-T07 | 오류 Workspace/Export 요청 | 오류 시 차단, 승인된 정상 출력만 생성 | 미실행 |
MCP:94 | MCP-T08 | 서버 종료/클라이언트 실패 | UI 정상, 오류 기록 | 미실행 |
MCP:95 | MCP-T09 | 미검증 계산/추론 관계 | 미지원/제안 표시, 확정값 생성 금지 | 미실행 |
MCP:96 | MCP-T10 | 대량 조회/로그/민감 데이터 | 페이지 처리, 범위 제한, 비밀정보 미기록 | 미실행 |

## Open gates
- Resolve grouped HERO-VIS/HERO-NAME and missing individual originals; distinguish parent/child HS and SET, candidate vs approved, repeated cross-owner IDs.
- Reopen UI CFG, MODMETA, unnumbered DATA/service/document requirements and all non-numbered Hero AC; lexical inventory cannot establish exhaustive denominator or true missing AC.
- MB-19 v2 fallback conflict remains; no silent change.
- Existing common AC applicability must be mapped semantically, not counted as individual AC merely by group.
- PLAN-01-09 historical reconciliation and PLAN-01-10 approval required.

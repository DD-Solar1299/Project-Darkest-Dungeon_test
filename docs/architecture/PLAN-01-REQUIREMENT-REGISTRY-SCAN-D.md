# REM-06 pass 3D
Table rows and headings only.
## LOC-DATA-001 v1.0
https://app.notion.com/p/418c68f5db4c812f99cbec146da946c3
Body chars 1633; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## LocalizationEntry / 표시 규칙
### 처리 순서
### 서로 구분할 것
### 프로젝트 번역 관련 참고 이슈
### 불명확 / 검증 필요

## REL-002 v1.0
https://app.notion.com/p/418c68f5db4c81af8dd4f1204b05727e
Body chars 1551; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 목표 관계 그래프
### 조회 요구
### 구현 경계
### 필수 출력
### 검증

## REL-001 v1.0
https://app.notion.com/p/418c68f5db4c81fab671fd0edbf96145
Body chars 2059; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 관계 원칙
### 구현 단계별 범위
### 관계 만들기 예시
### 사용자 조회 방향
### 관계 표시 오류 방지
### 검증 항목

## DATA-001 v1.0
https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad
Body chars 3554; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 확정 데이터 원칙
### 공통 Record 모델 (설계 기준)
### FileRef
### HeroData / 하위 데이터 (합의된 계약을 기반으로)
### Hero Card 추가 조회 모델 (기존 Confirmed 데이터 구조)
### 서비스/화면 규칙
### 검증

## DATA-002 v1.0
https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0
Body chars 10211; rows 9
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 지원 대상 입력 파일과 분석 단계
### 근거로 사용한 Crusader 구조
### File Scanner / Parser 기준
### 직접 참조 예시
### 미확정
## 영웅 데이터 사전 분석 — 2026-12-03
## 기술 사전 검증 체크리스트
## 성전사 원본 텍스트 분석 — 2026-12-03
## 실파일 입력 및 화면 매핑 — Steam 빌드 27064903
### Parser 및 출처 예외
| TV-H01 | 실제 info/art 파일에서 ID·스탯·성장·저항 원문과 정규화 결과 대조 | 부분 확인 · info/art 원문 |
| TV-H02 | launch/target 실제 토큰, 방향, 복수/자신/예외 및 레벨 차이 대조 | 부분 확인 · 위치 토큰 원문 |
| TV-H03 | 스킬→effect→buff 및 장비/장신구 참조를 실제 ID로 해석; 누락·중복 보고 | 부분 확인 · 기술→효과→버프 및 강화 코드 표본 |
| TV-H04 | skel 헤더 버전, atlas 페이지, PNG 존재 및 애니/FX 참조 확인 후 최소 재생 시험 | 부분 확인 · Atlas/Skel/PNG 및 FX 참조 |
| TV-H05 | DLC/난이도/모드 동일 ID 후보 보존 및 실제 적용 규칙 별도 확인 | 부분 확인 · DLC/Workshop 경로와 중복 파일 |
| TV-H06 | loc2/XML 키, 대사, 기본 이름, 파티 조건 원문 대조 | 부분 확인 · XML 키 및 LOC2 파일 존재 |
| TV-H07 | 세이브 캐릭터 식별, 클래스 연결, 원본 해시 불변 확인 | 미실행 |
| TV-H08 | 몬스터 점유/대상 유효성, 전투 공식 및 특수 메커니즘 실제 게임 비교 | 미실행 |
| TV-H09 | Workspace 복사/충돌/원본 불변 및 MCP 권한·승인 시험 | 구현 이후 |
## REQ-EDIT-001 v1.0
https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2
Body chars 4895; rows 3
## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화
## 2026-12-03 — 도감 설정·모드 생성 정합화
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-09/12)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Workspace / Import / Export
### Workspace File Import
### 사용자 복사 옵션
### Export 목표
## 2026-11-26 확정 보강 — Main Content Drop Import
## 2026-11-28 — 도구(Export) 범위 변경 결정
### 확정사항
### 검토용 설계안 (미확정)
| READ-001 | Base/Local/Steam/User Custom 파일 | 읽기 전용 조회 | 원본 Record |
| WRITE-001 | 편집 대상 | 원본 복사 → Workspace 변경값 별도 저장 | User Changes |
| EXPORT-001 | Workspace 변경 데이터 | 개별 데이터, Localization, 사용자 모드, Excel, PowerPoint Export | 별도 결과 파일 |
## REQ-LOC-001 v1.0
https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad
Body chars 2815; rows 4
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-06)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Localization
### 세부 정책
### 후속 검증
## 2026-11-26 확정 보강 — UI 언어와 영웅 이름 표시
| LOC-001 | 게임·모드 Localization | 한국어/영어 및 확장 언어 문자열 표시 | 현지화 이름·문장 |
| LOC-002 | 프로그램 UI 언어 파일 | UI 자체의 다국어 선택, 별도 번역 파일 확장 | UI 텍스트 |
| LOC-003 | 실제 Data ID | Localization 키/값 누락 탐지 | Missing 목록 |
| LOC-004 | 게임 설정·기존/타 언어 loc2·다른 Source | Localization 생성 후보 및 사용자 검토 | 사용자 변경/Export |
## REQ-MOD-001 v1.0
https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9
Body chars 3654; rows 5
## 2026-12-03 — CL-A 권장 처리 및 현행 기준
## Clarify 보완 추천 — 도구
## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화
## 2026-12-03 — 도감 설정·모드 생성 정합화
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-10/11)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Mod Manager / Game Settings
### Mod Metadata
### Mod 관리
### 고급 목표
### 미확정 / 검증
| MOD-001 | 이름/Title/Version/Language/Tags/Source 목록 | 원본 메타 존재 여부 확인 |
| MOD-002 | Local/Steam 등 Source 구분 | Source Manager 연동 |
| MOD-003 | Mod 활성화 관리 | 프로그램 내부 상태와 실제 게임 적용 분리 |
| MOD-004 | Mod 적용 순서 관리 | 게임의 실제 Load/Override 규칙 조사 필요 |
| MOD-005 | 동일 Data ID/Resource 변경으로 충돌 후보 탐지 | 동일 ID ≠ 실제 충돌, 유형별 분석 규칙 필요 |
## REQ-MON-001 v1.0
https://app.notion.com/p/418c68f5db4c815cb06af0d142ff1a19
Body chars 1466; rows 5
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Monster Viewer
### 검증 항목
| MON-001 | Monster 기록 | 이름·Data ID·Localization·Source·Stats·Resistances·Skills 표시 | 기본 상세 |
| MON-002 | Dungeon / Region | 등장 Dungeon별 Monster 분류 | Dungeon → Monster |
| MON-003 | Race / Species | 종족·유형별 분류 | 종족별 목록 |
| MON-004 | Encounter Table | 테이블 구성 Monster 조회 | Encounter별 목록 |
| MON-005 | 관련 ID | Dungeon, Interior, Encounter, Skill, Effect, Quirk 연결 | 관계 Viewer 이동 |
## REQ-CUR-001 v1.0
https://app.notion.com/p/418c68f5db4c81bfbdc3d9ca36b50a1c
Body chars 4210; rows 23
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Curio / Quirk
### Curio
### Quirk
### 관계 정책
## Curio Export Specification — 2026-11-26 사용자 승인 사항
### 출력 목적 및 파일 형식 (사용자 확정)
### 출력 유형
### 미확정 / 차기 버전 검토
| CUR-001 | Curio ID | Name, ID, Localization, Source, Raw Data | 기본 정보 |
| CUR-002 | Dungeon | 던전별 골동품 조회 | Curio 목록 |
| CUR-003 | Interaction Item | 사용 가능 아이템별 Curio 조회 | Item → Curio |
| CUR-004 | Game Type / Viewer Category | 원본 유형과 프로그램 편의 분류 구분 | 유형 필터 |
| CUR-005 | Curio + Item | 상호작용 조건·결과, Loot, Buff, Debuff, Effect | 상호작용 상세 |
| CUR-006 | Curio ID | 관련 Dialogue / Localization 조회 | 대사 |
| CUR-007 | 관련 Quirk | 강제/특별 상호작용과 행동 조건 표시 | Quirk ↔ Curio |
| QUIRK-001 | 기본 목록·Type·Effect·Localization |
| QUIRK-002 | 관련 Building 탐색 |
| QUIRK-003 | Curio 강제/특별 상호작용 탐색 |
| QUIRK-004 | Monster 관계 |
| QUIRK-005 | 관련 Stat Modifier |
| QUIRK-006 | Provision/Item 관계 |
| EXP-CUR-001 | 지역별 출력 | 상단에 공용 골동품, 폐허 골동품 등 지역 제목 및 지역별 페이지 번호 표시. 카드 내 지역 중복 표기 제외 |
| EXP-CUR-002 | 출처 및 상태 | 원본, 로컬 모드, 스팀 모드, 커스텀 모드, 편집 결과, 최종 적용 데이터 표시. 출처와 편집/적용 상태는 내부적으로 분리. 모드명, DLC 구분 지원 |
| EXP-CUR-003 | Data Status 통합 | Override, Modified, Added, Conflict, Load Priority를 한 컴포넌트에서 확인. 정상 덮어쓰기와 충돌 구분 |
| EXP-CUR-004 | Localization & Dialogue 통합 | 번역 ID, 현재/원본 이름, 번역 상태, 기본 조사 및 아이템 상호작용 대사를 함께 확인 |
| EXP-CUR-005 | 기본 언어 | 프로그램 설정 언어로 출력 |
| EXP-CUR-006 | 언어 대체 | 해당 번역 파일이 없으면 영어 출력 |
| EXP-CUR-007 | 출력물 구분 | 공략형, 상세형, 비교형, 검증형 선택 |
| EXP-CUR-008 | 기본 템플릿 | 기존 골동품 공략.pptx를 공략형 기본 템플릿으로 지정 |
| EXP-CUR-009 | 자동 페이지 분할 | 기본 2개 카드 배치, 홀수 종료 및 긴 골동품의 연속 분할 지원 |
| EXP-CUR-010 | 표시 항목 선택 | 이미지, ID, 유형, 출처, DLC, 통합 상태, 통합 번역/대사, 조사/아이템 결과, 관련 기벽, 상세 효과, 누락/참조 오류, 경로, 버전, 출력일 선택 |
## REQ-WORLD-001 v1.0
https://app.notion.com/p/418c68f5db4c81d49b6fe6d3dce59b15
Body chars 1586; rows 0
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — World
### 콘텐츠 확장
### 미확정

## REQ-DATA-001 v1.0
https://app.notion.com/p/418c68f5db4c81d58034f1ba5cfba44f
Body chars 2253; rows 0
## 2026-12-03 — CL-A 권장 처리 및 현행 기준
## Clarify 보완 추천 — 도감 12개 소분류
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — 공통 게임 데이터
### Viewer 종류
### 공통 기능
### 관계 조회 예시
### 제약

## REQ-HERO-001 v1.0
https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd
Body chars 18392; rows 10
## 2026-12-02 — 소분류 재통합 검토본
## 2026-12-02 — SDD 관리 범위 분리
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 — Hero Viewer
### 기능 ID와 범위
### Hero List — 기존 Confirmed 요구사항 보존
### Hero Card — 기존 Confirmed 요구사항 보존
### Preview 및 기술 확정
### 범위·충돌·검증
## 2026-11-26 확정 보강 — 영웅 기본 이름
## 2026-11-26 확정 보강 — 영웅 소분류 및 기능 범위
### 영웅 상태창
### 영웅 뷰어
### 영웅 관계
### 공통 제약
### 변경 이력
## 2026-11-26 확정 보강 — 스킬 범위·효과·마을 건물 및 설명 UX
### 영웅 상태창 추가 요구사항
### 영웅 뷰어 연동
### 설명 표시 UX
### 반영 범위 및 변경 이력
## 2026-11-26 확정 보강 — 영웅 대사·파티 이름·전용 콘텐츠
### 영웅 관계 (Hero Relations)
### 더보기 (More)
### 파티 이름 (Party Name)
### 변경 이력
## 2026-11-26 확정 결정 — 영웅 소분류 명칭 변경
## 확정 보강 — 영웅 구성 게임 세이브 연동 (Game Save Integration)
### 기술 검토 항목 (미확정)
## 확정 보강 — 영웅 도감 전용 이벤트 분리
## 2026-11-27 확정 보강 — 영웅 설정 (Hero Settings)
### 목적 및 확정 요구사항
### 신규 영웅 제작
### 전용 콘텐츠 및 이벤트
### 설계 후보 (미확정)
### 제약 및 기술 검토
### 변경 이력
## 2026-11-27 확정 보강 — 공통 편집 엔진 및 영웅 설정 연동
### 확정 아키텍처 및 기능 요구사항
### 공통 엔진 세부 설계 후보
### 기술 검토 및 제약
### 변경 이력
## 2026-11-27 확정 보강 — Game UI Editor 조작 및 가시성
### 기능 요구사항
### 화면 구성 및 UX 설계안
### 가시성 및 편집 보조 기능
### 조작 키 설계 후보 (미확정)
### 제약 및 검증
### 변경 이력
| REQ-HERO-020 | Hero Record | 실제 기본정보, Source, Skill, 장비, 관련 파일 조회 | Hero 상세 |
| SAVE-01 | Steam 및 로컬 세이브 경로 탐색 |
| SAVE-02 | 세이브 바이너리 형식과 디코딩 |
| SAVE-03 | 캐릭터 고유 식별 및 클래스 매핑 |
| SAVE-04 | 세이브의 모드 구성 및 데이터 연결 |
| SAVE-05 | 수동 갱신 또는 자동 변경 감지 |
| SAVE-06 | 던전 진행, 사망, 마을 시설 이용 등 특수 상태 |
| SAVE-07 | 저장값과 계산값 구분 및 계산 검증 |
| SAVE-08 | 사용자 구성 복사 방식 |
| SAVE-09 | 게임 실행 중 일관된 읽기 및 원본 보호 |
## REQ-COM-002 v1.0
https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8
Body chars 4227; rows 0
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-04/05/07/13)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항
### REQ-GLOBAL-001 — 프로그램 공통 사용 기능 (기존 Notion Confirmed)
### Toolbar / Sidebar / StatusBar
### 검색 및 Favorites
### 수용 기준 및 보류
## 2026-11-26 확정 보강 — 공통 검색·즐겨찾기·상태바
### 검색 엔진
### 즐겨찾기
### StatusBar
## 2026-12-04 — FAV-004 번호 누락 재확인
## FAV-004 최종 처분

## REQ-COM-001 v1.0
https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee
Body chars 2793; rows 9
## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-02/03/08)
## 이 문서의 목적
## 이 문서에 담을 내용
## 현재 확보된 기준
## 작성·검토 항목
## 출처
## 변경 이력
## 통합 상세 요구사항 (원본 기준)
### Source 상태와 공통 제약
### 수용 기준
### 상태 / 출처
| SRC-001 | 게임 설치 폴더 | 게임 파일 스캔, 유형 분류, Index 구성 | Base Game 데이터 |
| SRC-002 | 로컬 Mod 폴더 | 모드 파일 재귀 탐색 및 구분 | Local Mod 데이터 |
| SRC-003 | Steam Workshop 경로 | Workshop 모드 구조 분석 | Steam Mod 데이터 |
| SRC-004 | 사용자 지정 파일/폴더 | 지정 리소스 분석 | User Custom Mod 데이터 |
| VIEW-COM-001 | Viewer 종류·Source | 데이터 목록 및 이름 오름/내림, Data ID, Source 정렬 | 목록 |
| VIEW-COM-002 | Pin 대상 | 일반 목록과 고정 목록 구분, 재실행 후 유지 가능 구조 | 고정 목록 |
| VIEW-COM-003 | 이름·ID·Localization·사용자 입력 | 해당 조건 검색 | 검색 결과 |
| VIEW-COM-004 | 선택 Record | 기본 정보·Source·Raw Data·Localization·User Changes·Related Data 조회 | 상세 보기 |
| VIEW-COM-005 | 관련 Record 선택 | 데이터 유형에 해당하는 Viewer로 이동 | 관련 Viewer |
## Pending Registry body scan
- CHG-001 | 418c68f5db4c81318692dfd661a72ad7 | v1.0 | Registry
- DEC-001 | 418c68f5db4c81c39fe0e476047eb9e8 | v1.0 | Registry
- PROJ-001 | 418c68f5db4c810dbca5c3b173f626c7 | v1.0 | Registry
- DOC-001 | 418c68f5db4c8174a0b2cbd680b617ee | v1.0 | Registry
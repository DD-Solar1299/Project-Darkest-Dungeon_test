# UX-03 — 프로젝트 사용 컴포넌트 선정 v0.1

2026-12-07 · Draft / 사용자 승인 대기. SDD V1~V3 동결 준수. V1 적용 후보만 선정하며 제품 소스·요구사항·우선순위·AC·기술 게이트 불변. V2 이후 요구는 기존 승인 범위에서 별도 유지한다. UX-02 고유 ID 72개 전수 대조. 화면별 대표 배정은 설계 추적용이며 개별 AC 전수 대조 또는 기술 검수 완료가 아니다. 사용자의 별도 후보 체크 결과는 전달받지 않았으므로 아래는 AI 제안이다.

## 분류 기준

필수: v1 승인 기능 구현에 필요한 UI 책임의 우선 후보(정확한 Qt 형태 및 배치 승인 아님). 선택: 같은 기능의 대체/보조 표현, 후속 화면에서 선택. 보류: 기술·성능·UX 검증 또는 후속 범위 필요. 제외: v1에서 사용할 근거가 없어 미배정(영구 금지 아님). 필수라는 판정은 기존 P0/P1/P2 우선순위를 올리지 않는다. 한 기능의 구현 대안은 모두 중복 제작하지 않는다.

| 분류 | 필수 | 선택 | 보류 | 제외 |
| --- | --- | --- | --- | --- |
| CMP-01 | 6 | 2 | 0 | 0 |
| CMP-02 | 5 | 2 | 0 | 1 |
| CMP-03 | 6 | 1 | 1 | 0 |
| CMP-04 | 5 | 2 | 1 | 0 |
| CMP-05 | 6 | 1 | 1 | 0 |
| CMP-06 | 5 | 2 | 1 | 0 |
| CMP-07 | 6 | 2 | 0 | 0 |
| CMP-08 | 3 | 3 | 2 | 0 |
| CMP-09 | 8 | 0 | 0 | 0 |
| 합계 | 50 | 15 | 6 | 1 |

## 72개 선정 매트릭스

| ID | 컴포넌트 | 판정 | 주요 적용 화면 | 대표 요구사항 참조 | 선정 이유 및 제한 |
| --- | --- | --- | --- | --- | --- |
| CMP-01-01 | Text Field | 필수 | 모드 생성·영웅 설정 | MB-12; HSET-001/011 | 이름·ID·메타데이터 입력 |
| CMP-01-02 | Text Area | 필수 | 번역·영웅 설정 | LOC-006; HSET-009/011 | 장문 원문과 편집값 분리 |
| CMP-01-03 | Number Input | 필수 | 영웅 구성·스킨 | HB-001/002; HS-08~10/15 | 단계·슬롯·우선순위 정수 입력 |
| CMP-01-04 | Decimal Input | 필수 | 영웅 구성·뷰어 | HB-U05; REQ-HERO-060~061 | 직접 수치 입력·배율; 허용 범위는 계약 참조 |
| CMP-01-05 | Search Field | 필수 | 공통·영웅 목록·번역 | T-01~04; HL-005; LOC-021 | 범위별 검색 재사용, 검색 범위 독립 |
| CMP-01-06 | Autocomplete | 선택 | 영웅 설정·모드 생성 | HSET-005; MB-06 | 기존 ID 검색의 보조 수단; 임의 자동 연결 금지 |
| CMP-01-07 | File Picker | 필수 | 데이터 경로·가져오기·내보내기 | SRC-001~004; IMP-001~005; HS-17/20 | 파일/폴더 지정과 읽기 전용 경계 |
| CMP-01-08 | Color Picker | 선택 | 영웅 뷰어·설정 | REQ-HERO-070~082; CFG-01~09 | 배경 색상 선택 구현 후보; 상세 테마 UX 미확정 |
| CMP-02-01 | Dropdown / Combo Box | 필수 | 공통·영웅 뷰어/구성/스킨 | REQ-HERO-010~012/030~033; HB-009 | 단일 데이터·스킨·캐릭터 선택 |
| CMP-02-02 | Multi-select | 필수 | 스킨·모드 생성·출력 | HS-11; MB-02/04; DOC-001~007 | 복수 구성 선택; 선택과 포함 상태 구별 |
| CMP-02-03 | Checkbox | 필수 | 스킨·모드 생성 | HS-11/14~15; MB-02 | 포함/제외 및 독립 옵션 |
| CMP-02-04 | Radio Group | 선택 | 설정·영웅 구성 | HB-009; CFG-01~09 | 상호 배타 선택의 대안; Dropdown/Segmented와 중복 금지 |
| CMP-02-05 | Switch | 선택 | 프로그램 설정·MCP | CFG-09 | ON/OFF 스타일 후보; 기본 OFF 및 명시 승인 유지 |
| CMP-02-06 | Segmented Control | 필수 | 즐겨찾기·영웅 구성 | REQ-COM-002; HB-009 | 동일 화면 범위 전환; 즐겨찾기 전체/메뉴/데이터 |
| CMP-02-07 | Slider | 필수 | 영웅 뷰어·스킨 | REQ-HERO-060~061/070~082; HS-03 | 시간 기반 Seek·줌; 원본 프레임 가정 금지 |
| CMP-02-08 | Dial | 제외 | v1 미배정 | 해당 필수 근거 없음 | 회전 Dial은 v1 조작에 불필요; Slider/수치 입력 사용 |
| CMP-03-01 | Primary Button | 필수 | 전역 | T-11; MB-16; HSET-CORE-009 | 주요 실행·저장·검증; 권한 우회 금지 |
| CMP-03-02 | Secondary Button | 필수 | 전역 | T-11; MB-03/04 | 취소·닫기·복귀; 원본/정상본 보존 |
| CMP-03-03 | Icon Button | 필수 | AppShell·영웅 목록 | T-09/10; HL-008 | 즐겨찾기·설정·Pin; 독립 상태 |
| CMP-03-04 | Toggle Button | 필수 | 영웅 목록·스킨 | HL-008; HS-08~10 | 고정·잠금 상태 유지 |
| CMP-03-05 | Button Group | 선택 | 영웅 뷰어·목록 | HL-001; HV-MODE-001~003 | 보기/재생 명령 묶음; Segmented와 책임 구별 |
| CMP-03-06 | Split Button | 보류 | 내보내기 | DOC-001~007; MB-16 | 기본 명령 즉시 실행은 승인·검증 흐름과 충돌 우려; 명시 형식 선택 우선 |
| CMP-03-07 | Link / Command Link | 필수 | 영웅 도감·Viewer | HC-006; HD-007; HB-007 | 정확한 RecordRef·출처 이동; 미구현 목적지 안내 |
| CMP-03-08 | Disabled Button | 필수 | 전역 | HC-006; MB-15/20; CFG-09 | 미지원/권한/검증 조건에 따른 비활성; 이유 제공 |
| CMP-04-01 | Tab | 필수 | 공통 Viewer·영웅 설정 | REQ-HERO-020; HSET-001~014 | 관련 콘텐츠 전환; 상태 유지 |
| CMP-04-02 | Sidebar | 필수 | AppShell | S-01~05/11~12 | 단일 스크롤·자동/수동 접힘·다중 고정 |
| CMP-04-03 | Accordion | 필수 | AppShell | S-03~05 | 임시 Hover와 클릭 고정 분리; 재시작 초기화 |
| CMP-04-04 | Tree View | 필수 | 데이터 파일·모드 생성 | SRC-001~004; MB-08/17 | 파일/계층 데이터; 관계는 근거가 있을 때만 |
| CMP-04-05 | Breadcrumb | 선택 | 데이터 파일 | S-11/12; REQ-HERO-090~092 | 현재 경로 표시의 보조 패턴; Toolbar 현재 메뉴와 구분 |
| CMP-04-06 | Pagination | 보류 | 대량 조회 | T-01~05; HL-005/006 | 페이지 방식·가상 스크롤·점진 로딩 선택은 성능 검증 후 |
| CMP-04-07 | Stepper / Wizard | 선택 | 모드 생성·내보내기 | MB-02~05/15/16 | 단계 진행 방식 후보; 강제 Wizard 확정 아님 |
| CMP-04-08 | Toolbar / Menu Bar | 필수 | AppShell | T-01~11; S-11 | 상단 Toolbar 필수; 전통 Menu Bar 별도 채택 아님 |
| CMP-05-01 | List View | 필수 | 공통·검색·영웅 도감 | T-03/04; HD-007 | 레코드 목록 및 정확한 이동 |
| CMP-05-02 | Table View | 필수 | 번역·모드 관리·영웅 설정 | LOC-009/021/023; MOD-001/005; HSET-012 | 정렬/비교용 행·열, 출처 보존 |
| CMP-05-03 | Card / Grid View | 필수 | 영웅 목록 | HL-001~004; HC-001~003 | 기본 6열 및 반응형/횡스크롤; 영웅 카드와 연결 |
| CMP-05-04 | Property Grid | 선택 | 영웅 설정·Raw Data | HSET-001~012; REQ-HERO-020 | 속성표가 적합할 때만; 전문 편집기 대체 금지 |
| CMP-05-05 | Key–Value Detail | 필수 | 영웅 카드·구성·도감 | HC-004/005; HB-001/006; HD-004 | 값·단위·누락/미확인 구분 |
| CMP-05-06 | Badge / Tag | 필수 | 공통·영웅 구성·모드 | HL-003~007; HB-U01/U02; MOD-001 | 출처·태그·상태 표시; 원본/분석/사용자 구분 |
| CMP-05-07 | Code / Raw Viewer | 필수 | 공통 Viewer·영웅 설정 | REQ-HERO-020; HSET-012 | 원본은 읽기 전용; User Changes 분리 |
| CMP-05-08 | Chart / Metric | 보류 | 분석/Report 후속 | SDD-BASELINE-001; SDD-DOC-004 | 독립 Report/분석 확장을 v1에 추가하지 않음; 기존 수치 표시는 Key–Value |
| CMP-06-01 | Panel | 필수 | 전역 | REQ-HERO-020; HB-001~005 | 정보 책임 단위 분리 |
| CMP-06-02 | Group Box | 선택 | 설정·영웅 구성 | CFG-01~09; HB-001~005 | 관련 입력 그룹화; 시각 표현 선택 |
| CMP-06-03 | Splitter | 선택 | Viewer·번역·비교 | REQ-HERO-020; LOC-006; HB-U04 | 패널 폭 조절 후보; 고정 배치와 비교 검토 |
| CMP-06-04 | Dock Panel | 보류 | 보조 편집 패널 | REQ-HERO-020; HSET-012 | 이동 가능한 도킹의 직접 근거 부족; 고정 패널 우선 |
| CMP-06-05 | Scroll Area | 필수 | AppShell·모든 긴 목록 | S-01~05; HL-001 | 스크롤 및 현재 상태 유지 |
| CMP-06-06 | Grid Layout | 필수 | 영웅 목록·카드 | HL-001; HC-004/005 | 6열 반응형 및 4×2 능력치/저항 표시 |
| CMP-06-07 | Stacked Layout | 필수 | AppShell·Viewer | S-11; HV-MODE-001~003 | 선택 화면 전환 및 복귀 |
| CMP-06-08 | Responsive Layout | 필수 | AppShell·영웅 목록 | S-01/02; HL-001 | 좁은 화면 자동 축소; 최소 폭 수치 UX-05에서 검증 |
| CMP-07-01 | Progress Bar | 필수 | 스캔·저장·Export | T-11; S-07; MB-15/16 | 측정 가능한 작업의 실제 진행률; 추측 금지 |
| CMP-07-02 | Busy Indicator | 필수 | 공통 조회·스캔 | T-05; S-07 | 완료율 미확인 작업 상태; 가짜 퍼센트 금지 |
| CMP-07-03 | Skeleton | 선택 | 영웅 목록·Viewer | HL-002; REQ-HERO-050~052 | 로딩 형태 후보; Busy Indicator와 중복 최소화 |
| CMP-07-04 | Empty State | 필수 | 검색·영웅 도감 | HL-005; HD-006/U01/U02 | 없음/미등록/불일치/탐색 실패 구분; 요구된 미존재 영역 숨김 |
| CMP-07-05 | Error State | 필수 | 전역 | T-11; HL-007; IMP-007; MB-15 | 원인·근거·재시도 가능한 경우 제공 |
| CMP-07-06 | Inline Validation | 필수 | 영웅 설정·번역·모드 생성 | HSET-CORE-006; LOC-009; MB-15/20 | 검증 결과 표시; 미확인 필수 오류 출력 차단 |
| CMP-07-07 | Toast / Notification | 선택 | 즐겨찾기·Import | T-09/10; IMP-007 | 일시 알림 후보; 중대한 오류는 지속 패널/대화상자 |
| CMP-07-08 | Status Bar / Indicator | 필수 | AppShell·Viewer | B-01~09; REQ-EDIT-001 | 상태·레코드·읽기 전용/편집 상태 구분 |
| CMP-08-01 | Modal Dialog | 필수 | 영웅 카드·설정 | HL-003/004; HC-001~007 | 독립 메뉴 아닌 영웅 카드 상세 팝업; 실제 Modal 방식은 검토 |
| CMP-08-02 | Confirmation Dialog | 필수 | 종료·복사·Export·MCP | T-11; HC-007; HS-20; CFG-09 | 위험 변경 전 명시 확인; 취소 시 불변 |
| CMP-08-03 | Tooltip | 필수 | 공통·영웅 뷰어/구성 | S-12; HV-DESC-001~008; HB-008 | Hover 설명 및 전체 경로; 키보드 접근 고려 |
| CMP-08-04 | Popover | 선택 | 영웅 뷰어·구성 | HV-DESC-001~008; HB-008 | 클릭 상세는 필수, Popover vs 상세 패널은 선택 |
| CMP-08-05 | Context Menu | 선택 | 파일·영웅 목록 | HL-008; REQ-HERO-090~092 | 우클릭 보조 명령; 접근 가능한 기본 명령 유지 |
| CMP-08-06 | Drawer | 보류 | 공통 필터 | REQ-COM-002 | 슬라이드 Drawer 구체 방식 근거 부족; 일반 패널 우선 |
| CMP-08-07 | Overlay Selector | 선택 | 영웅 뷰어 | REQ-HERO-010~012 | roster 이미지 검색 Dropdown의 오버레이 구현 대안; 단일 선택 기능 필수 |
| CMP-08-08 | Modeless Dialog | 보류 | 보조 창 | HV-MODE-001~003 | 독립 확장 화면과 비모달 창은 별개; 창 수명·포커스 검증 필요 |
| CMP-09-01 | Preview Canvas | 필수 | 영웅 뷰어·스킨 | REQ-HERO-050~052/070~082; HS-03 | Spine/정적 fallback; Runtime 기술 게이트 유지, Vector 제외 |
| CMP-09-02 | Playback Controls | 필수 | 영웅 뷰어·스킨 | REQ-HERO-060~061; HS-03 | 재생/정지/반복/속도/Seek; 시간 기반 |
| CMP-09-03 | Position / Range Selector | 필수 | 영웅 뷰어·구성·설정 | HV-RANGE-001~003; HB-002; HSET-003 | 1~4열 사용/대상 표시; 조회와 편집 분리, 검증 규칙만 |
| CMP-09-04 | Diff Viewer | 필수 | 영웅 구성·설정·번역·모드 | HB-U04; HSET-012; LOC-006/011; MOD-005; MB-10 | 기본/사용자/원문/변경 비교; 차이와 실제 충돌 구분 |
| CMP-09-05 | Relation Graph | 필수 | 모드 생성·영웅 도감 | MB-14; HD-U04 | 모드 관계 시각화 필수 후보; 영웅 도감 P2 유지, 등록·근거 관계만 |
| CMP-09-06 | Drag & Drop Zone | 필수 | Workspace·영웅 뷰어 | IMP-001~007; REQ-HERO-100~102 | 검증 후 User Custom 보관·Workspace 편집; 기본 Skip |
| CMP-09-07 | Reorder List | 필수 | 모드 관리·스킨 | MOD-004; HS-08~10/14~15 | 순서 계획·팔레트·FX 우선순위; 실제 게임 적용과 분리 |
| CMP-09-08 | Undo / Redo | 필수 | 영웅 설정 | HSET-012 | Workspace 변경 이력; 원본/실제 게임 파일 조작 금지 |

## 화면별 대표 배정 (CMP- 접두어 생략)

표의 01-01/02는 CMP-01-01 및 CMP-01-02 의미. 아래 목록은 필수 후보 중심이며 전체 화면에 모든 공통 컴포넌트를 반복하지 않는다. 선택 후보는 위 매트릭스에서 확인. 화면별 정확한 필수/선택 및 실제 AC는 해당 설계 단계에서 추적한다.

| 화면 | 요구사항 근거 | 대표 CMP ID | 주의사항 |
| --- | --- | --- | --- |
| AppShell / Home | UI-MASTER-001 T/S/H/B | 01-05,02-01,03-01/02/03/08,04-02/03/08,06-05/07/08,07-01/02/04/05/08,08-02/03 | 현재 메뉴·상태·복귀·미지원 메뉴 표시; Home 상세 배치 UX-05 |
| 데이터 파일 / Source | SRC-001~004; P-01~32 | 01-07,02-01/03,04-04,05-01/02/06/07,07-01/05/06 | 4개 원본과 Workspace/모드 내보내기 구분 |
| 통합검색 / 즐겨찾기 | T-01~04/09/10; REQ-COM-002 Q-01~52 | 01-05,02-06,03-03/04/07,05-01/02/06,07-04/05 | 페이지/데이터 즐겨찾기와 Pin 독립 |
| 프로그램 설정 / MCP | CFG-01~09; SDD-MCP-001 | 01-01/07,02-01/03,03-01/02/08,04-01,07-05/06/08,08-02 | UI/게임 언어 분리; MCP 기본 OFF·명시 승인; 자체 채팅 제외 |
| 영웅 목록 / 카드 | HL-001~008; HC-001~007 | 01-05,02-01/02/03,03-03/04/07/08,05-03/05/06,06-06/08,07-04/05,08-01/02 | 기본 6열, 4×2 스탯/저항, 5개 이동 목적지; 카드 독립 메뉴 아님 |
| 영웅 뷰어 | REQ-HERO-010~102; HV-MODE/RANGE/DESC | 01-05,02-01/03/07,03-01/03/07/08,04-01,05-01/05/07,06-01,07-04/05,08-03,09-01/02/03/06 | 기본/확장, 시간 기반 재생, 실제 Bone, Vector 제외; 검증되지 않은 결과 금지 |
| 영웅 구성 | HB-001~010/U01~05; SM-001~010 | 01-01/03/04,02-01/02/03/06,05-02/05/06,07-05/06,08-03,09-03/04 | 가상 구성과 직접 입력 모드, 저장/계산값/미확인 분리 |
| 영웅 도감 | HD-001~007/U01~04; SM-010 | 01-05,03-07,04-01,05-01/02/05/06,06-01,07-04/05,09-05 | 실제 대사·이벤트·등록 만화/관계; HD-U04 P2 |
| 영웅 스킨 | HS-01/03/06~20 | 01-01/03/05/07,02-01/02/03/07,03-04/08,05-02/03/06,07-05/06,08-02,09-01/02/07 | 호환성·슬롯·FX·잠금·검증 분리; 미확인 필수 규칙 차단 |
| 영웅 설정 | HSET-001~014; HSET-CORE-001~009 | 01-01/02/03/04/05/07,02-01/02/03,04-01,05-02/05/07,07-06,08-02,09-03/04/06/08 | Workspace 편집만; Undo/Redo/Reset/검증, 등록 만화·관계 관리 |
| 번역 도구 | LOC-001~027 | 01-01/02/05/07,02-01/02/03,04-01,05-02/07,07-05/06,08-02,09-04 | 원문/번역/후보 비교, 검증 및 Workspace 저장; 내부 AI API 제외 |
| 모드 관리 | MOD-001~005; MODMETA | 01-05,02-01/02/03,05-02/06,07-05/06,09-04/07 | 실제 적용과 순서 계획 분리; 동일 ID≠실제 충돌 |
| 모드 생성 | MB-01~20 | 01-01/03,02-02/03,03-01/02/07/08,04-04,05-01/02/06,07-05/06,08-02,09-04/05 | 병합/분리 새 Workspace, 의존성/관계·검증·명시 전달 |
| 도구 > 내보내기 | DOC-001~007 | 01-07,02-01/02/03,03-01/02/08,05-01/05,06-01,07-01/05/06,08-02 | PPTX/XLSX/DOCX/TXT; 템플릿/미리보기; PDF/MD 제외 |
| Workspace / 모드 내보내기 | W-01~26; IMP-001~007; SDD-WORK-001 | 01-07,03-01/02/08,04-04,05-02/07,07-01/05/06/08,08-02,09-04/06 | 복구 초안≠명시 저장≠Export; 원본 불변, Skip, 정상본 보호 |
| v1 후속 메뉴 | SDD-BASELINE-001 | 03-08,04-02/03,07-08,08-03 | 몬스터/골동품/던전/마을/대분류 도감은 메뉴 및 필수 참조만; 상세 v2 |

## 공통 적용 계약 (설계안)

- 공통 Widget/Pattern으로 재사용. Sidebar Hover와 고정·자동 축소 상태, Favorite/Pin, UI/게임 언어, 원본/Workspace, 실제/가상 값, 문서/모드 Export를 분리.
- Dropdown vs Tab vs Segmented: 데이터 선택 / 다른 콘텐츠 화면 / 동일 화면 조회 범위. Hero selector 검색·roster는 유지하며 구현 형태는 UX-07에서 비교.
- Modal/Confirmation: 명시 확인 및 취소, 위험 동작은 Service에서 권한·검증 재확인. Disabled는 이유 제공; 단순 UI 비활성만으로 권한을 보장하지 않음.
- Loading/Empty/Error/Unknown/ReadOnly/Editable/Disabled/Focus/Selected 상태를 구분. 서비스 오류 및 미검증 결과는 임의로 정상 표시하지 않음.
- 실제 PySide6 위젯의 Qt 클래스·조합 후보는 UX-02 참조. 새로운 런타임·의존성·게임 규칙·기능 범위를 추가하지 않음.
- v1 미지원 메뉴의 상세 기능, Vector Overlay, 독립 AI 채팅, PDF/MD 문서 출력은 추가하지 않음. 관계도는 MB-14 및 HD-U04 근거 내에서만 사용하며 HD-U04 P2 유지.
- UX-04 Design System에서 토큰/색상/간격/타입/아이콘 및 상태 표현 설계. UX-05~08에서 화면별 컴포넌트와 개별 요구사항·AC 연결. 실제 UAT/Qt 검수 별도.

## 검증 및 다음 작업

- UX-02 고정 커밋 187a662c0dea92f91ffd98d7f23fd7124b72333a의 72개 ID/명칭을 사용; 중복 및 누락 없음. 분류 수 합계 72.
- SDD 기준선과 UI Master, 영웅 6개 원문, 공통/Source/번역/모드/출력/Workspace 원문 조회. 최신 범위 동결 우선. 대표 ID 및 원문 근거 매핑은 설계 초안; 개별 AC 전체 감사 및 실제 코드 대조 미수행. MCP 세부 원문 미조회(CFG-09/기준선 근거만).
- 사용자 승인, 브라우저/Qt 실행·제품 UAT 미실행. 보류/제외는 기능 삭제 또는 우선순위 변경이 아님.
- UX-04 착수 전/중 선정 수정 가능. 정식 변경은 Change Set/Revision 승인 절차를 따름.

## 근거 원문
- [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68)
- [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1)
- [REQ-COM-001](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee)
- [REQ-COM-002](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8)
- [SDD-HERO-LIST-001](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1)
- [SDD-HERO-001](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926)
- [SDD-HERO-BUILD-001](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c)
- [SDD-HERO-CODEX-001](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7)
- [REQ-HERO-SKIN-001](https://app.notion.com/p/42ac68f5db4c816b8767deef19534586)
- [영웅 설정 SDD](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc)
- [REQ-LOC-001](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8)
- [REQ-MOD-001](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9)
- [SDD-MOD-BUILDER-001](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351)
- [SDD-DOC-004](https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043)
- [REQ-EDIT-001](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2)
- [UX-02](https://app.notion.com/p/42fc68f5db4c819c97d0ce5f061139a1)

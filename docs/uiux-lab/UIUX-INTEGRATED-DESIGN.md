# UI/UX 통합 설계 문서 — v0.1

문서 ID: LIB-UX-20261208-INTEGRATED (설계 자료 관리용, 신규 SDD ID 아님)
작성일: 2026-12-08 KST
상태: REVIEW / USER_REVIEW_COMPLETE / UX-10 HOLD
범위: UX-01~09 통합, 화면·컴포넌트 설계 기준, 사용자 검토, 개발 적용 문서, 잔여 검증.
근거 고정: GitHub 0808a165814c50362dee3bab890b264b323b1c76 · Draft PR #53 · docs/uiux-20261207-preview.
사용자 지시: 최종 승인하지 않고 통합 문서 작성. 기존 승인 SDD/PLAN/제품 코드/main/기술 게이트/AC·TV 변경 없음.

## 01. 문서 목적과 관리 규칙

이 문서는 단순 목차가 아니라 공통 UI 설계 기준 및 화면 책임을 한 곳에서 검토할 수 있는 통합 초안이다. 개별 UX 문서는 상세 사양·와이어프레임·HTML·검수 증거의 출처로 계속 유지한다. 통합 초안이 정식 요구사항 또는 기존 승인 기준선을 대체하지 않는다. 충돌 시 해당 제품 버전의 승인 SDD 및 명시된 최신 CR/Revision → 승인 PLAN/API 계약 → 이 통합 초안과 해당 상세 UX → 역사 샘플 순으로 확인한다. 충돌을 발견하면 임의로 확정하지 않고 변경 요청으로 분리한다. Notion은 검토/결정 관리, GitHub는 고정 버전의 문서/프로토타입 소스, Document Registry는 공식 승인 자료의 기준. Figma 보류 유지.

| 구분 | 의미 | 처리 |
|---|---|---|
| 기존 승인 계약 | 승인 SDD/PLAN/CR | 유지, 변경은 별도 승인 |
| 설계 후보 | UX-03~08의 구체 컴포넌트·치수·배치 | 사용자 검수 완료 / 최종 승인 보류 |
| 역사 자료 | UX-01/02 초기 외형 및 V1/V2 Viewer 확장 샘플 등 | 삭제하지 않음, 버전 구분 |
| 검수 증거 | UX-09의 실제 범위별 결과 | 제품 합격과 분리 |
| 잔여 검증 | 실브라우저/Qt/제품 AC·TV·UAT 등 | NOT_RUN/부분/보류 명시 |

## 02. 적용 범위 및 최신 변경 기준

| 구분 | V1 | V2 | V3+ |
|---|---|---|---|
| 메뉴 구조 | 9 대분류 / 51 소분류 | 9 / 49 | 10 / 55 |
| 영웅 | 6개 화면 | 6개 | 6개 |
| Viewer 전투 확장 | 해당 버전 승인 역사 계약 | 해당 버전 승인 역사 계약 | 폐지, 분석 및 연구 > 전투 시뮬레이션으로 이전 |
| 기타 범위 | 데이터 파일 6, 즐겨찾기 1, 도구 4, 공통 설정 | 승인 V2 범위 | 해당 버전의 승인 범위 |

V1의 몬스터·골동품·던전·마을·대분류 도감 전체 전문 화면 구현, V2 Report·자원 관리자·공식 모드 매니저, V3 전투 시뮬레이션 전체 구현은 이번 통합 초안에서 확대하지 않는다. 기존 요구 버전별 기능을 소급 제거하지 않는다. V3+ 영웅 뷰어 v0.2가 정보·시각화의 현행 참고, V1/V2 원계약 및 역사 HTML은 해당 버전 참고. 최신 CR C05/C06 및 NAV-MATRIX R004/NM-009/010 적용: Viewer 전투 관련 문맥만 조건부 CS 이동, CS에서 가상 구성 가져오기, 자동 실행/저장/역전파 금지. 구성·도감 과거 전달 버튼의 현행 재사용 금지.

## 03. 컴포넌트 설계 기준

UX-02 도감 72개(61 조작, 11 표시). UX-03 후보 분류: 필수 50, 선택 15, 보류 6, 제외 1. 필수 후보는 UI 책임을 충족할 방법이지 사용자 시각 승인·Qt 클래스 확정·P0 승격이 아니다. 선택은 대체/보조 표현, 보류는 검증/후속 범위, 제외는 V1 미배정이다. 한 기능에 대체 UI를 모두 중복 구현하지 않는다.

| 분류 | 기준 |
|---|---|
| 입력 CMP-01 | label 별도, 단위/범위/오류 문구, 빈 값≠0, 원본 복사 가능·편집 금지, 경로 처리 Service 위임 |
| 선택 CMP-02 | 데이터 선택 Dropdown, 같은 조회 범위 Segmented, 독립 옵션 Checkbox, 상호배타 Radio; 시간·배율 단위 |
| 명령 CMP-03 | 주요 명령·보조/취소 구별, Icon 접근 이름, 위험 변경 별도 승인, Disabled 사유, Pin과 Favorite 독립 |
| 탐색 CMP-04 | Tab 콘텐츠 전환, Sidebar 화면 전환, Accordion 임시 Hover와 고정 분리, Tree 정확 참조 |
| 데이터 CMP-05 | 목록/표/카드/Key–Value/Raw 역할 분리, 정렬 방향, exact ID/Source/Mod, 단위·0/미확인 구별 |
| 레이아웃 CMP-06 | 공통 Panel/Grid/Stacked/Scroll; 단일 Sidebar 스크롤, 좁은 폭에서 잘림 방지 |
| 상태 CMP-07 | 측정 가능한 진행률만 표시, Busy 별도, Empty/Error/Unknown/Partial/Stale 분리, 재시도/근거 |
| 오버레이 CMP-08 | Modal/Confirmation/Tooltip, Esc·focus 복귀, Hover 필수 정보 단독 제공 금지, 위험 변경 취소 시 불변 |
| 특화 CMP-09 | Preview 시간 기반, Diff 전후·근거, Relation 실제 참조, Drop/Undo/Reorder는 저장 경계 유지 |

### 03-A. 전체 컴포넌트 후보표 (72개)

UX-03 선정표에서 ID/명칭/후보/화면/근거를 옮김. 구체 선정 사유는 UX-03 원문 참조. CMP-09-03 및 Viewer 확장 표현은 최신 CR의 버전 오버레이를 함께 표시하며 후보 판정 수는 변경하지 않음.

| ID | 컴포넌트 | 후보 | 주요 적용 화면 | 근거 |
|---|---|---|---|---|
| CMP-01-01 | Text Field | 필수 | 모드 생성·영웅 설정 | MB-12; HSET-001/011 |
| CMP-01-02 | Text Area | 필수 | 번역·영웅 설정 | LOC-006; HSET-009/011 |
| CMP-01-03 | Number Input | 필수 | 영웅 구성·스킨 | HB-001/002; HS-08~10/15 |
| CMP-01-04 | Decimal Input | 필수 | 영웅 구성·뷰어 | HB-U05; REQ-HERO-060~061 |
| CMP-01-05 | Search Field | 필수 | 공통·영웅 목록·번역 | T-01~04; HL-005; LOC-021 |
| CMP-01-06 | Autocomplete | 선택 | 영웅 설정·모드 생성 | HSET-005; MB-06 |
| CMP-01-07 | File Picker | 필수 | 데이터 경로·가져오기·내보내기 | SRC-001~004; IMP-001~005; HS-17/20 |
| CMP-01-08 | Color Picker | 선택 | 영웅 뷰어·설정 | REQ-HERO-070~082; CFG-01~09 |
| CMP-02-01 | Dropdown / Combo Box | 필수 | 공통·영웅 뷰어/구성/스킨 | REQ-HERO-010~012/030~033; HB-009 |
| CMP-02-02 | Multi-select | 필수 | 스킨·모드 생성·출력 | HS-11; MB-02/04; DOC-001~007 |
| CMP-02-03 | Checkbox | 필수 | 스킨·모드 생성 | HS-11/14~15; MB-02 |
| CMP-02-04 | Radio Group | 선택 | 설정·영웅 구성 | HB-009; CFG-01~09 |
| CMP-02-05 | Switch | 선택 | 프로그램 설정·MCP | CFG-09 |
| CMP-02-06 | Segmented Control | 필수 | 즐겨찾기·영웅 구성 | REQ-COM-002; HB-009 |
| CMP-02-07 | Slider | 필수 | 영웅 뷰어·스킨 | REQ-HERO-060~061/070~082; HS-03 |
| CMP-02-08 | Dial | 제외 | v1 미배정 | 해당 필수 근거 없음 |
| CMP-03-01 | Primary Button | 필수 | 전역 | T-11; MB-16; HSET-CORE-009 |
| CMP-03-02 | Secondary Button | 필수 | 전역 | T-11; MB-03/04 |
| CMP-03-03 | Icon Button | 필수 | AppShell·영웅 목록 | T-09/10; HL-008 |
| CMP-03-04 | Toggle Button | 필수 | 영웅 목록·스킨 | HL-008; HS-08~10 |
| CMP-03-05 | Button Group | 선택 | 영웅 뷰어·목록 (확장 모드 표기만 V1/V2 역사) | HL-001; HV-MODE-001~003 |
| CMP-03-06 | Split Button | 보류 | 내보내기 | DOC-001~007; MB-16 |
| CMP-03-07 | Link / Command Link | 필수 | 영웅 도감·Viewer | HC-006; HD-007; HB-007 |
| CMP-03-08 | Disabled Button | 필수 | 전역 | HC-006; MB-15/20; CFG-09 |
| CMP-04-01 | Tab | 필수 | 공통 Viewer·영웅 설정 | REQ-HERO-020; HSET-001~014 |
| CMP-04-02 | Sidebar | 필수 | AppShell | S-01~05/11~12 |
| CMP-04-03 | Accordion | 필수 | AppShell | S-03~05 |
| CMP-04-04 | Tree View | 필수 | 데이터 파일·모드 생성 | SRC-001~004; MB-08/17 |
| CMP-04-05 | Breadcrumb | 선택 | 데이터 파일 | S-11/12; REQ-HERO-090~092 |
| CMP-04-06 | Pagination | 보류 | 대량 조회 | T-01~05; HL-005/006 |
| CMP-04-07 | Stepper / Wizard | 선택 | 모드 생성·내보내기 | MB-02~05/15/16 |
| CMP-04-08 | Toolbar / Menu Bar | 필수 | AppShell | T-01~11; S-11 |
| CMP-05-01 | List View | 필수 | 공통·검색·영웅 도감 | T-03/04; HD-007 |
| CMP-05-02 | Table View | 필수 | 번역·모드 관리·영웅 설정 | LOC-009/021/023; MOD-001/005; HSET-012 |
| CMP-05-03 | Card / Grid View | 필수 | 영웅 목록 | HL-001~004; HC-001~003 |
| CMP-05-04 | Property Grid | 선택 | 영웅 설정·Raw Data | HSET-001~012; REQ-HERO-020 |
| CMP-05-05 | Key–Value Detail | 필수 | 영웅 카드·구성·도감 | HC-004/005; HB-001/006; HD-004 |
| CMP-05-06 | Badge / Tag | 필수 | 공통·영웅 구성·모드 | HL-003~007; HB-U01/U02; MOD-001 |
| CMP-05-07 | Code / Raw Viewer | 필수 | 공통 Viewer·영웅 설정 | REQ-HERO-020; HSET-012 |
| CMP-05-08 | Chart / Metric | 보류 | 분석/Report 후속 | SDD-BASELINE-001; SDD-DOC-004 |
| CMP-06-01 | Panel | 필수 | 전역 | REQ-HERO-020; HB-001~005 |
| CMP-06-02 | Group Box | 선택 | 설정·영웅 구성 | CFG-01~09; HB-001~005 |
| CMP-06-03 | Splitter | 선택 | Viewer·번역·비교 | REQ-HERO-020; LOC-006; HB-U04 |
| CMP-06-04 | Dock Panel | 보류 | 보조 편집 패널 | REQ-HERO-020; HSET-012 |
| CMP-06-05 | Scroll Area | 필수 | AppShell·모든 긴 목록 | S-01~05; HL-001 |
| CMP-06-06 | Grid Layout | 필수 | 영웅 목록·카드 | HL-001; HC-004/005 |
| CMP-06-07 | Stacked Layout | 필수 | AppShell·Viewer | S-11; HV-MODE-001~003 |
| CMP-06-08 | Responsive Layout | 필수 | AppShell·영웅 목록 | S-01/02; HL-001 |
| CMP-07-01 | Progress Bar | 필수 | 스캔·저장·Export | T-11; S-07; MB-15/16 |
| CMP-07-02 | Busy Indicator | 필수 | 공통 조회·스캔 | T-05; S-07 |
| CMP-07-03 | Skeleton | 선택 | 영웅 목록·Viewer | HL-002; REQ-HERO-050~052 |
| CMP-07-04 | Empty State | 필수 | 검색·영웅 도감 | HL-005; HD-006/U01/U02 |
| CMP-07-05 | Error State | 필수 | 전역 | T-11; HL-007; IMP-007; MB-15 |
| CMP-07-06 | Inline Validation | 필수 | 영웅 설정·번역·모드 생성 | HSET-CORE-006; LOC-009; MB-15/20 |
| CMP-07-07 | Toast / Notification | 선택 | 즐겨찾기·Import | T-09/10; IMP-007 |
| CMP-07-08 | Status Bar / Indicator | 필수 | AppShell·Viewer | B-01~09; REQ-EDIT-001 |
| CMP-08-01 | Modal Dialog | 필수 | 영웅 카드·설정 | HL-003/004; HC-001~007 |
| CMP-08-02 | Confirmation Dialog | 필수 | 종료·복사·Export·MCP | T-11; HC-007; HS-20; CFG-09 |
| CMP-08-03 | Tooltip | 필수 | 공통·영웅 뷰어/구성 | S-12; HV-DESC-001~008; HB-008 |
| CMP-08-04 | Popover | 선택 | 영웅 뷰어·구성 | HV-DESC-001~008; HB-008 |
| CMP-08-05 | Context Menu | 선택 | 파일·영웅 목록 | HL-008; REQ-HERO-090~092 |
| CMP-08-06 | Drawer | 보류 | 공통 필터 | REQ-COM-002 |
| CMP-08-07 | Overlay Selector | 선택 | 영웅 뷰어 | REQ-HERO-010~012 |
| CMP-08-08 | Modeless Dialog | 보류 | 보조 창 | HV-MODE-001~003 |
| CMP-09-01 | Preview Canvas | 필수 | 영웅 뷰어·스킨 | REQ-HERO-050~052/070~082; HS-03 |
| CMP-09-02 | Playback Controls | 필수 | 영웅 뷰어·스킨 | REQ-HERO-060~061; HS-03 |
| CMP-09-03 | Position / Range Selector | 필수 | V1/V2 원계약; V3+ 전투 시뮬레이션 / 설정의 원문 필드 | HV-RANGE-001~003; HB-002; HSET-003; CR C05/C06 |
| CMP-09-04 | Diff Viewer | 필수 | 영웅 구성·설정·번역·모드 | HB-U04; HSET-012; LOC-006/011; MOD-005; MB-10 |
| CMP-09-05 | Relation Graph | 필수 | 모드 생성·영웅 도감 | MB-14; HD-U04 |
| CMP-09-06 | Drag & Drop Zone | 필수 | Workspace·영웅 뷰어 | IMP-001~007; REQ-HERO-100~102 |
| CMP-09-07 | Reorder List | 필수 | 모드 관리·스킨 | MOD-004; HS-08~10/14~15 |
| CMP-09-08 | Undo / Redo | 필수 | 영웅 설정 | HSET-012 |

### 03-B. 공통 상태 및 접근 기준

Default, Hover, Pressed, Focus, Selected, Disabled, Read Only, Editable, Loading, Empty, Error, Warning/Unknown, Success, Dirty/Saved (14개 상태군). 상태색만으로 의미 전달 금지. Focus와 Selected 병존, 비활성 이유, RO 텍스트 선택/복사, 오류 사유 및 지원되는 재시도, 부분/미확인 결과 명시. 실제 성공 응답 이전 Success 금지. Workspace 상태 대표 우선순위 오류→작업 진행→저장 필요→완료→대기. 권한/저장/검증/Export 독립. 취소 시 대상 데이터 불변.

## 04. 디자인 시스템

기존 테마 계약: 다크/라이트/시스템, 기본 다크, 즉시 미리보기·적용 시 영구 저장, UI 배율 80~150%(10% 단위, 기본 100%), UI 애니메이션 기본 ON/효과음 OFF. 정확 토큰/타입/치수는 UX-04 후보. canonical JSON은 design-system.html의 design-tokens 블록.

| Token | 역할 | Dark | Light |
| --- | --- | --- | --- |
| canvas | 전체 배경 | #15181D | #F2F4F7 |
| surface | 기본 패널 | #20242B | #FFFFFF |
| raised | 보조 영역 | #2B3039 | #E9EDF2 |
| border | 컨트롤 경계 | #718092 | #778394 |
| text | 기본 문자 | #E8EDF3 | #202833 |
| muted | 보조 문자 | #AAB5C3 | #4F5E70 |
| disabled | 비활성 문자 | #84909E | #687583 |
| accent | 주요 명령 | #A9C8F4 | #305C92 |
| onAccent | 주요 명령 글자 | #15243A | #FFFFFF |
| hover | Hover 배경 | #303640 | #E9EFF7 |
| pressed | Pressed 배경 | #394250 | #D7E0EC |
| selected | Selected 배경 | #303F55 | #DDE9FA |
| selectedBorder | Selected 경계 | #91B9EF | #305C92 |
| focus | 키보드 포커스 | #9BC5FF | #245DA7 |
| success | 성공 | #8BD7AC | #216741 |
| warning | 경고/미확인 | #F1C276 | #805000 |
| danger | 오류/위험 | #FFA2A2 | #A52C35 |
| info | 안내 | #A5CDF8 | #225A93 |
| readonly | 읽기 전용 | #BBC4D1 | #475569 |
| editable | 편집 가능 | #8BD7AC | #216741 |
| preview | 미리보기 기본 배경 | #111318 | #E3E7ED |

| 항목 | 100% 논리 px 후보 |
|---|---|
| 제목/Viewer/패널 | 24/32, 20/28, 16/24 (크기/줄높이; 600) |
| 본문/label/보조 | 14/21(400), 14/20(500), 12/18(400) |
| 글꼴 | Segoe UI / 맑은 고딕 / 시스템 sans; Raw Cascadia Mono / Consolas |
| spacing | 4/8/12/16/20/24/32/40; 패널 내부·사이 16, 컨트롤 간 8/12 |
| control/row | 28 밀집 / 32 기본 / 40 주요; 데이터 행 32, Sidebar 행 36 |
| 아이콘/모서리 | 16/20/24, stroke 1.7; radius 4/6/8/12 |
| border/focus | 1px / 2px 및 offset 2px |
| 툴바/상태바 | 48/32 compact 후보, 56/36 PLAN-05 비교 후보 |

일반 문자 대비 목표 4.5:1, 지정 경계 3:1. UX-04 지정 38/38 계산 통과(실제 모든 상태 대비/접근성 인증 아님). Qt 구현 시 의미 기반 ThemeTokens/StyleFactory, QPalette/QSS/delegate 후보. HTML/CSS를 제품 기술 스택으로 확정하지 않으며 실제 Windows 글꼴·DPI·배율·접근성 검증 필요.

## 05. 전체 프레임 및 공통 Viewer

```text
[☰ / Logo·Home / 현재 메뉴 / 통합검색 / UI 언어 / 즐겨찾기 / 설정 / 종료]
[Sidebar: 대분류·소분류] [Main: 화면별 목록·상세·Preview·편집기]
[Version / Data Sources / Path / Records / Workspace / Error / Back]
```

V1 Sidebar: 데이터 파일6, 즐겨찾기 독립, 영웅6, 몬스터6, 골동품5, 던전6, 마을6, 도감12, 도구4 (소분류 51; 즐겨찾기는 독립 화면). 현행 버전별 메뉴 원문 UI-MASTER-001 및 CR 참조. 1920×1080 권장/1280×800 초기/800×600 최소 후보; 240/56 sidebar, 1000px 미만 자동 축소, Hover 200/150ms, 전환150ms 후보. 수동/자동 축소 분리, Hover 임시 펼침, 클릭 고정, 다중 고정 및 단일 임시 Hover. 전체 메뉴에서 미지원 화면은 사유를 표시. 실제 최소 폭/높이 및 focus, 긴 문자열, DPI 검증 전 확정 금지.

| 역할 | 책임 |
|---|---|
| CL | 전체 탐색·검색·필터·정렬·목록/카드 |
| CS | 간소화 선택·검색 Dropdown·이전/다음·목록 바로가기 |
| CV | 시각화 |
| CB | 구조 및 수치 |
| CC | 설명·관계 |
| CK | 스킨·자산 |
| CE | Workspace 편집/검증 |
| CD | Basic/Source/Raw Data/Localization/User Changes/Related Data/FileRef |
| CN | 정확 참조 탐색 및 Back |
| CU | 권한·상태·반응형 |

전문 화면에 전체 목록이나 모든 상세 탭을 강제 중복하지 않는다. exact RecordRef 및 Source/Mod/record revision으로 식별, 동일 data_id 별도 유지. 게임 표시명 선택 언어→참조 언어→영어→data_id, UI 언어 선택→영어→내부 키. Q01~52 검색 계약(자동300ms, IME 종료 후, 취소/오래된 응답 폐기), Pin/Favorite 독립, Pin은 필터 범위 내 우선. 정렬 시 0과 null 분리, 누락은 마지막. Back 100 및 query/filter/sort/view/scroll/선택 복원, 현재 전역 scope와 dirty 유지. 삭제 대상은 목록 복귀·사유, 범위 제외 선택은 보존하고 상세 숨김, 임의 대체 금지. 이전/다음 순서는 마지막 목록 순서 후보(검토 필요). B04 범위 staged Apply/Cancel, 빈 범위 유효; 범위 변경은 generation 갱신, index revision 증가/재스캔 아님(UX09 최신 정정). 명시 재탐색 시 index 변경. 정확 지원 route만 이동; 카드 5개 링크 외 전문 화면은 sidebar·문맥 링크 재사용(R004).

## 06. 영웅 6개 화면 설계

| 화면 | 와이어프레임 구성 | 책임/제한 |
|---|---|---|
| 목록·카드 | 검색/필터/정렬 → 6열 standing Grid 또는 횡스크롤 → 큰 카드 팝업 | HL001~008/HC001~007, 이름 우하단/출처, 8+8(4×2), 5개 전문 화면 링크, Save RO 및 미확인 매핑; Base 관련 복사만 |
| 뷰어 | 간소화 영웅/스킨 선택 → Preview·Skill/Action/Animation → 설명·관련·파일 | V3+ 정보·시각화 v0.2, NM009 조건부; 전투 확장 제외. 시간 재생·FX/Bone·배경·Pan/Zoom, Vector 제외 |
| 구성 | 기본/사용자/Save → 8+8 및 장비·스킬·직접값 → 비교/저장/공유 | HB/SM, 가상값과 원본 분리, Save RO, 실제 계산 미검증. V3+ NM010은 CS에서 가져오기 |
| 도감 | 배경·대사·파티 정의·이벤트·관련·등록 관계/만화 | HD, 원본 근거/사용자 등록 분리, 실제 매칭/전투 판정은 V3+ CS, 관계 그래프 P2 |
| 스킨 | 좌 후보 → 중앙 Candidate/Planned Preview → 우 Palette/FX → 계획/검증 | 10 SPEC 기능군, 270 상세/77 AC/61 TV 기존 분모, 영웅별 슬롯/잠금/FX 낮은 우선순위 숫자·동순위 충돌, 실제 병합 출력 게이트 |
| 설정 | 좌 14 편집 영역 → 원본/저장본/draft → 우 Diff/검증/가이드 → 명시 저장 | HSET14/CORE9/SET10, 8단계 신규 마법사 후보, D08-B 공통 편집기; 실제 모드와 앱 등록 독립 |

공통 Preview: Play/Pause(위치 유지)/Stop(시작 위치)/Playback Reset(속도·반복)/View Reset(표시) 분리; Battle Reset은 전투 시뮬레이션 전용. 선택/route/source/Preview 변경 시 런타임 해제 및 stale 응답 폐기. 정확 스킨 fallback과 자산 권리는 기존 계약 참조. 만화는 공식 제작사 배포 또는 해당 영웅 모드 포함 및 정확 매칭·내부 등록·검증 조건, 별도 만화 모드/유저 창작/외부 경로 제외. 실제 만화 등록·렌더 미검증.

## 07. 기타 V1 11개 화면 및 공통 설정

| 화면 | 구성/기능 | 제한 |
|---|---|---|
| 기본 게임 | 경로·탐색·파일/Raw/관련 | RO, 관련 파일 복사만 |
| 로컬 모드 | 모드/파일 목록·metadata | RO, 정확 모드별 참조 |
| Steam Workshop Mods | 동일 Source 화면 | RO, 실제 Workshop 경로 검증 |
| 사용자 커스텀 모드 | 원본 보관·파일 조회 | RO, Workspace에서 편집 |
| Workspace Copy | 작업 목록/파일/Diff/복구/저장/검증/Import | W01~26/IMP001~007, 실제 FS 안전 |
| 모드 내보내기 | committed 작업/PackagePlan/목적지/승인 | A17, 생성·인식·활성·적용 구분 |
| 즐겨찾기 | 전체/메뉴/데이터·검색·이동·해제 | unavailable 보존, Pin 독립 |
| 번역 도구 | 문자열/참조 자료/외부 AI/비교/변환/일관성 | LOC001~027, 자체 AI API 제외, 정확 entry/occurrence/승인 |
| 모드 관리 | 독립 필터/metadata/태그/Diff/내부 순서 | 실제 게임 순서/승자 추정 금지 |
| 모드 생성 | registry/구성·병합·분리/관계·충돌/검증 | MB01~20, 입력 불변, 새 Workspace |
| 내보내기(문서) | 대상/범위/형식/frozen dataset/미리보기 | DOC001~007, PPTX/XLSX/DOCX/TXT만 |
| 공통 설정(별도) | CFG01 일반/02 경로/03 언어/04 검색/05 단축키/06 Workspace/07 로그/08 외부 링크/09 AI | 검증 후 Apply/Cancel, MCP 기본 OFF |

모드 Export와 문서 출력 분리. 태그·고급 번역·그래프·일부 설정은 상세 설계/자리표시이며 전 기능 동작 구현이 아니다. UX08 화면 분류 9개는 설계 작업 구분, 신규 메뉴/요구사항 ID 아님.

## 08. 데이터·저장·서비스 공통 기준

원본 4개 출처와 Save RO, Workspace만 실제 모드 편집, 앱 내부 가상 구성/사용자 관계/역할·태그·만화/설정은 별도 A11/I11, 모드 파일에 자동 포함 금지. UI에서 DB/parser/FS 직접 호출 금지; 승인된 P01/P02 Application Service/DTO/RouteRegistry/TaskRef 계약과 허용 간선 사용. A06 원본 조회, A07 편집 preview, A09 탐색, A10 Favorite, A11 앱 데이터, A12 Preview, A13 Workspace, A14 Validation, A15 모드 분석, A16 모드 생성, A17 패키지, A18 문서, A19 작업/진단; 구체 허용 간선은 PLAN02-04 및 API 계약 우선, 이 표는 신규 의존성 아님.

```text
원본/Save RO → 읽기 / 복사·Import 계획
                 ↓ (승인/검증)
Workspace draft → ChangePreview → 명시 commit → committed registry
                                         ↓
                            검증 → 별도 Export 승인 → Custom Mod
가상 Build / 앱 등록 → 앱 전용 저장 (독립)
문서 출력 → 고정 DocumentDataset → 별도 renderer (독립)
```

Import 검사→User Custom 보관→Workspace 복사→Index 갱신→지원 화면 이동; 기본 Skip, overwrite 별도 승인, 필수 그룹 원자 처리. 일반 화면 이동은 draft 유지, 작업 교체/종료 저장·폐기·취소. 자동저장/recovery≠명시 commit, 실패·stale 정상본 보호, Undo/Redo 100그룹/32MiB 기존 계약, 미정 보존 기간 자동 삭제 금지. SAVE_BLOCK 안전 불명은 저장 금지, 안전 미완성 명시 commit은 registry 등록 가능(Ready 아님), EXPORT_BLOCK 최종 출력 금지. 승인 fingerprint 및 exact revision/generation/index/workspace/entry/자료 버전 확인; 번역 검수 후보와 commit 분리, 잘못된 Workspace 또는 stale job 차단. 동일 workspace_id registry 1건. A17 실제 Export 별도 승인/검증, A16 병합은 승인 후 신규 Workspace, 입력 불변. 실제 경로·파일·권리·serializer·게임 적용은 기술/제품 게이트.

## 09. 사용자 검토 항목 (승인하지 않음)

검토 ID는 이 통합 자료의 관리용 번호다. 2026-12-09 KST 사용자 직접 선언("사용자 검수 완료")에 따라 R01~R12 전체 검토 절차를 완료로 기록한다. 개별 유지·수정·보류 판단 또는 추가 의견은 별도로 제출되지 않았으므로 임의 확정하지 않는다. 검토 완료 표시가 자동으로 공식 승인이나 제품 합격이 되지 않는다.

| 검토 ID | 영역 | 확인할 사항 | 근거 | 검토 상태 |
|---|---|---|---|---|
| R01 | 컴포넌트 선정 | 72개 후보의 필수/선택/보류/제외, 특히 Dial·Pagination·Dock·Chart·Modal 형태; 기존 우선순위는 변경하지 않음 | UX-03 | 검수 완료 |
| R02 | 시각 디자인 | 다크/라이트 21역할, 글꼴, 글자 크기, 아이콘 의미·라이선스, 밀집/기본/주요 컨트롤 | UX-04 | 검수 완료 |
| R03 | AppShell | 48/32 vs 56/36, 240/56, 1000px 경계, Hover200/150ms, Home·상태바 순서 | UX-05 | 검수 완료 |
| R04 | 공통 선택·탐색 | 이전/다음 기준(마지막 필터 목록 후보), Back 복원, scope 제외 표시, 링크 배치 | UX-06/07-07 | 검수 완료 |
| R05 | 영웅 목록·카드 | 6열/횡스크롤, 카드 modal 크기, 스탯·저항 아이콘, Pin/Favorite, 이름·Source 표현 | UX-07-01 | 검수 완료 |
| R06 | 영웅 뷰어 | V3+ 정보·시각화 배치, Preview 크기, playback/tooltip/파일·관련 작업; 전투 확장 되살리지 않음 | UX-07-02 | 검수 완료 |
| R07 | 영웅 구성 | 기본/사용자/Save 전환, 가상/직접값, 비교·역할/태그·공유 흐름, 미저장 보호 | UX-07-03 | 검수 완료 |
| R08 | 영웅 도감 | 대사/일지/배경/파티/관계 탭, 만화 표시와 출처 제한, 목록/그래프 P2 | UX-07-04 | 검수 완료 |
| R09 | 영웅 스킨 | 3열 vs 좁은 단일열, 후보/예정 Preview, 슬롯 잠금/FX 충돌, 계획 저장/복원 | UX-07-05 | 검수 완료 |
| R10 | 영웅 설정 | 14개 내부 메뉴, 원본/저장본/draft, 8단계 신규 Wizard, 공통 UI/Image/GIF 도구 | UX-07-06 | 검수 완료 |
| R11 | 기타 V1 | 원본 4·Workspace·모드 Export·즐겨찾기·번역·관리·생성·문서 Export·CFG, 상세 placeholder 보완 | UX-08 | 검수 완료 |
| R12 | 예외/접근성 | 미지원/부분/빈/실패/권한/미저장/복구, 키보드·긴 번역·DPI 화면 검토 | UX-09 | 검수 완료 |

기록 방식: 검토 ID / 사용자 의견 / 유지·수정·보류 / 영향 화면·CMP·요구 ID / 변경 문서·버전 / 재검증 필요 여부. 기존 승인 계약을 바꾸는 의견은 CR로 분리. 사용자 검수 완료는 기록하되 시각 후보의 공식 최종 승인과 제품 합격은 보류한다.

## 10. 개발 시 적용할 문서

개발 시에는 해당 버전의 공식 SDD/PLAN/API/AC·TV를 먼저 확인하고, 아래 상세 UX의 최신 초안을 시각 참고로 사용한다. 실제 코드 반영·PR 병합 승인 아님.

| 작업 | 정식 근거(문서 링크) | 적용 UX |
|---|---|---|
| 기준선/범위 | [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68), [PLAN-001](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921) | 02, 06, 07 |
| 앱 공통 | [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1), [FE-COM-001](https://app.notion.com/p/418c68f5db4c81008de6df630089c114), [PLAN-05](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c) | UX03~06 |
| 조회/탐색/검색 | [SDD-VIEW-001](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a), [API-COM-001](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), [REQ-COM-002](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8), [PLAN-05-04](https://app.notion.com/p/42dc68f5db4c8157beb0cde4c3ed1f7a) | UX05/06/07-07 |
| 영웅 공통 | [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79), [FE-HERO-001](https://app.notion.com/p/418c68f5db4c8190b777d2c58e739f6b), [API-HERO-001](https://app.notion.com/p/418c68f5db4c81eaa892c43f96bddb39), [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d) | UX07-01~07 |
| 버전별 이동 | [CR-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7), [NAV-MATRIX-001](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb) | UX07-02 v0.2/07-07/09 |
| 데이터/Workspace | [REQ-COM-001](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee), [REQ-EDIT-001](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2), [PLAN-06](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6) | UX07-05/06/08 |
| 도구/출력 | [PLAN-08](https://app.notion.com/p/42ec68f5db4c81f194bbf180bc5ee91f), [PLAN-09](https://app.notion.com/p/42ec68f5db4c814f91d7e7786b864249), [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8), [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9), [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351), [DOC](https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043) | UX08 |
| 검증 | [TEST-001](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13), UX09 증거, 기존 A01~A06 및 제품 기술 게이트 | UX09, 별도 UAT |

구현 시 승인된 의존성·DTO·검증 규칙만 사용. 정확 Qt 위젯/클래스 구조는 개발 설계 검토 필요. 기존 작업 우선순위와 T05 진행을 변경하지 않는다. HTML은 합성 prototype이며 실제 게임 자산·파일·계산·권한·영속성을 제공하지 않는다.

## 11. 검증 기록과 잔여 조건

기존 UX09 증거: 13/13 JS 구문, 누적 127 모의 DOM assertion(13개 초기 실행 포함), 462/462 색상 선언 일치, 추가 순수 회귀 13/13. 이전 18개 순수 회귀와 초기 index 실제 Chromium 1개는 역사 증거로 보존. 127개는 서로 다른 회차, 최종본 전수 재실행 아님. 12개 나머지 실제 브라우저 NOT_RUN. UX08 누적 57개, UX07-07 59개 등과 합산하여 제품 전체 검수 성공으로 표시하지 않음. 38/38 지정 대비 계산은 별개.

| 검증 관리 ID | 잔여 조건 | 통과에 필요한 증거 | 상태 |
|---|---|---|---|
| G01 | 실제 HTML 브라우저 | 고정 커밋 13개 로드, 1920/1280/800 × dark/light; 78 관측 및 대표 8 시나리오, console·screenshot·결과 | 부분(초기 index만 실제) |
| G02 | 세부 상호작용 | 전체 72 후보 중 적용 대상/6+11 화면 버튼·검색·정렬·필터·오류·취소·복원·stale | 모의 부분 |
| G03 | 반응형 및 시각 | 999/1000/1001, 1920/1280/800, DPI 100/125/150/200, UI80/100/150; 잘림·긴 한영·스크롤 | 실제 미실행 |
| G04 | 접근성 | Tab/Shift+Tab/Enter/Esc/키보드-only, Focus 복귀·IME·색각/대비·접근 이름 | 부분 모의/실제 미실행 |
| G05 | 실제 Qt 통합 | Windows x64 PySide6, Shell/Viewer/서비스 DI·AST·허용 간선/route/비동기·성능·수명 | 미실행 |
| G06 | 기술 게이트 | A01 FS/경로·보호, A02 Qt/WebEngine, A03 Spine, A04 LOC2, A05 패키지/Load Order, A06 Save/DSON의 별도 최신 증거 및 기존 조건 | 별도 관리; 이번 재검증 안 함 |
| G07 | 데이터/편집 안전 | 정확 출처·revision·실제 권한·serializer·atomicity·복구·재시작·권리·실제 앱/Workspace 저장 | 제품 미실행 |
| G08 | 출력/게임 | 실제 문서 renderer/Custom Mod 패키지/인식·활성·적용 분리, 별도 승인 및 결과 증거 | 제품 미실행 |
| G09 | 요구사항 전수 추적 | 스킨270행/77AC/61TV 및 나머지 기존 ID·AC/TV 양방향 누락·중복 검사 | 미수행 |
| G10 | 사용자 시각 검토/UAT | 사용자 검수 완료 기록, 실제 제품 UAT 별도 결과 | 사용자 검수 완료 / UAT 미실행 |

[브라우저 검증 runner](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/verify-ux09.mjs) 작성본은 실행 미검증; 독립 Playwright 환경에서 실행 및 결과 확인 필요. 실제 브라우저·Qt·기술 게이트가 통과했다고 표시하지 않는다. 위 조건들은 검증 관리용 분류이지 새로운 SDD/AC/TV ID나 승인된 출시 게이트 변경이 아니다.

## 12. 상세 자료 및 버전 관리

아래 고정 GitHub 커밋은 UX09 보완을 포함한 현재 통합 검토 기준. Notion의 이전 첨부와 원래 고정 링크는 작성 시점의 이력이다. 실제 13개 HTML은 각자 독립 예제이며 하나의 제품 앱으로 합쳐진 상태가 아니다.

| 자료 | Notion | GitHub 정의서 | HTML | 비고 |
|---|---|---|---|---|
| UX-01 독립 설계 환경 | [보기](https://app.notion.com/p/42fc68f5db4c81a79640ca43dd7463cc) | — | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/index.html) | 역사 초기 샘플 |
| UX-02 컴포넌트 도감 | [보기](https://app.notion.com/p/42fc68f5db4c819c97d0ce5f061139a1) | — | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/component-gallery.html) | 72개; 초기 디자인 |
| UX-03 컴포넌트 선정 | [보기](https://app.notion.com/p/42fc68f5db4c819fb247deac1388f023) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-03-COMPONENT-SELECTION.md) | — | 72개 후보 판정 |
| UX-04 Design System | [보기](https://app.notion.com/p/42fc68f5db4c8126b9a0e85356ecf46c) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-04-DESIGN-SYSTEM.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/design-system.html) | 공통 시각 후보 |
| UX-05 AppShell | [보기](https://app.notion.com/p/42fc68f5db4c81378aaad314028d663b) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-05-APPSHELL-WIREFRAME.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/appshell-wireframe.html) | V1 9/51 |
| UX-06 공통 Viewer | [보기](https://app.notion.com/p/42fc68f5db4c81518b66c9e019e8b1a7) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-06-COMMON-VIEWER.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/common-viewer.html) | 역할·정보·탐색 |
| UX-07-01 영웅 목록·카드 | [보기](https://app.notion.com/p/42fc68f5db4c8126ac01f4474c9f6a8a) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-01-HERO-LIST-CARD.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-list-card.html) | 6열/카드 |
| UX-07-02 영웅 뷰어 | [보기](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-02-HERO-VIEWER.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-viewer.html) | V3+ v0.2; V1/V2 역사 별도 |
| UX-07-03 영웅 구성 | [보기](https://app.notion.com/p/42fc68f5db4c8187b538e3d2b881f75d) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-03-HERO-BUILD.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-build.html) | 가상 구성; 역사 버튼 주의 |
| UX-07-04 영웅 도감 | [보기](https://app.notion.com/p/42fc68f5db4c81ceb713cf5f2f87e726) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-04-HERO-CODEX.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-codex.html) | 등록/원본 구분 |
| UX-07-05 영웅 스킨 | [보기](https://app.notion.com/p/42fc68f5db4c81d0ab31d1bf411d35b1) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-05-HERO-SKIN.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-skin.html) | 슬롯/FX/계획 |
| UX-07-06 영웅 설정 | [보기](https://app.notion.com/p/42fc68f5db4c8125aa62f5686d4de098) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-06-HERO-SETTINGS.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-settings.html) | Workspace/앱 저장 분리 |
| UX-07-07 영웅 연동 | [보기](https://app.notion.com/p/42fc68f5db4c81b68dc4d95b423d0c7d) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-07-07-HERO-INTEGRATION.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/hero-integration.html) | UX09 수정 우선 |
| UX-08 기타 V1 | [보기](https://app.notion.com/p/42fc68f5db4c810098cdcbc291dcc3c6) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-08-V1-WORKBENCH.md) | [HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/v1-workbench.html) | 11화면+설정; UX09 수정 우선 |
| UX-09 검수 | [보기](https://app.notion.com/p/42fc68f5db4c81179ac3eacf38459155) | [MD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0808a165814c50362dee3bab890b264b323b1c76/docs/uiux-lab/UX-09-PROTOTYPE-VERIFICATION.md) | — | REVIEWED_WITH_OPEN_ITEMS |

## 13. 변경 관리 및 종료 상태

2026-12-08: UX01~09 통합 초안 신규 작성, 72개 후보·21색/테마·공통/영웅6/기타11 화면·사용자 검토 12개·잔여 검증 10개·개발 자료 연결. R01~R12/G01~G10은 이 문서용 관리 분류로 제안. 이전 상세 원문 삭제·공식 승인·기술 게이트 변경·개발 반영·PR 병합 없음. UX-10 HOLD(작성 당시); 별도 요청 전 최종 승인하지 않는다.

2026-12-09 KST: 사용자 직접 선언에 따라 UI/UX 통합 문서 v0.1의 사용자 검수 완료(USER_REVIEW_COMPLETE)를 기록. R01~R12 검토 절차 완료, 개별 결정·수정 의견 미제출. 설계 내용 변경 없음(버전 v0.1 유지). UX-10 최종 승인 HOLD 유지; G01~G09 기존 상태 및 G10 실제 제품 UAT 미실행 유지. 다음 단계는 잔여 검증 조건 확인 및 별도 최종 승인 판단. 제품 코드·SDD·PLAN·Main·PR 병합·기술 게이트 변경 없음.

## 14. 2026-12-09 — V3 Beta 전체 프론트엔드 제작 전 사용자 변경사항 및 후속 작업

사용자 요청의 범위: V3 Beta UI/UX를 만들기 전 변경사항 전달 및 다음 작업 정리. 아래의 UI 수정 요청은 현행 검토 기록에 추가하되 아직 제품 코드/HTML 전체를 수정한 결과가 아니다. V1 동결 및 기존 Tasks 승인 범위 보존, V2/V3 전체 Tasks NO-GO, UX-10 최종 승인 HOLD 유지. R01~12 기존 사용자 검수 완료는 당시 설계 기준의 이력이며 신규 변경분의 검수까지 완료했다는 의미가 아니다. 요구사항 기준선 정식 개정, 제품 구현 착수/병합 및 기술 게이트 해제는 별도.

### 변경사항 및 검사 기준 (기존 ID 연결, 신규 공식 REQ/AC/TV ID 없음)

| 사용자 변경 요청 | 구현/설계 기준 | 확인 기준 |
|---|---|---|
| 하단바 Data Sources | UI-MASTER B01~04, C07/C08 유지. Base/Local/Steam/Custom 4개를 한 드롭다운 내부 체크박스로 구성. 하단바의 개별 상시 토글 제거, 완료/적용·취소, 기본 전체, 전체 해제, 마지막 적용값 복원. Records 별도 상태 항목. | 열기→선택 초안→적용/취소; 빈 범위 정상(집계 가능 Records 0/0, 불가 N/A), 모드 관리 독립 필터, scope 변경으로 인덱스 재생성/원본 변경 금지. |
| 모든 드롭다운 확장 표시 | 닫힘 >, 열림 v 모양(chevron-right/down), 실제 펼침 상태로 결정. Hover 임시 확장/클릭 고정 모두 동일한 열림 표시. 하단 팝업의 공간에 따른 위/아래 배치와 화살표 의미는 독립. | 실제 닫힘/열림, hover 이탈, 고정/해제, 복수 고정 및 언어 전환에서 일치. 단순 이동 leaf에는 확장 화살표 불필요. |
| 대분류 아이콘 | UI-MASTER 2026-12-05 보강 및 PLAN-05-04 유지, V3 10개 대분류 모두 의미별 아이콘. 펼침: 아이콘+명칭, 접힘: 동일 아이콘+Tooltip/접근 이름. | 10/10 누락 없음, 언어 전환/고정/접힘에서 동일 group ID와 icon 유지. |
| 실제 사용자 UI 정리 | 설계용 크기/픽셀 조절, 강제 오류·합성 상태, 검수 ID/설계 설명, 테스트 시나리오 전환 등은 제품 UI 제외. 승인된 UI 배율/테마/패널 조절 및 모드 제작용 실제 좌표·이미지 편집, 제품 진단 기능은 구분하여 유지. | 제품 모드와 별도 review/test harness 분리; 실제 서비스 미연동은 명시, 가짜 성공/집계/수치 금지. |

아이콘 제안(정확한 도형/패키지 승인 아님): 데이터 파일 folder-tree, 즐겨찾기 star, 영웅 shield, 몬스터 skull, 골동품 box, 던전 map, 마을 house, 도감 book-open, 분석 및 연구 chart-no-axes-combined, 도구 wrench. 기존 UI Master 아이콘 계약 우선. 구체 SVG/Qt 아이콘과 접근성·라이선스는 검수 후 확정.

### V3 Beta 기준 및 화면 범위

[요구사항 통합 정의서](https://app.notion.com/p/430c68f5db4c81e09590d863c53212b2) · [설계 통합 정의서](https://app.notion.com/p/430c68f5db4c8192a9b6fa280deb5948) · [V2 기준선](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db) · [V3 기준선](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0) · [UI-MASTER](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1) · [NAV-MATRIX](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb) · [CR-V3-NAV](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7) · [P09](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json) · [SDD-V3-CS-001](https://app.notion.com/p/42ec68f5db4c819882f8fa338fd9202c).

현행 V3 목표: 10 대분류/55 소분류(즐겨찾기 독립), V3 자체 265 REQ/365 AC/141 TV(이전 259/359/136 역사; PH-TV15 보류), V1/V2에서 계승한 요구사항과 개정 overlay 포함. V3 자체 요구사항 수를 전체 Beta 기능 수로 간주하지 않음. P09 55 route 후보는 실제 제품 route 지원/전체 기능 구현 승인 아님. 49개 V2 화면 기반 + V3 6개 추가 프로파일; V3 전체 개별 요구사항-컴포넌트 적용성 전수 추적은 아직 필요.

| 대분류 | 소분류 수 | V3 목표 화면 |
|---|---:|---|
| 데이터 파일 | 6 | 기본 게임, 로컬 모드, Steam Workshop Mods, 사용자 커스텀 모드, Workspace Copy, 모드 내보내기 |
| 즐겨찾기 | 독립 | 즐겨찾기 |
| 영웅 | 6 | 목록, 뷰어, 구성, 도감, 스킨, 설정 |
| 몬스터 | 6 | 목록, 뷰어, 구성, 도감, 스킨, 설정 |
| 골동품 | 5 | 목록, 뷰어, 도감, 스킨, 설정 |
| 던전 | 6 | 목록, 뷰어, 구성, 도감, 스킨, 설정 |
| 마을 | 6 | 마을 모습, 뷰어, 구성, 도감, 스킨, 설정 |
| 도감 | 9 | 기벽 / 질병, 버프 / 디버프, 장신구, 아이템 / 자원, 효과 / 효과검색기, 영웅의 기상 / 절망, 일지, 원본 데이터 조회, 설정 |
| 분석 및 연구 | 6 | 데이터 관계 탐색기, 게임 시스템 탐색기, 전투 시뮬레이션, 밸런스 분석, 성능 분석 및 최적화, 리포트 |
| 도구 | 5 | 모드 관리, 모드 생성, 일괄 조정 및 자동화, 내보내기, 자원 관리자 |

별도 Home/프로그램 설정, 내부 편집기·대화상자·내부 진입점은 55 소분류에 중복 집계하지 않음. V3 리포트 분석 및 연구, 모드 분석기 모드 관리 내 책임, 모딩 기법 도감/제작자 가이드 모드 생성 내부, 번역 및 폰트/Scene Composer는 승인된 내부 진입 계약 사용. 영웅 Viewer는 정보/애니메이션/관련 데이터, 전투 시뮬레이션이 가상 전투 및 배치/판정/결과 전담. NM009 조건부 및 NM010 가져오기, V2+ 카드 19개 방향/기존 영웅 5개는 최신 NAV/P09 지원 조건 및 exact ref 유지. 내부 분석/진단 배치 및 동적 route는 해당 원문/검증 기준 확인 후 반영. 기존 V1/V2 역사 화면을 V3에서 그대로 활성화하지 않음.

### 후속 작업 순서 (권장, 전체 V3 제품 구현 승인 아님)

1. 기존 통합/개별 요구사항 및 Revision·P09 기준으로 V3 화면/내부 진입/컴포넌트/상태/서비스 연결 표 보완. 55 route마다 해당 원문 ID·지원 여부·사용 가능한 실제 기능과 미연동 기능 분리, V2 784 분류 셀의 단순 복제 대신 V3 차이 확인. 원문 누락/충돌을 별도 기록.
2. 제품 공통 프론트엔드 기반을 먼저 구성: 현재 PySide6/Qt 코드·라우트·기존 V1 구현 재사용 및 영향 검토, 전체 AppShell, 10개 아이콘, 55개 메뉴 화면, Home/Settings/Favorites, 공통 목록·Viewer·상태·모달·정확 선택/Back. V3 UI 전용 격리 리뷰 브랜치/실행 모드 제안(정식 지원 route 활성화/제품 변경은 별도 허용 범위 검토). 실제 실행 가능 UI와 디자인 초안 구분.
3. 완성된 프로그램 언어 기준 파일 연동: [UI 언어 기준본](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9dd596795d403e9b7a391510f439e83645cdac40/docs/architecture/ui-terminology/UI-LANGUAGE-BASELINE-HANDOFF_v1.0.md), 고정 commit eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1; PR55 현재 Draft open, main 미병합. 13 기본 + ko-x-project(ko2) 별도 전체 카탈로그, 각 1189 키/총 16646 항목. 실제 UTF-8 JSON keys 사용, menu/label/action/tooltip/상태/오류 표시 키 바인딩, UI 언어 선택→영어→내부 키 및 승인된 사용자 언어/override 계약 확인; 게임 언어 독립. V3 추가 문자열만 영어 기준·문맥·보호 변수로 차이표 작성, 14개 파일 증분 보완 및 실제 전환/재시작/폴백/글꼴·레이아웃 검증. 기존 파일 전체 재번역이나 임의 키 생성 금지. 한국어/프로젝트 한국어 및 다른 언어 실제 실행 미검증.
4. 55개 화면의 역할별 공통/전문 컴포넌트 제작·실제 서비스 없는 기능은 명시 미연동/차단. 합성 fixture는 리뷰 전용, 원본/Save RO, Workspace 변경·Export 등 실제 쓰기 기능 안전 게이트 유지. 화면 설계/조작 검토와 V2/V3 제품 Tasks를 분리. UI에서 DB/FS/parser 직접 호출 금지.
5. 전체 화면을 하나의 실행 가능한 제품형 Qt 리뷰 앱으로 검사. Qt 실행 환경/권한 제약 시 단일 제품형 통합 HTML을 대체 검토 자료로 사용(실제 Qt 제품 동작/배포 파일로 오인하지 않음). 기존 HTML들을 그대로 복제·연결하는 대신 공통 상태/스타일/메뉴와 화면 템플릿 통일. 검토 도구는 별도 harness 또는 개발 모드로 분리, 실제 일반 화면에 노출하지 않음.
6. 실제 픽셀/간격/스크롤·해상도·DPI·키보드·언어·아이콘 누락·화살표·출처 적용/취소를 검수하고 G01~G10과 기존 기술 게이트에 연결. 사용자 확인 후 UX-10 승인/개발 인계 판단 별도. 실제 서비스 연결 및 V2/V3 전체 기능 작업은 해당 승인/게이트에 따름.

### 기존 인터랙티브 통합 검수 HTML

[영웅 화면 연동 및 통합 검수 HTML — 고정 GitHub](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/b5f058c7f349ef7ecc9f441962ac785c74e2a028/docs/uiux-lab/hero-integration.html) · blob f254c2fbd6151323c530c7b45262d91052edac78. UX07-07 기존 합성 6개 영웅 화면의 연동 상태와 V3 이전 계약 확인용. 이번 변경사항 또는 전체 Beta 55 화면을 구현한 새 HTML이 아님. 실제 브라우저/Qt 실행 검증 추가 미실행. 제작자용 [UI/UX 통합 보고서](https://app.notion.com/p/430c68f5db4c814cbd66e34f70d2ee97)에도 기존 HTML 12개 삽입됨. 이 통합 설계 문서에 해당 HTML을 직접 첨부하여 접근 제공.

변경 기록: 사용자 수정 요청 수록 및 후속 작업 계획 추가, 기존 v0.1 설계 원문·사용자 검수 이력 보존. 새 변경분 미구현/미검수. 실제 제품/SDD/PLAN/Tasks/언어 파일/기존 HTML 소스/main 변경 0. UX-10 HOLD 유지.

## 15. 2026-12-09 — Alpha/Beta 병행 작업 경계 및 V3 화면 매핑

사용자 결정: Alpha(V1) 실제 프론트엔드 설계·제작은 별도 대화, 현재 대화는 V3 Beta 전체 화면 요구사항 매핑 및 UI/UX 설계 전용. Alpha 공통 구현 결과를 참조하되 별도 대화의 작업 상태를 임의 변경하지 않음. 14절 사용자 변경 요청 유지. UX-10 HOLD, V2/V3 전체 Tasks NO-GO 및 기존 승인 범위 유지. 실제 Beta 제품 구현/라우트 활성화/병합 승인은 이번 결정에 포함되지 않음.

| 작업 관리 ID(제안) | 작업 | 종료 조건 | 상태 |
|---|---|---|---|
| BUX-01 | V3 기준선·화면 인벤토리 | 55개 route 후보, global/internal 구분, 최신 통합/개별 기준 및 overlay 고정 | 완료 — 기준 입력 고정 |
| BUX-02 | 요구사항 양방향 추적 | 계승 V1/V2 + V3 REQ/AC/TV의 화면·내부 진입·비UI 책임 및 예외 연결, 미연결 명시 | 진행 — V3 자체 추적 초안/계승 일부 |
| BUX-03 | Alpha 공유 계약·V3 차이 | 실제 공유 컴포넌트 ID, props/상태/이벤트, 토큰/아이콘, 공통 변경 영향, 버전별 차이, 고정 증거 | 대기 |
| BUX-04 | V3 AppShell·공통 UX | Data Sources 체크 dropdown, 열린 화살표, hover/pin, 10 아이콘, navigation/Back/권한·상태 | 대기 |
| BUX-05 | 계승 화면 상세 설계 | 49개 계승 화면 기준 확인 및 V3 변경 반영; Alpha 공통 재사용 | 대기 |
| BUX-06 | V3 전문 기능 화면 | 6개 신규 프로파일 및 내부 화면·조건부 진입 설계, 실제 기능 미연동 명시 | 대기 |
| BUX-07 | 다국어 차이표 | 14개 기준 카탈로그와 UI 키 비교, 신규/변경/누락/변수·문맥 확인, 실제 연동은 Alpha 공통 기반과 협의 | 대기 |
| BUX-08 | V3 통합 검토용 HTML | 전체 화면 탐색과 실제 사용자 UI 구조, test harness 분리; 실제 제품 코드와 혼동 금지 | 대기 |
| BUX-09 | 통합 검수/인계 준비 | 사용자 변경 검수, Alpha 차이·UI coverage·잔여 기술 게이트, 사용자 확인 및 별도 승인 | 대기 |

Alpha 결과를 받을 때 공통 변경은 컴포넌트 ID/변경 전후/적용 버전/이벤트·상태 계약/고정 commit/검증 근거/영향 화면을 기록하고 Beta에서 수용 여부 검토. Alpha가 끝날 때까지 Beta 설계를 중단하지 않고 공통 미확정 사항은 후보로 표시. 실제 구현은 제품 Tasks 및 기술 게이트에 따름.

초기 근거: [P09 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e6cdcb33d9c8c1ba4a52bc03c33a0c569706e4e2/docs/architecture/P09-V2-V3-ROUTE-UIUX-AND-SERVICE-INTEGRATION-CONTRACT_v0.1.json). V3 55 소분류 route 후보(중복 0), V2 component contract 연결 49개/784셀, V3 extension 필드 11개, global 3개, internal_views 전체 계약 30개(버전 적용 여부 개별 확인). 이는 P09 데이터의 구조 추출이며 REQ/AC/TV 전수 검수·실제 라우트 동작·V3 개별 컴포넌트 적용성 검증 아님. P09의 후보 판정 및 open evidence 유지. 다음 BUX-01 최신 원문 기준 고정 및 BUX-02 화면별 추적.

[초기 55개 화면 매핑표 및 작업 계획](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f464e66a155c34d54ea80de9c1a1a1937ab0b08d/docs/uiux-lab/V3-BETA-UIUX-MAPPING.md)

## BUX-01 — V3 Beta 기준 입력 확정 (2026-12-09 KST)

[전체 화면 매핑·원문 고정 목록](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/606ac98a984b2adb1aac7cd45b1145d1dac56096/docs/uiux-lab/V3-BETA-UIUX-MAPPING.md)에 BUX-01 검수 결과 추가. 최신 V1/V2/V3 기준선·통합 원문·13개 V3 개별 페이지 및 승인 overlay, P09 직접 대조. 10/55, global3, V3 적용 내부 후보30/30 상위 route 일치, V2 49/784 계승 +6 신규(확장 필드 11). FIX30+EXT R002 REQ265/AC365/TV141 중복0, PH-TV15 보류. MA/MTL 내부 이동, Report 이동, AL 자원 관리자, CS 전투 전담 등 버전별 변경 보존. 별도 V3 Alpha 리뷰 PR79(6e6851a) 확인, 제품 Alpha와 분리, 재사용 검토 대상. BAA R08 연구·GR/BM은 참고, 승인 범위 확대 없음. BASELINE_INPUT_PINNED / ROUTE_INVENTORY_COMPLETE / DETAIL_TRACE_PENDING. 다음 BUX-02 개별 REQ/AC/TV↔화면/비UI 책임 전수 매핑. UX10 HOLD 및 V2/V3 전체 Tasks NO-GO, 실제 제품 검증/route binding 미실행, 기존 요구사항/PLAN/main/Alpha 브랜치 불변.

## BUX-02-01 — V3 자체 요구사항 추적 및 V2 등록 부분집합 (2026-12-09 KST)

상태: V3_OWN_TRACE_DRAFT_COMPLETE / INHERITED_TRACE_PARTIAL / BUX-02_IN_PROGRESS. 사용자 지시로 Alpha 인계 답변 대기와 독립적으로 진행.

- FIX30 정식 포인터 754개 및 10개 원문 스냅샷 blob 일치, EXT R002 17개 반영. V3 자체 REQ 265/AC 365/TV 141. 원문 REQ↔AC 468, AC↔TV 517(역방향 517, active/conditional/context/deferred 구분), 관계 불일치 0. 공통/상위 gate 참조는 별도, PH-TV15 보류 유지. 이는 문서 관계 확인이지 제품 시험 아님.
- 265개 REQ 각각에 실제 원문 제목·output·source pointer·선행 참조·제약·후보 화면/슬롯/CMP ID·AC/TV를 기록. 후보 37개 CMP 역색인, 화면 역색인. V3-NAV-016은 제품 UI가 아닌 Master 관리로 분리. UI 배치·서비스 연결·컴포넌트 구현 승인 아님. chart 후보 보류 상태 등 기존 CMP 판정 유지. V3-NAV의 역사 10/57 문구는 최신 CR/RES/NAV/EXT 현행 10/55 우선. 확장 4종 비활성화 시 등록 데이터 유지.
- G14/G15 V2 등록 93개 원문 행 및 승인/AC 초안 상태를 유지하고 V3 후보 host를 연결. E04 54개 처분 이력 별도, 중복 가능, 신규 ID 합산 금지. V1 계승 전체/V2 나머지 leaf·현행 CR 상세·784셀 재분류·전문 컴포넌트 및 정확 AC별 UI/서비스 검증은 미완료. 따라서 BUX-02 전체 완료로 표시하지 않음.
- 다음 BUX-02-02: V1 계승 정식 원문 및 V2 잔여 등록/그룹/overlay를 구분하여 실제 UI 적용 범위 검수, 누락·충돌·미확인 근거 명시. 이후 Alpha PR79 인계 결과 기반 공통/전문 CMP props/state/event/DTO 대조(BUX-03 등). 기존 BUX-01 55 route+3 global+30 내부 후보 유지. 제품 Tasks 전체 진입 NO-GO, UX10 HOLD, main/SDD/PLAN/Alpha 및 제품 코드 변경 없음.

[V3 265행 양방향 추적 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d808b255dcf800a2096b29377b1f0c1772f9952d/docs/uiux-lab/BUX-02-V3-OWN-REQUIREMENT-TRACE_v0.1.json) · [V2 93행 계승 후보 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/45fbfe140749b7336f1cf17e41a640707a47077b/docs/uiux-lab/BUX-02-V2-REGISTER-SUBSET_v0.1.json)

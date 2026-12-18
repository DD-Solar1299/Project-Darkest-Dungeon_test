# UX-04 — Design System v0.1

2026-12-07 · Draft / 사용자 승인 대기. UI-MASTER-001 G-01~14 및 UX-03 선정표 근거. 디자인 토큰과 UI 표현 제안이며 기능·SDD V1~V3·우선순위·기술 게이트·제품 소스 변경 없음. UX-03 필수 50/선택 15/보류 6/제외 1 유지. 필수 후보는 디자인 규칙 적용 대상이며 개별 위젯을 모두 구현한 것은 아님.

## DS-01 디자인 방향 / 확정과 후보의 분리

데이터 조회·편집 중심의 중립 데스크톱 UI, 차분한 청회색 강조와 게임 리소스 표시 영역 분리. 무단 게임 이미지·게임 폰트·외부 아이콘 자산 사용 없음. 정확한 색상·타입·간격·아이콘은 신규 제안. 기존 UX-02 HTML은 초기 예시로 보존.
- 기존 G-01~03: 다크/라이트/시스템, 기본 다크, 즉시 미리보기·적용 시 영구 저장.
- G-08~11: 배율 80~150%, 10% 단위, 기본 100%; UI 애니메이션 기본 ON, 효과음 기본 OFF(게임 사운드와 독립).
- G-04~07/G-12~14, UI Master의 창 기억·복구·초기화 정책 그대로. 이 샘플은 영구 저장·효과음·창 상태를 구현하지 않음.
- 기존 UI Master 후보값: 권장 1920×1080, 초기 1280×800, 최소 800×600, 자동 축소 기준 1000px, Sidebar 240/56px, Hover 펼침/접힘 200/150ms, 애니메이션 150ms. 모두 논리 px 임시값, 최소 창 확정 아님. S-02 / UX-05 검증 대상.

## DS-02 색상 토큰 (테마별 21역할)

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

시스템 모드는 OS 테마 해석을 통해 Dark/Light 동일 토큰을 선택. 상태에 의미를 부여하는 색은 임의로 바꾸지 않고 문자·아이콘/표식을 동반한다. 원본/편집 권한은 별도 상태; 삭제와 실패가 같은 danger 색을 쓸 수 있어도 명령/결과 문구를 분리. 대비 목표: 지정 일반 문자 4.5:1, 지정 비텍스트 경계 3:1. 실제 환경에서 추가 검증 필요.

## DS-03 Typography (100% 논리 px 후보)

| 역할 | 크기 / 줄 높이 | 굵기 |
| --- | --- | --- |
| 화면 제목 | 24 / 32 | 600 |
| Viewer 제목 | 20 / 28 | 600 |
| 패널 제목 | 16 / 24 | 600 |
| 본문 및 데이터 | 14 / 21 | 400 |
| 버튼·입력 label | 14 / 20 | 500 |
| Caption / Source / ID 보조 | 12 / 18 | 400 |

Segoe UI / Malgun Gothic(맑은 고딕) / 시스템 sans-serif 후보; Raw·코드·ID는 Cascadia Mono / Consolas / monospace 후보. 설치 여부에 따라 fallback; 글꼴 파일 배포하지 않음. 한글·영문·숫자·긴 Localization 및 비라틴 문자 fallback 실제 Windows 테스트 필요. 표의 수치는 우측 정렬, 단위 및 누락 구분. 확대는 OS DPI와 사용자 배율 중복 적용 방지 및 잘림 검증.

## DS-04 Spacing / Shape / Size

| 항목 | 후보 |
| --- | --- |
| 간격 토큰 | 4, 8, 12, 16, 20, 24, 32, 40 |
| 컨트롤 | 28 밀집 / 32 기본 / 40 주요 |
| 행 높이 | 32; 긴 데이터는 높이 증가 허용 |
| 아이콘 | 16 보조 / 20 기본 / 24 강조 |
| radius | 4 소형 / 6 컨트롤 / 8 패널 / 12 대화상자 |
| Border / Focus | 1px / 2px + offset 2px |
| Toolbar / StatusBar | 48 / 32 (신규 후보, 줄바꿈·배율 대응) |
| 패널 내부 / 패널 간 | 16 / 16; 컨트롤 간 8 또는 12 |

고정 높이로 다국어·배율을 잘라내지 않고 최소 높이로 사용. 주요 화면의 최종 크기 및 적응형 레이아웃은 UX-05~08에서 결정. CSS rem 시뮬레이션은 Qt DPI 동작을 보장하지 않는다.

## DS-05 아이콘

선 아이콘 20px 기본, 16/24px 변형, 기준 stroke 1.7px 예시. 일관된 의미: search, favorite(별 윤곽/채움), pin(별과 구분), back, folder, settings, save, close. 실제 패키지·아이콘 이름·라이선스·저작권 검토 필요. 샘플은 자체 단순 SVG/문자만 사용. 9개 대분류 아이콘의 정확한 도형은 UX-05에서 결정, 펼침 아이콘+이름/접힘 동일 아이콘만 및 accessible name/Tooltip 유지(2026-12-05 UI Master). 색 또는 아이콘만으로 필수 의미 표현 금지.

## DS-06 상태 표준

| 상태 | 표현 토큰 / 표식 | 동작 기준 |
| --- | --- | --- |
| Default | 기본 text/surface/border | 기본 상태 |
| Hover | hover + text | 마우스 임시 강조; 선택과 구별 |
| Pressed | pressed + text | 눌리는 순간 |
| Focus | focus 2px 외곽선 + 2px 간격 | 키보드 이동에서 항상 표시; selected와 병존 |
| Selected | selected + selectedBorder + 체크/선택 레이블 | 탭·목록·메뉴 선택 |
| Disabled | disabled 문자 + 비활성 상태 설명 | 권한·게이트 등 이유 제공; 버튼 비활성만으로 권한 보장 금지 |
| Read Only | readonly 문자 + 잠금/READ ONLY | 읽기/복사 가능; 편집 불가 |
| Editable | editable 문자 + EDITABLE | Workspace에 한함; 저장 여부와 독립 |
| Loading | info + 작업 중/진행률 또는 불확정 표시 | 미측정 진행률 표시 금지 |
| Empty | muted + 빈 결과 사유/다음 행동 | 미존재/미등록/필터 빈 결과 구분 |
| Error | danger + 오류 레이블·근거 | 실패, 재시도/해결 |
| Warning / Unknown | warning + 경고/미확인 문구 | 미검증 결과를 정상으로 표시 금지 |
| Success | success + 완료 레이블 | 실제 성공 응답 이후에만 표시 |
| Dirty / Saved | warning 저장 필요 / success 저장됨 | 저장과 완료/Export를 별도로 표시 |

B-05 대표 Workspace 상태 우선순위 오류 → 작업 진행 → 저장 필요 → 완료 → 대기. 오류 해결과 로그 삭제 분리. Source/Workspace 권한, Dirty, 저장/Export 진행, 결과물 존재와 프로젝트 완료를 독립 상태로 유지한다. 기존 요구사항의 상태 전환 우선. 애니메이션 OFF는 시각 전환만 제거하며 실제 작업은 계속; 앱 최소화의 렌더/작업 규칙 S-06~08 유지.

## DS-07 컴포넌트군 적용 기준

| 분류 | 대표 후보 | 규칙 |
| --- | --- | --- |
| CMP-01 입력 | Text Field, Text Area, Number, Decimal, Search, File Picker | 32px 기본, 28px 밀집, 40px 주요 조작; label 별도; focus ring, 오류 문구 및 읽기 전용 선택/복사; 파일 선택은 Service로 전달 |
| CMP-02 선택 | Dropdown, Multi-select, Checkbox, Segmented, Slider | 데이터 선택=Dropdown, 같은 범위 전환=Segmented, 독립값=Checkbox; 명시 label; Hero roster 포함, 시간/배율 단위 표기 |
| CMP-03 명령 | Primary, Secondary, Icon, Toggle, Link, Disabled | 기본 32px, 아이콘 20px; 주요 명령 1개 권장; 위험 명령 danger 문자/경계+확인; Pin/Favorite 분리 |
| CMP-04 탐색 | Tab, Sidebar, Accordion, Tree, Toolbar | 탭/메뉴 선택은 배경+경계+문자; Hover와 Selected와 고정 구별; 자동 축소·복원 및 접근 이름 |
| CMP-05 데이터 | List, Table, Grid, Key–Value, Badge, Raw Viewer | 행 32px 후보; 데이터 수치 우측 정렬; 정렬 방향 표시; 원본 ID/출처 표시; 누락/0/미확인 구분; 카드 6열 반응형 |
| CMP-06 레이아웃 | Panel, Scroll Area, Grid, Stacked, Responsive | 패널 16px, 내부 8/12px, 패널 간 16px; 콘텐츠 우선; 단일 Sidebar 스크롤, 중첩 스크롤 최소화 |
| CMP-07 상태 | Progress, Busy, Empty, Error, Validation, StatusBar | 확정 진행량만 퍼센트; 무한 로딩 별도; 오류·없음·미확인 구별; 오류 텍스트/근거/재시도; 상태색만 의존 금지 |
| CMP-08 오버레이 | Modal, Confirmation, Tooltip | 키보드 Focus/Esc, 닫은 후 호출 위치로 포커스; 위험 변경 명시 확인; Tooltip은 보조 설명, 필수 내용 단독 제공 금지 |
| CMP-09 특화 | Canvas, Playback, Range, Diff, Relation, Drop, Reorder, Undo/Redo | 미리보기 배경 별도; 재생 시간 기반; 위치/대상 레이블·선택 표식; Diff +/- 및 원본/변경; 관계 근거; Drop/순서/Undo는 Workspace 경계 유지 |

## DS-08 구현·접근성 인계

PySide6에서 의미 기반 ThemeTokens/StyleFactory(이름 제안), QPalette 및 필요한 범위 QSS, custom delegate/paint와 RuntimeAdapter에서 동일 의미 토큰을 참조하는 방향. 화면별 hard-coded 색상 금지 제안. CSS를 Qt에 그대로 이식하거나 실제 코드 구조를 확정하지 않는다. OS 창/파일 선택/접근성 및 DPI, 키보드 Tab/Shift+Tab/Enter/Esc, 접근 가능한 이름, Focus/Selected 동시 표현, 동작 후 포커스 복원, 번역 텍스트 길이/스크롤, 색각 시뮬레이션을 UX-09/UAT에서 검증. User Custom 포함 원본 읽기 전용, Workspace만 편집, Export 명시 승인 유지.

## DS-09 검증 / 산출물

- [HTML 미리보기 (고정 커밋)](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4a36e3862e918f8a64a641ab101b7d942b2b46ec/docs/uiux-lab/design-system.html). 독립 HTML, 외부 의존성 없음. 다크/라이트/시스템, 80~150% 배율, 애니메이션 스타일, 적용/취소/기본값 세션 모의, 색상 토큰, 타입·간격, 상태, 자체 SVG 아이콘, 조합 샘플, 대비표. 실제 AppShell 또는 Hero 화면 와이어프레임은 아님.
- canonical token JSON은 HTML의 design-tokens 블록에 포함. 아래 수치 검사는 그 토큰으로 계산. 별도 제품 코드 미변경.
- 정적 대비 검사 38/38 통과: 각 테마 19쌍, 일반 문자 15쌍 목표 4.5:1, 경계/Focus 4쌍 목표 3:1. 최저 일반 문자 5.64:1, 최저 경계 3.49:1. 지정 조합에 한정, 장애인 접근성 인증 아님.
- JS 구문 검사 통과. 실제 브라우저/Notion embed/Windows Qt·DPI/스크린리더/색각·UAT 미실행. 애니메이션은 버튼 색상 전환만 예시, 설정 영구 저장 미연동. UX-02 72종 전체 재스타일링은 미실행. 화면별 도식과 치수/반응형은 UX-05~08 이후 검토.
- 사용자 승인 대기; 다크 기본과 테마 정책은 기존 승인 유지. 새 토큰·타입·치수·아이콘 후보는 수정 가능. Main 병합 없음, PR #53 Draft 유지.

## 근거

- [UX-03 선정표](https://app.notion.com/p/42fc68f5db4c819fb247deac1388f023)
- [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1)
- [FE-COM-001](https://app.notion.com/p/418c68f5db4c81008de6df630089c114)
- [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68)

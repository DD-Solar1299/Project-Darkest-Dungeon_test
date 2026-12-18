# UX-05 — AppShell 와이어프레임 v0.1

2026-12-07 · Draft / 사용자 시각 검토 대기. PLAN-05 설계 10/10 COMPLETE/APPROVED 상태 유지. Figma 사용 보류 결정 준수. UX-04 토큰(21색 역할/테마) 재사용. 기존 SDD V1~V3, 제품 코드, 서비스 계약, AC/TV, 우선순위 및 기술 게이트 변경 없음. 실제 제품 스크린샷이나 신규 기능 구현이 아닌 독립 HTML 검토용 프레임이다.

## AS-01 전체 영역 및 크기

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ ☰ │ Logo/Home │ 현재 메뉴(대분류 : 소분류) │ 통합검색 │ UI 언어 │ ☆ │ 설정 │ 종료 │
├─────────────────┬──────────────────────────────────────────────────────────────────────┤
│ Sidebar         │ Main Content                                                         │
│ 9개 대분류      │ Home / 선택 route의 화면 (공통 프레임 유지)                          │
│ 51개 소분류     │ 목록 / Viewer / 구성 / 도감 / 스킨 / 설정 / 도구                      │
│ 단일 스크롤     │ 내부 내용별 스크롤                                                    │
├─────────────────┴──────────────────────────────────────────────────────────────────────┤
│ Version │ Data Sources 4/4 ▼ │ Path │ Records n/N │ Workspace │ Error n │ ← Back   │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

| 프레임 | Sidebar | Main 폭 | Main 높이 (48/32 후보) | Main 높이 (56/36 후보) |
| --- | --- | --- | --- | --- |
| 1920×1080 | 240 | 1680 | 1000 | 988 |
| 1280×800 | 240 | 1040 | 720 | 708 |
| 800×600 | 56 | 744 | 520 | 508 |

위는 100% 논리 px, 경계/패딩/줄바꿈 제외 산술값이다. 기존 PLAN-05 56/36과 UX-04 48/32를 비교 모드로 제공, UX-04 compact를 초안 기본으로 선택. 기존 PLAN-05 행 36px 보존(일반 데이터 행 32px과 별도). 창이 좁거나 배율이 높으면 바의 최소 높이를 넘어 줄바꿈 허용, 실제 800×600 최소 창/1000px auto 기준은 검증 전 확정 금지. Sidebar 240/56, 200/150ms Hover 후보 및 150ms 애니메이션 후보 유지; 샘플은 Hover 지연만 구현하고 펼침 애니메이션은 미구현. UI 배율 80~150%, DPI 별도 검증. 가변 Main, 단일 Sidebar scroll. 실제 Windows DPI나 resize jitter 검증 아님.

## AS-02 Toolbar / 현재 메뉴

| 요소 | CMP | 원문 근거 | 표시/동작 |
| --- | --- | --- | --- |
| Hamburger | 03-03/04 | S-01~05 | 수동 collapse와 auto 분리, 고정 상태 유지 |
| Logo/Home | 03-07 | UI-HOME-001/002 | 홈 진입, Back과 구분 |
| CurrentMenu | 05-05 | S-11/12 | Logo와 Search 사이, 말줄임/Tooltip, 상세 데이터 이름은 Main |
| GlobalSearch | 01-05/05-01 | T-01~05,Q-01~52 | 현재 적용 출처, 동일 ID 복수 출처 별도, 일치 문장/강조, 정확 RecordRef 이동; 번역문 검색 별도 |
| Language | 02-01 | T-06~08,G/L | UI 언어 즉시 전환; 게임 번역과 별개 |
| Favorite | 03-03/04 | T-09/10,CG-R06 | 현재 페이지 등록/재클릭 해제; 개별 데이터 및 Pin 독립 |
| Settings | 03-03 | CFG-01~09 | 9개 설정 분류 진입, MCP 기본 OFF/승인 유지 |
| Exit | 03-03/08-02 | T-11 | 미저장 확인, 저장 성공 후 종료; 실패 중단; 진행 작업 완료 또는 안전 취소 |

HTML은 합성 영웅 레코드 4개에서 Enter 검색/일치 강조/출처 분리/모의 RecordRef만 검토. 실제 SearchService, IME·자동 검색·페이지·revision, 필드 순위 및 메뉴 검색 전체 구현 아님. 한·영 Toolbar/메뉴/주요 상태 표시만 전환(모든 문구/팝업 완전 번역 미구현); 게임 언어 변경 없음. 페이지 즐겨찾기만 모의, 개별 데이터 탭은 빈 예시. 설정 상세는 UX-08. 종료는 intent/dialog만 표시, 브라우저·프로그램·파일을 실제 종료/저장하지 않음.

## AS-03 Sidebar 메뉴 (현행 9 / 51)

| 순서 | 대분류 | 소분류 | 아이콘 후보 | V1 |
| --- | --- | --- | --- | --- |
| 1 | 데이터 파일 (6) | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 | folder | 진입 범위 |
| 2 | 즐겨찾기 (0) | 독립 화면 | star | 진입 범위 |
| 3 | 영웅 (6) | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 | shield | 진입 범위 |
| 4 | 몬스터 (6) | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 | skull | sidebar only |
| 5 | 골동품 (5) | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 | box | sidebar only |
| 6 | 던전 (6) | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 | map | sidebar only |
| 7 | 마을 (6) | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 | home | sidebar only |
| 8 | 도감 (12) | 기벽 · 질병 · 장신구 · 스킬 · 버프 / 디버프 · 효과 · 영웅의 기상 / 절망 · 아이템 · 나레이션 · 일지 · 사운드 / 영상 · 설정 | book | sidebar only |
| 9 | 도구 (4) | 번역 도구 · 모드 관리 · 모드 생성 · 내보내기 | tool | 진입 범위 |

UI Master 12-02 R-01~09의 51개가 이전 45개를 대체. PLAN-05-04의 대분류 아이콘(특히 몬스터 Skull)을 동일 group key로 펼침/접힘에 사용, 정확 자산은 후보. 자체 SVG이며 최종 아이콘 라이선스/접근성 검토 필요. 미지원은 메뉴를 보존하고 클릭 시 현재 화면에서 사유 안내, 실제 상세 route를 열지 않음. 영웅 도감 v1 유지, 대분류 도감 v2. 영웅 카드 독립 메뉴 아님. 도구 내보내기와 데이터 파일 모드 내보내기 분리. 모의 route 문자열은 실제 RouteRegistry ID를 확정하거나 대체하지 않는다.

## AS-04 반응형 / Navigation 상태

| 입력 | 상태 전이 |
| --- | --- |
| 펼침 그룹 Hover | 200ms 뒤 임시 1개, 다른 임시 닫음, 고정 유지 |
| 그룹 이탈 | 150ms 뒤 미고정 닫힘, 자식 영역 이동은 유지 |
| 클릭 | 미고정→고정 / 고정→해제 및 접힘, 동일 포인터 재확장 억제 후보 |
| 수동 접기 | manual toggle, pins 유지 |
| 1000px 미만 | auto=true, effective=manual OR auto |
| 폭 복원 | auto=false, manual 유지, 고정 복원 |
| 접힘 아이콘 클릭 | 대분류 기본 진입, 미지원 안내, 즐겨찾기는 독립 |
| 소분류 클릭 | route 선택과 pinned/hover 분리 |
| 재시작 | pinned/hover 초기화, 제품 설정에 따른 route 복원은 계약 유지 |
| Back | 최대 100, origin/query/scroll/선택/필터 복원, 공통 출처와 dirty 유지 |

실제 NavigationContext revision, 삭제 레코드 fallback, stale, sort 및 서비스 재조회는 PLAN-05-04/B-09 제품 검증 대상. 샘플 history는 route/query/scroll/record/filter/tab만 모의, 동일 영웅 레코드 문맥 전달. 실제 설정 영구 저장 없이 세션 재시작 버튼으로 출처/테마/언어/즐겨찾기 상태 유지 예시, 시작 화면은 홈으로 고정한 모의. 접근 이름 및 focus 표시는 후보이며 실제 Qt 키보드/스크린리더 검증 없음.

추가 정적 보완: 접힌 영웅 아이콘은 영웅 목록으로 연결, 데이터 파일/도구 대분류는 소분류 진입 링크 표시. 고정 그룹으로 포인터가 이동할 때 이전 임시 그룹 닫힘 예약을 보존하도록 보완. DOM 이벤트 실행 검증은 미실행.

## AS-05 Main Content / Home

홈 배치 후보: 상단 게임 버전 정보 + 야영지 Contain 이미지 자리(최대 높이 200px 후보, 실제 자산 없음) → 로드/제작 중/완료 모드 3카드 → 등록 경로 목록 → 유효 외부 링크(미등록 숨김). H-01~09/UI-HOME-001~011. 카드 클릭은 모드 관리 및 Workspace 필터 intent, 전역 source 범위에 따라 합성 집계 변경. 최초 성공 Export 완료 이력, 실제 모드 식별, 저장/결과물 상태 분리는 원문 유지; 실제 집계 서비스/게임 버전 검출 미연동. 독립 모드 관리 필터는 기존 계약 유지. 경로는 합성 [sample] 값, 실제 OS 탐색기 미실행. 사용자 야영지 이미지와 기본 URL은 미제공으로 미등록. 화면 상세는 UX-06~08.

## AS-06 Status Bar

| 요소 | 원문 | 동작 |
| --- | --- | --- |
| Version | UI-SB-006 | 실제 프로그램 버전, Hover 정보, 클릭 로그 및 정보 |
| Data Sources | B-01~04/UI-SB-007 | 4개 원본 출처, 체크 중 임시, 완료 적용/취소 유지, 전체 해제 허용 |
| Path | UI-SB-008 | Hover 임시/클릭 고정/재클릭 해제, 선택 RecordRef 원본 위치 우선, 설정만 경로 수정 |
| Records | UI-SB-009 | 결과/선택 출처 내 전체, 해당 없음 — |
| Workspace | B-05/UI-SB-010 | 오류→진행→저장 필요→완료→대기, 프로젝트 완료/결과물 독립 |
| Error | B-06/07/UI-SB-011 | 미해결 오류 개수만, 클릭 오류 로그, 로그 삭제≠해결 |
| Back | B-08/09/UI-SB-012 | 이전 route 및 화면 상태 복원, 공통 범위 유지, 없으면 비활성 |

상태바에는 4개 출처만 선택(Workspace/Export를 출처로 추가하지 않음); 조회 범위만 변경, 원본/Workspace 변경·재인덱싱 없음. HTML은 출처 staging, 선택 건수, 빈 범위, 합성 영웅 결과/전체, 경로 hover/pin, workspace 우선순위 및 error/logs 진입을 모의. 실제 오류 중복 제거/해결/로그 삭제·작업 TaskEvent·저장 및 내보내기 미연동. 실제 제품 버전 확인 불가로 — 표시.

## AS-07 구현 인계 / 검증

기존 PLAN-05-03/04/05/09와 공통 Navigation·Settings·Source·Search 계약을 재사용. UI는 공개 Application Service 호출만, 직접 SQLite/Parser/FS 쓰기 금지. 신규 서비스·업무 간선·요구사항 ID 발행 없음. 실제 최소화는 S-06~08 규칙(렌더·소리 일시정지, 데이터 작업 계속, 복원) 유지하며 HTML에서 실제 OS 최소화 미구현. 실제 Windows/Qt DPI 및 각 크기 테스트, 999/1000/1001 경계, 고정/hover timer race, 긴 한영 문자열, scroll/keyboard/Focus, 저장 실패/dirty/종료, 실제 Search/Source/Back 및 UAT는 NOT_RUN.

- 독립 HTML: [고정 커밋](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/c9a4151bbef36c1eb6f427a6da853bb05b2a5b99/docs/uiux-lab/appshell-wireframe.html). 3개 크기 프리셋·폭 슬라이더·테마·배율·바 높이 비교, mock 상태 조작. 외부 의존성/실제 게임 리소스 없음. 브라우저보다 프레임 넓으면 가로 스크롤.
- 순수 JavaScript 상태 모델 21/21 검사 통과(제품/DOM 테스트 아님): 9 groups / 51 submenus; two pinned + one hover; only one temporary; auto preserves pins; manual persists after auto restore; pins restored; unpin leaves other pinned; route changes preserve pins/dirty; hero context; back restores query/scroll; future route blocked; staged not applied; cancel retains scope; all off allowed and dirty retained; favorite independent of group pin; favorite toggle removal; history bounded 100; error precedence; running precedence; dirty precedes done; restart clears pins and hover, retains applied scope.
- HTML JS 구문 검사 통과. 실제 브라우저 이벤트, Notion embed, PySide6 렌더·실제 해상도/DPI·접근성·제품 AC/UAT NOT_RUN. Figma 호출 없음.
- UX-04의 정확한 색상 토큰 재사용, 새 바 높이/배치/아이콘/200px banner는 사용자 검토 후보. 이전 LIB-WF-001 및 PLAN-05 원문 보존. 다음 UX-06 Common List/Selection/Navigation/Data/Viewer(기존 역할 분리 유지). 제품 Main 병합 없음.

## 근거
- [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1)
- [PLAN-05 공통 UI](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c)
- [PLAN-05-04 Sidebar / Navigation](https://app.notion.com/p/42dc68f5db4c8157beb0cde4c3ed1f7a)
- [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68)
- [UX-04 Design System](https://app.notion.com/p/42fc68f5db4c8126b9a0e85356ecf46c)
- [LIB-WF-001 기존 와이어프레임](https://app.notion.com/p/41ac68f5db4c811f96fbc14312756392)

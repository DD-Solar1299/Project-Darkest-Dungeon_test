# UX-07-07 — 영웅 화면 간 연동 및 통합 검수 v0.1

2026-12-07 · REVIEWED_WITH_OPEN_ITEMS / Draft · 사용자 시각 검토 대기. UX-07-01~06과 UX-04/05/06, PLAN-07-09/10, COMMON-HERO-001, PLAN-05-04, X01 A, D08-B, CR-V3-NAV-001 C05/C06, NAV-MATRIX-001 R004 및 NM-009/010 최신 결정 우선. 실제 제품/SDD/PLAN 승인 상태, 40/97, 7 위험, 69 overlay, AC/TV, main 불변. 6개 개별 HTML과 6개 정의서 직접 재조회, JS 구문 모두 통과. 개별 기존 모델 검사 기록 44+15+46+39+28+36=208건은 이전 실행 기록이며 이번 전수 재실행 아님.

## 화면/연동 책임
| 화면 | 역할 | 상태/데이터 |
| --- | --- | --- |
| 목록·카드 | CL, HC popup, 5개 고정 카드 링크 | exact RecordRef, 검색/필터/정렬/Grid/횡스크롤/Save 조건/스크롤, A10 Pin/Favorite |
| 뷰어 | CS/CV, 공통 시간 Preview | 선택 영웅·스킨·Action/Skill/Animation, P03/A12. V3+ 독립 확장 폐지 |
| 구성 | CB, 가상 입력·검증된 계산 | A06 BuildSnapshot, A11/I11 가상 구성/태그·공유, SaveCharacter RO |
| 도감 | CC, 배경/대사/정의/관련 조회 | A06/A08 원본·A11 등록 관계/만화 별도 |
| 스킨 | CK, 후보/예정/팔레트·FX 계획 | 같은 Workspace ID/plan revision, A16→A13/A14/A08 |
| 설정 | CE, 실제 Workspace 편집/공통 편집 호출 | A13/I08, A07→A13, A11 별도 앱 등록, A17 별도 Export |

CD 7개 정보군은 필요한 위치 재사용, 모든 화면 강제 탭 아님. CN/CU 공통. 원본 네 출처와 Save 읽기 전용; Workspace/Save는 다섯 번째 원본 출처 아님. V1 9/51, V2 9/49, V3+ 10/55(분석 및 연구), 영웅 6개 유지. V1/V2 역사 Viewer 확장 계약 유지, V3+ CS 전담: 스킬 사용/대상 위치 UI, 유효 대상, 배치·파티 매칭, 피해·회복/잔여 HP, 실행·임시 전투. 원본 스킬 필드/가상 능력치·도감 파티 정의는 유지.

## 교차 검수 결과
| 검수 로컬 ID | 관찰 및 조치 | 처분 |
| --- | --- | --- |
| UXI-01 | 개별 fixture/선택 상태 불일치: 공통 exact ref(동일 ID·동일 출처 다른 모드 포함)로 통합 축소 모델 | 모델 반영 |
| UXI-02 | X01 선택→참조→영어→ID, UI 언어 별도; 기존 샘플 일부 생략 | 모델 반영 |
| UXI-03 | 카드 5개 이동/Back, 일반 이동은 dirty 폐기 금지. 기존 Build 전환 확인은 작업 교체/종료에 한정; 개별 HTML 실제 통합 아님 | 모델 반영/개별 상세 통합 미구현 |
| UXI-04 | R004 카드 고정, 전문 화면 반복 링크 금지. NM-002~004/031 사이드바, 005 조건부 후보, 006 정확 참조 인라인 지원 조건, NM-009 승인 문맥 직접 진입; NM-010 CS 가져오기, 역방향 후보/자동 실행·저장 금지 | 모델 반영; 구체 route ID 미확정 |
| UXI-05 | V3+ Viewer v0.2 확장/범위/배치/결과 제거 확인. Build/Codex 이전 HTML 버튼 역사 표현 잔존, V3+ 통합에서 제외 | 문서/통합 모델 정정; 역사 HTML 보존 |
| UXI-06 | 같은 Workspace의 Skin plan/Settings draft, 안전 미완성 명시 commit registry 1건, 실패/auto/app 저장 제외, SAVE_BLOCK≠EXPORT_BLOCK | 모델 반영; 실제 A1/A5 미검증 |
| UXI-07 | Build/Save/Workspace/앱 relation 및 BattleInstance 독립, 직접값 0/null, CS 임시 상태 역전파 금지 | 모델 반영; 실제 계산/Save 미검증 |
| UXI-08 | Pause 유지, Stop 시작, Playback Reset/View Reset 독립, route/source/selection/preview 변경 release 및 stale 폐기 | 합성 모델 반영; 실제 runtime 해제 NOT_RUN |
| UXI-09 | 현재 전역 범위 Apply/Cancel·빈 범위, 삭제 복귀 목록, 이전 cursor 재사용 금지, request generation/index/record/app/build/workspace revision 분리 | 모델 반영; 실제 비동기/DB 미검증 |
| UXI-10 | 공통 편집기 D08-B/만화 출처 12-07/지원 전문 편집/역할·태그, Skin 270행 및 77 AC/61 TV | 기존 문서 계약 유지, 상세 구현/전수 추적 미수행 |

번호는 로컬 검수용이며 신규 요구/AC/TV 아님. 위 10행은 설계 교차 검수, 제품 합격 아님. 실제 공통 navigation은 일반 route 이동에 draft를 유지하고 작업 종료/프로젝트 이탈 시 저장/폐기/취소, 정확 대상 교체는 작업별 보호. Back 100, 현재 버전/지원 불가 이력 복귀 차단, V1/V2 전환 시 CS 이력 제거, CS 임시 상태 이탈/범위 변경 시 무효화, 팝업/탭은 별도, current scope/dirty 유지, 삭제 목록+사유, stale 재조회. compact 이전/다음 순서(UX-06 마지막 필터 순서 후보)는 사용자 승인/제품 검증 남음.

## 통합 축소 모델
[HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/708c5232922b7b3d7f0a5af23db54ba9cd28b908/docs/uiux-lab/hero-integration.html)
공통 합성 5 RecordRef, 동일 data_id 세 건, 4 source, 선택/참조/en/ID fallback, 카드/5개 이동, Back context, scope stage/apply/cancel, Pin/Favorite, stale token, 독립 build/app/workspace/registry, Skin/Settings 동일 workspace, NM-009 supported 가정 및 NM-010 snapshot, CS 임시값 입력 분리, 공통 Preview 시간/lease 모의, 종료 보호. V1/V2 역사 표시와 V3+ 역할 비교. 실제 여섯 상세 HTML의 코드/DOM을 합친 앱은 아니고 축소 인터랙션 계약 샘플. 실제 쓰기·계산·Save·Spine·전투 실행·공유·Export 없음. 원본/자료 없음. 카드와 사이드바 UI는 디자인 후보; 실제 전체 AppShell/반응형/DPI/접근성 미검증. 실제 저장 fingerprint/승인/복구는 UX07-06 상세 참조, 통합 샘플의 commit은 성공/실패 가정만. 실제 프로젝트 이탈은 저장/폐기/취소 확인, 샘플은 취소/명시 폐기 모델만.

## 검사 및 종료
새 통합 순수 모델 59/59 통과: exact same data ID same source different mods; X01 four stages; UI and game language independent; card exact viewer; back context viewer; card exact build; back context build; card exact codex; back context codex; card exact skin; back context skin; card exact settings; back context settings; unsupported keeps context; pin independent favorite; pin first even missing; zero vs null sorted; pending does not change scope; empty scope valid selection preserved; fresh response; language stale; selection stale; index stale; deleted back list no substitution; back keeps current scope no substitution; copy no registry; ordinary route retains dirty; same workspace identity; skin draft seen by settings; unsafe commit blocked; failed commit blocked; safe incomplete registered once; registry no duplicates; build dirty preserved; app build save no workspace change; relation app revision isolated; codex reads registered relation; relation both endpoints; pause keeps time; stop rewinds only; playback reset separate; view reset separate; release on route switch; candidate planned invalidates; V1/2 no NM009; V3 unsupported blocked; camp context blocked; NM009 exact revision no auto execution/save; NM010 immutable input zero; no reverse propagation; no direct build button; dirty exit cancel preserved; explicit discard restores only draft; history capped at 100; save fixture class dedup and source exact; leaving CS clears temporary input; version switch removes incompatible history; unsupported back retains current route; scope change drops obsolete CS data.
JS 구문 통과. 기존 6개 개별 HTML 구문 재확인 6/6. 개별 208건 이전 기록 합산은 새로운 통합 검사와 별개. 실제 브라우저 DOM/Notion embed/Qt/DPI/접근성/DI/AST/실제 route/Save/Spine/파일/권리/계산/영속성/UAT NOT_RUN. A01~A06 기술 상태는 이번 작업에서 재검증하지 않음; 별도 기술 검증 담당 결과 우선. Skin 270 상세 행의 양방향 전수 역추적 및 제품 AC/TV 미수행. 사용자 시각 승인 전 UX-07 APPROVED 아님. 7/7 초안 작성, UX-08 다른 V1 화면 설계 진입 가능; UX-09 검증 및 UX-10 승인 인계 별도.

## 기준 및 산출물
- [PLAN-07-09/10](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [PLAN-05-04](https://app.notion.com/p/42dc68f5db4c8157beb0cde4c3ed1f7a)
- [CR-V3-NAV-001](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7)
- [NAV-MATRIX-001 R004](https://app.notion.com/p/42ec68f5db4c815d99cdcc2f99529ccb)
- [UX-07-01](https://app.notion.com/p/42fc68f5db4c8126ac01f4474c9f6a8a)
- [UX-07-02 v0.2](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec)
- [UX-07-03](https://app.notion.com/p/42fc68f5db4c8187b538e3d2b881f75d)
- [UX-07-04](https://app.notion.com/p/42fc68f5db4c81ceb713cf5f2f87e726)
- [UX-07-05](https://app.notion.com/p/42fc68f5db4c81d0ab31d1bf411d35b1)
- [UX-07-06](https://app.notion.com/p/42fc68f5db4c8125aa62f5686d4de098)
- [검수 기준 GitHub 고정 커밋](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/tree/c2e7023d2e7315deefbb231764166363e48d90e2/docs/uiux-lab)

## 2026-12-08 — UX-09 검증 보완 (현행 초안)

Source 범위 적용 시 Index Revision 증가를 제거하고 요청 generation만 변경. 선택·dirty 보존 및 6개 신규 회귀 검사. 기존 59개 검사 기록/HTML 첨부는 역사. [최신 HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-integration.html) · [UX-09 검수 기록](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/62bb20ae4323c9bfe8be2fe389b913989e166987/docs/uiux-lab/UX-09-PROTOTYPE-VERIFICATION.md). 제품 검증/시각 승인 아님. 기존 본문과 고정 링크는 해당 작성 시점 이력.

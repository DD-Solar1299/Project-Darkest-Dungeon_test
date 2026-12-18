# MP-06 — V1~V6 UI/UX 통합 설계 v0.1
2026-12-07 KST | LOGICAL_DESIGN_REVIEW_COMPLETE / PHYSICAL_ROUTE_VISUAL_BINDING_VERIFY_OPEN

## 1. 권위 및 범위
- [MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [PLAN-05-10 최종 승인](https://app.notion.com/p/42dc68f5db4c813eac68e15fe0ab83a3), [PLAN-05](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c), [PLAN-04-06 Navigation](https://app.notion.com/p/42cc68f5db4c8135a13bdb214eefc8a8).
- [V2 MENU](https://app.notion.com/p/42dc68f5db4c81ffad86d1ac9de85584), [V3 NAV](https://app.notion.com/p/42ec68f5db4c8129ae7bdd2addd4d5ce), [CR-V2-RES-001](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), [V4 NAV](https://app.notion.com/p/42ec68f5db4c81d19dc1ea1d6baad862), [V5](https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b), [V6](https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154).
- [MP-05 통합 서비스](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7a92286a7fcc3128ad2d4e817eb0037ced0e9788/docs/architecture/MP-05-INTEGRATED-SERVICE-ARCHITECTURE_v0.1.md), [UI 계약·메뉴·컴포넌트·서비스 매핑 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/219366f354bfa6d20c5d85db70c099f13b30a1cb/docs/architecture/MP-06-UI-CONTRACT-MAP_v0.1.json) — blob 7d720eb75ad7b2a45903fd4a915f6648ad01e18d. PLAN05-02~09 60행 원문, V3 고정 menu.tree_review, G13 원래 49×16 표 및 MP05 계약 입력 고정.
- 기존 PLAN05 10/10 COMPLETE/APPROVED는 설계만. 하위 컴포넌트 후보와 실제 visual/Qt/Route/DI/제품 시험 구분. 신규 정식 ID, 메뉴 범위, 모듈, API 및 호출 승인 없음. 이번 UI는 논리 설계이며 Figma 또는 코드 직접 수정 아님.

## 2. Information Architecture / Menu
| 대분류 | V1 | V2 현행 | V3 현행 |
| --- | --- | --- | --- |
| 데이터 파일 | 6 | 6 | 6 |
| 즐겨찾기 | 독립 화면 | 독립 화면 | 독립 화면 |
| 영웅 | 6 | 6 | 6 |
| 몬스터 | 6 | 6 | 6 |
| 골동품 | 5 | 5 | 5 |
| 던전 | 6 | 6 | 6 |
| 마을 | 6 | 6 | 6 |
| 도감 | 12 | 9 | 9 |
| 도구 | 4 | 6 | 7 |
| 분석 및 연구 | — | — | 7 |
| 합계 | 9/51 | 9/50 | 10/58 |

즐겨찾기는 대분류 독립 화면, 소분류 합계에서 제외. V1 몬스터/골동품/던전/마을/대분류 도감은 sidebar only(영웅 도감과 구분); 구현된 상세 route로 가장하지 않음. Home/Settings/팝업/탭을 소분류 합계에 포함하지 않음. 159개는 세 버전 menu item occurrence 합계이지 고유 화면 수 아님. V2 9/49, V3 10/57 동결본 및 V3 NAV-AC03 원문 보존; CR overlay만 현행 수 반영, AC 상세 변경은 해당 Plan. 도구 Resource Manager 마지막 추가. 실제 V1 route registry/구현체를 이번에 직접 확인하지 않았으므로 design_key는 임시 비교 키이고 실제 영속 Route ID가 아니다.
### V1 메뉴 순서
| 대분류 | 소분류 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 · 질병 · 장신구 · 스킬 · 버프 / 디버프 · 효과 · 영웅의 기상 / 절망 · 아이템 · 나레이션 · 일지 · 사운드 / 영상 · 설정 |
| 도구 | 번역 도구 · 모드 관리 · 모드 생성 · 내보내기 |

### V2 메뉴 순서
| 대분류 | 소분류 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 / 질병 · 버프 / 디버프 · 장신구 · 아이템 / 자원 · 효과 / 효과검색기 · 영웅의 기상 / 절망 · 일지 · 원본 데이터 조회 · 설정 |
| 도구 | 번역 도구 · 모드 관리 · 모드 생성 · 내보내기 · 리포트 · 리소스 관리자 |

### V3 메뉴 순서
| 대분류 | 소분류 |
| --- | --- |
| 데이터 파일 | 기본 게임 · 로컬 모드 · Steam Workshop Mods · 사용자 커스텀 모드 · Workspace Copy · 모드 내보내기 |
| 즐겨찾기 | 독립 화면 |
| 영웅 | 영웅 목록 · 영웅 뷰어 · 영웅 구성 · 영웅 도감 · 영웅 스킨 · 영웅 설정 |
| 몬스터 | 몬스터 목록 · 몬스터 뷰어 · 몬스터 구성 · 몬스터 도감 · 몬스터 스킨 · 몬스터 설정 |
| 골동품 | 골동품 목록 · 골동품 뷰어 · 골동품 도감 · 골동품 스킨 · 골동품 설정 |
| 던전 | 던전 목록 · 던전 뷰어 · 던전 구성 · 던전 도감 · 던전 스킨 · 던전 설정 |
| 마을 | 마을 모습 · 마을 뷰어 · 마을 구성 · 마을 도감 · 마을 스킨 · 마을 설정 |
| 도감 | 기벽 / 질병 · 버프 / 디버프 · 장신구 · 아이템 / 자원 · 효과 / 효과검색기 · 영웅의 기상 / 절망 · 일지 · 원본 데이터 조회 · 설정 |
| 분석 및 연구 | 모드 분석기 · 데이터 관계 탐색기 · 게임 시스템 탐색기 · 모딩 기법 도감 · 전투 시뮬레이션 · 밸런스 분석 · 성능 분석 및 최적화 |
| 도구 | 번역 도구 · 모드 관리 · 모드 생성 · 일괄 조정 및 자동화 · 내보내기 · 리포트 · 리소스 관리자 |

V2/V3 도감 9개: 원본 데이터 조회 내부 11영역(미분류 데이터, 능력치, 스킬, 상태, 보상 테이블, 대사, 나레이션, 사운드, 영상, 시각효과, 게임규칙), 상세 7+원본 11+설정 1=19 기능 항목. 상위 메뉴 9개와 구분. V3 분석 및 연구 7개, BAA 독립 도구 1개, PH는 리포트 내부, AL은 번역 도구, AMM은 모드 관리. V4 CL-V4-06 A안: 도구 > 모드 생성 내부 창작, 기존 분석/전문 설정/번역 연결. B안 독립 창작 메뉴 미채택. V5 CL-V5-06 A안 기존 도구/연구/모드 생성 우선, V6 CL-V6-06 A안 기존 도구/연구/설정·상태·감사 우선. V4~V6 Resource Manager 계승, 실제 총수/route/탭명 미승인. 10/58 유지 가능성은 방향이지 확정 수 아님.

## 3. AppShell / Responsive / Design System
```
AppShell (P01)
 Toolbar: Logo | CurrentMenu | GlobalSearch | UI Language | Favorite | Settings | Exit
 Body: Sidebar (scroll / hover / pin / collapse) | MainContent (P02 route stack)
 StatusBar: Version | Data Sources | Path | Records | Workspace | Error | Back
 OverlayHost: Search popup / Tooltip / Dialog / Task progress
 P03 Runtime display (supported preview only)
```
기존 [Figma AppShell 28:48](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=28-48), [1920](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=28-51), [1280](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=28-117), [800](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=28-183), [Sidebar variants](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=34-227), [Skull](https://www.figma.com/design/ZMnAMWuxq06w94vChiywFI/?node-id=37-168) 기록 재사용. 신규 Figma 조회/렌더/수정 없음. 검토 프레임 1920×1080/1280×800/800×600, Toolbar56/Status36/Sidebar240·56/1000px breakpoint, Noto Sans KR 20/16/14/12 논리px, hover 200/150ms 후보. 시각 수치/색상 실제 제품 확정 아님. Window resize≠UI scale(80~150%)≠Windows DPI; dark 기본/light/system 정책 유지. semantic tokens→theme→primitive→composite→screen. 키보드 포커스/이름, 색상 외 상태 label/icon, 스크롤/폭·팝업 경계, IME/접근성 실증 별도.
Sidebar: manualCollapsed OR autoCollapsed; hover 최대1, pinned 그룹 독립, hover leave 시 미고정 접힘, 클릭 고정/해제, Hamburger 상태 보존, collapsed icon-only, Skull 몬스터. 시작 시 pin/hover 초기화(Record Pin과 별개). Back stack 최대100 기존 설계, 내부 탭/팝업 상태와 route history 구분.

## 4. Route / Navigation / 호환
RouteRegistry 기존 논리 필드 route_id, entity_type, capability, support_status, required_context. 확장 후보: stable labelKey, parent/entry kind, introduced version/overlay ref, lifecycle/support reason, context schema/version, legacy aliases (verified only). 실제 ID를 메뉴 문자열/언어/DataID로 만들지 않음. 임시 design_key를 설정/즐겨찾기에 저장 금지.
A09 resolve(RecordRef,capability) 및 back(NavigationContext) 순수 metadata; UI만 화면 이동. NavigationContext exact source/record/workspace/build, query/filter/sort/scroll, index_revision, 필요 tab/selection/analysis ref 후보. stale cursor는 새 조회, 이전 화면 복귀 시 exact ref 재해석; 삭제는 지원 목록 및 안내, 모호/미지원은 현재 문맥 보존, 임의 다른 출처 연결 금지. 일반 이동은 dirty 보존, 프로젝트 닫기/전환/앱 종료는 저장/폐기/취소. P03 재생 해제는 화면 lifecycle, worker 취소와 별도. V1 도감 강제 이동 금지; V2 소유권 근거로 전문 설정/공용 도감 설정 연결, 공용 Loot 전용 편집기 미승인.
V1→V2 기벽·질병 통합, 스킬/나레이션/사운드·영상 등 원본 조회 내부로 이동한 항목은 의미 대응 검토 후보. 실제 legacy route string/alias 및 기존 bookmark mapping은 코드 확인 후 확정, 미해결 참조 보존. CL06 사용자 확인→백업→복사본 변환→검증→활성화, 실패 이전 정상본. FAV-004 번호 공백 유지. 메뉴 검색과 데이터 검색은 A09 metadata+A05 UI projection 후보, 새 서비스 간 호출 금지.

## 5. 공통 Component / 화면 템플릿
PLAN05-02~09 60개 기존 행/60개 고유 후보 ID 보존(10+9+4+5+7+7+7+11). 원문 행과 출처는 JSON. 일부 과거 행의 A01/A02/A19/A04 직접 표시 문구는 최신 P01/P02 공개 계약 및 MP05 허용표가 우선. 후보 ID/Qt 매핑은 제품 구현 또는 Figma 최종 승인 아님.
| 화면/템플릿 | 구성 |
| --- | --- |
| AppShell/Home | Toolbar/Sidebar/StatusBar, cards/summary/links, state/task/dialog host |
| Data File | SourceSelector, FileTree/List, FileDetail/Raw, coverage, scan control, Workspace/Export handoff |
| Viewer | Search/Sort/Filter, List/Card/Table, Detail, Raw/Related/Localization/Source, Favorite/Pin, supported preview |
| Build/Editor | virtual composition or exact Workspace context, draft/dirty, change preview/validation/approval, owner-specific editor |
| Resource | list/filter/type/support, preview, evidence/relations, compare/handoff, path/rights; P03 supported playback |
| Tool/Report | scope, input/dataset, preview, result/diagnostics, output choice/receipt |
| Analysis | target/revision/conditions, graph/table, evidence, unresolved/partial/stale, virtual result, handoff |
| Creative | plan/member/technique/scene, support classification, review/diff, approved Workspace handoff |
| Research | isolated supported scope/authority, explicit permissions, observed vs mock, audit/stop; default disabled |
| Settings/Favorites | form/patch/apply, path registration via P01, settings revision, list tabs and unresolved refs |

기존 10종 기본: Button, Field/Search, Select/MultiSelect, Tabs/Segment, Check/Radio/Switch, Card, List/Table/Tree, Tooltip/Popover/Dialog, State/Progress, ScrollArea. 공통 Props localized label, accessible name, visible/enabled, permission/support/verification, loading/error, revision. UI 이벤트 사용자 intent만 발생, controller가 Result/TaskEvent 처리. Layout, list delegate, 실제 objectName 및 component variants는 후속 Detail Plan. 사용자 요구 없는 독립 Component 도감 메뉴를 새로 만들지 않음.

## 6. ViewModel / Service Binding
| UI family | caller | 기존 서비스 참조 | ViewModel projection | 보호 |
| --- | --- | --- | --- | --- |
| SHELL | P01 | A01, A02, A05, A09, A10, A11, A19 | shell settings, source/task/diagnostic state, search, route metadata | P02 consumes public frontend projection; no direct A01/A02/A19 |
| SOURCE | P02 | A06, A09, A12, A13, A14, A17 | FileEntry/Page, coverage, SourceRef, raw, workspace/export | P01 owns registration/scan; A06→A04 inventory projection candidate |
| HOME | P02 | A09, A11, A13, A15, A17 | committed registry, first-success history, list, app links | P01 source/build projection; independent calls no aggregate service |
| FAVORITES | P02 | A05, A06, A09, A10 | route/record exact refs, Page, pin/favorite state | unresolved retained; Pin separate |
| VIEWER | P02 | A05, A06, A07, A08, A09, A10, A12 | query/page, exact refs, detail/raw/related/LOC/resource | A07 read for viewing; P03 playback; edit only handoff |
| BUILD | P02 | A06, A09, A11 | virtual BuildRef, stats, app collection | independent A06/A11; no Save/Workspace changes |
| EDITOR | P02 | A06, A07, A08, A09, A12, A13, A14 | ChangePreview, WorkspaceRef, ValidationReport | source read only; owner route; approval |
| RESOURCE | P02 | A06, A08, A09, A12, A13, A14, A17, A07 | resource/compatibility/preview refs, context | P03 playback; specialist editing; new menu V2+, no new engine |
| TRANSLATION | P02 | A07, A09, A11, A13, A14, A17 | LocalizedValue, candidate, approved reference materials | separate UI language, A07/A11 independently; LOC014 excluded V1 |
| MOD_MANAGER | P02 | A09, A11, A15, A14 | mod list, load context, diff, internal plan | external apply gated; A15/A11 independent |
| MOD_CREATION | P02 | A09, A13, A14, A16, A17, A08 | committed composition, merge/split/patch preview | A16→A13; no draft auto-register |
| MOD_EXPORT | P02 | A13, A14, A17, A09 | PackagePlan, ApprovalRef, ExportReceipt | separate destination and approval; no install |
| DOCUMENT | P02 | A06, A18, A09 | DocumentDataset/RenderPlan/Receipt | non-A06 trusted projection unresolved; separate document output |
| SETTINGS | P02 | A09, A11, A07 | settings snapshot, patch, language | P01 registration/diagnostic projections and intents; no P02 A01/A19 |
| REPORT | P02 | A06, A18, A09 | ReportDataset, scope, comparison evidence | V2 logical Report/Save responsibility placement open; manual RO |
| ANALYSIS | P02 | A05, A06, A08, A09, A12, A18 | AnalysisSnapshot, graph, comparison, virtual context | V3 new logical responsibilities; service binding candidate only |
| BATCH | P02 | A09, A13, A14, A15, A16 | target set, dry run, approval, progress | V3 logical BAA; A0~A5; no unattended |
| CREATIVE | P02 | A06, A07, A08, A09, A12, A13, A14, A16, A17, A18 | CreativePlan, technique refs, candidates, review | V4 inside mod creation; physical service placement open |
| RESEARCH | P02 | A09 | isolated capability/support and evidence projections | V5/V6 no actual engine/external binding approval; existing entries first |
19개는 UI 계약 분류 후보이지 새 ViewModel 클래스/서비스 수 아님. P01/P02의 기존 direct allowlist membership 확인, 실제 binding/DI/dispatch는 미검증. P03 재생은 P02→P03→A12 기존 경계; P01/P02 협력은 공개 frontend 상태/intent. P02→A01/A02/A04/A19 직접 금지, P01→A13 직접 금지. AppShell 종료·Drop은 P02 승인된 A13 호출 경계에 intent 전달; A19 오류/로그는 P01 projection, File inventory는 A06→A04의 최소 read projection 후보. A05 A04-only; A06 A07 read-only; A11 자료와 A06/A08/A07/A15 독립 호출, 신뢰된 결과 snapshot 검증 전 임의 UI payload 사용 금지. Home P02→A13 committed registry + A17 최초 성공 이력 + A15 목록 독립 조합, 별도 aggregate service 금지. A18 비-A06 Report/Tool trust gap 및 미래 서비스 물리 위치 MP05 잔여. 
ViewModel 후보 common fields: route/context, query draft/applied, exact selected refs, immutable projection/snapshot, generation/revision, item/total/coverage, loading/empty/partial/error, support/verification/permission, dirty/preview/task/receipt, diagnostics, back/scroll anchors. ViewModel은 표시 및 intent 상태만, 게임 규칙/쓰기/승인 권위 아님. Controller receives intent→scope/capability check via service→async request→generation/revision check→state projection. UI는 Qt main thread, worker via existing task contract; backend Qt 독립. Query debounce 300ms, 최소1글자, IME 완료, 안정 cursor; actual performance 별도. 입력 미지정≠빈 선택, Source first all four/last applied persist, Done commits/cancel retains, Mod Manager independent, Save/Workspace fifth source 아님.

## 7. 상태·지원·작업 경계
READ ONLY / EDITABLE / ANALYSIS(V3) 명시. 화면 전환이나 분석 mode는 쓰기 권한 아님. 독립 상태 축: 데이터 접근/지원, verification, Result(OK/PARTIAL/ERROR/CANCELLED), Task, capability/approval, draft/dirty, revision/stale. Empty 정상과 실패 구분, unknown count≠0. 기존 StatusBar Workspace error>working>dirty>completed>idle 표시 우선 후보, RO 별도. Task queued/running/cancel requested/terminal, commit 이후 취소를 rollback 표시 금지. Confirm dialog는 exact target/revision/plan/validation/destination과 권한, UI 확인 자체로 backend gate 우회 불가. 원본/Save RO, 사용자 자료 저장/Workspace 편집/Mod Export/Document Export/actual apply 별개. V5/V6 실제 엔진/전송/비용/보존/장치 동작은 별도 승인, 연구 화면 자동 활성 금지.
Graph UI는 MP04 node/edge ref, direction/kind/resolution/evidence/condition, visible/hidden/truncated count 및 same snapshot, 표/목록 대체, 실제 실행/인과와 분리.

## 8. Resource Manager / G13
CR-V2-RES-001 사용자 승인 메뉴만 활성 범위. 내부 9개 후보: Graphics, Skin, Animation, Audio, Video, Typography, Game UI, Environment, Localization. 27개 리소스 유형은 후보 목록이며 모든 편집 허용 아님. 기존 전문 스킨/도감 설정/Localization/던전·마을 구성/V4 제작 소유권 유지. A12/P03/A08/A14/A09 및 전문 A07/A13/A17 독립 서비스 계약; 신규 엔진/DB/직접 호출 없음. 지원된 미리보기/참조/형식/출처/호환성 및 편집 후보; 미지원 바이너리, 인코딩, Bank 빌드, 폰트 제작 차단. 실제 9개 분류의 탭/패널 구조, Route, 편집 capability, 27개 지원 매핑은 상세 Plan.
MP01 G13 동결 후보표 49×16=784 셀 원본 유지, Resource Manager 1×16 후보행 추가 → 현행 50×16=800 후보 셀. 추가 행: 검색=COMMON_APPLICABILITY_CANDIDATE; 정렬=REVIEW; 필터=COMMON_APPLICABILITY_CANDIDATE; 목록=COMMON_APPLICABILITY_CANDIDATE; 카드=REVIEW; 상세=COMMON_APPLICABILITY_CANDIDATE; Raw=REVIEW; Related=COMMON_APPLICABILITY_CANDIDATE; Source=COMMON_APPLICABILITY_CANDIDATE; LOC=REVIEW; Pin=REVIEW; Favorite=REVIEW; Compare=CONDITIONAL_VERSION_AND_SUPPORT; 편집진입=SPECIALIST_HANDOFF_ONLY; Validation=CONDITIONAL_SUPPORTED_FORMAT; Export=REVIEW. 승인된 mandatory/optional/NA 판정 아님. G13 OPEN 유지; G14/G15 별도. G13은 독립 즐겨찾기/내부 탭까지 전수 의미 확정으로 해석 금지.

## 9. 추적 / 검증 / 인계
| 검사 | 결과 |
| --- | --- |
| 메뉴 V1/V2/V3 | 9/51, 9/50, 10/58 재계산 일치 |
| 기존 component 후보 | 60행/60 고유 ID |
| UI family | 19 |
| 미등록 UI binding edge | 0 (기존 P01/P02 allowlist만 검사) |
| 메뉴 항목 binding family 누락 | 0 (159 occurrence) |
| V3 NAV 개별 ID 참조 | 16/16 |
| G13 현행 후보 셀 | 800 (승인 아님) |
| 신규 확정 Route ID / 직접 호출 | 0/0 |

V3 NAV 16개 REQ와 26 AC/10 TV 기존 고정 참조 보존; JSON에는 REQ별 AC 참조/설계 대응 영역 기록. V4 NAV4, V5/V6 Clarify 정책은 상위 범위만 연결. 805개 V1 및 507 등록 항목의 전수 UI 의미/AC 확정 아님. 실제 Figma/Qt layout/DPI/IME/keyboard, route registry migration, unsupported/dirty/stale, capability/worker lifecycle, actual viewmodel binding/DI, 제품 시험 NOT_RUN. V2 G13~15, BL-R04/05, IA-15, PH-TV15, V5 G14/V6 D06/D18, P04-I02~08 및 7 위험/RIGHTS OPEN 유지. 기존 시각 상세/야영지 image/일부 Toolbar placeholder 등 미확정. 코드/main/Figma/동결 원문 변경 없음; V1 개발 지속.
MP06 상위 논리 설계 완료, Master Plan Review. 다음 MP07 Workspace 통합 설계: lifecycle, preview/approval/commit/recovery/export, safe path/identity, revision/lock, source protection; MP08 migration, MP09 actual verification.

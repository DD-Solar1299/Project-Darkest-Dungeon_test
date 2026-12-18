# V3 Detail Plan — V2 prerequisite comparison and COM/NAV contract review v0.2
2026-12-07 KST. STRUCTURAL_TRACE_COMPLETE / LOGICAL_CONTRACT_REVIEW_READY / V2_PHYSICAL_CAPABILITY_OPEN / PRODUCT_NOT_RUN.
User directed all 265 requirements trace, V2 predecessor comparison, COM/NAV detailed contract review. This is approval-ready logical/DTO design review, NOT final implemented physical signature or V2 acceptance, not new formal scope. No V1 code/Tasks/main/Figma/automation change. Keep 7 risks/RIGHTS and A01–06, PH-TV15 DEFERRED. No product test.
## 1. Exact trace evidence
[265-row trace](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1b6439409712471a11fcfb8cf6e388023111a4ca/docs/architecture/V3-DETAIL-TRACE-001_v0.1.json) blob 454a262b9f62cf25f54127c93b6bae53a342295a. FIX30 + EXT R002, 265/365/141, 771 unique; master ID set diff 0, 754 historical pointers verified against 10 immutable review blobs, 17 EXT formal IDs. 468 REQ–AC reverse match 0 difference; 508 base role-labelled AC/TV occurrences + 9 EXT role edges, both directions difference 0. Historical metric 539 remains historical; not the same denominator as this explicit 4-role subset; no claimed recalculation of 539. P0/P1/P2 121/135/9, 140 active TV / PH-TV15 deferred. Original AC/TV execution NOT_RUN.
433 predecessor occurrences: 288 V1/V2 pin presence, 95 V2 registered row presence excluding historical disposition, 32 unresolved exact source/group, 18 historical non-equivalence (not the 16 insufficient-original denominator). 97 total V2 register occurrences including historical dispositions; 44 distinct registered IDs / 73 consumer REQ. All 93 registered V2 entries present in G14/G15, all source rows present; not exhaustive V2 canonical functionality. 18 dispositions retained, 82 historic originals/16 insufficient relations untouched. Earlier 754 pointer check first attempted using only id field and found 359 AC false mismatches; corrected schema-aware id/ac/tv lookup and re-ran before saving; zero final mismatch. No equivalent function inferred from ID or group match.
## 2. V2 actual prerequisite contract comparison
All eight named V2 relation-source pages reopened; 259 historical V3 requirements reference these pages; six new EXT use own delta/NAV parent, not a V2 extension grant. Source groups overlap; the row-level exact references remain in trace. Each group is a necessary capability candidate for affected consuming features only, not mandatory dependency for every row, not implemented. Individual V2 evidence/source status in trace reference catalog; complete source semantics and actual capability proof still open.
| V2 source read | V3 rows using source | Approved scope and consuming V3 design | Gate / required proof |
|---|---:|---|---|
| [COM v1.3](https://app.notion.com/p/42cc68f5db4c815781c5e905870ca153) | 39 | common Source/Viewer/Relation/Compare, CL02/03 shared/owned edit, manual batch; COM/BAA | exact source/revision, shared capabilities, manual preview/validation, no auto mutation; V2 canonical mapping open |
| [MM v1.0](https://app.notion.com/p/42dc68f5db4c8129b965dce77597db5c) | 37 | list/compare/conflict/order/profile, MM vs MC; MA/AMM | basic static Diff vs actual override, verified profiles/MINT/backup, A05; no auto external application |
| [REL v1.0](https://app.notion.com/p/42cc68f5db4c81cea4b0d9ca3d37e420) | 31 | direct/reverse/cross-mod; evidence, unknown/multiple candidates; DRE/GSE | actual typed record/ref corpus, cycle/coverage, rule semantics not inferred |
| [GATE v1.3](https://app.notion.com/p/42dc68f5db4c813da28dde70bb9a0728) | 40 | CL06 migration, explicit backup and copy; CL04 conditional save; PERF/MTL and other gated areas | physical migration, real formats, benchmark, rights and A01–06; no acceptance from policy |
| [HERO v1.0](https://app.notion.com/p/42dc68f5db4c81dfa0fdc00f22365d32) | 44 | base/Save/virtual Build distinct; no guessed departure reason; CS/BA | V2 monster build and hero data/calc inputs, exact refs, occupancy, verified rules; A06 only save-related |
| [LOC v1.1](https://app.notion.com/p/42dc68f5db4c81b182d4c948dd9ce613) | 26 | R003 Resource Manager > Translation & Fonts; approved rules/tokens/terms/translation review; AL | matched LOC2/roundtrip/game display A04; no own AI API activation or unapproved external transfer |
| [RPT v1.2](https://app.notion.com/p/42dc68f5db4c81f3860cf3be4f00084f) | 26 | 8 report types, manual existing save comparison, challenge conditional; PH | A06 approved read copy, campaign/denominator/time, no automatic snapshots or continuous monitoring |
| [MENU v1.1](https://app.notion.com/p/42dc68f5db4c81ffad86d1ac9de85584) | 16 | current 9/49, resource manager, creator guide, 9 codex groups, raw viewer 11 internal; NAV | actual V2 registry, legacy alias and migration, exact support and V2 AC/TV |
V2 93-register and 43 individual review conditions, NAV19/ERR8 shared candidate from MP09 are not formal complete. V2 Detail Plan and verified capability entry criteria remain OPEN. No runtime test in this work.
## 3. COM physical-contract review against actual V1 code (pinned source read, not run)
| Existing actual type | Reuse decision recommendation | Missing / proposed extension |
|---|---|---|
| [SourceRef/RecordRef/RevisionContext](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/models/identity.py) | reuse existing UUID, typed source, revision; no DataID fallback | analysis exact scope needs explicit mode ALL/SELECTED/EMPTY, excluded source coverage and multiple revisions; rule revision separate, require exact record revision for consuming target |
| [RecordSnapshot/Result](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/contracts/result.py) | reuse raw/parsed/user_changes, related files/evidence, OK/PARTIAL/ERROR/CANCELLED, separate Verification | virtual state separate from immutable real snapshot; L1–L5 independent of Verification; condition/result scope/coverage; no new data store |
| [RequestContext/ChangePreview/ApprovalRef](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/contracts/context.py) | keep authority trusted adapter and approval revision/fingerprint; preview only until A13 | analysis or route context never grants permission; separate validated apply; approved Workspace only A13, A14 validation; explicit Export |
| Research history/profile | separate durable user record, derived cache only invalidated | schema/version/store/serialization/atomic persistence/limits not yet physically approved; migration requires V2 capability |
| Job/visualization | existing task/result/diagnostic contract, dataset/coverage authoritative | actual worker orchestration, measurement budgets, cancellation, graph algorithm caps, cache key and performance goals need Plan/Verify |
Candidate logical models from v0.1 retained: AnalysisScope, AnalysisContext, AnalysisResult, ResearchRecord, AnalysisProfile, AnalysisJob. Prefer existing Evidence over duplicate EvidenceRef. Candidate context contains selected exact refs, selection mode, source/index revision(s), rule revision, virtual inputs, seed if used and coverage; result uses existing Result envelope, data level, verification and source evidence. No frozen class signatures; no new module/service edges, 40/97 unchanged. Scope/identity and role contracts can be accepted as design constraints, physical APIs/persistence require V2 exact evidence and architecture check.
## 4. NAV physical-contract review
[NavigationService](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/contracts/navigation.py) currently groups(), route(route_id), resolve_menu(route_id), resolve_record(ref,capability). [Route/RouteResolution](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/models/navigation.py) READY/PENDING/DEFERRED and reason, exact target ref. [RouteRegistry](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/backend/services/common/navigation.py) source only supports V1 hero record routes when enabled, deferred groups monster/curio/dungeon/hamlet/codex; no V2 actual registry, no V3 actual routes. [NavigationContext](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/contracts/context.py) origin_route/selected_ref/query/filters/sort/scroll/workspace_ref/build_ref; missing explicit view, full revision scope and dirty protocol. [NavigationState](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/frontend/app/navigation_state.py) UI local bounded history; current back skips unsupported route, need preserve explicit unresolved reason in V3 candidate. [FavoriteTarget/Pin/SettingsSnapshot](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a621a34869f6ae471bfc6e6930c069a740aa8ffe/src/dd_viewer/shared/models/preferences.py) route/record identities separate; settings implementation subset, no EXT authority.
Reuse A09 read-only route resolution (no DB/filesystem/authority). P02 orchestrates context and dirty confirmation; receiver validates exact ref and current revision through its allowed contract. Candidate extend context with view mode, selected key/position, expected revision, return token, dirty decision and capability reason only where needed; preserve existing constructor compatibility, no new edge approved. Migration preview/explicit approval/backup→copy→validate→activate; failure preserves old data, unknown mapping retains prior ID. Back restores search/filter/sort/view/scroll/selection; deleted/stale/unsupported returns reason. No auto-save/discard. Existing V1 code references are pinned at a621a34869f6ae471bfc6e6930c069a740aa8ffe; no V1 route rename/implementation. V2 registry not supplied/verified; no invented stable V2/V3 IDs.
### Current menu (10/55; approved NAV A–D)
| Group | Submenus | Count |
|---|---|---:|
| 데이터 파일 | 기본 게임 / 로컬 모드 / Steam Workshop Mods / 사용자 커스텀 모드 / Workspace Copy / 모드 내보내기 | 6 |
| 즐겨찾기 | 독립 화면, 소분류 0 | 0 |
| 영웅 | 영웅 목록 / 영웅 뷰어 / 영웅 구성 / 영웅 도감 / 영웅 스킨 / 영웅 설정 | 6 |
| 몬스터 | 몬스터 목록 / 몬스터 뷰어 / 몬스터 구성 / 몬스터 도감 / 몬스터 스킨 / 몬스터 설정 | 6 |
| 골동품 | 골동품 목록 / 골동품 뷰어 / 골동품 도감 / 골동품 스킨 / 골동품 설정 | 5 |
| 던전 | 던전 목록 / 던전 뷰어 / 던전 구성 / 던전 도감 / 던전 스킨 / 던전 설정 | 6 |
| 마을 | 마을 모습 / 마을 뷰어 / 마을 구성 / 마을 도감 / 마을 스킨 / 마을 설정 | 6 |
| 도감 | 기벽 / 질병 / 버프 / 디버프 / 장신구 / 아이템 / 자원 / 효과 / 효과검색기 / 영웅의 기상 / 절망 / 일지 / 원본 데이터 조회 / 설정 | 9 |
| 분석 및 연구 | 데이터 관계 탐색기 / 게임 시스템 탐색기 / 전투 시뮬레이션 / 밸런스 분석 / 성능 분석 및 최적화 / 리포트 | 6 |
| 도구 | 모드 관리 / 모드 생성 / 일괄 조정 및 자동화 / 내보내기 / 자원 관리자 | 5 |
Current override of old 10/57, 7 research etc. C01: MA remains inside Mod Manager for config/diff/dependency/conflict/compat/update/order and Mod Creator for implementation techniques/unknowns/research; shared engine/summary. MA-002 exact Added/Modified/Removed/Replaced/Referenced/Unchanged/Unknown. C02: MTL primary entry Mod Creator; guide distinct, contextual link. C03: Report moved to Research, PH within Report; Document Export separate. C04: static mod size/duplicates/unused candidates and game PERF015–018 entry in Mod Manager; actual game measurement conditioned, PERF018 P2. C05/06: V3 CS owns combat range/target/execute, hero information/build preserved; imports hero/monster config and occupancy; PROT 0% virtual dummy distinct from actual monster; HP/other details candidates, not approved. NM009 selection only. V2 19 directions + existing hero 5 preserved, no repeated row button; approved C conditional inline/context routes and D codex inheritance; 8 held NAV unchanged. EXT default links ON, external/internal addons/user guides separately OFF; valid+enabled Home only, hidden no space, settings persistence; launch explicit, permission/rights/OS isolation unknown blocks; no add-on execution until H20. Existing help/creator guide unaffected. ERR shared diagnostic state separate from visibility or log deletion. All exact changes in [NAV CR](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f3d3b1420f40ac32bf49cecd9c3b41463d41b173/docs/architecture/INV-V3-CR-NAV-001_R001_Change_Set.json) and [approved NAV matrix](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7636e6f17b83a75ea671eaf2348e8ab83b08eb45/docs/architecture/NAV-MATRIX-001_NM-A06_R002_NM-A07_R001.json).
## 5. Individual existing acceptance contracts: 42/42 review entries (NOT_RUN)
COM 10 use adopted original verification input/expected. NAV 26 candidate fixture inputs/expected with current overlay; EXT 6 existing conditions. No new test IDs or replacement baseline. Exact formal REQ and TV roles in trace. All inputs below are design candidates, not executed fixtures or acceptance.
| Existing AC | REQ refs | Candidate input | Expected/contract | Current overlay |
|---|---|---|---|---|
| V3-COM-AC01 | V3-COM-01 | 동일 Data ID/서로 다른 Source 2개 및 미인식 필드가 있는 레코드 입력 | RecordRef별 원문·정규화·가상값·변경값과 10개 논리 구성요소의 관계를 추적; 누락을 0으로 만들지 않음 | — |
| V3-COM-AC02 | V3-COM-02 | 다중 모드, 빈 선택, 필터 미지정, 실패 출처를 각각 입력 | 선택/제외/오류 범위 및 Revision 유지, 빈 선택을 전체로 해석하지 않음 | — |
| V3-COM-AC03 | V3-COM-03 | 직접·역방향·다단계·교차 모드·순환·미해결 관계 표본 | 각 경로 및 근거를 구분, 순환 종료, 추정 관계로 자동 이동하거나 실제 실행을 단정하지 않음 | — |
| V3-COM-AC04 | V3-COM-04, V3-COM-07 | COM-04: L1~L5 및 별도 검증 상태를 가진 결과; COM-07: 출처/규칙 변경 및 근거 누락 | 04: 수준과 검증 상태 독립 및 L5 실제 게임 일치 과장 금지; 07: 근거/조건/Revision/제한 표시, 변경 시 stale 및 기존 증거 보존 | — |
| V3-COM-AC05 | V3-COM-05, V3-COM-06 | COM-05: 동일 가상 입력·규칙·필요 난수 설정 반복; COM-06: 동일 조건과 상이/누락 조건 비교 | 05: 재현 가능한 범위의 결과 일치 및 가상/실제 분리; 06: 비교 기준 일치 여부 표시, 비교 불가 차이 산출 금지 | — |
| V3-COM-AC06 | V3-COM-08, V3-COM-10 | COM-08: 연구 결과 저장 후 원본 변경/삭제 및 재실행; COM-10: 기본/사용자/모드 프로필 복사·Import/Export와 실패 | 08: 이전 기록 보존 및 재검증 표시; 10: 조건·버전·미해결 참조 보존, 실패 시 이전 정상본 유지 | — |
| V3-COM-AC07 | V3-COM-09 | 그래프/추세/히트맵/흐름/비교/타임라인의 지원 Dataset과 누락값·미확인 관계 | 표시 값·범위·집계가 근거 데이터와 일치하고 누락과 실제 0을 구분; 지원되지 않는 유형 표시 | — |
| V3-COM-AC08 | V3-COM-11 | 8개 연계 대상에 분석 결과 전달, 미지원/오래된 Revision 및 미저장 문맥 포함 | 각 기능에 출처·Revision·조건·근거·검증 상태 전달, 실패 이유 표시, 자동 저장/변경 없음; V4는 자료 참조만 | — |
| V3-COM-AC09 | V3-COM-12 | 수동/일괄/조건부/반복/복합 실행, 승인 전/후, 변경된 Revision, 취소/실패 입력 | 분석은 변경 없이 수행, 실제 쓰기는 미리보기·검증·유효 승인 후 Workspace 경계에서만; stale 거부, 결과/오류 기록; 예약·상주·무인 적용 없음 | — |
| V3-COM-AC10 | V3-COM-13 | 대기·실행·취소·실패·부분 결과 작업과 source Revision 변경, 캐시·영구 기록 표본 | 상태/진행/규모/시간/실패 원인·완료 범위 표시, 캐시만 무효화, 영구 기록/정상본 보존; 미측정과 0 구분 | — |
| V3-NAV-AC01 | V3-NAV-001 | V1/V2 saved route registry and version; unknown/renamed route | stable stored IDs unchanged; explicit migration only; unresolved no auto-remap | — |
| V3-NAV-AC02 | V3-NAV-001, V3-NAV-013 | old menu and favorites, missing/ambiguous destination; preview/backup/restore | supported destination only; ambiguous preserved; no destructive migration | — |
| V3-NAV-AC03 | V3-NAV-002, V3-NAV-003 | current approved menu tree 10/55, old 10/57 as historical | 10 major/55 minor; all approved labels and order; no old independent MA/MTL | V3 10/55 replaces historical 10/57 |
| V3-NAV-AC04 | V3-NAV-002 | research 6 exact names; MA/MTL not independent | DRE,GSE,CS,BA,PERF,Report only; PH within Report | six research submenus replace historical seven |
| V3-NAV-AC05 | V3-NAV-003 | tools 5; Report→research, AL→Resource Manager, MA/MTL retained through owners | 5 tools; full retained behavior and correct owner; no duplicate engine | five tools, current NAV R001 and V2 RES R003 |
| V3-NAV-AC06 | V3-NAV-004 | one menu with internal tabs/sections; count only submenus | no extra sidebar count; internal state separate from persistent route | — |
| V3-NAV-AC07 | V3-NAV-004 | hover, click pin, scrolling, responsive/manual collapse | existing V1 behavior preserved; no unintended route mutation | — |
| V3-NAV-AC08 | V3-NAV-005 | same shared search/filter/sort on 2 supported screens; selected scope | same service/contract, scope and supported states; no duplicate backend | — |
| V3-NAV-AC09 | V3-NAV-005 | same list/detail/state and unsupported/partial inputs | same provenance and states; no unknown-as-zero | — |
| V3-NAV-AC10 | V3-NAV-006 | role matrix: read/analysis/edit/validation; common/shared definition ownership | owner explicit; no direct writes or cross-responsibility bypass | — |
| V3-NAV-AC11 | V3-NAV-007 | MA in MM/MC, MTL/guide and PERF/AMM overlapping entry points | common engine reused; guide and MTL remain distinct purposes; no duplicate storage | — |
| V3-NAV-AC12 | V3-NAV-008 | same DataID, 2 sources; exact Related Data link; NM009 hero→CS selection only | exact selection transfer; NM009 loads selection only, no run/save | — |
| V3-NAV-AC13 | V3-NAV-008 | missing/deleted/unsupported/ambiguous target; no guessed ref | reason and unresolved ref retained; no fallback to other source | — |
| V3-NAV-AC14 | V3-NAV-009 | selected exact SourceRef/RecordRef/Workspace and revision, NM009 | preserve exact refs and revisions; destination rechecks; no implicit write | — |
| V3-NAV-AC15 | V3-NAV-009 | search/filter/sort/view/scroll/selection before navigation/back | restore all six context fields; invalid selection is explicit | — |
| V3-NAV-AC16 | V3-NAV-009 | dirty draft and cancel, stale revision, no auto-save/discard | cancel leaves origin/draft intact; commit only separate approved workflow | — |
| V3-NAV-AC17 | V3-NAV-010 | analysis result ref and full condition/revision/evidence/verification, valid vs unsupported receiver | exact ref, condition and evidence retained; no auto-apply | — |
| V3-NAV-AC18 | V3-NAV-010 | source or rules revision changes while result retained | stale/revalidation marker; historical result retained | — |
| V3-NAV-AC19 | V3-NAV-011 | original read, virtual analysis, authorized workspace edit; state labels | mode labels distinguish analysis from edit permission | — |
| V3-NAV-AC20 | V3-NAV-011 | navigation to editable screen, no approval/capability; deny write | deny write without valid approval; no inferred authority | — |
| V3-NAV-AC21 | V3-NAV-012 | queued/running/partial/complete/failed/cancelled, same job state in UI | status/result/verification distinct; partial and warning separate | — |
| V3-NAV-AC22 | V3-NAV-013 | legacy exact menu route/favorites/pins/settings; backup/copy/validation/activation | old identifiers and data retained; failure old good state; no auto conversion before approval | — |
| V3-NAV-AC23 | V3-NAV-013 | orphan favorites and pins; source deleted/stale; preserve unresolved | no delete/remap by label; unresolved list | — |
| V3-NAV-AC24 | V3-NAV-014 | unsupported, unknown, unverified, permission denied; reason separate | explain unsupported/unverified/denied; no new authority | — |
| V3-NAV-AC25 | V3-NAV-015 | V1 9/51, V2 9/49, V3 10/55; extension sections not new menus | correct version matrix; EXT visibility not independent sidebar | — |
| V3-NAV-AC26 | V3-NAV-016 | current trace with 35 COM/NAV REQ, 42 AC, 15 NAV TV; duplicate/missing IDs | trace exact existing IDs; no new duplicate formal IDs | — |
| V3-NAV-AC27 | V3-NAV-017 | register/edit/delete/group/order/toggle 4 types; restart | 등록/수정/삭제/분류/정렬/개별 표시 및 활성화 저장 | — |
| V3-NAV-AC28 | V3-NAV-018 | fresh config; empty/valid/invalid/hidden entries; link on, others off | 초기 상태 확인; 유효 등록 및 활성화 모두 충족 시 선택 섹션 표시; 숨김 시 공간 미점유 | — |
| V3-NAV-AC29 | V3-NAV-019 | invalid executable/permission/explicit click, launch failure; no launch on registration | 유효 경로 및 사용자 명시 실행; 실패 안내; 자동 실행 없음 | — |
| V3-NAV-AC30 | V3-NAV-020 | incompatible manifest, unknown trust, denied permission, path escape, isolated process | 호환성/권한 확인 실패 시 실행 차단; 원본 직접 변경 금지 | — |
| V3-NAV-AC31 | V3-NAV-021 | valid web/local guide and invalid target; basic help and creator guide | 유효한 대상만 표시; 기존 기본 도움말/제작자 가이드 영향 없음 | — |
| V3-NAV-AC32 | V3-NAV-022 | disable/re-enable/restart; order, hidden and config persisted | 재활성화 및 재시작 후 등록값/순서/숨김 복원 | — |
### NAV existing TV15 scope (NOT_RUN)
| TV | active/direct AC | conditional/context/deferred | Current criterion |
|---|---|---|---|
| V3-NAV-TV01 | V3-NAV-AC01, V3-NAV-AC02 | V3-NAV-AC13 | existing formal scope retained |
| V3-NAV-TV02 | V3-NAV-AC03, V3-NAV-AC04, V3-NAV-AC05, V3-NAV-AC06 | — | 10/55, six research/five tools and internal menu distinction |
| V3-NAV-TV03 | V3-NAV-AC07 | — | existing formal scope retained |
| V3-NAV-TV04 | V3-NAV-AC12, V3-NAV-AC13, V3-NAV-AC14, V3-NAV-AC15, V3-NAV-AC17 | — | exact context/NM009; Back 6 states |
| V3-NAV-TV05 | V3-NAV-AC18 | — | existing formal scope retained |
| V3-NAV-TV06 | V3-NAV-AC16, V3-NAV-AC19, V3-NAV-AC20 | — | dirty protection and nonexecution |
| V3-NAV-TV07 | V3-NAV-AC08, V3-NAV-AC09, V3-NAV-AC10, V3-NAV-AC11 | — | existing formal scope retained |
| V3-NAV-TV08 | V3-NAV-AC22, V3-NAV-AC23 | — | existing formal scope retained |
| V3-NAV-TV09 | V3-NAV-AC21, V3-NAV-AC24 | — | existing formal scope retained |
| V3-NAV-TV10 | V3-NAV-AC25, V3-NAV-AC26 | — | existing formal scope retained |
| V3-NAV-TV11 | V3-NAV-AC27, V3-NAV-AC28, V3-NAV-AC31 | — | existing formal scope retained |
| V3-NAV-TV12 | V3-NAV-AC29 | — | existing formal scope retained |
| V3-NAV-TV13 | V3-NAV-AC30 | — | internal add-on permission/isolation fail closed |
| V3-NAV-TV14 | V3-NAV-AC27, V3-NAV-AC32 | — | existing formal scope retained |
| V3-NAV-TV15 | V3-NAV-AC28, V3-NAV-AC31 | — | 10/55 and help/creator guide regression |
COM no standalone TV; inherited parent gates, not 0 tests required. All 35 REQ and 42 AC/15 TV trace, no new IDs.
## 6. Review disposition / remaining blockers
- V3 full STRUCTURAL trace complete. V2 93 current register and 433 reference occurrences classified; eight named source group policies compared. V2 actual capability, semantic leaf crosswalk incl 32 unresolved and historical exceptions remain OPEN. Do not stop independent design or create synthetic dependency just because historical reference missing; block affected execution where capability unverified.
- COM/NAV logical responsibility and candidate DTO/fixture contracts ready for user review; no finalized physical API/schema/route registry or UAT. No actual source code changes, tests or main merge. A01–06 and 7 risks/RIGHTS keep existing status. H18–21 continue, PH-TV15 stays deferred.
- Next: user review of COM/NAV logical contract; independent MA/DRE/GSE/MTL detail design using confirmed scope and exact ID trace; V2 necessary capability and physical contract reconciliation in parallel, not implementation authorization.

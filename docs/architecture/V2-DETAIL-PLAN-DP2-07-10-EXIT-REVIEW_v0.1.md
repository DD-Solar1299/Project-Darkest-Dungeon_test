# V2 Detail Plan — DP2-07~10 통합 검토 및 종료 판단 v0.1
2026-12-07 KST | DETAIL_DRAFT_REVIEW_COMPLETE_IN_REGISTERED_SCOPE / CANONICAL_TRACE_PARTIAL / PHYSICAL_AND_TECHNICAL_VERIFY_OPEN / TASKS_NOT_AUTHORIZED.
사용자 지시: V2 DP2-07~10 상세 Plan 마무리. 기존 기준선과 변경 이력 보존. 별도 대화의 DP2-07이 본 검토 작성 중 완료됨. 해당 공식 DP2-07 [상세 계약](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d8a5ac9a7b3f417f9cab4fb61ae80c2224b8bad9/docs/architecture/DP2-07-RESOURCE-MOD-LOC-DETAIL-CONTRACT_v0.1.json) blob 0c568aafa85efc0a58b3918dd5f3a48e2f3c6d48 및 [상세 설계](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2e37290da6deeb12c389259f094f1cd4d5d1003e/docs/architecture/DP2-07-RESOURCE-MOD-MANAGEMENT-CREATION-DESIGN_v0.1.md)를 우선한다. 본 [DP2-07~08 보완 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d57aa45d453629dcaf34ce76ba8cd513ab76f863/docs/architecture/DP2-07-08-TOOLS-REPORT-DETAIL-REVIEW_v0.1.json) 및 [보완 설계](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/30f9e0c2d1a74a9b6a27c53f9866c7b147eb94d0/docs/architecture/DP2-07-08-TOOLS-REPORT-DETAIL-REVIEW_v0.1.md)는 Workspace Copy/모드 내보내기 연결 및 Report·문서 출력 상세와 통합 검토 증거. 중복 3화면×16=48 분류 일치, 합산하지 않음. 기존 DP2-07 세부 탭/수락 후보 원문 우선, 별도 산출물 교체하지 않음.
[DP2-09~10 전수 등록부](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d5433acc51395fb1c47ba3016b778874675ab6a9/docs/architecture/DP2-09-10-SERVICE-GATE-AND-EXIT-REGISTER_v0.1.json) blob 5532f2ca50061d1d8f16c4bcc20e7dccc73eb400. 고정 원본 12개 일치 및 후속 공식 DP2-07 1개 추가 대조. 이 검토는 물리 코드·실제 제품 수락 또는 전체 사용자 승인 아님.

## DP2-07 — 자원 관리자·모드 관리·모드 생성
공식 DP2-07 3화면/48셀, 자원6 기능군, 관리8/생성11 내부 탭, 기존 요구사항 원문/제목 67(LOC27/MB20/MOD5/ADV4/MINT11), AC-MB20 원문, G01~04/가이드9분류, 시나리오77 후보(중복 가능), 신규 ID/실제 시험0. 본 보완의 Workspace/게임 Export 2화면×16=32 별도 연결하여 DP2-07 통합 화면 5개/80셀. 자원 준비와 공용 정의/전문 편집/문자열의 책임 유지. 모드 생성 committed registry, Scene Composer 및 가이드; A17 최종 명시 게임 Export, A18 문서 별도. R003~005 최신 정책·MEDIA R002/CL06, LOC014 보류. 기존 LOC1~4 v1.0 개별 원문 및 5~27 v1.1 표의 27개 원문 행을 종료 등록부에 모두 기록. 본 보완 초안의 초기 23개 표+4개 그룹 참조를 보강했으며 원문 우선순위를 추정하지 않음. 실제 지원/형식/외부 매니저 인터페이스/권리 검증은 별도.

## DP2-08 — Report·문서 출력·Save
2화면/32셀 기존 분류 보존. 26 RPT +14 EXP-CUR =40 DP2-02 등록 행을 원문 그대로 연결. RPT25 그룹 조건 상세 후보 + RPT17 기존 무번호 개별 조건, EXP14 조건 설계 후보. 문서에 포함한 6개 전용 템플릿/4 형식/8 Report 용도/4 콘텐츠 프리셋을 각각 구분한다. 
| 전용 템플릿 | 페이지형 기본 | 구성 | 근거/제약 |
| --- | --- | --- | --- |
| 영웅 | 3 | 기본정보·능력치/저항; 전투/야영 스킬; 장비/장신구/구성/특수 | 레벨·Build·스킨·Source/Revision; 원본/가상/Save 분리 |
| 몬스터 | 2 | 기본정보·능력치/저항/스킬; AI/출현/특수/보상 | 난이도 그룹/점유·실제 AI·보상 근거, 보스 자동 확장 |
| 골동품 | 2카드/페이지 | 기존 EXP-CUR-001~014; 지역 제목/번호·상호작용·결과·언어/상태 | 긴 카드 자동 분할, 기존 PPTX 예시 근거; 다른 영역 강제 금지 |
| 던전 | 3 | 구조/해금; 출현/Encounter; 퀘스트/보스/보상 | 고정 구조/생성 규칙 분리, 미검증 확률 표시 |
| 마을 | 3 | 배치; 강화/비용; District/Estate/Event/보상 | 개별 건물/시설, Save 현재와 기본 정의 분리 |
| 도감 | 가변 | 19 기능의 유형별 카드·표·본문·관계·배치 | 공용 정의/지원 상태/원본 경로, 인벤토리/공용 이미지 변경 이력 |
ReportDataset immutable snapshot, same denominator/unit/evidence across UI and renderer; A18 only existing A06/I10 path, non-A06 tool projection trust boundary pending. Save A06 실제 read/decode 미검증. 2개 이상 사용자 보유 Save 비교만, challenge conditional V2; no auto snapshot/continuous monitor. 문서 출력 오류와 게임 패키지 EXPORT_BLOCK 독립. PPTX/XLSX/DOCX/TXT만, PDF/CSV/MD 미채택. 실제 템플릿 파일·렌더러·페이지 분할/한글/이미지 검증 별도.

## DP2-09 — 서비스/DTO/권한 및 기술 검증 계약
20 서비스 + 기존 RuntimeAdapter, 15 DTO와 12 권한 정책 그룹 원문 유지. 실제 메서드명/저장 schema, owner 및 dispatch를 새로 확정하지 않는다. 
| 계약 영역 | 입력 | 출력 | 기존 책임 및 관계 | 실패 검수 | Gate |
| --- | --- | --- | --- | --- | --- |
| 공통 탐색·검색 및 49 화면 | registered Source scope, Query, selected refs, independent UI language | read-only stable Page/index revision, exact detail, local path/status, selection | A01/A02/A04/A05/A06/A09, P01/P02; A05→A04 only active | empty vs unknown, same DataID multiple sources, stale cursor, parser partial, no direct filesystem/index UI | IDENTITY, real parser support, search/IME/keyboard |
| 도메인 Viewer·도감 | RecordRef, typed query, source and revision, confirmed relation evidence | typed projections / reference evidence / known raw values / support status | A06→A04/A07(RO)/A08/A12/D03; A08→I05/D02 | no guessed relation/role/range/loot probability, retain unknown and exact owner | actual parser/field/rule/asset evidence, V1 inherited regression |
| 공용/전문 편집 및 자원 | exact WorkspaceRef, record/file, supported field/schema, ChangePreview/ApprovalRef | committed receipt or distinct recovery draft, validation report, index pending if postcommit failure | P02→A13; A13→I08/A14/A04; A12 RO; P03 runtime separate; A07→A13 only approved edit | unsupported binary edit, unsafe write, stale or replay, missing authority, source hash unchanged; no A12 direct writer | A01 Windows safe write, actual typed support, rights |
| Localization/AI | exact Source/ID/Hash/occurrence/language/revision, approved rules/selected data, job/fingerprint | read-only candidate or validated preview, explicit approved change receipt; separate format output | A07→I05/I06/A13; I13 authorized subset; no A07→A11 or autonomous approval | protected token/hash/ID, fallback not actual value, conflicting approval, stale result/mismatched job, unauthorized data transfer; LOC014 deferred | A04 actual matched XML/LOC2, A01, rights, actual MCP capability |
| 모드 관리·생성 | exact source/snapshot and internal plan, committed WorkspaceRefs, conflict/merge decisions; external target only verified | comparison/order plan, new workspace merge/split or result, validation report; external apply/readback separate | A15→A04/A08; P02 passes immutable result to A16; A16→A13/A14/A08, no direct A15→A16 | no auto external apply/optimization; no dirty registration; unverified load result remains unknown; backup/rollback fail closed | A05 actual manager/load/package, A01 and rights; external interface owner physical OPEN |
| Report/Save | immutable viewer/tool snapshot or user-provided Save fingerprint, scope, conditions and coverage | ReportDataset candidate, comparable/unknown metrics, challenge evidence and verified condition only | A06/A08/A14 existing projections; A18 export consumes validated dataset; Report/Save physical owner and non-A06 trust boundary unresolved | no direct UI file reader; no direct A18→A15/A16/A07/A11; missing not zero; no background Save; incompatible comparison no delta | A06 actual Save; validate DTO provenance/producer path before activation; not new module approval |
| 문서·게임 출력 | document projection + template + output scope/approval OR committed Workspace + final validation + explicit export destination | separate DocumentReceipt or ExportReceipt; format reopen/manifest/previous normal result | A18→A06/I10 only existing; A17→A14/I08/I09, no A17→A13 | document can explain game EXPORT_BLOCK, never bypass final game validation; no auto install/overwrite; failure protects prior output | format renderer, A01 output safety, A05 package, rights |
| NAV/ERR/Migration/MCP | exact trusted context, capability, revision, old schema/route and user-approved migration or operation | route/back state; same diagnostic state, new validated copy only, permission-bound result | A09 no direct dependency; A19→I12; A11→I11; I13 allowed subset; no I13→A09/A10/A11 | no dirty auto-save/discard, no log delete as resolved, no scope escalation, old normal preserved, unresolved refs not deleted | H15/H16, actual route IDs/schema, error dedup and recheck, MCP tests |
| 서비스 | 논리 작업 | DTO | 보호 |
| --- | --- | --- | --- |
| A01 SourceService | logical candidates: discover/register/validate/list/unregister | SourceRef, RevisionContext, Result | registration settings only; caller submits RefreshSource explicitly |
| A02 ScannerService | logical candidates: scan/rescan | TaskRef, ScanReport | registered RO scope; no index publish |
| A03 ParserService | logical candidates: parse | FileRef, ParseResult | internal read; I03 only |
| A04 IndexService | logical candidates: refresh/get/resolve/query | RecordRef, Resolution, Query, Page, IndexSnapshot | derived index publish only |
| A05 SearchService | logical candidates: search/suggest | Query, Page<SearchHit> | actual A04-only; history A11 separately via UI |
| A06 ViewerService | logical candidates: list/detail and supported typed projections | RecordRef, Query, Page, typed projection | RO; A07 read-only; existing Hero wrapper compatibility |
| A07 LocalizationService | logical candidates: resolve/getLocalization/preview_changes | LocalizedValue, TranslationCandidate, ChangePreview | read I05/I06; edit preview via A13, no independent writes |
| A08 RelationService | logical candidates: getRelations | RecordRef, Page<RelationRef> | I05/D02 read; reverse same edge; graph expansion candidate |
| A09 NavigationService | logical candidates: resolve supported route / return context | NavigationContext, capability / route result | no save/discard on navigation; UI performs route |
| A10 FavoriteService / Pin | logical candidates: list/toggle/pin/unpin | RecordRef, preference result | app preferences, no original modifications |
| A11 SettingsService | logical candidates: get/validate/apply settings and approved collections | settings revision, BuildRef, registered relation / reference collection, internal mod plan | approved app-owned data only; D08-A/HB-U03/HD-U01/U02; no MCP exposure |
| A12 ResourceService | logical candidates: resolve/getSpineResources | FileRef, ResourceRef, ResourceSet | RO metadata; P03 plays/disposes |
| A13 WorkspaceService | logical candidates: preview/apply/save/list committed/restore | WorkspaceRef, ChangePreview, ApprovalRef, receipt | sole game-data edit; I08 committed authority; draft excluded |
| A14 ValidationService | logical candidates: validate | exact snapshot, ValidationReport | rules and evidence; no implicit approval; I08 read |
| A15 ModManagementService | logical candidates: compare/list/conflict/order plan | SourceRef, comparison / load context | internal plan vs game actual; approved external apply separate; no A16 direct call |
| A16 ModCreationService | logical candidates: list_workspaces/get_composition/preview_merge/preview_split/stage | committed WorkspaceRef, composition, plan | A13 committed registry; approved staging through A13; ModBuilder alias |
| A17 ModExportService | logical candidates: preview/export | PackagePlan, ApprovalRef, ExportReceipt | A14/I08/I09; explicit destination; no install; no A13 call |
| A18 DocumentExportService | logical candidates: preview/export | DocumentDataset, RenderPlan, DocumentReceipt | A06/I10; non-A06 projection trust open; no direct A15/A16/A07/A11 |
| A19 DiagnosticsService | logical candidates: list_errors/log | ErrorInfo, Result | I12 redacted diagnostics; no secret/absolute path |
| I13 MCP Adapter | logical candidates: list_tools/invoke | RequestContext, Result, TaskRef | OFF default; subset of implemented authorized capabilities; no arbitrary files/settings |
| 기존 기술 | 현행 보존 판정 | 종료 증거 | 차단 범위 |
| --- | --- | --- | --- |
| A01 | DEFERRED | isolated authorized Windows copy, handle/ACL/reparse/TOCTOU/locks, failure before/after commit, restore and original hashes | real Workspace mutation/physical output safety only; safe preview remains |
| A02 | COMPLETE_WITH_LIMITATIONS; resource PARTIAL | existing 23 lifecycle observations; long workload and bounded memory/handles/VRAM, clean process exit, DPI/IME/keyboard/exception observations | long-session/UI acceptance not whole viewer read |
| A03 | PARTIAL_STATIC; visual UNVERIFIED | authorized exact 2.1.x body/FX/atlas/page/mesh/slot and render/release; static bounds separate from visual | actual runtime/FX compatible editing, no static pass elevation |
| A04 | BLOCKED_MATCHED_SAMPLE_INTAKE | same source/build/pipeline XML + en/ko LOC2, exact IDs/Hash/occurrence/flags, read compare before compiler separate approval; roundtrip and game display | actual conversions/output/blue code fix claims |
| A05 | PARTIAL_OBSERVED_ONLY | same build isolated profile/copy, five comparison groups and four package stages, exact modfiles/metadata/reference, approved external apply+readback/rollback, actual game recognition | actual external settings/load winners and package output |
| A06 | SYNTHETIC_ONLY_ACTUAL_NOT_RUN | authorized chosen isolated Save slot, manifest/independent SHA, no concurrent writes, actual identity/decode/roster/record coverage, original before/after hashes | real Save/Report/challenge, independent static reports allowed |
| RIGHTS | OPEN | version/license/transitive obligations/asset use+distribution, actual rights and compatibility, DEC-DIST approval | affected external execution/reuse/distribution |
A01~06 독립 작업 기존 결과/한계 보존. 기술 7위험(IDENTITY/WRITE/RUNTIME/LOC2/SAVE/LOADORDER/PACKAGE) + RIGHTS OPEN. 11 synthetic 시험 후보 및 기존 MP05/MP07 흐름 18개 허용 호출 확인. 실제 제품 시험0; 본 검토가 외부 기술 결과를 해제하지 않음. H15/16 actual migration/Route/Back/error key; H17 resource/Report/render; H13 UI/UAT and H06 AST/DI/dispatch remain open.

## DP2-10 — 전체 통합 검수
| 검수 항목 | 결과 |
| --- | --- |
| 공통 화면 | 49 |
| 16 기능 셀 | 784 |
| M/O/N/E | 397/342/17/28 |
| 세부 도메인/도구 화면 | 39 |
| 세부 셀 | 624 |
| 계승 화면 | 10 |
| 분류 변경 | 0 |
| 등록 REQ | 93 |
| 등록 원문/Revision/설계 연결 | 93/93 일치 |
| NAV/ERR | 19 방향/8 유형 |
| LOC 원문 | 27/27 (001~004 우선순위 해당 표 미명시) |
| 모듈/관계 | 40/97 |
| 순환 | 0 |
| 기존 흐름 | 18/18; 허용 외 0 |
| 실제 제품 시험 | 0 |
| 신규 정식 ID/관계 | 0 |
49=39 세부 설계 + 원본 4화면 및 영웅 6화면 V1 계승 공통 설계. 39 세부 화면 624셀은 784에 포함, 별도 추가 기능 아님. 화면별 구성은 후보이며 실제 Route/지원/시각 검수 미완료. 93은 등록 범위로 전수 기능 분모가 아님. 35개 기존 inline 조건, 1 무번호 개별 조건, 25 RPT 그룹 상세, 32 EXP/조회 조건 초안의 정식 처분 필요. 16 잔여 그룹 leaf coverage OPEN.
| 잔여 그룹 | 담당 | 범위 | 상태 |
| --- | --- | --- | --- |
| P-01~32/SRC-001~004 | DP2-03/09 | 공통 Source/탐색/읽기 | OPEN |
| Q-01~52/CFG/FAV | DP2-03 | 검색/설정/즐겨찾기; FAV004 공백 | OPEN |
| VIEW-COM/NAV/COM-X | DP2-03 | 기존 공유 계약 및 NAV19/ERR8 | OPEN |
| HERO/HL/HC/HV/HB/HD/SM/HSET/HERO-VIS | DP2-03/09 | V1 6영웅 소분류 회귀 및 V2 승인 확장; ROSTER/EXP-HERO는 DP2-08 | OPEN |
| MON-001~005 | DP2-04 | 등록 5개; 후보 MON006~020 미승격 | OPEN |
| CUR-001~009/QUIRK-001~006 | DP2-04/06/08 | 등록13개, CUR008/009 그룹 보존 | OPEN |
| DUN-001~004/INT-001~003 | DP2-05 | 기존 그룹 7개; 원문 개별 의미 미확인 | OPEN |
| HAM-001~006/BUILD-001~003 | DP2-05 | 기존 그룹 9개; 원문 개별 의미 미확인 | OPEN |
| CV-01~15/CSET-001~024 | DP2-06 | 35개 등록 + CV12~15 공통 원문 | OPEN |
| MODMETA/MOD/ADV/MINT | DP2-07 | 기존 Mod Manager/연동 제목 및 공유 계약 | OPEN |
| MB-01~20/CREATE-01~07 | DP2-07 | 기존 ModCreation/Workspace, CREATE 그룹 | OPEN |
| LOC-001~027/CFG-03 L-01~27/LOCALIZE-01~07 | DP2-07 | 자원 관리자 번역 편입; LOC014 보류 | OPEN |
| W-01~26/IMP-001~007 | DP2-07/09 | Workspace 공통 보호·이관 및 검증 | OPEN |
| DOC-001~007/EXPORT-001/EXP-CUR/EXP-HERO/EXP-MON/EXP-DUN/HAM/CDX | DP2-08 | 문서 출력·전용 템플릿; DOC 문서 참조 | OPEN |
| RPT-01~26 | DP2-08 | 등록26; 상세 조건 초안 | OPEN |
| MCP-001~015/C01~12/T01~10 | DP2-09 | 기존 권한·연동 회귀; V1 불변 | OPEN |
E04 54 중 50 개별 동등성/정확 원문 미해결, E03 91/45, BL-R04 PARTIAL, BL-R05 역사82/16, FAV004 공백, IA15 유지. H05 784 physical/UI support, 93+full scope canonical, 32 AC 처분 및 RPT25/actual verification required. 그룹 원문을 개별 leaf로 자동 승격하지 않음.

## 상태와 다음 단계
| 단계 | 판정 |
| --- | --- |
| DP2-01 | STRUCTURE_CHECKED |
| DP2-02 | PARTIAL_CANONICAL_TRACE_OPEN |
| DP2-03 | DRAFT_REVIEW |
| DP2-04 | DRAFT_REVIEW |
| DP2-05 | DRAFT_REVIEW |
| DP2-06 | DRAFT_REVIEW |
| DP2-07 | DRAFT_REVIEW |
| DP2-08 | DRAFT_REVIEW |
| DP2-09 | LOGICAL_CONTRACT_AND_GATE_REGISTER_DRAFT_COMPLETE |
| DP2-10 | EXIT_AUDIT_COMPLETE_IN_SCOPE; FULL_APPROVAL_OPEN |
DP2-07~09 설계 검토안/게이트 등록 완료. DP2-10 등록 범위 통합 종료 감사 완료. V2 전체 Detail Plan을 승인 종료로 처리하지 않는다. DP2-02 전수 원문/정식 AC·TV 관계를 근거 중심 처분, DP2-03~09 사용자 검토, 실제 필요한 V1 능력 및 물리 서비스/Route/스키마/검증 조건 확인, 해당 미해결 항목의 기술/권리 및 실제 제품 증거, 이후 별도 V2 Tasks 승인. 설계상 허용된 독립 조회나 초안까지 기술 게이트로 일괄 차단하지 않는다. V1 코드/main/PR/Tasks, V3 기준선·승인, Figma/자동화 변경 없음.

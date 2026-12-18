# MP-05 — V1~V6 서비스 아키텍처 통합 설계 v0.1
2026-12-07 KST | LOGICAL_DESIGN_REVIEW_COMPLETE / PHYSICAL_API_DI_AND_VERIFY_OPEN

## 1. 권위와 범위
- [MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [MP-02](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ade8e25dfc9a8e0a00fe1552f6ce7b6be95df24a/docs/architecture/MP-02-INTEGRATED-ARCHITECTURE_v0.1.md), [MP-03](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7facca2e20eda397582b041577c617007fda31e5/docs/architecture/MP-03-INTEGRATED-DATA-ARCHITECTURE_v0.1.md), [MP-04](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1a7887564db885a329eea28659b2e583709a3ee6/docs/architecture/MP-04-INTEGRATED-RELATION-ARCHITECTURE_v0.1.md).
- [PLAN-04-10 최종 사용자 승인](https://app.notion.com/p/42dc68f5db4c8196aff7f4a655dc9f92), [API-COM-001](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), [PLAN-02-04](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [V2 RESP](https://app.notion.com/p/42dc68f5db4c8128af90d744cd2f5d91). 세부 PLAN04-02~09 원문 및 최신 HB-U03/HD-U01/U02/D08-A/B/PLAN08~09 보완 적용.
- [고정 서비스 계약/추적 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eb78b92d491a95f6dfc147995c6a4b8412172e2c/docs/architecture/MP-05-SERVICE-CONTRACT-MAP_v0.1.json) — blob daad63c3a2dc3d2ee9df60e2911cd2ed49d3c915. 원문 Notion 포인터와 MP02~04 불변 핀 포함.
- PLAN04 COMPLETE/APPROVED는 설계 종료. P04-I01 문서 정합화 CLOSED; P04-I02~08 OPEN. 56개 PLAN04 후보 AC NOT_RUN. 이전 기술 보고의 REVISION_REQUIRED는 당시 코드 기준이며 최신 코드 상태로 재판정하지 않음.
- API는 데스크톱 내부 호출 계약. 서버/HTTP/REST/microservice/새 SDK/Provider/런타임 도입 승인 아님. 아래 명칭·시그니처·DTO/권한 그룹은 기존 계약 및 통합 논리 후보, 신규 정식 서비스·REQ/AC/TV 또는 실제 구현 승인 아님.

## 2. 서비스 카탈로그
| ID | 서비스 | 논리 연산 | 입출력 계약 | 책임/보호 |
| --- | --- | --- | --- | --- |
| A01 | SourceService | logical candidates: discover/register/validate/list/unregister | SourceRef, RevisionContext, Result | registration settings only; caller submits RefreshSource explicitly |
| A02 | ScannerService | logical candidates: scan/rescan | TaskRef, ScanReport | registered RO scope; no index publish |
| A03 | ParserService | logical candidates: parse | FileRef, ParseResult | internal read; I03 only |
| A04 | IndexService | logical candidates: refresh/get/resolve/query | RecordRef, Resolution, Query, Page, IndexSnapshot | derived index publish only |
| A05 | SearchService | logical candidates: search/suggest | Query, Page<SearchHit> | actual A04-only; history A11 separately via UI |
| A06 | ViewerService | logical candidates: list/detail and supported typed projections | RecordRef, Query, Page, typed projection | RO; A07 read-only; existing Hero wrapper compatibility |
| A07 | LocalizationService | logical candidates: resolve/getLocalization/preview_changes | LocalizedValue, TranslationCandidate, ChangePreview | read I05/I06; edit preview via A13, no independent writes |
| A08 | RelationService | logical candidates: getRelations | RecordRef, Page<RelationRef> | I05/D02 read; reverse same edge; graph expansion candidate |
| A09 | NavigationService | logical candidates: resolve supported route / return context | NavigationContext, capability / route result | no save/discard on navigation; UI performs route |
| A10 | FavoriteService / Pin | logical candidates: list/toggle/pin/unpin | RecordRef, preference result | app preferences, no original modifications |
| A11 | SettingsService | logical candidates: get/validate/apply settings and approved collections | settings revision, BuildRef, registered relation / reference collection, internal mod plan | approved app-owned data only; D08-A/HB-U03/HD-U01/U02; no MCP exposure |
| A12 | ResourceService | logical candidates: resolve/getSpineResources | FileRef, ResourceRef, ResourceSet | RO metadata; P03 plays/disposes |
| A13 | WorkspaceService | logical candidates: preview/apply/save/list committed/restore | WorkspaceRef, ChangePreview, ApprovalRef, receipt | sole game-data edit; I08 committed authority; draft excluded |
| A14 | ValidationService | logical candidates: validate | exact snapshot, ValidationReport | rules and evidence; no implicit approval; I08 read |
| A15 | ModManagementService | logical candidates: compare/list/conflict/order plan | SourceRef, comparison / load context | internal plan vs game actual; approved external apply separate; no A16 direct call |
| A16 | ModCreationService | logical candidates: list_workspaces/get_composition/preview_merge/preview_split/stage | committed WorkspaceRef, composition, plan | A13 committed registry; approved staging through A13; ModBuilder alias |
| A17 | ModExportService | logical candidates: preview/export | PackagePlan, ApprovalRef, ExportReceipt | A14/I08/I09; explicit destination; no install; no A13 call |
| A18 | DocumentExportService | logical candidates: preview/export | DocumentDataset, RenderPlan, DocumentReceipt | A06/I10; non-A06 projection trust open; no direct A15/A16/A07/A11 |
| A19 | DiagnosticsService | logical candidates: list_errors/log | ErrorInfo, Result | I12 redacted diagnostics; no secret/absolute path |
| I13 | MCP Adapter | logical candidates: list_tools/invoke | RequestContext, Result, TaskRef | OFF default; subset of implemented authorized capabilities; no arbitrary files/settings |
A01~A19+I13=20개 논리 서비스. I13은 외부 어댑터이며 업무 서비스 아님. P03 RuntimeAdapter 재생/해제는 별도; ResourceService는 파일/메타 해석만. ModBuilderService는 A16의 화면 별칭, 별도 구현 금지.
A06 기존 Hero 계약의 이름/입출력 호환성 유지, 정확 field/signature mapping은 Detail Plan. A05 검색 전용 A04-only, A07 read/edit 분리. A06에는 A07 read-only 주입. A01 등록 후 명시 RefreshSource, A02 단독 scan은 publish 아님. A03 I03만 호출, A04가 I06/I07 조율. A08 I05/D02 조회. A09 route metadata 사용, 이동은 UI. A13 게임 데이터 변경 권위, A14 I08 읽기 snapshot, A16→A13 committed registry, A17→A14/I08/I09, A18→A06/I10. 조회·분석·승인·실제 효과 분리.

## 3. 공통 Protocol / DTO
| 계약 | 논리 필드 | 불변 조건 |
| --- | --- | --- |
| RecordRef | entity_type, record_id, data_id, source, source_id, source_mod_id?, record_revision? | exact identity; no DataID-only selection |
| SourceRef | source_id, source_type, root_ref, mod_id?, source_revision, status | Save separate; no arbitrary path |
| FileRef | source_id, path, absolute_path?, file_type, source, exists?, read_status, fingerprint? | external redaction; unknown distinct |
| Evidence | source_id, file_ref, span, raw_value, evidence_type, verification, parser_version?, confidence? | direct vs inferred; not approval |
| Query | scope, source_filter?, text?, filters, sort, page_request, language | unspecified != empty; scope check |
| Page | items, total?, next_cursor?, index_revision | stable sort and stale cursor |
| Result<T> | status, data?, warnings, errors, evidence, verification, revision?, operation_id? | OK/PARTIAL/ERROR/CANCELLED; verification independent |
| RevisionContext | source_revision?, index_revision?, record_revision?, workspace_revision? | do not substitute revisions |
| ChangePreview | preview_id, workspace_id, base_revision, changes, conflicts, validation, approval_scope | preview is not approval |
| NavigationContext | origin_route, selected_ref?, query/filter/sort/scroll, workspace/build_ref? | UI context only |
| TaskRef | operation_id, state, generation, revision_context | task state != result status |
| RequestContext | caller, capability, scope, operation_id | trusted adapter/bootstrap; no caller authority |
| TaskEvent | sequence, state, progress?, message_key, result_ref? | result delivery, not reverse business call |
| ErrorInfo | code, category, severity, message_key, safe_context, source_ref?, file_ref?, record_ref?, revision?, operation_id?, retryable, cause_ref? | redacted diagnostics |
| ApprovalRef | purpose, caller/session, target, expected revision, plan hash, destination where applicable, operation | candidate binding; final recheck/replay prevention |
15개는 공통 핵심 계약 선정 수이며 전체 타입 목록 아님. 순수 dataclass/불변 snapshot 후보, shared/models는 contracts import 금지, contracts→models/errors 허용; errors는 역참조 금지. Qt/SQLite/파일 handle/구현 객체/변경 가능한 collection을 공개 DTO로 반환하지 않음. exact lookup과 resolve 분리. RecordRef/SourceRef/FileRef MP03 및 RelationRef MP04 계약 보존. 외부 직렬화는 schema version, UUID/enum/optional/unknown 및 크기·권한 검증; 구체 schema와 codec 미확정.
Protocol segregate: read-only, preview, effectful 변경, validation, output 별도 노출. 실제 타입 및 메서드 이름은 기존 구현 계약과 호환성 검토; UI·MCP가 raw DTO 값 또는 사용자 선언 PASS로 신뢰/승인 조작 금지. Report/Save/Analysis/Graph/Creative/Runtime/External DTO의 정확 필드는 후속 Plan; MP03 22 계열과 MP04 10 그래프 참조, 물리 소유권 추가 승인 아님.

## 4. Capability / 권한 정책
| 논리 그룹 | 책임 후보/기존 소유 | 조건 | 보호 |
| --- | --- | --- | --- |
| READ | A04 A05 A06 A07 A08 A12 | exact scope; support and evidence; A07 read only | none; no original write |
| REGISTER_SCAN | A01 A02 A04 | validated registration/scan scope; explicit handler | settings/derived index only |
| APP_DATA | A10 A11 | approved collection + revision + explicit user operation | never I13; separate app store |
| PREVIEW | A07 A13 A15 A16 A17 A18 | exact inputs and snapshot; no effect | no commit or implicit approval |
| VALIDATE | A14 | exact scope/ruleset/input revision; mandatory evidence | validation != approval |
| WORKSPACE_CHANGE | A13 | trusted local approval + target/plan/revision + final safety check | I08 only; Windows gate |
| MOD_EXPORT | A17 | independent approval destination/overwrite + validation | I09; no auto install |
| DOCUMENT_EXPORT | A18 | validated dataset + destination confirmation + rights | I10; no mod export history |
| EXTERNAL_MANAGER | A15 | V2 separate approved verified actual apply capability | not internal plan; LOADORDER gate |
| MCP | I13 | OFF; enabled/implemented/authorized intersection; session/capability checks | same services; no self approval |
| ENGINE_RESEARCH | V5 | isolated session/build/rights/explicit approval | not runtime product activation |
| EXTERNAL_IO_RESEARCH | V6 | mock first; authority/auth/permission/cost/retention independent | no automatic action/replay |
12 그룹은 설명 분류이며 실제 capability enum/승인 범위 확대 아님. 호출 가능 = 기능 구현·검증 및 지원 범위 ∩ 활성 설정 ∩ 신뢰된 caller/session 권한 ∩ exact target/scope ∩ 현행 revision ∩ 필요한 별도 승인/기술·권리 게이트. 불명/미지원/권한 없음/검증 실패 구분. 승인 토큰은 목적·작업·대상·revision·plan hash·destination/overwrite(해당 시)·caller/session에 결합 후보, 최종 효과 직전 재검증. 만료/취소/권한 철회/stale/replay 거부. 원본 및 Save 도구 쓰기 금지. 신규 Custom acquisition은 기존 좁은 예외만. 앱 자료(HB-U03, HD-U01/U02, D08-A)와 Workspace D08-B, Custom Mod/문서 출력 별도.

### MCP
I13 최대 직접 대상 A01,A02,A04,A05,A06,A07,A08,A12,A13,A14,A15,A16,A17,A18,A19. 이것은 도구 공개 권한이 아니다. 기본 OFF, 실제 구현·권한·지원·사용자 승인 범위의 교집합만 tools/list/invoke 후보. 로컬 stdio 우선 후보, 실제 transport/SDK/auth 미확정. I13→A09/A10/A11 및 DB/파일/shell 직접 금지, Save/절대경로/비밀 기본 제외. UI와 동일 업무 서비스, 별도 로컬 신뢰 승인 없으면 write/export 비활성. 외부 응답은 스스로 승인할 수 없음. timeout/disconnect/OFF/revoke 이후 새 요청 차단, 미커밋 취소 및 완료 결과 조정; uncertain effect 자동 재시도 금지. 외부 AI/MCP, V5 게임 대사 연구, V6 Bridge 별개; 비용·전송·보존 독립 승인. LOC014 자체 AI API V1 제외.

## 5. DI / 호출 방향
Bootstrap(X01 composition) = 설정 로드→adapter→순수 D01~D03 정책/공통 계약→서비스→UI 및 선택 I13. 생성자 주입 우선, global singleton/service locator 금지. shared와 bootstrap은 실제 import 검사 시 분리. UI는 Protocol, 구현체 선택은 bootstrap; domain은 pure, infrastructure는 승인 helper; backend→frontend 금지, MCP는 shared public 계약. S01은 read resource not import. 이벤트는 결과 전달, 숨은 업무 호출/동적 역호출 금지. I12 worker fixed handler는 D02 명시 제출 흐름, 새로운 직접 간선 아님.
| 예시 | 허용표 직접 쌍 (호출 순서 전체가 아님) | 추가 제약 |
| --- | --- | --- |
| search | P01→A05, A05→A04 | 기존 계약 |
| viewer | P02→A06, A06→A04, A06→A07, A06→A08, A06→A12 | A07 read-only |
| refresh | A01→I01, A01→A11, A04→A02, A04→A03, A04→I04, A04→I05, A04→I06, A04→I07 | caller explicit job -> I12 fixed handler -> A04; composition/dispatch exception not new direct edge |
| workspace | P02→A13, A13→I08, A13→A14, A14→I08, A13→A04 | A14 snapshot read only |
| creation | P02→A16, A16→A13, A16→A14, A16→A08 | committed registry only |
| export | P02→A17, A17→A14, A17→I08, A17→I09 | no A17→A13 |
| document | P02→A18, A18→A06, A18→I10 | tool snapshot trust open |
| user_data | P02→A11, P02→A06, P02→A08, P02→A07, P02→A15, A11→I11 | independent UI calls, no cross-service hidden edge |
| mcp | I13→A05, I13→A06, I13→A07, I13→A08, I13→A13, I13→A14, I13→A17, I13→A19 | max allowlist subset examples only; capability approval separately |
9개 예시 총 45개 간선 발생(중복 포함) membership 검사만; 실제 실행/DI/AST/dispatch 아님. A05→A07 최대 허용표에만 남고 현행 실행 제외. A05→A11, A13→A16, A14→A13, A04→A13, A17→A13, A18→A15, A07→A11, A15→A16, I13→A11/A09/A10 금지 유지. UI 독립 호출로 A11 앱 자료 및 A06/A08/A07/A15 결과 조합 가능하되 backend가 발급한 신뢰 snapshot/fingerprint 검증 전 다른 서비스의 임의 UI payload를 권위로 사용 금지. A18 비-A06 Tool/Report 전달 신뢰 계약과 공통 Diff 배치 미해결; 새 직접 간선 임의 추가 금지, 안전한 구현 불가 시 해당 기능 제한/변경관리.

## 6. Result / Error / Task / Revision
- Result OK/PARTIAL/ERROR/CANCELLED 후보. OK 빈 목록 정상; PARTIAL item/coverage/diagnostics; ERROR data 없음 원칙. verification 독립(미검증≠실패≠PASS). ErrorInfo 기존 의미 NOT_FOUND/AMBIGUOUS/INVALID_INPUT/PATH/ACCESS_DENIED/UNSUPPORTED/PARSE_ERROR/RESOURCE_MISSING/STALE_REVISION/CONFLICT/APPROVAL_REQUIRED/VALIDATION_FAILED/IO_ERROR/CANCELLED 등, 기존 02-06 분류와 후속 enum 정합화. 민감 경로/비밀 없는 message_key/context, operation correlation.
- Task QUEUED→RUNNING→SUCCEEDED/PARTIAL/FAILED/CANCELLED, CANCEL_REQUESTED 중간. Result status와 Task state 독립. TaskEvent sequence/generation, progress 미측정은 unknown. Worker IO/CPU, UI Qt thread queued bridge, backend Qt 독립. 오래된 generation/revision 결과 표시/적용 금지. UI 종료 dirty/작업 확인. 단일 writer, destination exclusivity.
- source/index/record/workspace revision 및 rule/schema/input fingerprints MP03 분리. 읽기는 고정 scope/snapshot, page cursor revision/query fingerprint/stable sort. 미일치 재조회. Search 300ms/최소1글자/IME 완료 및 기존 Q01~52 유지, 한글 품질 실증 별도. Navigation back context와 미저장 draft 보존; 자동 저장/폐기 금지.
- effectful: preview→검증→신뢰 승인→직전 scope/revision/fingerprint/권한/경로 재검증→staging/commit→receipt/refresh. 같은 operation_id+request fingerprint 재시도는 기록된 결과 또는 진행 상태, 다른 payload 거부 후보. irreversible commit 이후 취소를 rollback으로 표시 금지. 불명 결과 reconcile 먼저, 자동 재실행 금지. 실패 이전 정상본 보호/복구는 MP07. Save/Export/Apply/Document 독립.
- A17의 GENERATED/RECOGNIZED/ACTIVATED/GAME_APPLIED 근거 구분; A18 PPTX/XLSX/DOCX/TXT, V2 템플릿 요구만 유지(실제 renderer 미검증). PDF 참고 자료, 새 PDF 출력 요구 아님.

## 7. 후속 버전 서비스 책임
| 버전 | 영역 | 기존 참조 후보 | 신규 책임/경계 |
| --- | --- | --- | --- |
| V2 | CSET | A06, A07, A08, A09, A12, A13, A14, A16, A17 | 공용 정의 편집/전문 소유 정의·참조 분리, 지원 필드만; A13 단일 쓰기 |
| V2 | RPT | A06, A08, A14, A18 | Report/Save 독립 논리 책임 후보; Save 수동 RO, DocumentExport 별개 |
| V2 | EXP-CUR | A06, A18 | 공통 출력 projection/템플릿 재사용, Custom Mod Export와 분리 |
| V2 | CUR | A04, A06, A07, A08, A12 | 실제 정의·출처·관계 및 대사 근거 유지 |
| V2 | QUIRK | A04, A06, A08 | 도감/전문 참조, 확인된 발동만 |
| V2 | MON | A04, A06, A07, A08, A12 | Encounter 정의/참조 근거 구분 |
| V2 | CV | A04, A06, A07, A08, A12, A09 | RO 도감, CV-11 개별 원문 미확보; 공용 설정 별도 |
| V3 | COM | A04, A14, A19 | 분석 입력 고정/출처/revision, 가상값과 실제값 분리 |
| V3 | MA | A04, A08, A15 | 파일·데이터 비교와 근거; 자동 병합/설치 금지 |
| V3 | DRE | A04, A08 | 추론과 입증된 관계 분리; 참조 존재≠필수 선행 |
| V3 | GSE | A04, A08 | 실증 없는 규칙 확정 금지 |
| V3 | MTL | A06, A08, A11, A19 | 기법·근거·revision·권리; 저장 위치 및 스키마 미확정 |
| V3 | CS | A06, A08 | 실제 게임/Save 변경 금지; 공식 계산식 실증 |
| V3 | BA | A04, A06, A18 | 분모·조건·계산 근거; 가상 비교 결과 |
| V3 | AMM | A15, A04, A08, A14, A19 | 프로필/순서/동기화 계획과 실제 적용 분리; A05 기술 게이트와 혼동 금지 |
| V3 | BAA | A13, A14, A15, A16 | A0~A5 승인 경계, Dry-run→재검증→명시 승인; 예약/상주/무인 금지 |
| V3 | AL | A07, A11, A13, A14, I13 | 후보 자동 적용 금지, 보호 토큰/권한/외부 전송 분리 |
| V3 | PH | A06, A18 | V2 Report/Save 계약 소비; PH-TV15 보류, 지속 수집 금지 |
| V3 | PERF | A19 | 측정/제품 기능 수락 분리, 게임 프로세스 계측 미승인 |
| V3 | NAV | A09, A10, A11 | 기존 승인 메뉴 10/57, route/구체 상태 상세 별도 |
| V4 | COM | A16, A13, A14, A08 | 공통 창작 계획 유형, 기획≠실제 변경; 기존 Workspace |
| V4 | THM | A16, A06, A08, A12, A13, A14, A17 | THM R002, 기존 형식 및 단일 승인 Workspace 출력; 새 DB/엔진 금지 |
| V4 | AIC | I13, A07, A16, A13, A14 | 외부 MCP만 선택, 텍스트/구조 초안; 자체 Provider/Orchestrator/자동 비용 금지 |
| V4 | STY | A16, A06, A08, A07, A12, A13, A14 | CM R002 완료 영상/내장 오디오, 기존 등록; 편집/인코딩/별도 동기화 제외 |
| V4 | SYS | A16, A08, A13, A14 | SYS 조건·상태 표현 공통 소비; 신규 Save 필드/런타임 변수 금지 |
| V4 | ECO | A16, A06, A08, A13, A14 | 기존 시설/이벤트/자원 표현만; 신규 통화/엔진/정기 처리 V5 연구 |
| V4 | DUN | A16, A06, A08, A13, A14 | 기존 Quest/Encounter/검증 기법, 임의 실시간 재구성 금지 |
| V4 | UCT | A16, A11, A13, A14 | V3 BAA/템플릿 재사용, 정의 Import≠실행 권한, SDK/임의 코드 보류 |
| V4 | NAV | A09, A11 | 도구>모드 생성 내부 우선; 실제 Route/메뉴 수 미확정 |
| V5 | COM | A14, A19 | 정적/가상 우선, 권리·독립 승인, G14 OPEN |
| V5 | ENG | A12, A19 | 허가 API/기존 형식 우선; DLL/ABI/로드 방식 미선정, 격리본만 별도 승인 |
| V5 | AI | A07, A11, I13, A19 | 기존 MCP와 구별; 대사만, OFF/수동, 비용·전송·실행 승인 별도 |
| V5 | SYS | A14 | 임시 상태 우선, 실제 Save RO, 별도 저장/엔진 미승인 |
| V5 | ECO | A14 | 신규 통화/주기 처리 지원 미확정; V4 기존 형식과 분리 |
| V5 | DUN | A14 | 기존 V4 기획과 런타임 변화 구분, 재로드/복구 증거 |
| V5 | GFX | A12, A14 | V1 프리뷰와 실제 게임 렌더 분리; G11 대체 우선, 신규 재생 엔진 미승인 |
| V6 | COM | A14, A19 | 기본 OFF; 연결/실행/전송/비용/보존/배포 별도 |
| V6 | BRG | A19 | 모의/허가 API 우선, V5 실제 관측 의존 시 기술 검증; MCP adapter와 동일시 금지 |
| V6 | EVT | A14, A19 | 인증/재전송 검사→후보→미리보기→독립 승인→실행 연구; 자동 재실행 금지 |
| V6 | G2G | A14 | 권위/방향/단위/revision; 단방향 모의 우선, 자동 덮어쓰기/지급 금지 |
| V6 | STR | A14, A19 | 입력 후보와 실제 동작·출력 분리; 별도 승인 |
| V6 | DEV | A14, A19 | 안전 범위/사용자 한도/긴급 정지 검증; 위해 기기 제외, 실제 출력 OFF |
| V6 | OPS | A11, A14, A19 | 비밀 최소화; 보존·권한·비용 별도, 실제 저장 위치 미확정 |
43개 영역 및 507 등록 ID 참조는 MP02/03 domain-level allocation 보존; 새로운 물리 service/call edge 아님. V2 93개는 전체 V2 아님; 추가 scope group JSON 유지. V2 Report/Save 독립 논리 책임과 A18 출력 구분, 도감 공용 정의/전문 소유 참조 및 보상 예외, V1 도감 확대 금지. V3 COM/MA/DRE/GSE/MTL/CS/BA/AMM/BAA/AL/PH/PERF/NAV: 분석·연구·가상 결과/승인된 작업, A0~A5 분리, no unattended. V4 기존 형식/창작 후보, THM/CM R002 보존. V5/V6 isolated capability research; 실제 서비스/transport/persistence/Provider/engine 미승인, 앞 버전 필수 의존성으로 만들지 않음.

### 현행 변경 입력 — CR-V2-RES-001 (메뉴 승인)
최신 [Resource Manager 변경 기록](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673) 및 Master Plan overlay 반영. 도구 > 리소스 관리자 V2 도입 및 V3~V6 계승. V1 9/51 유지, V2 9/50, V3 10/58; V4~V6 정확 수/route 미확정. 27 리소스 항목/내부 9분류는 검토 후보, 전체 편집 승인 아님. P02는 A12/P03/A08/A14/A09 및 전문 A07/A13/A17 계약을 독립 소비, A12→A13 등 신규 직접 간선 금지. 기존 전문 편집 소유권 유지, Resource Manager 독립 업무 서비스/DB/엔진 없음. MEDIA/CM R002 지원 한계 유지(미지원 바이너리/영상 인코딩/Bank 빌드/폰트 제작 미승인). MP06의 메뉴·route·지원 매트릭스에 인계. 신규 정식 REQ/AC/TV ID 부여 전 기존 507개 등록 참조 수에 합산하지 않음.

## 8. 구조 검사 / 인계
| 검사 | 결과 |
| --- | --- |
| 기존 논리 서비스/모듈/허용 간선 | 20/40/97 |
| 핵심 DTO/권한 분류 | 15/12 |
| 후속 영역/등록 ID | 43/507 |
| 대표 흐름/간선 발생 | 9/45 |
| 미등록 flow 간선 / 모듈 / data family | 0/0/0 |
| 선정 금지 간선 allowlist 포함 | 0 (A05→A07 최대 허용 예외 별도) |
| 신규 승인 물리 모듈/간선 | 0/0 |
실제 DI mock, AST/import, worker dispatch, service implementation, negative permission/approval, real Windows writes, external transport, product tests 미수행. 기존 PLAN04 AC56 및 COM-AC12 NOT_RUN, PLAN03 AC66 NOT_RUN, TV-D PARTIAL9/NOT_RUN1은 기존 기록, P04-I02~08 OPEN. BL-R04/05, V2 G13~15, IA-15, PH-TV15, V5 G14/V6 D06/D18, 7 위험 및 RIGHTS 유지. 새 기준선/코드/main/자동화 변경 없음. Master Plan Review, MP05 상위 논리 설계 완료(물리 API/DI/Capability 미확정). V1 기존 개발 지속. MP06 UI/UX 통합 설계: 서비스 소비·route·상태·권한·오류·progress·지원/미지원 및 복귀 문맥, MP07 Workspace/승인, MP08 compatibility, MP09 verification.

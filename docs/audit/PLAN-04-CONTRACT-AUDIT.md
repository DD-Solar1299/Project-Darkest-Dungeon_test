# PLAN-04 CONTRACT AUDIT

> GitHub 게시본 · 2026-12-05 KST: 사용자 요청에 따라 검증 보고서 4개만 기존 Draft PR #2 브랜치에 반영한다. 본문의 '게시/commit 없음'은 최초 감사 종료 시점의 기록이다. 원시 로그·Notion 사본·경로 목록·진단 스크립트는 로컬 전용이며 저장소에 포함하지 않는다. 아래 evidence-local 경로는 검증 당시 로컬 증거 위치이며 GitHub 링크가 아니다. 분석 기준 커밋과 이번 문서 게시 커밋을 구분한다. 승인 설계·완료 상태·위험·권리 게이트는 변경하지 않는다.

2026-12-05 KST · 20개 논리 서비스=A01~A19+I13. 40개 논리 모듈/물리 파일·클래스 수와 구분한다. Method 열은 승인 문서의 논리 메서드 후보이며 실제 Python 시그니처는 별도 표로 제시한다. 타입·의존성 변경 승인 아님.

## 서비스 계약 대조

| Service | Module | Method | Input / Output | DTO | Error | Permission | Dependency 허용 / 실제 | Implementation | Evidence | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SourceService | A01 | discover/register/validate/list/unregister | SourceRef/등록 결과 → Result 또는 TaskRef (원문 표 참조) | SourceRef/등록 결과 | Result/ErrorInfo; 부분 실패/누락 구별 | 등록/설정 변경과 조회 분리 | I01, A11 / legacy import 아래 표; DI 미구현 | 경로 등록 일부 / 탐색 Stub | backend/discovery/source_discovery.py | P04-I02 제품 실증 없음 |
| ScannerService | A02 | scan/rescan | TaskRef/ScanReport → Result 또는 TaskRef (원문 표 참조) | TaskRef/ScanReport | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | I02, I12 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| ParserService | A03 | parse | FileRef/ParseResult → Result 또는 TaskRef (원문 표 참조) | FileRef/ParseResult | Result/ErrorInfo; PARSE_ERROR/UNSUPPORTED | 조회/작업 scope 제한; 원본 RO | I03 / legacy import 아래 표; DI 미구현 | legacy Stub | backend/parser/darkest_parser.py | P04-I02 제품 실증 없음 |
| IndexService | A04 | refresh/get/resolve/query | RevisionContext/Record/Resolution/Page → Result 또는 TaskRef (원문 표 참조) | RevisionContext/Record/Resolution/Page | Result/ErrorInfo; STALE/AMBIGUOUS | 파생 index 게시만 | A02, A03, I04, I05, I06, I07, I12 / legacy import 아래 표; DI 미구현 | legacy Stub | backend/index/store.py | P04-I02 제품 실증 없음 |
| SearchService | A05 | search/suggest | Query/Page/SearchHit → Result 또는 TaskRef (원문 표 참조) | Query/Page/SearchHit | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | A04, A07 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I01 A04-only |
| ViewerService | A06 | getDataList/getData/get_related_files | RecordRef/Page/DataDetail → Result 또는 TaskRef (원문 표 참조) | RecordRef/Page/DataDetail | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | A04, A08, A12, A07, D03 / legacy import 아래 표; DI 미구현 | legacy Stub | backend/services/hero_service.py | P04-I03 Hero/DTO 호환 |
| LocalizationService | A07 | resolve/getLocalization/preview_changes | LocalizedValue/ChangePreview → Result 또는 TaskRef (원문 표 참조) | LocalizedValue/ChangePreview | Result/ErrorInfo; 부분 실패/누락 구별 | read/preview 분리; 쓰기 A13 | I06, A13, I05 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| RelationService | A08 | getRelations | RelationRef/Page → Result 또는 TaskRef (원문 표 참조) | RelationRef/Page | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | I05, D02 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| NavigationService | A09 | resolve/back | NavigationContext/RouteResolution/RestorePlan → Result 또는 TaskRef (원문 표 참조) | NavigationContext/RouteResolution/RestorePlan | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | 공통 계약만 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| FavoriteService / Pin | A10 | list/add/remove/setPin/listPins | FavoriteTarget/RecordRef → Result 또는 TaskRef (원문 표 참조) | FavoriteTarget/RecordRef | Result/ErrorInfo; 부분 실패/누락 구별 | 등록/설정 변경과 조회 분리 | I11 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | FAV-004 미확정 유지 |
| SettingsService | A11 | get/validate/apply/reset | SettingsSnapshot/ApplyReport → Result 또는 TaskRef (원문 표 참조) | SettingsSnapshot/ApplyReport | Result/ErrorInfo; 부분 실패/누락 구별 | 등록/설정 변경과 조회 분리 | I11 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| ResourceService | A12 | resolve/getSpineResources | ResourceRef/ResourceSet → Result 또는 TaskRef (원문 표 참조) | ResourceRef/ResourceSet | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | I07, D03 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| WorkspaceService | A13 | create/copy/import_files/preview/apply/save/recover/list_revisions/preview_restore | WorkspaceRef/ChangePreview/ImportReport → Result 또는 TaskRef (원문 표 참조) | WorkspaceRef/ChangePreview/ImportReport | Result/ErrorInfo; 부분 실패/누락 구별 | Workspace 전용 승인 쓰기 | I08, A14, A04 / legacy import 아래 표; DI 미구현 | legacy Stub | backend/services/workspace_service.py | P04-I04 쓰기 게이트 |
| ValidationService | A14 | validate | ValidationReport → Result 또는 TaskRef (원문 표 참조) | ValidationReport | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | D03, I05, I08 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| ModManagementService | A15 | list/filter/diff/inspect/preview_metadata/recommend_order | SourceRef/diff/내부 계획 → Result 또는 TaskRef (원문 표 참조) | SourceRef/diff/내부 계획 | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | A04, A08 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| ModCreationService | A16 | list_workspaces/get_composition/preview_selection/preview_merge/preview_split/preview_dependencies/preview_compatibility/preview_metadata/recommend_order/stage | WorkspaceRef/MergePlan/ChangePreview → Result 또는 TaskRef (원문 표 참조) | WorkspaceRef/MergePlan/ChangePreview | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | A13, A14, A08 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| ModExportService | A17 | preview/export | ApprovalRef/Custom Mod 결과 → Result 또는 TaskRef (원문 표 참조) | ApprovalRef/Custom Mod 결과 | Result/ErrorInfo; APPROVAL_REQUIRED/VALIDATION_FAILED | 별도 Export 승인 | A14, I08, I09 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I04 쓰기 게이트 |
| DocumentExportService | A18 | preview/export | dataset/ExportRequest/문서 결과 → Result 또는 TaskRef (원문 표 참조) | dataset/ExportRequest/문서 결과 | Result/ErrorInfo; 부분 실패/누락 구별 | 문서 목적지 승인; 게임 RO | A06, I10 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| DiagnosticsService | A19 | list_errors/log | ErrorInfo → Result 또는 TaskRef (원문 표 참조) | ErrorInfo | Result/ErrorInfo; 부분 실패/누락 구별 | 조회/작업 scope 제한; 원본 RO | I12 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |
| MCP Adapter | I13 | list_tools/invoke | tool,args,trusted context → Result | RequestContext/Result | Result/ErrorInfo; 부분 실패/누락 구별 | 기본 OFF; 조회/변경/Export 분리 | A01, A02, A04, A05, A06, A07, A08, A12, A13, A14, A15, A16, A17, A18, A19 / 실제 호출 구현 없음 | 고정 트리에서 미구현 | Notion PLAN-04 계약 | P04-I02 제품 실증 없음 |

## 계약 원문
Source~Resource 입력·출력은 PLAN-04-03, Viewer 04-05, Navigation 04-06, Favorites/Settings 04-07, 작업 서비스 04-08, Diagnostics/MCP 04-09 원문을 그대로 재사용한다. 로컬 증거 snapshot JSON에 원문 필드와 승인 기록이 있다. API-COM의 ModCreation list_workspaces/get_composition/preview_selection도 유지한다. 표의 '미구현'은 이번 고정 트리 관측이며 미래 전체 프로젝트 부재 선언이 아니다.

## 실제 Python 메서드 / 시그니처
GitHub 고정 커밋의 AST 결과. NotImplementedError는 데이터 처리 구현으로 계산하지 않는다.

| File:line | Class.method | Arguments | Return | 상태 |
| --- | --- | --- | --- | --- |
| backend/discovery/path_resolver.py:17 | PathResolver.resolve_skin_folders | `self, hero: DiscoveredHero` | `list[Path]` | Stub |
| backend/discovery/path_resolver.py:21 | PathResolver.resolve_portrait | `self, hero: DiscoveredHero, skin_id: str` | `FileRef \| None` | Stub |
| backend/discovery/path_resolver.py:25 | PathResolver.resolve_spine_set | `self, hero: DiscoveredHero, action_key: str \| None=None, skin_id: str \| None=None` | `dict[str, FileRef]` | Stub |
| backend/discovery/source_discovery.py:29 | SourceDiscovery.__init__ | `self` | `None` | 본문 있음; 계약 충족 별도 |
| backend/discovery/source_discovery.py:32 | SourceDiscovery.register_root | `self, source: SourceType, path: Path` | `None` | 본문 있음; 계약 충족 별도 |
| backend/discovery/source_discovery.py:40 | SourceDiscovery.discover_heroes | `self, source: SourceType \| None=None` | `list[DiscoveredHero]` | Stub |
| backend/discovery/source_discovery.py:56 | SourceDiscovery.find_game_root | `self, hint: str \| Path \| None=None` | `Path \| None` | Stub |
| backend/index/store.py:17 | IndexStore.__init__ | `self, db_path: Path \| str=':memory:'` | `None` | 본문 있음; 계약 충족 별도 |
| backend/index/store.py:21 | IndexStore.upsert_hero | `self, hero: HeroData` | `None` | Stub |
| backend/index/store.py:24 | IndexStore.get_hero | `self, record_id: UUID` | `HeroData \| None` | Stub |
| backend/index/store.py:27 | IndexStore.list_heroes | `self` | `list[HeroData]` | Stub |
| backend/index/store.py:30 | IndexStore.add_relation | `self, relation: Relation` | `None` | Stub |
| backend/models/data_record.py:40 | DataRecord.is_modified | `self` | `bool` | 본문 있음; 계약 충족 별도 |
| backend/models/relation.py:32 | Relation.validate_phase1 | `self` | `None` | 본문 있음; 계약 충족 별도 |
| backend/parser/darkest_parser.py:32 | DarkestParser.parse_info | `self, text: str` | `DarkestParseResult` | Stub |
| backend/parser/darkest_parser.py:36 | DarkestParser.parse_art | `self, text: str` | `DarkestParseResult` | Stub |
| backend/parser/darkest_parser.py:40 | DarkestParser.merge | `self, info: DarkestParseResult, art: DarkestParseResult` | `DarkestParseResult` | Stub |
| backend/parser/loader.py:9 | FileLoader.read_text | `self, path: Path, encoding: str='utf-8'` | `str \| None` | 본문 있음; 계약 충족 별도 |
| backend/parser/loader.py:15 | FileLoader.read_bytes | `self, path: Path` | `bytes \| None` | 본문 있음; 계약 충족 별도 |
| backend/parser/spine_meta.py:28 | SpineMetaParser.inspect | `self, path: Path` | `SpineMeta` | Stub |
| backend/processing/normalizer.py:15 | DataNormalizer.normalize_hero | `self, discovered: DiscoveredHero, parse_result: DarkestParseResult, default_skin_id: str \| None=None` | `HeroData` | Stub |
| backend/processing/normalizer.py:32 | DataNormalizer.choose_default_skin_id | `self, skin_ids: list[str]` | `str \| None` | 본문 있음; 계약 충족 별도 |
| backend/services/hero_service.py:23 | HeroService.get_hero_list | `self, source_filter: SourceType \| None=None` | `list[HeroData]` | Stub |
| backend/services/hero_service.py:26 | HeroService.get_hero | `self, record_id: UUID` | `HeroData \| None` | Stub |
| backend/services/hero_service.py:29 | HeroService.get_hero_by_data_id | `self, data_id: str, source: SourceType \| None=None` | `HeroData \| None` | Stub |
| backend/services/hero_service.py:32 | HeroService.get_hero_portraits | `self, record_id: UUID` | `list[FileRef]` | Stub |
| backend/services/hero_service.py:35 | HeroService.get_hero_skins | `self, record_id: UUID` | `list[SkinInfo]` | Stub |
| backend/services/hero_service.py:38 | HeroService.get_hero_combat_skills | `self, record_id: UUID` | `list[CombatSkillEntry]` | Stub |
| backend/services/hero_service.py:41 | HeroService.get_hero_actions | `self, record_id: UUID` | `list[ActionEntry]` | Stub |
| backend/services/hero_service.py:44 | HeroService.get_hero_art_resources | `self, record_id: UUID` | `dict` | Stub |
| backend/services/hero_service.py:47 | HeroService.get_related_files | `self, record_id: UUID` | `list[FileRef]` | Stub |
| backend/services/hero_service.py:51 | HeroService.get_spine_resources | `self, record_id: UUID, action_key: str, skin_id: str \| None=None` | `SpineResourceSet` | Stub |
| backend/services/workspace_service.py:26 | WorkspaceService.import_files | `self, paths: list[str \| Path], target: str \| Path` | `list[ImportResult]` | Stub |

## DTO / Protocol 차이

| 대상 | 승인 계약 | 실제 코드 | 영향/판정 |
| --- | --- | --- | --- |
| RecordRef/SourceRef | SourceID+정확 식별, revision | 해당 클래스/Protocol 없음 | NOT_IMPLEMENTED |
| DataRecord | source_id/record_revision/Evidence/normalized projection | uuid4 기본 생성, source_root, mutable dict/list | 영속 ID/불변 snapshot 근거 부족 |
| FileRef | source_id/read_status/fingerprint; 미확인과 누락 구분 | exists=False 기본; absolute_path 노출 필드 | UNKNOWN을 MISSING으로 오인 가능, MCP 직렬화 차단 미구현 |
| Evidence | 원문 span/fingerprint/parser version/검증 상태 | Relation의 문자열 근거 일부 | 공통 Evidence 미구현 |
| Query/Page/Result | cursor/query fingerprint/index revision/상태 | 실제 타입 없음 | 검색/페이지/상태 호환 검증 NOT_RUN |
| RevisionContext/TaskRef | revision별 분리/generation/task state | 실제 타입 없음 | stale/cancel 실증 불가 |
| ChangePreview/ApprovalRef | 대상/revision/변경/목적지/replay 보호 | ImportResult만 존재 | 승인/Export 실증 불가 |
| NavigationContext | route/state/revision | 없음 | 화면 이동/복귀 시험 불가 |
| 불변성 | 중첩 컬렉션 포함 immutable snapshot | mutable dataclass; frozen만으로 list 보호 안 됨 | tuple 및 재귀 불변 후보 제안, 구현 안 함 |
| Qt/SQLite 독립 | shared/models→contracts 금지 | legacy 모델은 stdlib 기반; shared/contracts 없음 | 순수성 일부 확인, 전체 DEP-AC03 충족 아님 |

None/Empty/Missing/Unsupported/Unverified의 typed 구분과 외부 schema/UUID/enum 직렬화는 구현되지 않았다. 타입 검사 도구 새 설치 없이 AST 시그니처만 확인했다. mypy/pyright 시험 PASS 주장 없음.

## API-HERO 호환
기존 12개 조회명 중 HeroService에 10개가 있고 모두 Stub이다. get_hero_localization 및 resolve_localization은 없다. get_hero_list는 단일 SourceType|None 입력과 list[HeroData], API-HERO 초안은 SourceType[]와 HeroListItem[]다. get_hero/get_hero_by_data_id의 nullable 반환은 Result/Resolution으로 명시 호환 설계가 필요하다. get_hero_by_data_id의 SourceType만으로 동일 유형의 여러 Source를 구별하지 못한다. wrapper 이름 유지 제안은 승인 설계의 구현 인계이며 이번 구현이 아니다.

## 실제 import와 dispatch
legacy HeroService→backend.models 4개, IndexStore→hero/relation 모델, WorkspaceService→stdlib만. A05/A07/A06 공통 구현·DI container·I12 fixed handler·I13 MCP 구현이 없으므로 A05→A04-only나 read capability가 실제 실행에서 보장된다고 판단할 수 없다. A03 legacy Parser는 stdlib만 import하며 A04/I06/I07 역호출 코드는 관측되지 않았다. 그러나 '위반 없음'과 '최종 경계 구현 검증 완료'는 구분한다. bootstrap은 Qt smoke용으로 업무 서비스 조립이 없다. AST 정적 cycle0은 hidden event/dispatch 검사 대체가 아니다.

## 쓰기 및 출력
A16 committed registry는 A13 계약만 조회, A13→A16 역호출 금지. A06 User Changes는 주입된 Workspace snapshot projection으로 표현해야 하며 A06→A13 신규 간선 추가 금지. settings_revision은 Index/Workspace와 별개. setPin(record_id,view)도 내부 RecordID의 SourceID 매핑 지속성이 전제이며 DataID로 대체 금지. DocumentExport 필수 형식 PPTX/XLSX/DOCX/TXT 유지; PDF/MD 필수 추가 없음. A18의 A06 외 데이터셋은 allowlist 변경 검토 없이 직접 서비스 접근 금지.


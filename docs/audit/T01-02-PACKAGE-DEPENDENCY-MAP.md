# T01-02 — package and dependency execution specification v0.1
2026-12-06 KST. DESIGN_WORK_COMPLETE / ACTUAL_IMPORT_DISPATCH_TESTS NOT_RUN.
Sources: [PLAN-02-03](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [PLAN-02-10](https://app.notion.com/p/42dc68f5db4c8141b90af7b4fec43202), [T01-01](T01-01-CODE-INVENTORY.md), [ENV-06](../architecture/ENV-06-LAYOUT.md). Product main unchanged f690cfc6a140fcba535ce1736ae03bd869b7f49b. 
Actual main files are identified in column 4; target path candidates are relative to src/dd_viewer/ and NOT new approved design/class counts. I11 adapter and I12 worker/logging physical names are candidates inside backend; app_config/ holds configuration, not a second store. D03 pure policy candidate is backend/validation/ (IO-free) per PLAN-02-05; D02 rule candidate backend/relations/ (pure), with shared model definitions only in shared/models/. No bulk empty directory creation. S01 external, X01 split for checks. Existing approved 40/97 logical architecture copied exactly; static check of reconstructed rows: {"nodes":40,"edges":97,"unique":97,"cycles":0,"unknown":0}.

| ID | Role | Target package candidate | Existing main | Direct allowlist (maximum) |
|---|---|---|---|---|
| P01 | AppShell / Components | frontend/app/, frontend/components/ | bootstrap QWidget only | A01 A02 A05 A09 A10 A11 A19 |
| P02 | Viewer / Tool Views | frontend/views/ | none | P03 A05 A06 A07 A08 A09 A10 A11 A12 A13 A14 A15 A16 A17 A18 |
| P03 | Runtime Adapter | frontend/runtime/ | runtime README only | A12 |
| A01 | SourceService | backend/services/common/source.py | no service; I01 registration partial | I01 A11 |
| A02 | ScannerService | backend/services/common/scanner.py | none | I02 I12 |
| A03 | ParserService | backend/services/common/parser.py | no service; legacy I03 stubs | I03 |
| A04 | IndexService | backend/services/common/index.py | no service; I05 stub | A02 A03 I04 I05 I06 I07 I12 |
| A05 | SearchService | backend/services/common/search.py | none | A04 A07 |
| A06 | ViewerService / Hero | backend/services/hero/ | backend/services/hero_service.py stub | A04 A08 A12 A07 D03 |
| A07 | LocalizationService | backend/services/common/localization.py | none | I06 A13 I05 |
| A08 | RelationService | backend/services/common/relation.py | none | I05 D02 |
| A09 | NavigationService | backend/services/common/navigation.py | none | none |
| A10 | FavoriteService / Pin | backend/services/common/favorites.py | none | I11 |
| A11 | SettingsService | backend/services/common/settings.py | none | I11 |
| A12 | ResourceService | backend/services/common/resources.py | none | I07 D03 |
| A13 | WorkspaceService | backend/workspace/service.py | backend/services/workspace_service.py stub | I08 A14 A04 |
| A14 | ValidationService | backend/validation/service.py | none | D03 I05 I08 |
| A15 | ModManagementService | backend/services/tools/mod_management.py | none | A04 A08 |
| A16 | ModCreationService | backend/services/tools/mod_creation.py | none | A13 A14 A08 |
| A17 | ModExportService | backend/export/mod_service.py | none | A14 I08 I09 |
| A18 | DocumentExportService | backend/export/document_service.py | none | A06 I10 |
| A19 | DiagnosticsService | backend/services/common/diagnostics.py | none | I12 |
| D01 | Entity / Identity | shared/models/ | backend/models/data_record.py, file_ref.py, hero.py partial | none |
| D02 | Relation / Evidence | shared/models/relation.py, backend/relations/ (pure rule) | backend/models/relation.py partial | D01 |
| D03 | Game Rules / Validation Policy | backend/validation/policy.py (pure) | none | D01 D02 |
| I01 | Discovery | backend/discovery/ | backend/discovery/source_discovery.py partial | S01 |
| I02 | Scanner | backend/discovery/scanner.py | none | S01 |
| I03 | Parser | backend/parser/ | backend/parser/loader.py partial; darkest_parser.py stub | S01 |
| I04 | Normalization | backend/normalization/ | backend/processing/normalizer.py stub/temporary selection | D01 D02 |
| I05 | Index / Relation Store | backend/index/ | backend/index/store.py stub | D01 D02 |
| I06 | Localization Adapter | backend/localization/ | none | I03 |
| I07 | Resource Resolver / Runtime Metadata | backend/resources/, backend/runtime/ | backend/discovery/path_resolver.py and backend/parser/spine_meta.py stubs; backend/models/spine.py DTO | S01 |
| I08 | Workspace Adapter | backend/workspace/adapter.py | none; ImportResult in service | D01 |
| I09 | Mod Export Adapter | backend/export/mod_adapter.py | none | D01 |
| I10 | Document Writer | backend/export/document_writer.py | none | none |
| I11 | Settings / Favorite Store | backend/settings/store.py (candidate; app_config/ config separated) | none | none |
| I12 | Worker / Logging | backend/worker/, backend/diagnostics/ | none | none |
| I13 | MCP Adapter | backend/mcp/ | none | A01 A02 A04 A05 A06 A07 A08 A12 A13 A14 A15 A16 A17 A18 A19 |
| S01 | Data Sources | external read-only resource (not package) | outside repository | none |
| X01 | Shared / Bootstrap | shared/, bootstrap.py | src/dd_viewer/bootstrap.py minimal; contracts absent | none |

## Scope-specific rules (current overrides)
- D01/D04: A05 execution A04-only; A05→A07 remains maximum allowlist, inactive search edge. A07 read and edit protocols separate; A06 and default MCP read only; A07 edit→A13 explicit approval. A03 parse vs A04 exact lookup, no reverse or A03→I06/I07.
- D02: A01→A11→I11 registration result; caller explicitly submits RefreshSource only on success. I12 fixed typed handler wired to A04 by bootstrap. I12 must not import A04 implementation; no A01→A04, A04→A01, event-bus/service locator. Fixed job path is separate from 97 direct business edges. Restart reconcile registered source revision vs last published, coalesce identical scope/revision, fail stale preserving previous committed snapshot.
- D03: A16→A13 committed registry query; no A13→A16 event. P02 joins A13 current registry with A17 success history, no A17→A13.
- D08: legacy path_resolver.py REPLACE; OS/source discovery I01, resource I07/A12, protected path helper technical boundary. Spine metadata ownership I07; no duplicated resolver/parser. Old code must not be copied into both paths. Existing model/protocol is adaptable, not evidence of feature.
- HB-U03, HD-U01/U02, D08-A: A11/I11 app-scoped build/share file, comic and user-registered relations, translation materials, internal load-plan collection responsibility extensions; P02 calls separately from A06/A07/A08/A15. No A06→A11, A08→I11, A07→A11, A15→I11, I13→A11. D08-B A13 approval, I08 supported conversion/staging/commit, A14/D03 validation; no new edges or external writes.
- S01 all original/Save RO; explicit Base/mods ownership exclusion only. I13 maximum allowlist is not permission; only authorized and implemented capabilities, default OFF. I13→P02/A09/A10/A11 forbidden. A14→I08 read snapshot only. A12 not renderer, P03 not storage; frontend uses shared Protocol only.

## DEP-AC01–08 implementation/check plan (existing AC, all NOT_RUN)
| Existing AC | Expected and test design |
|---|---|
| DEP-AC01 | stdlib ast scan of all active package Python files: Import, ImportFrom with relative module resolution, TYPE_CHECKING included. Map each to role by reviewed manifest, unknown/unclassified paths fail review. No frontend backend/parser/SQLite/FS/writes; domain/shared no Qt/SQLite/IO; adapter no application implementation import. Legacy exception exact file list from T01-01, never expand; remove migrated paths, no sys.path hacks. |
| DEP-AC02 | Construct actual import graph separate from business-call graph, exclude self/internal edges only as specified, SCC/DFS cyclic components 0; report path and line. Do not treat logical DAG as actual proof. |
| DEP-AC03 | Isolated pure models/policies/contracts import with forbidden modules/import attempts observed. No external dependency. models→contracts forbidden; contracts may use models/errors; errors no reverse. |
| DEP-AC04 | Bootstrap construction with explicit injected fake adapters; no global locator; main→bootstrap only. No GUI necessary to exercise service. Assert no work during wiring, no default real filesystem access. |
| DEP-AC05 | P01/P02/P03 and I13 consume shared contracts only, negative fake direct storage/shell/write, MCP capability OFF/denial. A07 read vs edit injection. |
| DEP-AC06 | Synthetic originals/Save immutable before/after; unauthorized, stale, alias/unknown paths denied. Actual Windows write safety A1 gate; no enabled product writes. |
| DEP-AC07 | Inventory dynamic import/reflection, getattr dispatch, signals, task handlers and event registrations separately; unknown dynamic targets manual review/block. Fixed RefreshSource dispatch, generation/stale/failure/coalescing, no hidden reverse. Trace fake service calls against DEP-02; test forbidden edges even where import allowed. |
| DEP-AC08 | Installed wheel in isolated environment outside checkout: absolute dd_viewer imports for migrated files, package includes them, no root backend dependency for migrated slice; preserve legacy temporary until its migration. Full legacy removal only when consumers migrated. |

## Implementation boundaries
X01 split shared (pure) vs bootstrap (composition-only), I12 split Qt-independent scheduler/logger vs frontend queued bridge (P01/P02), A13/I08 and A17/I09 separate coordination vs storage. DI order: config→adapter→pure policies/contract services→higher services→UI and optional MCP. No work performed at construction. Boundary scanner needs path map + allowlist, static and runtime-dispatch evidence separate. 
Handoff: T01-03 contract work, T01-04 harness, T01-05 trace and T01-06 implementation scope. No source edits/CI/PR; 805 NOT_RUN/69 overlay/7 risks OPEN preserved.

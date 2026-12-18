# T01-01 — 기존 GitHub 코드 조사 v0.1
2026-12-06 KST | STATIC_AUDIT_COMPLETE; PRODUCT_TESTS NOT_RUN
기준: [TASKS-001](https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b), [PLAN-02](https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e), [PLAN-02-01](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d), [PLAN-03](https://app.notion.com/p/42cc68f5db4c81bbbdfec29e96f46a4f), [PLAN-04](https://app.notion.com/p/42cc68f5db4c81fab52dffba322e70a9), ENV-06/AGENTS.
Main commit f690cfc6a140fcba535ce1736ae03bd869b7f49b; tree 5e6535de93f7594b4588c96c4a02c645a0288488, recursive tree truncated=false, 44 blobs. 26 Python files directly read (including __init__ and tests). Non-code files inventoried; selected configuration, runtime, status, AGENTS, ENV-06 and license read. No execution, code changes, PR, merge, dependency change or new requirement.

## File inventory / proposed migration
Target paths relative to src/dd_viewer/ unless otherwise stated. Candidate only; T01-02~06 confirm boundaries and implementation approval. Existing files retained until selective migration.
| Current path | State / directly observed behavior | Candidate / treatment |
|---|---|---|
| backend/__init__.py | legacy package version | consolidate backend package |
| backend/discovery/__init__.py | exports | backend/discovery/ |
| backend/discovery/source_discovery.py | partial: register_root exists check + resolve; discover_heroes/find_game_root raise | backend/discovery/; exact SourceID, root type, dedup/overlap, safety, DLC/mode; PLAN03-01/02 |
| backend/discovery/path_resolver.py | 3 methods raise; A-D-only docstring legacy | discovery/resources responsibilities per PLAN03-08; no arbitrary slot cap |
| backend/index/__init__.py | exports | backend/index/ |
| backend/index/store.py | path constructor only; 4 methods raise, no SQL connection/schema | backend/index/; PLAN03-05 |
| backend/models/__init__.py | exports | shared/models/ |
| backend/models/data_record.py | dataclass SourceType, UUID4 default, is_modified; no persistent SourceID/revision | shared/models/; PLAN03-04/04-02 |
| backend/models/file_ref.py | mutable dataclass, defaults; no validated source-specific path/existence | shared/models/ and resource validation; PLAN03-01/08 |
| backend/models/hero.py | DTOs only, free-form dict/list, skin paths as strings | shared/models/; reconcile latest Hero contract |
| backend/models/relation.py | confidence=1 and allowed evidence type checked; blank evidence/target accepted by static logic | shared/models/ and relations; PLAN03-07 |
| backend/models/spine.py | resource and bone DTOs only | shared/models/; runtime/resource split |
| backend/parser/__init__.py | exports | backend/parser/ |
| backend/parser/darkest_parser.py | result DTO, 3 methods raise | backend/parser/; PLAN03-03 |
| backend/parser/loader.py | partial read_bytes/read_text, is_file check; errors=replace, no provenance/boundary/error contract | backend/parser/loader.py; adapt |
| backend/parser/spine_meta.py | supported strings + DTO; inspect raises | backend/parser/; independent implementation/rights gate A3 |
| backend/processing/__init__.py | exports | backend/normalization/ |
| backend/processing/normalizer.py | normalize raises; temporary A/B/C/D preference then first input | backend/normalization/; replace placeholder with approved policy |
| backend/runtime/README.md | notes only, no runtime | docs/architecture/ historical; A3 gate |
| backend/services/__init__.py | exports | backend/services/ |
| backend/services/hero_service.py | 10 methods raise; no wired DI; source-only lookup ambiguity | backend/services/hero/; PLAN04/07 |
| backend/services/workspace_service.py | ImportResult + import_files raises, no write implementation | backend/workspace/; PLAN06 protection; no writes before A1 |
| src/dd_viewer/__init__.py | package marker | retain |
| src/dd_viewer/__main__.py | bootstrap entry | retain |
| src/dd_viewer/bootstrap.py | minimal QWidget; --smoke QTimer quit | retain environment entry; T01 composition root, T03 AppShell not implemented |
| tests/test_models.py | 5 model smoke tests | tests/unit/; extend positive/negative evidence/identity |
| tests/test_phase1_not_implemented.py | 4 expected NotImplementedError | tests/unit/ temporary characterization; replace as corresponding feature implemented |
| pyproject.toml | src-only dd_viewer* package, pytest adds root and src | retain pins; migrate legacy backend, wheel installed-import regression candidate |
| requirements.txt | -e .[gui,dev] | retain |
| requirements-windows.lock | 10 pinned packages incl. PySide6/pytest; includes requirements.txt | retain; pip/bootstrap/build backend separately managed, no hash lock claim |
| .python-version | 3.14.10 | retain |
| .github/workflows/ci.yml | Windows x64, PR/workflow_dispatch, install/check/compile/test/Qt smoke/wheel build | retain; candidate installed-wheel import and boundary tests later |
| .gitignore | inventory | retain/review before implementation |
| AGENTS.md | approved collaboration/safety policy | retain |
| LICENSE | Unlicense for repository | not external code permission |
| README.md | inventory | update when implementation changes |
| STATUS.md | old Phase 1 TODO and references | historical archive per ENV06 |
| docs/BACKEND_PHASE1.md | inventory | historical archive per ENV06 |
| docs/HANDOFF.md | inventory | preserve, later update if relevant |
| docs/architecture/ENV-06-LAYOUT.md | approved target layout; migration pending | retain |
| docs/architecture/ENV-07-GIT-POLICY.md | inventory | retain |
| docs/architecture/ENV-08-SETUP.md | inventory | retain |
| docs/architecture/ENV-10-CI.md | inventory | retain |
| docs/architecture/ENV-12-VERIFICATION.md | inventory | retain |

25 explicit NotImplementedError methods: discovery 2 + resolver 3 + index 4 + darkest parser 3 + spine meta 1 + normalize 1 + hero 10 + workspace 1. Counts are methods, not requirements. No main product UI, actual scanner, localization/LOC2, relation index, resource renderer, search, favorites/settings/navigation, worker/cancel, validation/recovery, mod tools, export, MCP implementation located in tree. Do not infer missing product behavior from docs or external tools.

## Environment and CI
Python 3.14.10; PySide6 6.11.3; pytest 9.2.0; setuptools >=80,<90. Current package find includes only src/dd_viewer*, not root backend. Editable checkout plus pytest pythonpath makes legacy imports possible; wheel build success is not evidence of backend included or installed import. Confirm in T01-04/06 without duplicating implementation.
PR #1 final CI [47121488018](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/actions/runs/47121488018) SUCCESS, head 6ebd0e601f6aa5388a7f2f9f29dd620d5e8f67df; Git tree identical to main (5e6535de93f7594b4588c96c4a02c645a0288488). Jobs directly confirmed dependency/install/check, compile, tests, Qt smoke, wheel success. AGENTS records 9 tests passed in earlier ENV12 run 47119387217; final CI exact count not independently read from logs. main runs query returned 0; no new CI run. Product AC/TV remain NOT_RUN.

## Other branches / references
11 branches listed; main fixed as actual product snapshot. feature/backend-scaffold 84ee914451e8c6d71c6439a2d83cf993318cb752: 35 blobs, entrypoint raises SystemExit, Hero/Workspace classes pass, old pyproject Python>=3.12/PySide6>=6.6; layout reference only, no merge or duplicate imports. Docs branches are evidence, not main implementation; existing Draft PR #2 remains outside this task. Existing external-source audit 32 rows REUSE0/ADAPT7/REFERENCE18/REPLACE4/HOLD3 unchanged. DDTools/SkinPacker summaries are reference only; source permission not established. No direct external copy; skin independently implemented. No assumption that Unlicense covers external code.

## Handoff / acceptance
T01-01 static inventory completed, not product test or implementation acceptance. T01-02: map approved 40 modules/97 direct edges to package candidates, distinguish existing imports vs approved dependencies; define DI/composition root and boundary tests. T01-03: exact refs, request/result, evidence, error/revision/generation, approval contracts. T01-04: worker/cancel/redaction/synthetic safety harness and installed-wheel test candidate. T01-05: 805 traceability. T01-06: scope/AC/rollback before code changes.
Keep 805 active AC/TV NOT_RUN, 69 overlay, 7 risks OPEN, P04-I02~08 OPEN; technical gates A1~A6 and original read-only remain. No product code written, no tests run, no GUI/game execution. No new design decisions. Full non-code document body review and other branches' entire history outside T01-01 scope. This report is a static audit record, not an independent code review or product acceptance.

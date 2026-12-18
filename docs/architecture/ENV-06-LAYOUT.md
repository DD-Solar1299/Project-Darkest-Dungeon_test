# ENV-06 — Target repository layout (Review)
Source: SDD-BASELINE-001 Confirmed, https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68
Audited inputs: main c41a9ad, feature/backend-scaffold 84ee914. This is a proposed layout, not a migrated tree.

```text
src/dd_viewer/
  __init__.py
  __main__.py
  bootstrap.py
  app_config/
  shared/
    models/
    contracts/
    errors.py
  backend/
    discovery/
    parser/
    normalization/
    index/
    localization/
    relations/
    resources/
    services/
      common/
      hero/
      tools/
    workspace/
    validation/
    export/
    runtime/
    mcp/
  frontend/
    app/
    components/
    views/
      home/
      data_sources/
      favorites/
      settings/
      hero/
        hero_list/
        viewer/
        build/
        codex/
        skin/
        settings/
      tools/
        translation/
        mod_manager/
        mod_builder/
        document_export/
    runtime/
    resources/
tests/
  unit/
  integration/
  acceptance/
  fixtures/
docs/
  architecture/
  audit/
  archive/
scripts/
.github/workflows/
pyproject.toml
README.md
AGENTS.md
.gitignore
LICENSE
```

## Ownership
bootstrap wires concrete implementations; shared contains pure dataclasses, protocols, errors, IDs and DTOs without Qt/SQLite dependencies. Frontend depends on shared contracts, not parser/index/storage internals. Backend implements contracts; no frontend imports. Backend runtime handles resource metadata and runtime contract; frontend runtime owns display/playback adapter. No runtime engine selection yet. Discovery owns source registration/scanning/path validation; parser owns read-only loader and format parsing; normalization preserves provenance; index owns SQLite data and relation persistence; relations computes evidence-based links; resources resolves actual files. Common services coordinate search/navigation/favorites/settings and Viewer queries. Hero services own six hero feature use cases; tools services coordinate translation/mod management/mod creation/document output. Workspace alone owns edits, revisions and recovery; export separates custom mod and document outputs, validation gates writes. MCP calls same approved services; no direct storage access. UI navigation state stays frontend, persistent preferences through common service. No standalone v2 viewer folders.

## Migration map
| Existing main | Target | Treatment |
|---|---|---|
| backend/models/*.py | shared/models/ | preserve useful dataclasses, refactor source IDs/evidence |
| backend/discovery/*.py | backend/discovery/ | consolidate path resolver, no duplicate |
| backend/parser/loader.py | backend/parser/loader.py | adapt encoding/error policy |
| backend/parser/darkest_parser.py, spine_meta.py | backend/parser/ | preserve contract evidence; implement independently as approved |
| backend/processing/normalizer.py | backend/normalization/ | remove provisional skin fallback after rules verified |
| backend/index/store.py | backend/index/ | refactor stub |
| backend/services/hero_service.py | backend/services/hero/ | retain useful contracts, reconcile latest SDD |
| backend/services/workspace_service.py | backend/workspace/ | refactor stub, one write boundary |
| backend/runtime/README.md | docs/architecture/ | preserve historical evidence |
| tests/test_models.py | tests/unit/ | migrate and extend |
| tests/test_phase1_not_implemented.py | tests/unit/ | temporary characterization; replace with actual behavior tests as implemented |
| STATUS.md, docs/BACKEND_PHASE1.md | docs/archive/ | preserve as history, update links |
| feature src/main.py, app_config, frontend, shared | src/dd_viewer/ | reuse layout, not duplicate empty classes |
| feature .gitignore, tests layout | root/tests | adapt |
All target package paths above relative to src/dd_viewer unless tests/docs/root. Use installed src layout, absolute dd_viewer imports, no sys.path hacks. Packaging config and editable install in ENV-08. No bulk empty directories; create packages when tasks require them.

## Local data boundary (proposed)
Repository contains code, synthetic or licensed fixtures and app-owned assets only. Reference repo is sibling checkout, never imported at runtime. Original game/local/Workshop/user custom/save paths external and read-only. Proposed app data root %LOCALAPPDATA%/DDViewer: settings, logs, cache/index, managed workspace metadata; user-selected workspace and export directories external, disjoint from originals and each other. Workspace staging/recovery/snapshots under managed workspace; exact storage scheme and transaction semantics deferred to Plan. Never commit game assets, save data, real paths, credentials, databases, workspace contents, exports, binaries, .venv or caches. Use tmp_path for tests; real game tests opt-in local only.

## Migration gates
1. ENV-07 establish integration branch and PR rules; preserve existing branches.
2. ENV-08 install/pin dependencies and configure package discovery.
3. Selectively migrate main code and feature scaffold; update imports and tests in same change. No direct merge of duplicate trees.
4. ENV-12 verify package import, entrypoint, tests, Qt smoke and original data safety. Existing stub tests are not acceptance.
5. Plan/Tasks prerequisite: full ID/AC traceability and technical gates retained.
No source moves, code changes, tests, or CI runs in this document change. User approval of layout pending.

## Approval addendum
2026-12-03: user authorized ENV-06 layout and ENV-07 policy adoption and ENV-08 progression. Historical Review text retained. Migration and verification pending.

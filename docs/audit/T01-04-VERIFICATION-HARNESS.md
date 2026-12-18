# T01-04 — worker, diagnostic and protection verification harness v0.1
2026-12-06 KST | DESIGN_WORK_COMPLETE / EXECUTION NOT_RUN
Sources: [PLAN-02-06](https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58), [PLAN-02-07](https://app.notion.com/p/42cc68f5db4c8154acdaf71c45d6770f), [PLAN-02-08](https://app.notion.com/p/42cc68f5db4c8121812ec5cb64545cc1), [PLAN-02-10](https://app.notion.com/p/42dc68f5db4c8141b90af7b4fec43202), [PLAN-04-09](https://app.notion.com/p/42cc68f5db4c81779e6bc5b9481cbc72), [TEST-001 v1.0](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13), [T01-02](T01-02-PACKAGE-DEPENDENCY-MAP.md). Main f690cfc6a140fcba535ce1736ae03bd869b7f49b. Existing Qt/CI evidence only.
## Harness ownership and isolation
- X01 bootstrap constructor injection; I12 Qt-independent task scheduling/cancellation/logging; A19 diagnostics API; P01/P02 queued UI bridge; P03 owns runtime release. A04 index publication and I05 DB ownership; A13/I08 actual workspace write disabled pending A1. No direct UI→I12 business implementation, no I12→A04 import, no worker direct widget update. A19→I12 and A02/A04→I12 existing; common work contract D02 fixed handler only. No new module or edge.
- Candidate tests/unit/test_dependency_boundaries.py, tests/unit/test_contracts.py, tests/unit/test_worker_contract.py, tests/unit/test_redaction.py, tests/unit/test_protection_policy.py, tests/integration/test_refresh_dispatch.py, tests/integration/test_installed_package.py. Synthetic fixture directory tests/fixtures/ with manifests; pytest tmp_path fake original/Save/workspace/export directories only. No actual game, Steam profile, personal absolute path, binary or private data in repo. No bulk empty files, no new dependency. Implementation PR chooses actual files and test granularity.
- Isolated fake adapter/clock/cancellation token/scheduler/event collector and fault hooks injected; do not patch real files or trigger unsafe writes. Record reproducible fixture hash, commit, OS/Python/Qt, command, expected/observed and verdict. If timeout/commit ambiguous, reconcile before retry. No real timeout threshold or worker pool size invented.
## Existing TASK-AC01–08 and D02/D07 scenarios
| Existing AC | Synthetic expected / negative scenario |
|---|---|
| TASK-AC01 | queued result bridge owns UI thread; worker never directly touches widget; heartbeat under delayed fake scan; actual responsiveness measured separately A2 |
| TASK-AC02 | select generation g1→g2, g1 completes late; discard g1 even if success; compare scope and committed revision; close unsubscribes without cancelling shared job |
| TASK-AC03 | queued cancel, running cancel at safe point, timeout before publish; CANCEL_REQUESTED until terminal; cancel after irreversible commit reports actual success/partial not rollback |
| TASK-AC04 | same resource key simulated concurrent writer rejected; lock owner and revision rechecked after acquisition; OS interprocess lock actual A1 gate |
| TASK-AC05 | fake connection per owner, no cross-thread use; committed immutable snapshot retained by reader; actual SQLite/WAL/Windows test separately |
| TASK-AC06 | close stops submissions, cancels pending, drains safe commit/recovery and releases resources; no forced terminate; P03 session release |
| TASK-AC07 | fake IO/parse/internal exceptions converted to safe Result+ErrorInfo, sequence/order/progress, correlation ID preserved |
| TASK-AC08 | same scoped service call via fake UI and MCP; OFF rejects, no I13 privilege bypass, no unauthorized write or direct UI change |
| D02 / DEP-AC07 | registration failure/cancel no refresh; successful result explicit typed RefreshSource submit; fixed handler calls A04; generation compare; submit/run failure keeps registered revision plus last good snapshot stale; restart reconcile missing refresh and coalesce same scope/revision; no dynamic business dispatch or reverse callback |
## ERR / diagnostic security
Use existing ERR-AC01–08 and CONTRACT01–08. Test injected malformed file, invalid encoding, ambiguous lookup, missing vs unsupported, stale/cancel, failed operation and previous good state. I12 redaction before emit/persist/export; A19 safe DTO. Candidate redact absolute personal/Save paths, credential/token/authorization values and raw prompts, preserve safe relative path/record/source/error family/operation id. Tests use synthetic secrets and ensure absent from serialized Result/log/event; no claim of exhaustive security. One diagnostic per cause with correlation, error resolution not log deletion. Log export separate approved destination, not enabled here.
## SAFE-AC01–10 and protection gating
| Existing AC | Fixture / expected |
|---|---|
| SAFE-AC01 | before/after manifest hashes of synthetic original + Save; no changes after attempted forbidden operations |
| SAFE-AC02 | path traversal, case overlap, nested root, link/junction/reparse, hardlink alias, UNC/device/reserved name, path replacement; classify unknown as reject. Pure/fake only here; Windows actual identity+handle race validation A1 |
| SAFE-AC03 | default skip+notify, missing approval, changed target fingerprint or overwrite scope reject |
| SAFE-AC04 | stale revision/approval or input/target fingerprint mismatch rejects before effect |
| SAFE-AC05 | fake failure at prepare/staging/validation/commit/cleanup; journal restart idempotent; last good revision kept; actual crash/atomic publish A1 |
| SAFE-AC06 | simulated capacity/permission error preserves prior version/output; no automatic uncertain write retry |
| SAFE-AC07 | index refresh failure after successful commit keeps committed workspace and stale derived index; rebuild separately |
| SAFE-AC08 | unknown mandatory game/package rule/failed validation or missing distinct approval blocks export (A5/A1) |
| SAFE-AC09 | MCP OFF/spoofed caller/replay/expired scope/direct shell/DB or write request denied |
| SAFE-AC10 | virtual hero build leaves originals, Save, actual Workspace, committed registry unchanged; approved A11/I11 separate app collections/selected share file only after A1 |
Protect original RO including existing User Custom and Save; newly acquired custom copy exception only approved new separated destination then RO. Separate I05/I11/I12/I08/I09/I10 write roots, no implicit overwrite. D08-A/B and HD/HB app-specific boundaries inherited, no actual write enabled. Fake path policy cannot certify Windows protection; A1 handle/identity/TOCTOU, process lock, crash/recovery and permission tests needed before effects.
## ENV and commands (plan, not executed)
Python 3.14.10 / PySide6 6.11.3 / pytest 9.2.0, current Windows lock; use existing CI filters. Targeted python -m pytest path; python -m compileall -q src backend tests; python -m pip check; python -m dd_viewer --smoke in offscreen Windows; python -m pip wheel --no-deps . --wheel-dir <isolated temp>; install wheel outside repo into clean venv and verify migrated modules import without checkout/PYTHONPATH. Do not change pins or bootstrap/CI without scope. Prior 9 tests characterize environment/stubs only. First PR scope T01-06; other harness tests at relevant implementation slices.

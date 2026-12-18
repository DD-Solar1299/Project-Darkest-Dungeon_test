# AGENTS.md — DD1 Data Viewer & Mod Tool

## Authority and scope
- Notion SDD-BASELINE-001 is authoritative: https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68 . Use the current approved source document and version for each task. Figma is UI design evidence; GitHub is implementation evidence. If Notion is inaccessible, request a task-specific approved excerpt; do not infer missing requirements from old code.
- v1: common foundation, AppShell, data sources, search, favorites, settings, MCP, hero (list/viewer/build/codex/skin/settings), tools (translation/mod manager/mod builder/document export). Home is included. Standalone codex, monster, curio, dungeon and hamlet are sidebar-only in v1; detailed views/functions deferred to v2; required references only.
- Do not silently change scope, approved requirements, contracts or technology. Report conflicts and request approval for affected changes. Full ID/AC mapping remains a Plan/Tasks prerequisite.

## Non-negotiable safety
- Base Game, Local Mods, Steam Workshop, User Custom Mods and Save are read-only. Edit only Workspace Copy; explicit approved Export to separate destination. Reject path overlap, traversal and unsafe links; preserve originals and last good revision. No implicit overwrite.
- Preserve source identity, exact record references, provenance, errors and revision. Never guess relationships, skill ranks, game rules, skin slots or calculation results. Discovery order is not game override order.
- MCP default off; same service permissions and explicit approval for writes/exports. No direct storage bypass. Virtual hero builds do not edit actual files.
- Reference repository is not a runtime dependency. Skin functionality independently implemented, no direct reference-code copying. Check license/provenance before other reuse. Never commit game assets, real saves, credentials, local paths, DBs, exports or generated binaries.

## Architecture and environment
- Read relevant sections of docs/architecture/ENV-06-LAYOUT.md and ENV-07-GIT-POLICY.md. Target package src/dd_viewer; shared pure models/contracts, frontend UI, backend services/storage; bootstrap wires implementations. No frontend direct parser/index/storage access; no backend frontend imports. Workspace owns edit/recovery; validation gates export.
- Current root backend is legacy pending selective migration; no duplicate implementations or bulk empty folders. Use absolute dd_viewer imports after migration.
- Windows x64 Python 3.14.10, PySide6 6.11.3, pytest 9.2.0 verified in the local Windows .venv; ENV-08 installation and dependency lock verification completed (pip check passed; 9 tests passed). Follow docs/architecture/ENV-08-SETUP.md. Do not silently substitute versions. No new dependencies without justification and approval.

## Task workflow and context economy
1. Read this file, task ID, relevant approved requirement/AC, current branch/status and relevant handoff. Inspect only affected files, direct dependencies, shared contracts and relevant tests. Expand scope only when evidence requires it; avoid repeated full repository scans.
2. Confirm task objective, allowed files, expected output and test plan. If missing requirements block work, ask; continue independent safe work.
3. Implement minimal coherent change; preserve existing behavior outside scope. No unrelated formatting or speculative features. ChatGPT handles design/docs and scoped code; Codex implementation/debug; Actions repeatable verification. One owner per task; coordinate overlapping files.
4. Run targeted tests first; full suite for integration/release or cross-cutting changes. Use synthetic fixtures/tmp_path; real game tests opt-in local read-only. Report commands, environment, pass/fail/skipped counts and blockers. Stub tests are not acceptance. No fabricated success.
5. Update handoff or PR with task ID, source/version, AC, changed files, branch/base/head, tests, unresolved issues and next step. Keep concise; no full conversation transcript. Distinguish planned, implemented, tested, accepted.

## Git and CI
- Use approved integration branch chore/sdd-v1-environment until environment merge; subsequent task branches from latest main. No direct AI push to main, force push, branch deletion or merge without explicit user approval. Preserve existing branches. Stop on unexpected local changes; do not discard them.
- Conventional-style commits type(scope): subject; atomic logical changes. PR includes scope, requirement IDs, AC, actual tests, safety and rollback. User approval before merge; squash recommended. Revert via new PR.
- Do not trigger redundant Actions or full builds for docs-only changes; ENV-10 implements filters/concurrency; cumulative PR diffs may still trigger CI. Never skip required validation for quota; report blocker.
- Do not claim independent review of your own work. User approval and technical verification are separate.

## Current gates
ENV-08 local installation and Windows dependency lock verification completed; ENV-10 original CI passed (run 47115652789); ENV-11 work areas configured and scope corrected. ENV-12 minimal entrypoint and CI lock integration committed; CI run 47119387217, tested head 936775531dbfef56f1720684f8e1335adab07042: SUCCESS; 9 tests passed (0.04s), pip check, imports, compile, python -m dd_viewer --smoke and wheel build passed. User approved PR #1 closeout and squash merge conditional on final CI. DD1 parser/override/loc2/Spine/calculation/skin rules, Workspace recovery, actual game package recognition, MCP connection and license verification remain technical gates. Unverified mandatory export rules block export. No v2 implementation without change approval.

## Approval record
2026-12-03: user approved ENV-09 rules. User reports Codex checked the instructions; automatic discovery remains NOT VERIFIED. Explicitly read and apply AGENTS.md at task start; verify compliance through task evidence.

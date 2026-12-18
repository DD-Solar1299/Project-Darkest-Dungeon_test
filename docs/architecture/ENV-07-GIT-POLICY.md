# ENV-07 — Git branch and commit policy (Review)
2026-12-03. Source: approved SDD-BASELINE-001 and ENV-06-LAYOUT.md (Review).
Current branches verified via GitHub API: main c41a9ad; feature/backend-scaffold 84ee914; chore/env-04-audit 4835842; chore/env-04-codex-review 149d075; test/chatgpt-access-20261203 ba97d77. All report protected=false.
## Branches
main: stable integrated baseline; no direct AI pushes. No permanent develop branch. Proposed temporary chore/sdd-v1-environment from current main after approval; selectively import approved audit/architecture docs and scaffold, not merge duplicate source trees. Preserve audit, scaffold and test branches until reviewed. No deletion or force push without explicit approval.
Task branches from latest main: feature/<task-id>-<slug>, fix/<task-id>-<slug>, docs/<task-id>-<slug>, chore/<task-id>-<slug>, test/<task-id>-<slug>. Lowercase ASCII. One task owner and branch; no concurrent edits to same files without coordination. ChatGPT design/docs and scoped code, Codex implementation/debug, Actions repeatable verification. Reference repository read-only for implementation.
## Commits
Conventional-style type(scope): subject; types feat/fix/refactor/test/docs/chore/build/ci. Example chore(env): define package layout; feat(discovery): register source roots. Body or PR links task ID, requirement IDs and source version, rationale and test results. Atomic logical changes; no unrelated formatting, secrets, game assets or generated data. No fabricated test results.
## PR and merge
One logical task or coherent integration batch per PR; draft until ready. Include base SHA, scope, changed files, requirement/AC links, tests actually run, known failures, original-data safety, migration/rollback. Review diff and resolve conflicts; user explicit approval before main merge. Squash merge recommended for task branches; preserve historical audit branch commits. Do not self-certify independent review. Revert merged commit via new PR, never reset main. Branch protection currently absent; private Free account enforcement not verified, use manual gates until supported. No plan upgrade required by this proposal.
## CI economy
ENV-10 to configure PR/push filters, avoid duplicate runs, cancel superseded runs, skip docs-only changes except relevant checks, targeted local tests first, full suite on integration/release, Windows runner for platform-dependent tests. Never bypass required tests for quota; report quota blocker. No workflows changed here.
## Handoff
Record branch, base/head SHA, task IDs, changed paths, tests and next action in docs/HANDOFF.md or PR. Read only relevant files plus shared contracts and requirements. Stop on conflicts or scope changes. Notion remains authoritative for requirements; GitHub records implementation evidence.
## Approval
Review proposal only. ENV-06 approval and ENV-07 approval pending; no integration branch created, no code moved, no PR/merge/settings change. ENV-08 config and ENV-12 verification remain pending.

## Approval addendum
2026-12-03: user authorized ENV-06 layout and ENV-07 policy adoption and ENV-08 progression. Historical Review text retained. Migration and verification pending.

# PLAN-01 중간 공유 — 2026-12-04
Status: IN_PROGRESS / review only / NOT_RUN. Not a new approved baseline.
## Scope
1392 inventory IDs, 808 feature candidates (759 exact table IDs, 48 mention/group, 1 intentional gap FAV-004). 36 selected semantic relationship groups are not exhaustive. 5 source restorations, 42 uncertain scopes, AC/TV partial, REM-11 approval pending.
Historical prose audit: 503 non-table lines, 19 exact matches, 484 semantic review rows. All six final row files were fetched and IDs checked: 484 unique, zero missing/extra/duplicate.
| Domain | Total | Retained | Expanded | Relocated | Superseded | Partial | Unresolved | Excluded | Nonrequirement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HERO |132|100|0|3|3|7|3|0|16|
| VIEW |161|130|0|6|1|5|0|2|17|
| LOC |24|10|1|2|4|1|2|0|4|
| BUILD |41|23|3|0|6|2|2|0|5|
| SETTING |84|60|3|1|5|5|1|0|9|
| CODEX |42|28|1|2|5|1|0|0|5|
| Total |484|351|8|14|24|21|8|2|56|
No MISSING labels; not proof of no omissions.
## Sources
[Audit](PLAN-01-INVENTORY-HISTORICAL-PROSE-AUDIT.md), [Inventory](PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md).
- [HERO row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-HERO.md)
- [VIEW row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-VIEW.md)
- [LOC row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-LOC.md)
- [BUILD row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-BUILD.md)
- [SETTING row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-SETTING.md)
- [CODEX row review](PLAN-01-HISTORICAL-PROSE-ROW-REVIEW-CODEX.md)
Notion PLAN-001 https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921
## Approval evidence (documentary, not independently verified chats)
HISTORICAL_APPROVAL 60; HISTORICAL_DECISION 127; LEGACY_CONFIRMED 24; DELEGATED_DECISION 47; CURRENT_BASELINE 18; VIEW Confirmed Phase 1 161; HISTORY_ONLY 39; OPEN 8. Total 484.
AP-01 normalize VIEW approval categories (including nonrequirements); AP-02 distinguish direct approval vs documentary evidence; AP-03 Draft baseline not approval; AP-04 link delegation scope; AP-05 refine grouped IDs to individual requirements/AC; AP-06 revision/change reason; AP-07 reconcile GIF candidate vs approved (HERO-P133/SETTING-P028).
## Proposed unique gap registry (not approved)
| ID | Condition | Historical rows |
|---|---|---|
| GAP-001 | Revision/change reason | HERO-P016, LOC-P009 |
| GAP-002 | Dropdown roster filename | HERO-P019, VIEW-P040 |
| GAP-003 | Skin roster portrait filenames | VIEW-P063, VIEW-P064, VIEW-P065 |
| GAP-004 | Top portrait/name/skin selector | HERO-P033 |
| GAP-005 | Palette/skin merge | HERO-P040 |
| GAP-006 | Save record links/missing values | HERO-P098, BUILD-P015 |
| GAP-007 | Edit/Preview behavior | HERO-P145, SETTING-P040 |
| GAP-008 | Editor vs game hierarchy | HERO-P146, SETTING-P041 |
| GAP-009 | Viewer localization fallback | VIEW-P042 |
| GAP-010 | Description field contract | BUILD-P010 |
| GAP-011 | Shared vs hero UI scope/conflicts | SETTING-P025, SETTING-P042 |
| GAP-012 | Editor search/filter specifics | SETTING-P036 |
| GAP-013 | Codex related hero navigation | CODEX-P005 |
| GAP-014 | HERO-VIS source and HERO-010 ownership | HERO-P011 |
| GAP-015 | Source reuse/license/Save parser | HERO-P100, HERO-P122, BUILD-P017, SETTING-P017 |
| GAP-016 | Localization mapping and generation precedence | LOC-P016, LOC-P017 |
| GAP-017 | Common description component/Rank Indicator | BUILD-P011 |
29 rows grouped into 17 proposed items. Keep distinct subconditions (especially GAP-014~017); no deletion of historical IDs. Registry not yet created.
## Next review for Codex
Independently check counts, approval evidence, semantic grouping, superseded 24/excluded 2, source completeness, relevant-domain duplicate/conflict coverage, bidirectional traceability and PLAN-01 exit criteria. Report contradictions and missing evidence, recommend corrections before changing baseline. Proposed registry fields: GAP ID, historical row IDs, current requirement IDs, approval reference, owner/related docs, disposition, approval/verification/implementation statuses, AC, revision/change reason.
## Constraints
Read-only original game data; Workspace edits only; Export Custom Mod. No implementation, tests, main merge, Figma or approved requirement changes during this review. Notion is design/decision authority; GitHub is traceability working branch. PLAN-02 not authorized by this checkpoint.

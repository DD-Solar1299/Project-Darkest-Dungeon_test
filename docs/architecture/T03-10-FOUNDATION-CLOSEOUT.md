# T03-10 — Common UI integration and foundation closeout
2026-12-06 KST. User approved PR #15 review/merge and T03-10 integration, residual/gate classification and foundation closeout. PR #15 merged ce801a2d5876cb7ffc81c8b9c0724133f74447fb, exact prior head 138 tests PASS. Follow-up separate PR.

Authority: TASKS-001 v0.1, PLAN-05-02/04/05/06/07/08/09 and PLAN-05-10 final design approval, PLAN-04-09/10, SDD-VIEW-001 FIN/CL-A, PLAN-06/10 technical handoff. Existing 04-A/T, 05-A/T, 09-A/T, NAV001–006, H01–09, B01–09, Q30/31 and COM-AC04/05/07/08/10/12 are trace candidates, not new requirement IDs or product acceptance.

## Integrated foundations (not product completeness)
| Task | Evidence / status at base main | Remaining |
| --- | --- | --- |
| T03-01 | PR10 Shell, 9/51 registry, sidebar | native layout/focus, finalized visual design |
| T03-02/03 | PR11 read session source/search, scoped queries | full file inventory, richer search, counts, persistence |
| T03-04/05 | PR12 favorites/Pin/session preferences | actual list Pin, full CFG, durable recovery |
| T03-06/07 | PR13 worker and A19 session diagnostics | general queue, complete coverage, durable logs |
| T03-08 | PR14 exact common A06/A08 inspector | full domain consumer, loc/resource, relation page UI |
| T03-09 | PR15 common Qt primitives | model/view/table/tree, native acceptance |
| T03-10 | this PR integration and fixes | separate review/merge, native/actual product acceptance later |

### T03-10 corrections
- Back stores bounded parallel local route/search contexts (100), skips no-longer-supported routes. Re-query first page on return, restore only exact selected RecordRef with unchanged global scope/language and nonstale hit. No prior cursor reuse or rollback of global preferences. If exact target not on first page, clear selection and explain, not claim deletion. No cross-page scroll/selection restoration; domain Viewers own later exact navigation contexts.
- Home displays observed session registration/ready/selected counts, not loaded game mods or Workspace completion. Pre-observation counts unknown (not zero), after LIST/SourceUpdate empty is known zero. Game version, mod counts, project/export completion remain unknown. Same-route navigation does not clear current search context.
- Four new tests: complete two-source workflow with exact record/related/favorite/back, failed refresh and recheck, independent log deletion, registration removal/no substitution, source hash equality and new session; dirty settings/resize/V2 guard; minimize and busy close with delayed real session; bounded navigation history. Tests are synthetic checkout/offscreen, not native Windows monitor/DPI/IME/media or actual game.

## Residual classification and delivery
Classification: INDEPENDENT_BACKLOG = implementation possible without unresolved game/OS inputs, not done. DOWNSTREAM_CONSUMER = existing approved scope implemented at first consuming task. TECH_GATE = actual effects or claims blocked until evidence. No new requirements or changes to 40/97 direct-call policy. Foundation can be closed after separate PR merge without claiming these items completed.

| Category | Residual | Delivery / condition |
| --- | --- | --- |
| INDEPENDENT_BACKLOG | Search history/suggestions UI, AND/OR/exclude/advanced filters, exact favorite scope, full page controls, independent scope denominator, multi-page restoration | T03 residual/first T05/T06 query consumer; existing A05/A06 only, no guessed names |
| INDEPENDENT_BACKLOG | DataFile read-only tree/table/metadata and inventory detail projection; generic lazy list/model/table/tree; safer bounded large relation paging | T03 residual/first T05/T06 consumer; use committed FileRefs and explicit approved contracts |
| INDEPENDENT_BACKLOG | Full CFG01/03/04/05/08 fields, shortcut conflicts, approved link controls, complete labels/accessibility and richer app-level diagnostics | T03 residual or consuming T05/T06; no unsafe OS reveal, no unprovided resource/URL |
| INDEPENDENT_BACKLOG | General worker queue/task scheduling, safe retry and diagnostic coverage | T04 first write/validation consumer; preserve single owning SQLite and no write capability grant |
| DOWNSTREAM_CONSUMER | Workspace status/dirty/approval/registry, validated paths and path reveal, Home committed project counts | T04 PLAN06, A01 gate for physical effects; actual Export completion T07 |
| DOWNSTREAM_CONSUMER | Actual Hero List/Viewer Pin, selected context across subroutes, full detail and A12 resource metadata, domain relations | T05 PLAN07; localization/runtime technical gates feature-specific |
| DOWNSTREAM_CONSUMER | Actual mod counts and independent Mod Manager filter, link/media resources, tool-specific list/form | T06 PLAN08/07, actual package/read/write gates |
| TECH_GATE | Persistent preferences/source/identity/index/logs, registry/GOG discovery and safe relocation, restart/migration/recovery, physical reveal/write/delete | A01/IDENTITY/WRITE; no actual path/ACL/reparse/TOCTOU/recovery proof, keep volatile |
| TECH_GATE | Native Windows DPI 100/125/150/200%, UI scale, IME, focus/contrast, sustained Qt/WebEngine performance and media pause/resume | A02/RUNTIME and T08 real platform evidence; current offscreen logical resize only |
| TECH_GATE | Actual localized key bindings/LOC2, supported encoding and compiler | A04/LOC2; do not guess keys, name search/sort remains fallback |
| TECH_GATE | Actual Spine body/FX/sapper rendering and external code/assets rights | A03/RUNTIME; metadata only |
| TECH_GATE | Game load order, package recognition, Save/DSON and roster | A05/PACKAGE/LOADORDER, A06/SAVE; no engine claims |
| TECH_GATE | Figma detailed visual first-consumer review, user assets/links and actual game/UX acceptance | T05/T06/T08, actual assets/rights and native evidence as needed; no blanket redesign prerequisite |

No new dependencies, workflows, backend edges or actual game/Save writes. 805 product AC/TV NOT_RUN, 69 overlays, 40/97, 7 OPEN risks, PLAN06 technical INCOMPLETE, T02 FOUNDATION_COMPLETE_WITH_GATES remain unchanged. Final closeout status: T03 FOUNDATION_READY_FOR_MERGE_WITH_GATES only after successful exact-head CI; after explicit user merge, FOUNDATION_COMPLETE_WITH_GATES (not all requirements accepted). T04 next: PLAN06/D08-B safe Workspace/Validation contract and isolated synthetic storage only before A01. Do not enable actual physical mutations or Export. Actual CI evidence recorded separately in PR and Notion; rollback via reviewed revert PR; author review only.

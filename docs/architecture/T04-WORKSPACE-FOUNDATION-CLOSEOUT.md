# T04 — integration and foundation closeout candidate
2026-12-06 KST. PR #26 exact head 2736a19733cbc427ee4a842b44909324c8b18038: Windows CI 263 PASS; merged 2ad254405acf3278cdf31fbb83a3a9c0df557eb0.
Authority: TASKS-001, PLAN06-02/03/04/05/06/07/08/09, GAP01–06, PLAN07. No new requirement, AC, architecture or technical approval.

## Integration
- A13 trusted append of actual I08 stage into same live draft, exact generation, unchanged previous bytes/origins, new independent IDs. Conflicts skip. No append while edit preview outstanding. Acquisition is a separate operation, not a reversible ordinary edit ADD; existing disjoint lexical Undo/Redo remains, reports stale. Actual reverse projected size checked before mutation. Explicit cancellation clears internal pending grant.
- Only one active copied-project editor; dirty switch requires exact old ID/generation and explicit discard approval. New target opens before old volatile unregistered draft/history removed. Cancel leaves both. Save unavailable; no disk/registered-project deletion. Normal navigation retains active draft. Other copied drafts remain available. Single supported copy auto-open only with no active editor or same project; cross-project auto-switch cannot discard.
- Existing per-session 100 groups/32MiB history and replay budget retained; one active copied editor, separate sample remains. Logical bytes, not heap performance certification. Copy append itself not Undoable, full acquisition history/production committed-project switch, complete multi-target and domain Viewer integration deferred.

## Remaining and T05 readiness
| Classification | Remaining / prerequisite |
| --- | --- |
| FOUNDATION candidate | PR #17–26 merged; PR #27 CI/review required before FOUNDATION_COMPLETE_WITH_GATES; no product acceptance. |
| Independent backlog | Logical delete/restore and permanent deletion approval UI, autosave timer/recovery choices and lifecycle, advanced file/asset grouping, approved overwrite, acquisition undo policy, source re-observation for unchanged files, complete UX/registry counts and performance. |
| Downstream | Hero domain Viewer/RecordRef routes, semantic validators and asset closure in T05/PLAN07; mod/compat and package/Export in T06/T07; actual Figma and integrated product tests T08. |
| Technical gate | A01 OS identity/TOCTOU, durable storage/journal/pointer/leases/flush/ACL/ENOSPC/restart, archive acquisition and RO registration, actual delete/restore/export/MCP blocked; A02 runtime/performance, A03 Spine/rights, A04 LOC2, A05 package/load order, A06 Save/DSON conditionally blocked. |
| T05 entry | After this PR review/merge, static read-only hero list/detail, exact source/RecordRef and static resource candidates may proceed with T02/T03/T04 bounded contracts. Do not enable actual edit/export, Save/roster, Spine playback, LOC2 or unsupported Viewer capabilities. T04 residuals retain owners/status. |
805 product AC/TV NOT_RUN, 7 OPEN, PLAN06 INCOMPLETE, 40 modules/97 edges, 69 overlays unchanged. CI pending for this PR. Tests: existing project editor integration extended for append/undo/redo and new exact switch fixture; no real game or OS write.

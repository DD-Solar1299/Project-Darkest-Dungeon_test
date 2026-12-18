# T03-09 — Common Qt components and state presentation
2026-12-06 KST. User approved PR #14 review/merge and T03-09 implementation. PR #14 merged fb8d813cf18543134d6a23e0ab15c49337e3a4fa (132-test exact-head Windows CI). Separate follow-up PR.

Authority: PLAN-05-02/09 v0.1 and final PLAN-05-10 approval; UI-MASTER-001 v1.1, SDD-VIEW-001 v1.0 FIN/CL-A, ENV-06. Existing 02-A/T, 09-A/T candidate tests and COM-AC12, B01–09, Q01–52, T11, G01–03, VIEW-COM001–005 remain unchanged. No new requirement approval.

| PLAN component | Implemented consumer / limitation |
| --- | --- |
| P05-C-BTN | ActionButton / IntentToolButton in AppShell and panels; native focus/keyboard, non-default command buttons |
| P05-C-FIELD | TextField / moved existing CommittedSearchInput, actual toolbar and search filters; native IME still untested |
| P05-C-SELECT | SelectField + MultiSelectDialog, source draft all/clear/apply/cancel; no persistent preferences |
| P05-C-TAB | SegmentBar / DetailTabs, scroll buttons/elide; favorites/diagnostics/inspector |
| P05-C-CHOICE | ChoiceField used for source selection and settings history toggle; radio/switch mixed states not separately implemented |
| P05-C-CARD | SummaryCard home summary; no actual game camp image or full domain card |
| P05-C-COLLECTION | ProjectionList with exact payload identity retention/scroll when present, source/favorite/search/diagnostic/related consumers. Bounded page/item widgets, not final lazy QAbstractItemModel, table/tree or global Pin reordering |
| P05-C-OVERLAY | Shared question/confirm and MultiSelectDialog; plain text, Cancel/No default and Esc; approvals remain service-owned; other tooltips/menu native |
| P05-C-STATUS / P05-STATE | ViewStateLabel in search/inspector, independent data/Result/verification/permission/index revision, explicit loading/empty/partial/stale/error/unsupported/unavailable/cancel; unknown total not zero |
| P05-C-SCROLL | ScrollContainer in main/side, no extra nested scroll policy beyond current layouts |
| P05-TASK | TaskProgress in diagnostics uses task state; missing progress indeterminate |
| P05-DIALOG | Shared confirmation and settings dirty question, no write/approval bypass |
| P05-B-* | Existing version/source/records/diagnostics/back consumers; source apply/cancel and matched vs scope unknown tooltip. Actual validated path reveal/pin, Workspace representative state, scope denominator and persistent last applied remain pending |
| P05-WINDOW | Existing AppShell resize/close behavior retained; no media minimize/recovery or native DPI acceptance |

Semantic theme module preserves existing dark/light palette as provisional mappings, adds status/focus/disabled styles and token names; no new visual approval or Figma changes. All state labels are text (not color alone), accessible names on major controls, original raw data displayed read-only/plain text. No frontend backend/storage import, no new service/permission edges, no writes to original/Save or durable data, no v2 expansion. Six new tests (5 component/offscreen + 1 consumer integration); CI result in PR. Native Windows DPI/IME/contrast/keyboard/focus/visual acceptance and large Model/View workload remain open. T02 FOUNDATION_COMPLETE_WITH_GATES; 805 AC/TV NOT_RUN, 7 OPEN, PLAN06 INCOMPLETE, 40/97 and 69 overlays unchanged. Author review only, separate merge approval and reviewed revert PR.

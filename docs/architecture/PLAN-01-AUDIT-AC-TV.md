# PLAN-01-09-07/08 AC/TV audit — partial
2026-12-04. Document/static audit only; no implementation tests.
Sources reopened: AC-INVENTORY, AC-COMMON-UI, AC-COMMON-DATA, AC-HERO-SKIN-UNIFIED, AC-HERO-NONSKIN-REFINEMENT, TRACEABILITY-TOOLS, TRACEABILITY-WORKSPACE, TRACEABILITY-MCP, AUDIT-CHECKLIST; Notion skin 42ac68f5db4c816b8767deef19534586 and DATA-002 418c68f5db4c813d9fb7ddcec37d12e0.
## AC
| ID | Finding | Disposition |
|---|---|---|
| AUD-AC-01 | 839 lexical inventory keys not semantic denominator | reconcile unique requirements |
| AUD-AC-02 | 250 UI candidate rows | group fixtures refine |
| AUD-AC-03 | 52 common data candidate rows | COM-AC01–12 references |
| AUD-AC-04 | 270 skin scenario rows | retain |
| AUD-AC-05 | 175 existing AC reference candidates | semantic review |
| AUD-AC-06 | 95 new skin candidates | retain approved planning baseline |
| AUD-AC-07 | 44 non-skin rows | existing AC/TV links pending |
| AUD-AC-08 | common/viewer/settings individual scenarios | incomplete |
| AUD-AC-09 | MB 20/20 mapping recorded | detailed fixtures pending |
| AUD-AC-10 | translation/management/document | individual AC pending |
| AUD-AC-11 | Workspace/Import/Export | grouped AC refinement |
| AUD-AC-12 | MCP 15 embedded acceptance conditions | negative fixtures refine |
| AUD-AC-13 | normal/failure/exception | skin/non-skin explicit; others refine |
| AUD-AC-14 | reverse index partial | integrate |
| AUD-AC-15 | execution | NOT_RUN |
Static row counts 250+52+270+44=616; zero empty cells in parsed rows, not semantic completeness. Do not divide by 839.
## TV
Skin 244 rows with TV references, 26 with dash, 45 distinct referenced HS-TV numbers, zero absent from lexical TV number mentions in skin source (54 distinct numbers mentioned). This is lexical existence, not proof of defined gate or semantic match. 26 no-reference rows require applicability classification, not automatic missing TV. Original 156 links section-level.
| ID | Existing management gate | Source gate / candidate link | Evidence status |
|---|---|---|---|
| TV-P01 | Original hash | TV-H09/MCP-T04/COM-AC05 | NOT_RUN |
| TV-P02 | Source discovery | TV-H05/COM-AC02 | NOT_RUN |
| TV-P03 | RecordRef | COM-AC01/MCP-T02 | NOT_RUN |
| TV-P04 | Game load order | TV-H05 | NOT_RUN |
| TV-P05 | Localization | TV-H06/COM-AC03 | prior partial evidence; not rerun |
| TV-P06 | Skill range | TV-H02 | prior partial evidence; not rerun |
| TV-P07 | Combat calculations | TV-H08/MCP-T09 | NOT_RUN |
| TV-P08 | Save | TV-H07 | NOT_RUN |
| TV-P09 | Spine Atlas | TV-H04 | prior partial evidence; not rerun |
| TV-P10 | Skin slots | HS-TV source; exact links pending | prior partial evidence; not rerun |
| TV-P11 | FX merge | HS-TV source; exact links pending | prior partial evidence; not rerun |
| TV-P12 | Atomic save | COM-AC07/MB-AC03 | NOT_RUN |
| TV-P13 | Recovery | Workspace grouped AC | NOT_RUN |
| TV-P14 | Game package | TV-H09/COM-AC08 | NOT_RUN |
| TV-P15 | Document output | COM-AC11 | NOT_RUN |
| TV-P16 | MCP | MCP-T01–10 | NOT_RUN |
| TV-P17 | UI BE contract | COM-AC01–12 | NOT_RUN |
| TV-P18 | Performance | MCP-T10; thresholds open | NOT_RUN |
TV-H01–06 prior partial source evidence only; H07–08 NOT_RUN; H09 implementation later. TV-P links above are candidate crosswalk, not exact equivalence. AC used as related acceptance evidence, not replacement TV. All MCP-T01–10 unexecuted. Remaining: exact HS-TV definitions and per-ID semantic mapping, HV-TECH, full individual AC/TV, reproducible fixture/commands/thresholds, full registry audit. Codex local handoff remains separate. No approved source/main/Figma changes.

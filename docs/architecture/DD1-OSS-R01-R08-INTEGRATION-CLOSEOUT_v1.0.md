# OSS-R01~R08 integration closeout and GR evidence handoff v1.0
2026-12-09 KST. RESEARCH_RECONCILIATION_CLOSED_WITH_GATES / SCOPED_INTEGRATION_5_OF_8 / RULES_RUNTIME_OPEN / RIGHTS_OPEN.

## Scope
User explicitly restricted this independent conversation to data dictionary, mod rules, and evidence integration; no general V1 Tasks execution or progress promotion. Only PR76 merge approved. No new product code, requirement/AC/TV IDs, write/export, or game execution in closeout.

## Verified integration
Main 81e21c07e6b7ed2a9e4f441281ff7e138d186443, tree 571c668260c017c30d74114c89e949abc06a79f3 equals tested PR76 head tree. PR76 head 0cec40937cf344193767f75265ee5654a93309e1, base 8e0c635c380480f2fe00b8bebb2ded4b4255ad58, CI122 run 48243869556 job148097380207 checkout a5d0572, 450 passed in 39.77s, SUCCESS, 11 files +335/-7. Explicitly approved squash merge. No separate Main CI or independent review.
Compare e9852893a250fd8237a044a68aca328052c17550 to current Main: ahead5 behind0, precisely PR71/72/74/75/76 squash commits, 27 distinct changed paths, all src/dd_viewer or tests, no dependency/lock change. CI counts 408 baseline -> 425 -> 427 -> 429 -> 448 -> 450 (+42); not formal game/AC acceptance.

## Candidate disposition
| ID / source | Product integration and evidence | Dictionary/rule mapping and residual gates |
| --- | --- | --- |
| R01 MR29 | PR71 CI118 425; parser v4 ambiguous attached numeric field diagnostic. Prior 30 hero files/1153 nodes unchanged in lexer excerpt comparison. | DATA-002 GR02/03/10; historical 458 members/14874 lines/356 diagnostic events/3 narrow candidates; LLE884/177 not rerun; issue47 OPEN; no auto split or engine grammar claim. |
| R02 MR29 | PR72 CI119 427; exact same-source direct relationship and bounded two-hop evidence. | GR02/03/04/06/07; prior 543 skills/855 first-hop/275 multi-effect; 24 actual Buff records via excerpts; full matching Effect/Buff/Trinket, activation/chance/stack/loader rules OPEN. |
| R03 MR15 | Research and existing technical A06 handoff, not product integrated. | GR10/12; 14 synthetic,10 installation occurrences/9 unique,1599 objects/10646 fields; existing MOD-SPEC same dataset, not active Save or new counts. Read guard, actual isolated Save and bounds OPEN. |
| R04 MR15 | Research and A06 handoff, not product integrated. | GR10/12; 7 synthetic,2908 selected shape matches,6069 int/float ambiguous,9 unknown raw; hash collision candidates retained. No roster/game semantics. R03 prerequisite. |
| R05 MR30 | PR74 CI120 429; raw declaration display, no inferred unit/key/activation. | GR03/04/06/07; 24 actual Buffs and 2/24 XML key candidates, source/build equivalence unknown; generated tooltip and unit/rounding/game parity OPEN. |
| R06 MR36 | PR75/76 CI121 448/CI122 450 shared with R07; read-only known token/colour/LF signature and UI. | GR12 and cross-domain Localization; unknown syntax REVIEW, no full native grammar, lexical edit, compiler/LOC2/font proof. |
| R07 MR36/37 | PR75/76 shared; bidirectional counts, duplicate alignment unknown, explicit language/file/revision and UI. | Prior actual one-file excerpt EN3102/KO3112,2741 unique pairs, missing2/extra12 occurrences,mismatch12,unknown421,duplicate56; 491 issue records (14 error candidates/477 review). Not translation accuracy. |
| R08 MR38 | Research/applicability review complete; product not integrated. | GR01/05/06; 40 synthetic+45 memory scenarios,225 HP/DMG tokens, +20%225/-10%215/0%0; fractional DEF5 missed by rigid regex. No V1 batch backport. V2 CL03 manual/V3 BAA automation gated. |

Historical research 145 checks (39+30 shared R02/05+36 shared R06/07+40), 45 R08 memory scenarios separate. 8/8 research performed, 5/8 scoped product integrations, 2 A06 handoffs, 1 later-version handoff. No prior probes rerun or new test counts.

## Dictionary reconciliation
Existing LIB-DD1-RULES-001 v1.0: preserve 777 paths,5239 campaign values,366 reference/49 structural exception rows; not error counts. GR01~11 static scope, GR12 partial. 915 broader hero-to-Effect occurrences vs narrow 855 skill occurrences need same hash/member/filter reconciliation, never sum or replace. Existing 2022 Buff definitions/2019 IDs includes non_exported2, base2020 separate, mod24 separate. Base1189 Effect + mode26 each not effective runtime union. Existing Effect108 missing occurrences/46 names, Buff1 and Brain12 remain historical. MOD-SPEC v0.3 preserve 1911 field observations,23 recipes,14 profiles,25 research criteria/73 static cases; T/Q43 static checks/39 runtime NOT_RUN. Existing XML10 files EN unique9273/KO9274 and repeated4314 are separate from one mod XML occurrences; do not combine.
Evidence classes: DOCUMENTED_HISTORICAL, DOCUMENTED_2026, COMMUNITY_REPORTED, OBSERVED, DERIVED, TOOL_CONSERVATIVE, USER_REPORTED, UNKNOWN, RUNTIME_VERIFIED. Product CI separate. Preserve source/build/variant/file/hash/line or pointer/occurrence, absent/null/zero/duplicate, direct declaration vs effective application. Raw JSON parsed value not lexical byte preservation. R01/02/05/06/07 may inform conservative diagnostics, not substitute all authoring predicates or export gates. No default/mandatory/range/auto winner inference.
R03/04 existing technical A06 only, no duplicate automation or Save writes. R08 later-version gates unchanged. Six pinned root MIT licenses reference-only; MR30 server ISC separate; Qt/program/asset rights OPEN. No comprehensive license/security audit.
Research docs PR67/68/69/70/73 remain drafts/unmerged; PR66 independent path guard unchanged; issue47 open. No other merge approval.

## Fixed evidence (reopened)
Prior source review 59e80b350d0019185bf0ab35e2f681eabea69460; R01/03/04 report 6f9291dca90250b24cf966f9320584aeea919414; R02/05 c72a5b8b0e47b194a047dd28dc9999fab81f77e3; R06/07 2463f28209ead2e1c05a110696656978ca2ce218; R08 8859ac350a4ee8ad767c4e64c4a05ef58d7e6140; integrated plan 36875bed39d85229d54cc13471d8adf5d43860b0; actual Buff/XML R05 review dbd4472f701d4009c51c5627d9b2e109f65505c9. GR dictionary fixed report 0ce83a53e782e692b7674e7fd265f5ec89dd4630, creation spec v0.1 83293b204d788d33f1004460c39b2f757d119bf1. Notion OSS v0.8 / GR v1.0 / MOD-SPEC v0.3 / DATA-002 / PLAN06-09 reopened.

## Independent research next
1. Same-version Effect/Buff/Trinket source set; GR03/04/06/07 field/type/condition/target/duration/unit/key and 2026 rule deltas; reconcile missing/duplicate references and omission evidence without promoting engine claims.
2. GR12 loader/package and matched XML/LOC2; unknown grammar categories, duplicate semantics, source precedence. Existing T/Q39 runtime cases NOT_RUN, only separately approved isolated runtime.
3. GR10/12 DSON schema and backer evidence, existing A06 for active Save under separate isolated approval. R08 static numeric field research only.
4. Keep LIB-DD1-RULES-001 and LIB-DD1-MOD-SPEC-001 primary, DATA-002 parser facts, OSS register provenance. General Tasks not part of this conversation.

Scoped integration review closed with gates. Entire dictionary/mod rules work continues. No V2/V3 full Tasks GO or product acceptance.

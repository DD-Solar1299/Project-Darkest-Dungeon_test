# OSS-R02 / OSS-R05 — independent research verification v0.1

2026-12-09 KST | RESEARCH_CHECKS_PASS | PRODUCT_NOT_INTEGRATED | REAL_EFFECT_BUFF_GATE_OPEN

## Authority and inputs

- Main commit: `e9852893a250fd8237a044a68aca328052c17550`.
- Compared AGENTS.md, ENV-06, ENV-07, I03 parser/formats.py, I04 normalization/normalize.py and build_modifiers.py, A08 services/common/relations.py, relations/policy.py, A06 hero_build_projection.py, OSS 6-source reuse review, and Notion LIB-DD1-OSS-001 v0.4.
- Read-only user-provided heroes.zip SHA-256 `f5f72f731335f196379a46f964a7f453741e7f8d4225e666a9905f9971f0bdf8`. Actual effects.zip, Buff JSON, Trinket JSON and localization XML/LOC2 are **not mounted in this run**; previous research had a broader set of archives, and those results are not repeated as newly executed evidence here.
- Independent stdlib Python-only research harness generated in conversation; no code integrated into the product, no third-party source code copied, no original game assets/saves committed.

## Reproducible result

Command: `python verify.py --heroes /mnt/data/heroes.zip --out results.json` from the downloadable `DD1_OSS_R02_R05_Lab_v0.1.zip` (verify.py, REPORT.md, README.md, results.json). The generated laboratory contains 30 authored checks; **30 PASS / 0 FAIL**. This is a standalone restricted extractor, not direct execution of the product's I03/A08 services, Windows CI, independent review or acceptance testing.

Real heroes.zip:
- 15 hero `.info.darkest` definitions, 543 combat_skill/combat_move_skill/riposte_skill entries.
- 855 declared `.effect` value occurrences; 275 entries have multiple effect values.
- Crusader `smite` levels 0–4 refer to distinct `Unholy Killer 1` through `Unholy Killer 5`; `bulwark_of_faith` records multiple effect declarations per level.
- The counts are lexical first-hop declarations in the supplied archive, **not** resolved Effect targets or proof of game behavior.

## OSS-R02 disposition: PARTIAL_RESEARCH_PASS

Current `normalize()` creates direct ReferenceClaims for combat skill `.effect` -> effect and Effect `.buff_ids` -> buff; `build_modifiers.py` declares trinket/quirk `buffs` -> buff. Existing A08 RelationService and policy preserve exact same-source identity, evidence and statuses RESOLVED/AMBIGUOUS/MISSING/UNKNOWN/UNSUPPORTED, with no inferred cross-source winner.

Synthetic checks cover multiple effect/buff chains, missing/ambiguous targets, source separation, rank isolation, repeated occurrences, source scope denial, evidence spans and non-inferred activation/roles. Preferred use: a read-only, bounded, source-scoped projection over existing A08 and I04, retaining original fields, paths, record revisions, partial coverage and condition evidence. **Do not** use sorted first-wins, implicit local->base lookup, automatic role tags as facts, unknown->zero, or game combat effects computation. Actual Effect -> Buff coverage is not verified against live source files.

## OSS-R05 disposition: SYNTHETIC_DISPLAY_PROPOSAL_PASS

Existing Buff normalized JSON, trinket->buff claims and A07 localization are the data sources to reuse. Synthetic checks demonstrate raw/signed/zero amounts, duplicate-field refusal, null unresolved reference, absent locale, safely escaped output and exact placeholder substitution with missing/extra-parameter rejection.

Permitted prototype: evidence-labeled neutral declaration such as `Buff ID: b1 | stat_type: combat_stat_add | amount(raw): -0.25`. This **does not** establish percentage vs absolute units, arithmetic, conditional activation, tooltip key association, precision, custom colors, localization correctness or in-game UI parity. Never silently use a default translation/string, first candidate, or unverified percentage sign.

Proposed display projection fields (not approved API): source/RecordRef/revision, language, ordered raw fields, raw amount, optional localized display, resolution/coverage status, warnings and evidence.

## Remaining gates

1. Supply and inspect actual effect/buff/trinket data plus localized keys in read-only mode; test duplicates, omissions, multiple levels, conditional selectors, chance/stacking and missing/ambiguous references.
2. Validate exact tooltip localization keys and placeholders, markup/color escaping, unit and rounding rules, without game-parity claims before testing.
3. Map the research to approved requirements/AC and coordinate with existing I04/A07/A08/A06 owners. Do not expand V1 scope, introduce new service or task IDs, or change V2/V3 Plan merely due to an OSS idea.
4. Only after approval: dedicated branch, targeted existing product tests, Windows CI and acceptance checks. Source code rights and transitive dependencies remain an open gate; reference code is not a runtime dependency.
5. Preserve Base/Local/Steam/User Custom/Save read-only and Workspace-only writes. No real save writes, no product commit or main merge performed for this research.

Status: R02 PARTIAL; R05 PARTIAL; PRODUCT NOT_INTEGRATED; WINDOWS_CI NOT_RUN; RIGHTS OPEN.

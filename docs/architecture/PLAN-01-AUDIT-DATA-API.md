# PLAN-01-09-05/06 — document audit (partial)
2026-12-04. No implementation or local tests. Audit IDs are proposed tracking labels.

| ID | Data finding | Status |
|---|---|---|
| AUD-DATA-01 | RecordID/DataID separate | aligned |
| AUD-DATA-02 | Duplicate source IDs preserved | aligned |
| AUD-DATA-03 | data_type/entity_type alias | candidate mapping |
| AUD-DATA-04 | Persistent RecordID | open |
| AUD-DATA-05 | SourceRef/FileRef root identity | candidate |
| AUD-DATA-06 | HeroRecord/HeroData projection | open |
| AUD-DATA-07 | Raw/normalized separation | aligned |
| AUD-DATA-08 | Localization fallback latest policy | aligned |
| AUD-DATA-09 | Relation evidence vs inference | aligned |
| AUD-DATA-10 | Override/load order | local verification |
| AUD-DATA-11 | Save/Build separation | aligned |
| AUD-DATA-12 | Workspace revision | candidate |
| AUD-DATA-13 | Index invalidation | candidate |
| AUD-DATA-14 | Skin preview/merge independence | aligned |
| AUD-DATA-15 | Missing/error/unsupported/unverified | aligned |

| ID | FE/BE finding | Disposition |
|---|---|---|
| AUD-API-01 | Hero get_hero_by_data_id returns singleton/null vs multiple candidates | revise logical result; COM-AC01 |
| AUD-API-02 | SourceType filter cannot distinguish multiple registered roots | SourceRef/source_id query candidate |
| AUD-API-03 | Legacy string/null localization vs evidence-rich result | COM-AC03/12 |
| AUD-API-04 | Legacy arrays/null vs Result/Page | compatibility mapping; COM-AC12 |
| AUD-API-05 | Hero selector/skin/skill/action basic calls | aligned at logical level |
| AUD-API-06 | Extended battle/build/formation calls absent from legacy method table | design gap; HV-RANGE/RESULT |
| AUD-API-07 | Runtime lifecycle release absent from legacy method list | add release contract candidate |
| AUD-API-08 | Async cancellation and stale response handling | open; request/revision correlation candidate |
| AUD-API-09 | Frontend direct file opening vs backend read boundary | navigation/OS action separate; no direct parsing |
| AUD-API-10 | Workspace Import separate HeroService | aligned; COM-AC06 |
| AUD-API-11 | UI/MCP shared service and revision | aligned; COM-AC07/09/10 |
| AUD-API-12 | Effect/Buff historical v2 route | latest approval overrides; AUD-C01–03 |
| AUD-API-13 | Favorite remove UX historical open vs latest approved toggle | resolved policy |
| AUD-API-14 | ModCreationService vs ModBuilderService | alias only |
| AUD-API-15 | ValidationReport fingerprint and export approval | logical candidate; COM-AC08 |
| AUD-API-16 | Transport/authentication/serialization | open; MCP-C02/T01 |
| AUD-API-17 | Spine texture singleton vs multiple atlas pages | potential gap; local format evidence needed |

Sources: API-COM-001 418c68f5db4c818c96ecf0c0581f5def; DATA-001 418c68f5db4c8120805ec33a3a862dad; SDD-DS-001 41cc68f5db4c81e0b700d7274fe7ac87; SDD-DATA-001 41cc68f5db4c81079e30f2d3429bbffe; SDD-VIEW-001 41cc68f5db4c81c9a3cacb5a56eca69a; COMMON-HERO-001 42ac68f5db4c81569ac7f88ebeb76f79; SDD-MCP-001 42ac68f5db4c819f9672dd39f814921d; API-HERO-001 418c68f5db4c81eaa892c43f96bddb39; FE-HERO-001 418c68f5db4c8190b777d2c58e739f6b; BE-HERO-001 418c68f5db4c816fb83bef27a1c3056d.

Latest logical requirements prevail over historical method examples. No concrete DTO/signature approval. Remaining: detailed FE/API list/skin/settings/build/codex/tools, full field-level crosswalk, AC/TV mapping, local evidence via existing Codex handoff. 09-05/06 partial. No changes to approved sources/main/Figma.

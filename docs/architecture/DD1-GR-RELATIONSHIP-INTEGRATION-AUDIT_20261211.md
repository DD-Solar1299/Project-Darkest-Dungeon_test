# DD1 GR relationship integration audit — 2026-12-11 KST
PRESERVED_EVIDENCE_RELATIONSHIP_REVIEW_COMPLETE_WITH_GATES. Independent development asset/game data analysis; not general Tasks, new product requirements, implementation, or a new BM investigation.
## Evidence and baseline
Read actual Drive archive DD1_GR_Mod_Research_Archive_20261209.zip (1,658,253 bytes; SHA256 a27141bc81fe5e4666ef40292b3035848056adae0cf22d3f31ae18c0ab170ad6), its GR-01_12_Dictionary_v1.0.zip, seven nested evidence ZIPs and MOD-SPEC v0.1. Existing GR v1.0, PR78/80 evidence and project coordination rules retained. These are preserved projections, not freshly parsed game files. Original install/build/DLC/profile not confirmed. No new game execution.
## Integration review
24 existing relationship_guide rows retained, with evidence and limitations; 22 supplemental relation views (46 combined descriptive views, not distinct engine functions). Supplement includes critical hit→Effect (15), Death's Door→Buff (225), Effect→Effect (riposte_effect1), skill→Art (1128 with one art candidate), trinket→rarity490 and dungeon28, camping skill→class112 (105 found/7 missing) and Buff subtype89 name candidates, upgrade prerequisite1138 and currency928, monster special→monster182, dungeon→Prop138 (116 matched/22 other library absent), Prop→Curio62 (60 matched/2 special selectors), Plot Quest and event relations below, event→Plot Quest2, hero economy→Loot2/stack1, and definition→Localization keys. The views refine existing broad relations or expose already indexed relations; do not add them to prior totals.
## Previously unindexed fields
Traverse 34 retained plot quest JSON projections and 50 town event JSON projections; retain member/hash/JSON pointer/raw selector and target candidates. 59 source occurrences: 58 exact unique ID links, 1 tag selector (20 matching tree candidates). All source/target recorded digests match retained manifest. No inferred load winner or actual effect.
| Field | Occurrences | Result |
|---|---:|---|
| plot_quest_dependency |3|unique;5 explicit empty fields excluded|
| party_quirks_to_apply_on_completion.quirk_ids |24|unique|
| party_quirks_to_apply_on_failure.quirk_ids |24|unique|
| roster_buffs_to_apply_on_failure |4|unique|
| suggested_trinkets.trinket_id |1|unique|
| requirements.upgrades_purchased (tree+code) |2|unique|
| upgrade_tags_to_remove_on_ignore.upgrade_tag |1|tag selector,20 trees|
plot_darkest_dungeon_4→3→2→1 (dependency direction) contains no cycle in the extracted 3 edges. Corvids quirk success/failure raw chance preserved. plot_town_invasion_0 building tag/amount3 is a selector, not 20 direct links or proof of three actual upgrades removed. dd_trinket suggested, not a forced equip requirement. No runtime semantics inferred.
## Localization
Exact naming-pattern candidates matched to preserved English/Koreana XML key occurrence index. Seven groups, 1173 candidates, 1144 both unique, 29 neither; no assertion that absent keys are untranslated or a game error.
| Group | Candidates | Both unique | Not in key index |
|---|---:|---:|---:|
| hero names|15|15|0|
| hero combat skill names|105|105|0|
| camping skill names|64|64|0|
| monster names|269|254|15|
| trinket names|490|487|3|
| quirk/disease names|170|170|0|
| curio titles|60|49|11|
Preserve exact case, key patterns, source locations and language occurrence counts. Alias/shared keys, special display context and other source scope need verification. Actual runtime lookup, LOC2 and actual sprite/animation/FX resources remain open.
## Delivery and gates
16 static checks passed; CRC normal. DD1_GR_Relationship_Integration_Audit_20261211.zip, 42157 bytes SHA256 dad393e0acd9cf084aa6c8201a60f4ebb9b49f10f9fd92a42278431d85294221. [Drive verified readback](https://drive.google.com/file/d/12RkFeLcHopjxXrf_r1wyzIIQohiro5-2/view). 8 files: existing_relationship_review.csv, supplemental_relationship_guide.csv, new_reference_occurrences.csv, localization_candidates.csv, localization_summary.csv, checks.csv, summary.json, README.md. No original game assets or translation text. Existing GR dictionary counts, 5156/10955 prior recheck, source inventory, exception rows, runtime/rights/gates unchanged; new occurrence rows are supplemental projections, not additive without deduplication.
Next independent research: resolve 29 key candidates through exact source/key aliases, connect art definitions to actual resource paths, then acquire only missing original definitions/DLC/Prop for unresolved references. Existing A05/A06 and BM compatibility research owners retain their scopes. No new Tasks, product code, Save, Export or merged PR. Notion GR and MOD-SPEC authoritative.

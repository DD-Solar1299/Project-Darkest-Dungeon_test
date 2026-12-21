# GR03/04/06/07 source reconciliation v1.0
2026-12-09 KST | PARTIAL_ACTUAL_SOURCE_RECONCILIATION | FULL_TARGET_CORPUS_UNAVAILABLE
Independent dictionary/mod rules research only. No Tasks, product code, new requirements, game execution, Save or Export.

## Sources directly reopened
- heroes.zip SHA256 f5f72f731335f196379a46f964a7f453741e7f8d4225e666a9905f9971f0bdf8. Archive 2510 member entries, examined all 30 .darkest members (15 info +15 art), not all archive assets. 1153 line-oriented records. UTF8-sig, quote-aware line tokens, exact field names and occurrence position. No non-record non-comment lines detected in selected files. This is a narrow lexical extraction, not complete I03 product parser or engine grammar.
- ll_buff_descriptions.buffs.json 8198 bytes SHA256 b290a22a569500690881471a87b78086614d53a862ce627de799d2c4ce279a81. 24 records; JSON object-pair duplicate check found zero duplicate keys.
- lle_general.string_table(2).xml 828946 bytes SHA256 de757857e94b13eb9779657f2a0ad30300486a8973a83da347b995de9b45e5da. 3102 English/3112 Koreana entries. Same-build association to Buff JSON unverified. All three input digests unchanged after reading.
- Current mounted environment and two Library searches did not yield full effects/buffs/shared/trinkets/modes archives. Full definition recensus and target reference resolution NOT_RUN. No absence conclusion beyond present corpus.

## New count reconciliation
| Record / field | Occurrences | Unique names within field |
| --- | ---: | ---: |
| combat_skill.effect | 855 | 549 |
| combat_skill.human_effects | 30 | 22 |
| combat_skill.beast_effects | 15 | 11 |
| crit.effects | 15 | 12 |
| deaths_door.buffs | 75 | 5 |
| deaths_door.recovery_buffs | 75 | 5 |
| deaths_door.recovery_heart_attack_buffs | 75 | 5 |

Effect 915 occurrences / 594 distinct names; Buff 225 / 15 distinct names; total 1140. 543 skill/move/riposte records (525+15+3), 275 have multiple .effect values. Exact decomposition explains 855 narrow versus 915 broader counts at aggregate level. Historical row-level identity not rechecked because CSV/raw historical corpus unavailable. Exclude resistances.debuff and art tooltip settings from direct reference counts. No inferred load order, effective effect, activation or Buff calculation. Zero common IDs between 15 hero Buff names and 24 unrelated mod Buff sample IDs, not 225 missing targets in game.

## GR04 sample extension and GR05/06 boundary
24 unique Buff IDs; eight common fields id/stat_type/stat_sub_type/amount/remove_if_not_active/rule_type/is_false_rule/rule_data. has_description false1 / absent23. amount all integer1, always24, remove_if_not_active false24 and is_false_rule false24; nested rule_data.float integer0 and string empty in all24. No duration/duration_type observed; no defaults inferred. scouting_chance with empty subtype1; upgrade_discount23, all23 custom subtype equals exact own ID, 23 distinct custom subtype strings. Base earlier upgrade_discount weapon/armour observation does not exhaust mod subtype space. Treat custom subtype as OBSERVED, purpose as tooltip workaround candidate not verified gameplay discount. Candidate exact XML key pattern buff_stat_tooltip_{stat_type}_{id}: 2/24 each once in both English/Koreana, 22 not observed in this XML. No verified key binding, same build or locale fallback; do not generate actual tooltip strings. Actual positive-only sample no negative/zero/conditional/trigger behavior proven.

## Historical reconciliation / remaining targets
Reopened Notion GR v1.0 incl v0.5/v0.9, MOD-SPEC v0.3, OFFICIAL v0.4. Preserve existing historical counts separately:
- Base Effect 1189, historical mode26, current dictionary Radiant26/NG+26. Prior Base+historical mode audit 1215 definitions/1189 names,92 fields,10955 occurrences, chance observed 5..200%,393 >100%, buff_ids207 refs/156 records, duration repeated Wicked Surge. Do not cap chance at100%, choose duplicate winner, infer absence/default or merge variants.
- Buff 2022/2019 IDs, base2020 + non_exported2,28 stat types/50 combos/27 rule types; duplicate conflicting QUIRK_in_camp_HPRECOVERY_D and identical TB_DMG_B_2_H/L, StealthedCrit unresolved. Historical GR v0.5 references 1140 hero unique matches are not newly resolved.
- Trinket 490 unique/14 rarities; 1964 Buff refs (1932 unique matches,32 identical duplicate candidates,0 missing in historical scope); GR07 newer quirk170 unique,195 refs(193 unique matches,2 conflicting candidates,0 missing),130 reciprocal exclusions. Historical 175-row older snapshot separate. Actual current target bytes not available.
- Official 2026 registered document evidence: Daze/status conditions, Buff trigger25, trinket trigger4, custom tooltip id and quirk evolution duration types remain DOCUMENTED_2026 not runtime results. Previously inspected Workshop sample has shard-price omission5/92; no universal required price or subtype whitelist inference. Existing 2026 official document was read via Notion evidence register, not freshly re-fetched official source. 39 T/Q runtime cases NOT_RUN.
- No change to GR inventory, 777 paths, 5239 campaign entries, 366 reference /49 structural exception rows, MOD-SPEC 1911 field rows/23 recipes/14 profiles/25 static rules/73 cases. Do not add sample counts to earlier inventories. No new game/CI tests or release gates.
- Distinguish raw token, type, exact namespace/source/build/variant, duplicate occurrence, observed range, historical documentary rule, tool-conservative checks, runtime verified. No arbitrary required field, unit, activation, precedence, healing/stacking, or implicit 100% limits.
- Next input: same-build effects including modes, shared/buffs including non_exported, trinkets entries/rarities/sets, shared/quirk and DLC dependencies, hero/camping/monster/curio consumers and paired localization with relative paths; build/DLC/mod IDs and versions, active order only for effective-load claims. Read-only analysis, exact checksums and variant grouping; independently approved runtime later.

## Evidence package
GR03_04_06_07_Source_Reconciliation_20261209.zip 15505 bytes SHA256 fd13631ee0b493b178f0ef91d4d788ce97ef456d85fede18155386836e56012f, 7 files, CRC PASS: source_manifest, hero_member_manifest, hero_reference_occurrences (1140 rows), buff_sample_fields, buff_sample_key_candidates, summary.json, README. Derived evidence only in conversation attachment; no raw source or full translations committed. Notion authoritative research record. 

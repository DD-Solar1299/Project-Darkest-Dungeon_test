# BM05 — PBD static evidence integration
2026-12-09 KST. STATIC_EVIDENCE_INTEGRATED_WITH_LIMITATIONS / SOURCE_FREEZE_DRIFT_DETECTED. Main specimen only. BM04 deferred. BM01–03 pinned comparison only. Runtime/product NOT_RUN; no approved requirement, code or risk-status change.

## Source and independent package review
Workshop 824200473, reported installed project.xml 6.436 / TargetBuild25721; Steam buildid distinct namespace, compatibility unknown. Nexus/4 external patches excluded. Base is installed tree, not pristine certification.
Review ZIP SHA256 1022389687eded87f6e6b993c734c08177ef8cada90ecd4b87a59ae2b8c37e52; Full ZIP SHA256 ddb767ee2a9aded8e1e6f9dbf3a41797d5ba692961be800a2510dcdab86c7505. GPT streamed every manifest payload (72/72 Review, 137/137 Full), size/SHA256/CRC matched, common 72/72 identical, no duplicate paths. Self-excluded manifest differs. No bundled analysis scripts executed. Independent record counts: Base373815, LLE96499, Sunward5720, KCC14253, PBD160632; total650919. Inventory24331 rows (Base18630, PBD5701). PBD 5602 success, 86 partial, 7 unsupported, 6 Save-like excluded, no parse failure. Structural counts not entity counts. Source bytes were not provided to GPT; original hash/read-only claims and parser fixtures are Codex-reported.
Balance rows81959: Modified5705, Added50959, Unknown25295. Independent arithmetic check of all 3490 eligible values: zero mismatches (old/new numeric, absolute difference, relative percentage only old>0). Not independent validation of semantic equivalence or unit selectors. Full relations222330: Referenced117445, Unknown104885; lexical 76519/98279; typed or resource candidate40926/6606. Unresolved typed list130, not same as all 6606 unknown or all lexical unmatched. No active-provider proof.

## Source freeze limitation
Codex source_snapshot_revalidation.json reports initial Base18630 -> final18651, four changed volatile logs/backups (_windows/win64/NativeMods.log, TownRules.log, app.log, app.log.bak); 21 added files under five mods/DD1_GRLAB_* directories, metadata-only excluded from initial comparison, no missing files. Change actor/cause unknown. Existing 18616 nonlog general-file hashes unchanged; 10 private Save excluded. PBD file set5701 unchanged and all 5695 permitted hashes unchanged, 6 Save-like excluded. Source freeze DRIFT_DETECTED; analysis_checkpoint validation_passed=false, analysis_data_checks_passed=true and typed_layer_audit PASS. Do not turn overall freeze into PASS. Accept initial snapshot static evidence only; later analysis must revalidate baseline and exclude test fixtures from Base providers. Avoid simultaneous runtime tests against comparison root.

## Focused evidence
15 hero definitions / 529 skill records, 118 monster path families /1260 info variants, 287 brains /2109 AI rules, 61 encounter files /4603 declarations, 43 corpse marker actors vs792 death_class declarations, 3265 buffs, 79 potion effects, 150 curio IDs, 191 quirk/disease records. 337 Spine structures (222 v2.1.08,110 v2.1.27,4 v2.1.11,1 v2.1.18); 29 LOC2 files, 80965 binary localization entries; 469 narration rules (447 candidate references, 22 explicit empty). No mod audio bank does not establish absence of audio. 10 PDF metadata reports (268 pages) historical, not current engine proof. No source PDF inspected independently. 480 lexical anomalies, 5 unknown syntax, 5 duplicate key occurrences; 6 DM and 1 shortcut unsupported.
Balance examples from 19 and 17: crusader armour0 HP33->26 (-7,-21.21%), weapon0 damage6–12->7–14 (endpoint comparison); gold stack1750->2500 (+750,+42.86%); torch buy75->125 (+50,+66.67%); cutoffAlwaysHit .95->.90 (declared ratio delta -.05, not actual hit rate). Preserve units, old0/negative relative N/A, owner/type/ID/level/difficulty, purchase/sell/loot separation; no EHP or economy simulation. 5705 modified rows not 81959 confirmed changes.
Corpse_A actor has ferment/fumigate skills, brain corpse, number_of_turns_per_round=0, alive_round_limit=3. Ferment references self-heal/mark/poison chance; fumigate target ?1234 and extra target chance0.5. Actual action path, reanimation, object identity and probability NOT_RUN. Death-trigger class change distinct from active switch or summon; no hardcoded semantics inferred. Typed gap candidates: 82 brain-local skill, 47 encounter actor class, 1 resource literal path. Distinguish global lookup, owner/variant and level-qualified candidates. No automatic missing dependency or error conclusion.

## Research index
20 selected cases, 60 comparison rows; source analysis/modding_techniques.jsonl and 16_BM01_BM02_BM03_Technique_Comparison.jsonl. 35 insufficient comparator evidence, 7 same-function same-technique, remaining18 heterogeneous alternatives/variants/shared primitive or condition/layer; zero confirmed new engine features. Preserve classifications, no exact dedup from shared primitive. Original SHA/locations in ZIP.
|Row|Case|Source path / ID / location|
|---|---|---|
|1|Shared rule threshold|shared/rules.json / json:/cutoffAlwaysHit|
|2|Gear/skill level values|heroes/crusader/crusader.info.darkest / crusader_armour_0 / line8|
|3–5|Corpse actor, ferment, fumigate|monsters/corpse/corpse_A/corpse_A.info.darkest / file, line4, line5|
|6|Death class transition / HP carry candidate|monsters/ancestor_pod/ancestor_pod_D/ancestor_pod_D.info.darkest / line12|
|7|Variant summon array|effects/base.effects.darkest / Summon Affixed Fuseman 1 / line2182|
|8|Capture/release constraints|same / CaptureHag / line2471|
|9|Riposte|same / PBD High Riposte / line1182|
|10|Mode transition|same / switch_mode_beast_self / line490|
|11|Potion mixed effects|same / stoneskin_tonic1 / line4256|
|12|Combat-end buff lifetime|shared/buffs/base.buffs.json / POTION_PROT_B4 / json:/buffs/2653|
|13|Stack and price|inventory/base.currency.inventory.items.darkest / line1|
|14|Curio conditional summon|curios/curio_type_library.csv / iron_maiden / line149|
|15|Conditional/inverted buff|shared/buffs/base.buffs.json / TRINKET_DMGL_RANGED_B1 / json:/buffs/20|
|16|Generation table|campaign/quest/quest.generation.json / crypts / json:/generation/dungeon/generated_dungeons/0|
|17|Town event plot condition|campaign/town_events/base.town_events.events.json / plot_quest_town_invasion_0 / json:/events/46|
|18|Narration conditions/queue|audio/narration.json / loading_screen_start / json:/entries/0/audio_events/0|
|19–20|Spine header variants|monsters/man_at_arms/anim/man_at_arms.sprite.attack_mace.skel 2.1.11; monsters/crusader/anim/crusader.sprite.idle.skel 2.1.18 / byte0|

## Candidate integration / permission update
Existing V3 MA/DRE/GSE/MTL/AMM and V4 THM/SYS/DUN/STY/COM families only. Exact approved contracts not reaudited. T02/03/05/06/08/09/10 NOT_RUN; A03/A04/A05 static supplement; A06 Save not accessed; 7 risks and rights OPEN. User later explicitly permits game execution or use of files when that reduces token consumption. Permission is conditional, not actual execution or blanket approval to change originals, production Save, build, requirements, code or Export. Operational recommendation for subsequent Codex work: deterministic static tools first, targeted game tests only when needed and safe, separate test profile/copy and disposable Save, identify executable/source trust and version, record pre/post hashes, logs, actual actions and observed results; avoid running untrusted bundled scripts/native binaries blindly. Do not interpret permission as retroactive PASS. BM05 actual game execution none, no product/game test promoted. Existing source RO/Workspace Copy and separate export policy remain. No ZIP or original assets published. Main not merged. BM05 main static integration may close with recorded freeze exception; next BM06 The Nightmare independent.

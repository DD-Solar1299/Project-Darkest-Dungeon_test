# DD1 공통 모딩 기법 취합 v0.1
2026-12-09 KST. STATIC_REPORT_COMPILATION / RUNTIME_NOT_RUN. 사용자가 프로젝트 전체 작업에 GitHub 산출물 보존 정책 적용을 결정했다. BM01 추가 FX·진화 원문 검증은 BLOCKED_SOURCE_ACCESS 유지, 기존 BM01 종료 상태 불변. BM04 본편 DEFERRED_INPUT, BM07 별도 진행. 이번에는 기존 BM02/03/05/06 고정 보고서를 직접 재열람하여 18개 기법군을 취합. 기존 사례를 새 엔진 기능이나 신규 정식 REQ/AC/TV로 계상하지 않는다. 원본 및 ZIP 재파싱 없음.
## Sources
S02 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/46506375a92904027b106e5b0545861fd64b50e3/docs/architecture/BM02-Sunward-Isles-20261208-Evidence_Integration.md
S03 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bd152c208fb8b96d43c6abd53b6d7d1a9a8cbc96/docs/architecture/BM03-KCC-20261209-Evidence_Integration.md
S05 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/068ae7af4cd03f615175ff180710f15bcb1264e4/docs/architecture/BM05-Pitch-Black-Dungeon-20261209-Evidence_Integration.md
S06 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/faa71033c2bfdb648feac62d716bfbe80d5b86ea/docs/architecture/BM06-The-Nightmare-GRLAB-20261209-Evidence_Integration.md
BM04 documentary comparator only: https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e85222b1a71fcebfb4fdd7919e12623645692c69/docs/architecture/BM04-Black-Reliquary-20261118-Captains-Log-Documentary-Evidence.md (previous research, not reaudited here).
Policy https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/489a3bb036c5b170437d7562371877e7abac46f8/docs/architecture/DD1-RESEARCH-ARTIFACT-STORAGE-POLICY_v1.0.md
## Catalog
IDs CMT-01..18 are local catalog labels only. Each item is a reported static declaration or explicit hypothesis; source hashes and deeper details in pinned reports. No claim of full functional equivalence.
|ID|Technique|Anchor|Observed declaration and limitation|GR candidate|
|---|---|---|---|---|
|CMT-01|Disease to quirk|S03 row1 shared/quirk/koalapack.quirk_library.json /quirks/0 fishman_disease|fishman_quirk, duration181–241, town30; units/transition execution unknown|07|
|CMT-02|Cyclic state|S03 row2 same /quirks/11 watched|watched ↔ watched_evolved duration61–75/town30; actual loop/encounter behavior unverified|07/10|
|CMT-03|Item-driven state change|S03 row3 /quirks/0/use_item_changes|kcc_pelagic_whiskers -> kcc_blood_disease_default, non-disease slot0 empty buffs; not deletion or proven cure; activity/plot condition precedence unknown|07/09|
|CMT-04|Class-specific act-out|S03 row4 shared/quirk/koalapack.quirk_act_outs.json /quirk_act_outs/0|96 combat_start_turn_act_outs per Pelagic state; 18 standard classes and classless branches; not hero transformation or fallback proof|07/08|
|CMT-05|Monster class switch with resets|S02 rows3–4; S03 row6 effects/koalapack.effects.darkest line353 KCC Eye Stealth Upgrade 1|HP/buff/scale/cooldown/clear_initative options; preserve actual spelling; not identical to mode switch|03/08/10|
|CMT-06|Summon + cleanup transformation|S03 row7 monsters/eyeball_normal/eyeball_normal_A/eyeball_normal_A.info.darkest line11 eyeball_transform|Alternative to direct class switch; declaration order != execution|03/08|
|CMT-07|Corpse actor|S05 rows3–5 monsters/corpse/corpse_A/corpse_A.info.darkest lines4–5|ferment/fumigate, turns0, alive_round_limit3; actual action/reanimation not established|03/08/10|
|CMT-08|Death class transition|S05 row6 monsters/ancestor_pod/ancestor_pod_D/ancestor_pod_D.info.darkest line12|death_class and HP carry candidate; separate active switch and summon|08/10|
|CMT-09|Companion/capture/life link|S06 row7 monsters/drowned_anchor/drowned_anchor_D/drowned_anchor_D.info.darkest line1|companion, captor_empty, life_link; owner and variant unresolved|03/08/10|
|CMT-10|Disease-gated town event|S03 row15 campaign/town_events/koalapack.town_events.events.json /events/0 kcc_event_sirens_call_1|conditional event buff; actual eligibility/effect unverified|04/07/11|
|CMT-11|Conditional encounter|S06 row5 dungeons/weald/weald.conditional.7.mash.darkest lines1–4|shambler darkness0..0 local chance.12; collector inventory .79..1 local chance.05; no global probability|10|
|CMT-12|Quest difficulty and entry gate|S06 rows1–2 campaign/quest/quest.generation.json /generation/difficulty/generated_resolve_level_difficulties/3; quest.restriction.json /restriction/difficulty/resolve_level_threshold_table|resolve_levels[6,7,8]->difficulty7, table[2,2,3,4,5,99,99,99]; not max hero level|05/10|
|CMT-13|Plot-gated region progression|S02 rows9–12|week6 intro minimum, plot dependency and generation; ship/ship_wave distinct; exact raw pointers not in summary, no guaranteed trigger|10/11|
|CMT-14|Regional currency/district|S02 rows13–16|port, ryokan, shrine, koban; no purchase or supply-effect runtime confirmation|09/11|
|CMT-15|Rarity insertion|S06 row9 trinkets/hell.rarities.trinkets.json /rarities/4 mythical|insert_before candidate; effective placement/registration unknown|06/09/12|
|CMT-16|Nested loot|S06 row10 loot/hell_overrides.loot.json document|nested loot/reward definition; weights and actual distribution unknown|09|
|CMT-17|Audio alias to GUID|S02 resource summary 256 mappings; S03 row18 audio/koalapack.campaign.guid_overrides.json /event_guid_overrides/0; S06 row12 audio/hell.campaign.guid_overrides.json|event mapping/bank objects not successful playback or actual provider precedence|12 / media|
|CMT-18|Zero amount tooltip carrier|S03 row16 shared/buffs/koalapack.quirk.buffs.json /buffs/58 KCC_fishplague_siren_tooltip_1|display-purpose hypothesis only; tooltip rendering not verified|04 / UI|
## Research handling
Prioritize CMT01–04 (state and conditions), CMT05–09 (actor lifecycle), CMT11–14 (campaign/encounter), CMT17–18 (media/UI). Keep each mechanism distinct; no blanket deduplication. Related existing GR01–12 dictionary and v0.3 creation spec remain unchanged. Compare 2026 Ode documentation only where relevant; not retroactive observed syntax. BM05/06 source drift exceptions retained. Original access, all runtime/product checks, rights OPEN; no code change, no main merge. Each future BM adds exact source/version/hash/pointer/condition/action/owner/target/lifetime/limits to catalog if new or materially different, existing case reference otherwise. Research repository and Release binary migration pending; this text catalog saved on existing Viewer docs branch.

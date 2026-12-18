# BM02 — The Sunward Isles static evidence integration
2026-12-08 KST. Status: STATIC_EVIDENCE_INTEGRATED_WITH_LIMITATIONS (main specimen only). Not runtime/product acceptance. Research comparison against BM01; no changes to approved requirements, code, tests, or risk dispositions.

## Provenance and independent review
Workshop 1689234891, project.xml 1.22, TargetBuild=0, installed Base not certified pristine. Original mod and Base bytes not supplied to GPT; source hashes and original read-only checks are Codex-reported. GPT independently streamed every listed ZIP member, verified SHA-256 and byte length (CRC checked on full reads), 47/47 review and 89/89 full, 47 common members identical; no duplicate member paths. Manifest itself excluded from its own inventory. No bundled scripts executed.
- BM02_Sunward_Isles_GPT_Review_20261208.zip: bbd5624d24ba4efb419b1ef9ce3924d9b8f4dec1be026597e34dd19c21dcac71
- BM02_Sunward_Isles_Full_Analysis_20261208.zip: 5a9c1f3ca424b20d9612fa7c44249902a39fa7f9d716f21b9192ca6c435c1b5b
- Independent CSV inventory: 19,769 rows, Sunward 1,165 = 1,136 success +22 partial +2 failed +5 unsupported; independently counted relations 31,659 =15,073 Referenced +16,586 Unknown. Reported structural records 5,720 (not engine entity count). Base 18,604 files /373,813 records; 18,594 general-file hashes reported unchanged; 10 private Save excluded. Full JSONL files not independently semantically re-parsed.
- BM01 pinned comparison: [evidence](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4da365b3bbe2cae078845015ab92668e201136c3/docs/architecture/BM01-LLE-20261207-Evidence_Integration.json). Coverage and technique-index hashes in BM02 source manifest match BM01 integration records. BM01 remains closed; not a dependency or effective merged source.

## Comparison evidence
18 cases: same technique 7, alternative technique 2, variant 4, insufficient BM01 coverage 4, compatibility constraint 1; confirmed new engine techniques 0. Candidate links below use BM01 case IDs only for matching comparator source/path/ID; region examples use focused evidence rather than invented formal case IDs. All declaration evidence is static/report-derived, all game tests NOT_RUN, rights OPEN.
| BM02 comparison row (1-based) | Observation | Treatment |
|---|---|---|
|1|Persistent stress|BM01-CASE-01 additional evidence|
|2|Heal-over-time steal vs status transfer|BM01-CASE-02 alternative technique candidate; execution direction unknown|
|3–4|Burrow/unburrow class change, HP/buff/cooldown options|BM01-CASE-08 variants; preserve explicit options and spelling|
|5|Multiple summon array|BM01-CASE-07 variant; weights not probabilities|
|6–7|Riposte grant/clear|BM01-CASE-05/06 additional evidence|
|8|Quest-lifetime buff|BM01-CASE-10 additional evidence|
|9|Intro event to plot quest|BM01-CASE-14 variant; week 6 minimum, not guaranteed trigger|
|10–11|Region registration candidate and plot-gated normal generation|BM01 workshop focused region evidence; common technique|
|12|Explicit plot prerequisite chain|Alternative relative to selected LLE record; not proof LLE lacks dependency|
|13–16|Port, ryokan, shrine district, koban currency|Research candidates; BM01 direct counterpart insufficient; not new engine features|
|17|CoM wave transition list|Compatibility candidate, no effective load proof|
|18|Conditional encounter pool|BM01 workshop focused mash evidence; common technique|
Additional static resource evidence: 242 Spine body structures, 256 GUID override mappings resolved to event objects, 3 bank load declarations; supplement BM01-CASE-19/20 audio candidates, not playback certification.

## Existing contract candidates / implementation implications
- V4 DUN/STY/SYS/THM R002 and V2 DUN/CONFIG: source-qualified region definitions, plot prerequisite graph, progression and generation gates, conditional encounters and wave list; ship and ship_wave distinct; map_name and .dm candidate references only. UI coordinates and id_index are evidence, not effective registration or conflicts.
- V2 HAM/CONFIG, CDX/CSET-012 R002: district subtypes, custom currency and supply-effect replacement; optional properties, no automatic effect inference.
- V3 MA/DRE/GSE/MTL/AMM: preserve source/path/ID/line or JSON pointer/hash, alternatives and optional fields, unknown syntax and ambiguous references, compare-only vs effective providers. No approved REQ/AC/TV changes.
- A03/A04/A05 and T01/T03/T04/T05/T07/T08 supplementary static evidence only, no status promotion. 7 existing risks and rights OPEN unchanged.

## Limitations / follow-up
22 partial; 2 XML failures (version 4.4) retained as failures, isolated diagnostic metadata only: 9471 recovered rows, 9091 LOC2 ID matches, 7751 value-hash matches. One CSV structurally recovered with explicit comma delimiter; semantic identity unverified. 5 .dm unsupported. 1163 modfiles entries size-match, 2 unlisted (modfiles itself and uploader log); not loader acceptance. Runtime unlock, quest evaluation, merge order, wave/encounter weights, effect lifetime, Spine render, audio playback, localization fallback all NOT_RUN. Original rights, official latest release and DLC ownership/activation unverified. No original assets or raw ZIP published.
Next: separate BM02 add-on/compatibility inventory and representative delta research, not a dependency of BM03 KCC or V1. Main specimen integration can close independently; add-on research remains proposed, no supplied addon data. No final BM02-wide closure without deciding extension scope.
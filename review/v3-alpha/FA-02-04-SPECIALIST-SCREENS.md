# V3 Alpha v0.2 — FA-02~04 specialist screen pass

55/55 exact route layouts, 298 internal tabs (incl. P09 internal views outside Settings), 652 panel instances, 13 program settings tabs, 30 P09 internal views covered as tabs not extra sidebar routes. UX04 tokens and existing shell retained. Existing 14 catalogs ×1189 keys unchanged by blob; 182 original keys projected. 163 new draft terms EN/KO; ko-x-project uses KO candidate and other 11 catalogs English fallback. No approved language-file change. screen-specs.json is editable full screen data; alpha.html packs repeated panel definitions for offline use; 203 unique definitions.

UX07-01~06 hero functional groups represented, 8+8 stat labels, HSET14 sections, skin candidate/planned, palette/FX and three-panel layout, Viewer without battle extension; CS virtual ranks and import input only. Workspace and export separate, original/committed/draft views, mod manager independent filter, internal V3 view tabs, resource translation/font tabs. Data-bearing controls disabled and values unknown; no fake data, service requests, real writes, or persistence. Settings shell language/theme session controls work, other settings are review layouts. Layout grouping and new label wording are candidates. Many controls only unbound placeholders, not complete specialist widgets. V2/V3 other domains derive from P09 role contracts; individual detailed requirements/AC/TV not exhaustively checked. Native Qt Widgets connection, actual browser/Qt/Windows DPI/accessibility, user review, full front end completion remain open. Existing V3 review PR79 continued; separate Beta mapping doc's Alpha(V1) wording is not silently reconciled. No changes to product/main/SDD/PLAN/technical gates. UX-10 HOLD.

Final mock DOM 2019 assertions in one run (includes earlier suite): 55 route render, every specialist tab, settings tabs, 30 internal view IDs, language projection and delta fallback, safe disabled actions, tab click/retention, skin panels, sources/chevrons, no combat expansion. Counts are assertion executions, not unique requirements or product AC/TV. Actual browser/Qt NOT_RUN. Run node review/v3-alpha/verify-model.cjs; existing optional launch.py --check/--smoke not executed. Standalone HTML 187883 UTF-8 bytes.

## Screen mapping
| Route | Source | Tabs | Panels | Binding |
|---|---|---:|---:|---|
| data.base | UX08-01 | 3 | 8 | UNBOUND |
| data.local | UX08-01 | 3 | 8 | UNBOUND |
| data.steam | UX08-01 | 3 | 8 | UNBOUND |
| data.custom | UX08-01 | 3 | 8 | UNBOUND |
| data.workspace | UX08-02 | 4 | 10 | UNBOUND |
| data.export | UX08-03 | 3 | 8 | UNBOUND |
| hero.list | UX07-01 | 2 | 8 | UNBOUND |
| hero.viewer | UX07-02 v0.2 | 6 | 14 | UNBOUND |
| hero.codex | UX07-04 | 12 | 17 | UNBOUND |
| hero.settings | UX07-06 HSET001–014 | 14 | 30 | UNBOUND |
| hero.skin | UX07-05 | 5 | 12 | UNBOUND |
| monster.list | P09 list | 2 | 7 | UNBOUND |
| monster.viewer | P09 viewer | 6 | 14 | UNBOUND |
| monster.codex | P09 codex | 9 | 14 | UNBOUND |
| monster.settings | P09 editor | 10 | 22 | UNBOUND |
| monster.skin | P09 skin | 5 | 12 | UNBOUND |
| curio.list | P09 list | 2 | 7 | UNBOUND |
| curio.viewer | P09 viewer | 6 | 14 | UNBOUND |
| curio.codex | P09 codex | 9 | 14 | UNBOUND |
| curio.settings | P09 editor | 10 | 22 | UNBOUND |
| curio.skin | P09 skin | 5 | 12 | UNBOUND |
| dungeon.list | P09 list | 2 | 7 | UNBOUND |
| dungeon.viewer | P09 viewer | 6 | 14 | UNBOUND |
| dungeon.codex | P09 codex | 9 | 14 | UNBOUND |
| dungeon.settings | P09 editor | 10 | 22 | UNBOUND |
| dungeon.skin | P09 skin | 5 | 12 | UNBOUND |
| hamlet.viewer | P09 viewer | 6 | 14 | UNBOUND |
| hamlet.codex | P09 codex | 9 | 14 | UNBOUND |
| hamlet.settings | P09 editor | 10 | 22 | UNBOUND |
| hamlet.skin | P09 skin | 5 | 12 | UNBOUND |
| hero.build | UX07-03 NM010 | 6 | 12 | UNBOUND |
| monster.build | P09 encounter | 4 | 8 | UNBOUND |
| dungeon.build | P09 layout | 4 | 10 | UNBOUND |
| hamlet.build | P09 layout | 3 | 8 | UNBOUND |
| hamlet.list | P09 hamlet | 2 | 5 | UNBOUND |
| codex.quirk_disease | P09 codex | 6 | 13 | UNBOUND |
| codex.buff | P09 codex | 4 | 9 | UNBOUND |
| codex.trinket | P09 codex | 4 | 9 | UNBOUND |
| codex.item | P09 codex | 4 | 9 | UNBOUND |
| codex.effect | P09 codex | 4 | 9 | UNBOUND |
| codex.affliction | P09 codex | 4 | 9 | UNBOUND |
| codex.journal | P09 codex | 4 | 9 | UNBOUND |
| codex.raw_data | P09 raw | 13 | 27 | UNBOUND |
| codex.settings | P09 editor | 5 | 11 | UNBOUND |
| analysis.relations | P09 DRE | 3 | 7 | UNBOUND |
| analysis.systems | P09 GSE | 3 | 7 | UNBOUND |
| analysis.combat | P09 CS / C05 C06 NM009 NM010 | 3 | 7 | UNBOUND |
| analysis.balance | P09 BA | 2 | 6 | UNBOUND |
| analysis.performance | P09 PERF | 2 | 6 | UNBOUND |
| report.main | P09 RPT | 4 | 8 | UNBOUND |
| tools.mod_manager | UX08-06/P09 | 7 | 14 | UNBOUND |
| tools.mod_builder | UX08-07/P09 | 9 | 18 | UNBOUND |
| tools.batch_automation | P09 BAA | 4 | 9 | UNBOUND |
| tools.document_export | UX08-08/P09 | 4 | 9 | UNBOUND |
| tools.resource_manager | P09 RES/UX08-05 | 6 | 13 | UNBOUND |

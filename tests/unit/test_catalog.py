"""Catalog (non-hero categories): classification, lenient normalization, list/detail/links.

Synthetic fixtures follow the layouts observed in the user's install copy (2026-12-21);
no game files are committed.
"""
from uuid import uuid4
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import parse_address
from dd_viewer.backend.discovery.scanner import classify
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.catalog import CatalogService, COMMANDS

MONSTER_A = b'''display: .size 1
enemy_type: .id "unholy"
stats: .hp 15 .def 0% .prot 0.25 .spd 0 .stun_resist 25% .poison_resist 10% .bleed_resist 200% .debuff_resist 15% .move_resist 50%
skill: .id "axe_strike" .type "melee" .atk 72.5% .dmg 3 5 .crit 6%  .launch 21 .target 12
skill: .id "shield_bash" .type "melee" .atk 82.5% .dmg 2 4 .crit 6%  .effect "Stun 1" "Push 1A" .launch 21 .target 12
personality: .prefskill -1
monster_brain: .id skeleton_defender_A
death_class: .monster_class_id corpse_A .is_valid_on_crit False .type "corpse"
'''
ART_A = b'skill: .id "axe_strike" .anim "attack_axe" .fx "axe_strike" .targchestfx "blood_splatter"\n'
CORPSE = b'display: .size 1\nenemy_type: .id "corpse"\nstats: .hp 8 .def 0% .prot 0 .spd 0\n'
MASH = b'''hall: .chance 4 .types skeleton_defender skeleton_defender
hall: .chance 2 .types ghoul
room: .chance 1 .types skeleton_defender_A corpse_A
'''
PROPS = b'hall_curios: .chance 10 .types discarded_pack\nroom_treasures: .chance 3 .types heirloom_chest\n'
DUNGEON = b'{ "id_index": 1, "is_released": true, "requires_quest_to_display": false }'
BUILDING = b'''{ "on_start_town_visit_priority": 1,
  "requirements": { "number_of_quests_finished": 3, "highest_dungeon_level": 0 },
  "data": { "equipment_cost_discount_upgrades": [
     { "discount_percent": 0.10, "upgrade_tree_id": "blacksmith.cost", "upgrade_requirement_code": "a" } ] } }'''
TRINKETS = b'{"entries":[{"id":"sun_ring","buffs":["sun_ring_1"],"hero_class_requirements":["crusader"],"rarity":"uncommon","price":3000,"limit":1,"origin_dungeon":""}]}'
LOC = '''<?xml version="1.0" encoding="UTF-8"?>
<root><language id="english">
<entry id="str_monstername_skeleton_defender_A"><![CDATA[Bone Defender]]></entry>
<entry id="dungeon_name_crypts"><![CDATA[Ruins]]></entry>
<entry id="town_name_blacksmith"><![CDATA[Blacksmith]]></entry>
<entry id="str_inventory_title_trinketsun_ring"><![CDATA[Sun Ring]]></entry>
</language><language id="koreana">
<entry id="str_monstername_skeleton_defender_A"><![CDATA[해골 방패병]]></entry>
</language></root>'''.encode()


def put(root, rel, raw):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def scope(root, source=SourceType.BASE_GAME):
    root.mkdir(parents=True, exist_ok=True)
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), source, uuid4(), 0, SourceStatus.CANDIDATE), root, (), root_identity=(st.st_dev, st.st_ino))


def base_fixture(root):
    put(root, "monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.info.darkest", MONSTER_A)
    put(root, "monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.art.darkest", ART_A)
    put(root, "monsters/corpse/corpse_A/corpse_A.info.darkest", CORPSE)
    put(root, "dungeons/crypts/crypts.dungeon.json", DUNGEON)
    put(root, "dungeons/crypts/crypts.mash.darkest", MASH)
    put(root, "dungeons/crypts/crypts.props.darkest", PROPS)
    put(root, "campaign/town/buildings/blacksmith/blacksmith.building.json", BUILDING)
    put(root, "trinkets/base.entries.trinkets.json", TRINKETS)
    put(root, "localization/misc.string_table.xml", LOC)


def index(tmp_path, *extra):
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    scopes = []
    s = scope(tmp_path / "base")
    base_fixture(s.root)
    scopes.append(s)
    for builder in extra:
        scopes.append(builder(tmp_path))
    for gen, sc in enumerate(scopes):
        report, ok = service.refresh(sc, expected_revision=0, generation=gen)
        assert ok and report.complete, report.diagnostics
    return store, scopes


def test_catalog_classification():
    assert classify("monsters/a/a_A/a_A.info.darkest")[0] is FileKind.MONSTER_INFO
    assert classify("dlc/x/monsters/a/a_A/a_A.art.darkest")[0] is FileKind.MONSTER_ART
    assert classify("dungeons/crypts/crypts.dungeon.json")[0] is FileKind.DUNGEON
    assert classify("dungeons/crypts/crypts.3.mash.darkest")[0] is FileKind.DUNGEON_MASH
    assert classify("dungeons/crypts/crypts.props.darkest")[0] is FileKind.DUNGEON_PROPS
    assert classify("campaign/town/buildings/abbey/abbey.building.json")[0] is FileKind.TOWN_BUILDING
    # Outside the explicit folders the generic kinds stay.
    assert classify("scripts/x.mash.darkest")[0] is FileKind.DARKEST
    assert classify("campaign/x.building.json")[0] is FileKind.JSON
    assert set(COMMANDS) == {"catalog.list", "catalog.get"}


def test_broken_catalog_file_never_blocks_refresh(tmp_path):
    def broken(tmp):
        s = scope(tmp / "mod", SourceType.LOCAL_MOD)
        put(s.root, "monsters/x/x_A/x_A.info.darkest", b"skill: .type melee\nskill: .id a\nskill: .id a\n")
        put(s.root, "dungeons/bad/bad.dungeon.json", b"[1,2")
        put(s.root, "campaign/town/buildings/b/b.building.json", b"[]")
        put(s.root, "heroes/h/h.info.darkest", b"id_index: .index 1\ncombat_skill: .id s .level 0")
        return s
    store, scopes = index(tmp_path, broken)
    mod = scopes[1].ref.source_id
    assert store.resolve("hero_class", "h", mod).exact_ref
    monster = store.resolve("monster", "x_A", mod).exact_ref
    assert [s["id"] for s in store.get(monster).parsed_data["skills"]] == ["a"]
    assert store.resolve("dungeon", "bad", mod).kind.value == "MISSING"


def test_catalog_list_names_and_search(tmp_path):
    store, scopes = index(tmp_path)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    monsters = catalog.list(Query("catalog.monster", "koreana"), allowed_sources=allowed)
    assert monsters.status is ResultStatus.OK
    names = {i.data_id: (i.name, i.name_status) for i in monsters.data.items}
    assert names["skeleton_defender_A"] == ("해골 방패병", "OK")
    assert names["corpse_A"] == ("corpse_A", "MISSING")
    found = catalog.list(Query("catalog.monster", "english", text="bone"), allowed_sources=allowed)
    assert [i.data_id for i in found.data.items] == ["skeleton_defender_A"]
    dungeons = catalog.list(Query("catalog.dungeon", "english"), allowed_sources=allowed)
    assert [(i.data_id, i.name, i.ref.entity_type) for i in dungeons.data.items] == [("crypts", "Ruins", "dungeon")]
    buildings = catalog.list(Query("catalog.building", "english"), allowed_sources=allowed)
    assert [i.name for i in buildings.data.items] == ["Blacksmith"]
    trinkets = catalog.list(Query("catalog.trinket", "english"), allowed_sources=allowed)
    assert [(i.name, i.summary) for i in trinkets.data.items] == [("Sun Ring", "uncommon · crusader")]
    assert catalog.list(Query("catalog.nope", "english"), allowed_sources=allowed).status is ResultStatus.ERROR
    # Sources outside the allowed scope are never listed.
    assert catalog.list(Query("catalog.monster", "english"), allowed_sources=()).data.items == ()


def test_monster_and_dungeon_detail_link_each_other(tmp_path):
    store, scopes = index(tmp_path)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    ref = catalog.find("monster", "skeleton_defender_A", allowed_sources=allowed)[0]
    detail = catalog.detail(ref, allowed_sources=allowed, language="english").data
    assert detail.name == "Bone Defender"
    sections = {s.title_key: s for s in detail.sections}
    assert dict(sections["alpha.catalog.section.stats"].rows)["hp"] == "15"
    skills = dict(sections["alpha.catalog.section.skills"].rows)
    assert "Stun 1" in skills["shield_bash"] and "atk 72.5%" in skills["axe_strike"]
    appears = sections["alpha.catalog.section.appears_in"].links
    assert [l.data_id for l in appears] == ["crypts"]
    address = parse_address(appears[0].address)
    assert address.route_id == "dungeon.list" and address.param("id") == "crypts"
    assert [l.data_id for l in sections["alpha.catalog.section.related"].links] == ["corpse_A"]
    assert "alpha.catalog.section.art" in sections
    assert any(p.endswith(".art.darkest") for p in detail.files)

    dref = catalog.find("dungeon", "crypts", allowed_sources=allowed)[0]
    dungeon = catalog.detail(dref, allowed_sources=allowed, language="english").data
    dsec = {s.title_key: s for s in dungeon.sections}
    groups = dsec["alpha.catalog.section.monster_groups"]
    assert ("hall ×4", "skeleton_defender skeleton_defender") in groups.rows
    by_label = {l.label: l for l in groups.links}
    # Species name in a group → search link; exact variant → record link; unknown → no link.
    assert parse_address(by_label["skeleton_defender"].address).param("q") == "skeleton_defender"
    assert parse_address(by_label["Bone Defender (skeleton_defender_A)"].address).param("id") == "skeleton_defender_A"
    assert "ghoul" not in by_label
    assert dsec["alpha.catalog.section.curios"].rows[0] == ("hall_curios ×10", "discarded_pack")
    assert len(dungeon.files) == 3

    bref = catalog.find("building", "blacksmith", allowed_sources=allowed)[0]
    building = catalog.detail(bref, allowed_sources=allowed, language="english").data
    bsec = {s.title_key: s for s in building.sections}
    assert dict(bsec["alpha.catalog.section.requirements"].rows)["number_of_quests_finished"] == "3"
    assert bsec["alpha.catalog.section.upgrade_trees"].rows == (("tree", "blacksmith.cost"),)


def test_mod_repeat_lists_both_sources_and_falls_back_for_name(tmp_path):
    def mod(tmp):
        s = scope(tmp / "mod", SourceType.LOCAL_MOD)
        put(s.root, "monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.info.darkest",
            MONSTER_A.replace(b".hp 15", b".hp 40"))
        return s
    store, scopes = index(tmp_path, mod)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    items = [i for i in catalog.list(Query("catalog.monster", "english"), allowed_sources=allowed).data.items
        if i.data_id == "skeleton_defender_A"]
    assert sorted((i.ref.source.value, i.name_status) for i in items) == [("base_game", "OK"), ("local_mod", "FALLBACK_SOURCE")]
    refs = catalog.find("monster", "skeleton_defender_A", allowed_sources=allowed)
    assert refs[0].source is SourceType.BASE_GAME and len(refs) == 2
    mod_ref = refs[1]
    detail = catalog.detail(mod_ref, allowed_sources=allowed, language="english").data
    assert dict({s.title_key: s for s in detail.sections}["alpha.catalog.section.stats"].rows)["hp"] == "40"
    assert [parse_address(l.address).param("source") for l in detail.other_sources] == [str(scopes[0].ref.source_id)]
    denied = catalog.detail(mod_ref, allowed_sources=(scopes[0].ref.source_id,), language="english")
    assert denied.status is ResultStatus.ERROR


CURIO_LIBRARY = b''',,,,,,,,,,,,,,,,,,
,1,Discarded Pack,,Good,,,,,,,,,,,,,,
,,ID STRING,,RESULT TYPES,WEIGHT,% CHANCE,RESULT 1,R1 WEIGHT,R1 %,RESULT 2,R2 WEIGHT,R2 %,RESULT 3,R3 WEIGHT,R3 %,CURIO TRACKER ID,STRING,NOTES
,,discarded_pack,,Nothing,1,25.00%,N/A,N/A,N/A,N/A,N/A,N/A,N/A,N/A,N/A,,,
,,REGION FOUND,,Loot,3,75.00%,A,2,<- # Draws,,,<- # Draws,,,<- # Draws,,,
,,ALL,,Quirk,,,,,,,,,,,,,,
,,FULL CURIO?,,Effect,,,,,,,,,,,,,,
,,Yes,,Purge,,,,,,,,,,,,,,
,,TAGS,,Scouting,,,,,,,,,,,,,,
,,Treasure,All,Teleport,,,,,,,,,,,,,,
,,,,,,,,,,,,,,,,,,
,,Item Interactions,,ITEM,RESULT TYPE,,RESULT 1,R1 WEIGHT,R1 %,RESULT 2,R2 WEIGHT,R2 %,RESULT 3,R3 WEIGHT,R3 %,CURIO TRACKER ID,STRING,NOTES
,,,,skeleton_key,Loot,,A,3,<- # Draws,,,<- # Draws,,,,loot,The key opens it.,
,2,Heirloom Chest,,Mixed,,,,,,,,,,,,,,
,,ID STRING,,RESULT TYPES,WEIGHT,% CHANCE,RESULT 1,R1 WEIGHT,R1 %,RESULT 2,R2 WEIGHT,R2 %,RESULT 3,R3 WEIGHT,R3 %,CURIO TRACKER ID,STRING,NOTES
,,heirloom_chest,,Loot,1,50.00%,A,2,<- # Draws,,,<- # Draws,,,<- # Draws,,,
,,REGION FOUND,,Effect,1,50.00%,Blight 1,1,50.00%,Bleed 1,1,50.00%,,,,,,
,,ALL,,,,,,,,,,,,,,,,
,3,No Id Block,,Bad,,,,,,,,,,,,,,
'''
CURIO_PROPS = b'''Curio Prop Name,Sprite Reference,Curio Type,UI String Name,Audio Event Name
discarded_pack,discarded_pack,discarded_pack,discarded_pack,discarded_pack
old_chest,heirloom_chest,heirloom_chest,heirloom_chest,heirloom_chest
,,,,
'''
CURIO_LOC = '''<?xml version="1.0" encoding="UTF-8"?>
<root><language id="english">
<entry id="str_curio_title_discarded_pack"><![CDATA[Discarded Pack]]></entry>
<entry id="str_curio_content_discarded_pack"><![CDATA[A traveller's pack.]]></entry>
</language></root>'''.encode()


def _png(width=2, height=2):
    import struct, zlib
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    rows = b"".join(b"\x00" + b"\x00\x00\x00\xff" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def curio_mod(tmp):
    s = scope(tmp / "curio_mod", SourceType.LOCAL_MOD)
    put(s.root, "curios/curio_type_library.csv", CURIO_LIBRARY)
    put(s.root, "curios/curio_props.csv", CURIO_PROPS)
    put(s.root, "localization/curios.string_table.xml", CURIO_LOC)
    put(s.root, "panels/icons_equip/trinket/inv_trinket+sun_ring.png", _png())
    put(s.root, "trinkets/mod.entries.trinkets.json", TRINKETS.replace(b'"price":3000', b'"price":5000'))
    return s


def test_curio_classification():
    assert classify("curios/curio_type_library.csv")[0] is FileKind.CURIO_LIBRARY
    assert classify("curios/curio_props.csv")[0] is FileKind.CURIO_PROPS
    assert classify("other/curio_props.csv")[0] is not FileKind.CURIO_PROPS


def test_curio_library_blocks_props_and_dungeon_links(tmp_path):
    store, scopes = index(tmp_path, curio_mod)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    curios = catalog.list(Query("catalog.curio", "english"), allowed_sources=allowed).data.items
    assert sorted((i.data_id, i.name, i.name_status) for i in curios) == [
        ("discarded_pack", "Discarded Pack", "OK"), ("heirloom_chest", "Heirloom Chest", "FILE_TITLE")]
    ref = catalog.find("curio", "discarded_pack", allowed_sources=allowed)[0]
    detail = catalog.detail(ref, allowed_sources=allowed, language="english").data
    assert detail.description == "A traveller's pack."
    sections = {s.title_key: s for s in detail.sections}
    basic = dict(sections["alpha.catalog.section.basic"].rows)
    assert basic["alignment"] == "Good" and basic["region"] == "ALL" and basic["tags"] == "Treasure, All"
    results = dict(sections["alpha.catalog.section.curio_results"].rows)
    assert results["Loot 75.00%"] == "A ×2" and "Nothing 25.00%" in results
    assert dict(sections["alpha.catalog.section.curio_items"].rows)["skeleton_key"].startswith("Loot")
    # The base dungeon's props list names discarded_pack → link back to the dungeon.
    assert [l.data_id for l in sections["alpha.catalog.section.appears_in"].links] == ["crypts"]
    chest = catalog.detail(catalog.find("curio", "heirloom_chest", allowed_sources=allowed)[0],
        allowed_sources=allowed, language="english").data
    csec = {s.title_key: s for s in chest.sections}
    assert ("prop", "old_chest") in csec["alpha.catalog.section.appears_in"].rows
    effect = dict(csec["alpha.catalog.section.curio_results"].rows)["Effect 50.00%"]
    assert effect == "Blight 1 (50.00%), Bleed 1 (50.00%)"
    # Dungeon curio section links to the curio records (prop name resolved through curio_props).
    dref = catalog.find("dungeon", "crypts", allowed_sources=allowed)[0]
    dsec = {s.title_key: s for s in catalog.detail(dref, allowed_sources=allowed, language="english").data.sections}
    assert sorted(l.data_id for l in dsec["alpha.catalog.section.curios"].links) == ["discarded_pack", "heirloom_chest"]


def test_compare_with_original_and_trinket_icon(tmp_path):
    from dd_viewer.backend.resources.catalog_images import attach_icon
    store, scopes = index(tmp_path, curio_mod)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    refs = catalog.find("trinket", "sun_ring", allowed_sources=allowed)
    base, mod = refs[0], refs[1]
    detail = catalog.detail(mod, allowed_sources=allowed, language="english").data
    compare = {s.title_key: s for s in detail.sections}["alpha.catalog.section.compare_base"]
    assert ("definition.price", "3000 → 5000") in compare.rows
    assert parse_address(compare.links[0].address).param("source") == str(base.source_id)
    original = catalog.detail(base, allowed_sources=allowed, language="english").data
    assert "alpha.catalog.section.compare_base" not in {s.title_key for s in original.sections}
    # Icon: only from the record's own source; the base fixture has none.
    with_icon = attach_icon(detail, store=store, scopes=scopes)
    assert with_icon.image.status == "PNG_READY" and with_icon.image.dimensions == (2, 2)
    assert with_icon.image_path == "panels/icons_equip/trinket/inv_trinket+sun_ring.png"
    assert attach_icon(original, store=store, scopes=scopes).image.status == "MISSING"


EFFECTS = b'''effect: .name "Stun 1" .target "target" .chance 100% .stun 1 .on_hit true .on_miss false
effect: .name "Push 1A" .target "target" .chance 100% .push 1 .on_hit true .on_miss false
effect: .name "Sun Ward" .target "performer" .chance 100% .buff_ids "sun_ring_1" .on_hit true
'''
BUFFS = b'{"buffs":[{"id":"sun_ring_1","stat_type":"combat_stat_multiply","stat_sub_type":"damage_low","amount":0.1,"remove_if_not_active":false,"rule_type":"always","is_false_rule":false,"rule_data":{"float":0,"string":""}}]}'


def test_effect_and_buff_codex_link_both_ways(tmp_path):
    def extra(tmp):
        s = scope(tmp / "base2")
        put(s.root, "effects/base.effects.darkest", EFFECTS)
        put(s.root, "shared/buffs/base.buffs.json", BUFFS)
        return s
    store, scopes = index(tmp_path, extra)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    # Monster skill → effect links.
    mref = catalog.find("monster", "skeleton_defender_A", allowed_sources=allowed)[0]
    msec = {s.title_key: s for s in catalog.detail(mref, allowed_sources=allowed, language="english").data.sections}
    assert [l.data_id for l in msec["alpha.catalog.section.skills"].links] == ["Stun 1", "Push 1A"]
    eref = catalog.find("effect", "Stun 1", allowed_sources=allowed)[0]
    edetail = catalog.detail(eref, allowed_sources=allowed, language="english").data
    esec = {s.title_key: s for s in edetail.sections}
    assert dict(esec["alpha.catalog.section.effect_fields"].rows)["stun"] == "1"
    assert [l.data_id for l in esec["alpha.catalog.section.used_by_monsters"].links] == ["skeleton_defender_A"]
    assert parse_address(esec["alpha.catalog.section.used_by_monsters"].links[0].address).route_id == "monster.list"
    # Buff: values, and who uses it (trinket + effect).
    bref = catalog.find("buff", "sun_ring_1", allowed_sources=allowed)[0]
    bsec = {s.title_key: s for s in catalog.detail(bref, allowed_sources=allowed, language="english").data.sections}
    assert dict(bsec["alpha.catalog.section.buff_fields"].rows)["stat_sub_type"] == "damage_low"
    assert [l.data_id for l in bsec["alpha.catalog.section.used_by_trinkets"].links] == ["sun_ring"]
    assert [l.data_id for l in bsec["alpha.catalog.section.used_by_effects"].links] == ["Sun Ward"]
    tref = catalog.find("trinket", "sun_ring", allowed_sources=allowed)[0]
    tsec = {s.title_key: s for s in catalog.detail(tref, allowed_sources=allowed, language="english").data.sections}
    link = tsec["alpha.catalog.section.buffs"].links[0]
    assert link.data_id == "sun_ring_1" and parse_address(link.address).route_id == "codex.buff"
    from dd_viewer.shared.contracts.query import Query
    listed = catalog.list(Query("catalog.effect", "english"), allowed_sources=allowed).data
    assert {i.data_id for i in listed.items} == {"Stun 1", "Push 1A", "Sun Ward"}


def test_app_routes_are_all_supported():
    """The app's enabled route list must build (a bad route stops the app at start)."""
    from dd_viewer.bootstrap import APP_ROUTES, module_routes
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.shared.models.catalog import CATEGORY_BY_ROUTE
    from dd_viewer.modules import modules
    registry = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    assert all(registry.resolve_menu(r).supported for r in CATEGORY_BY_ROUTE)


def test_building_id_comes_from_its_folder(tmp_path):
    from dd_viewer.backend.normalization.catalog_content import normalize_catalog
    from dd_viewer.backend.parser.formats import parse_bytes
    from tests.unit.test_data_pipeline import scope as make_scope, ref as make_ref
    s = make_scope(tmp_path / "root")
    raw = b'{"id": "nomad_wagon", "requirements": {}}'
    for path in ("campaign/town/buildings/nomad_wagon/com.nomad_wagon.building.json",
                 "campaign/town/buildings/nomad_wagon/nomad_wagon.building.json"):
        parsed = parse_bytes(make_ref(s, path, raw), FileKind.TOWN_BUILDING, raw)
        [c] = normalize_catalog(parsed).candidates
        assert c.key.data_id == "nomad_wagon"


def test_ref_lists_are_reused_until_the_store_changes(tmp_path, monkeypatch):
    # Details with many links used to re-list every record of a type once per linked id.
    store, scopes = index(tmp_path)
    catalog = CatalogService(store)
    allowed = tuple(s.ref.source_id for s in scopes)
    calls = []
    real = store.list_refs
    monkeypatch.setattr(store, "list_refs", lambda **kw: calls.append(kw) or real(**kw))
    for _ in range(5):
        catalog.find("monster", "skeleton_defender_A", allowed_sources=allowed)
    assert len([c for c in calls if c == {"data_type": "monster"}]) == 1
    store.clear_derived()   # any write invalidates the kept lists
    assert catalog.find("monster", "skeleton_defender_A", allowed_sources=allowed) == ()


def test_base_game_never_indexes_its_mods_or_nested_dlc_copy(tmp_path):
    # Real install: game/mods (separate mods) and game/dlc/dlc (a copy the game does not load)
    # were indexed as base game records (~63% of 37,624 files).
    root = tmp_path / "base"
    base_fixture(root)
    put(root, "Mods/m/monsters/extra/extra_A/extra_A.info.darkest", CORPSE)
    put(root, "dlc/dlc/580100_crimson_court/monsters/extra2/extra2_A/extra2_A.info.darkest", CORPSE)
    put(root, "dlc/580100_crimson_court/monsters/cc/cc_A/cc_A.info.darkest", CORPSE)
    store = IndexStore()
    report, ok = IndexService(ScannerService(), ParserService(), store).refresh(scope(root), expected_revision=0, generation=0)
    assert ok
    paths = {e.ref.path.casefold() for e in report.entries}
    assert not any(p.startswith(("mods/", "dlc/dlc/")) for p in paths)
    assert "dlc/580100_crimson_court/monsters/cc/cc_a/cc_a.info.darkest" in paths
    assert {r.data_id for r in store.list_refs(data_type="monster")} == {"skeleton_defender_A", "corpse_A", "cc_A"}


def test_game_folder_is_refused_as_a_mod(tmp_path):
    from dd_viewer.backend.discovery.sources import inspect_root
    root = tmp_path / "DarkestDungeon"
    for d in ("heroes", "effects", "shared"):
        (root / d).mkdir(parents=True)
    (root / "_windows").mkdir()
    (root / "_windows" / "Darkest.exe").write_bytes(b"MZ")
    as_mod = inspect_root(root, SourceType.LOCAL_MOD)
    assert as_mod.status is SourceStatus.INVALID and as_mod.reasons == ("game folder; register as base game",)
    assert inspect_root(root, SourceType.BASE_GAME).status is SourceStatus.CANDIDATE


def test_name_lookup_uses_the_localization_index():
    store = IndexStore()
    plan = store._db.execute("EXPLAIN QUERY PLAN SELECT entry_key,text FROM localization_entries WHERE source_id=? AND language=? "
        "AND entry_key IN (?,?) ORDER BY +path,rowid", ("s", "english", "a", "b")).fetchall()
    assert any("localization_lookup" in str(tuple(row)) for row in plan)
    import inspect
    assert "ORDER BY +path,rowid" in inspect.getsource(IndexStore.localization_texts)

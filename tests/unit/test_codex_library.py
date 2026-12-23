"""Codex library: skills, virtue/affliction, items, narration, journals, media and extra sections.

Synthetic files follow layouts observed in the research archive (2026-12); no game files are used.
"""
import json
from dd_viewer.backend.normalization import codex_library as read
from dd_viewer.backend.services.common.catalog import CatalogService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import index, put, scope, _png, CURIO_LIBRARY

HERO = b'''combat_skill: .id "smite" .level 1 .type "melee" .atk 90% .dmg 0% .launch 21 .target ~12 .effect "Stun 1"
combat_skill: .id "smite" .level 0 .type "melee" .atk 85% .dmg 0% .launch 21 .target ~12 .effect "Stun 1"
combat_skill: .id "heal" .level 0 .type "ranged" .atk 0% .launch 43 .target @1234
combat_move_skill: .id "move" .move 1 1
'''
EFFECTS = b'effect: .name "Stun 1" .target "target" .chance 100% .stun 1\neffect: .name "Fear" .target "performer" .stress 5\n'
BUFFS = {"buffs": [{"id": "brave", "stat_type": "combat_stat_add", "stat_sub_type": "speed_rating", "amount": 2}]}
CAMP = {"skills": [{"id": "pep_talk", "level": 0, "cost": 2, "use_limit": 1, "hero_classes": ["crusader"],
    "effects": [{"selection": "individual", "requirements": ["afflicted"], "chance": {"code": "a", "amount": 0.75},
        "type": "buff", "sub_type": "brave", "amount": 1}],
    "upgrade_requirements": [{"code": "0", "currency_cost": [{"type": "gold", "amount": 1000}]}]}]}
TRAITS = {"traits": [
    {"id": "fearful", "overstress_type": "affliction", "buff_ids": ["brave"], "curio_tag": "Treasure", "curio_tag_chance": 0.5,
     "is_generated": True, "keep_loot": False,
     "combat_start_turn_act_outs": [{"id": "stress", "chance": 3, "data": {"number_value": 0, "string_value": "Fear"}}],
     "reaction_act_outs": [{"id": "block_heal", "chance": 0.5, "data": {"effect": "Fear"}}]},
    {"id": "stalwart", "overstress_type": "virtue", "buff_ids": []}]}
ITEMS = b'''inventory_item: .type "supply" .id "torch" .base_stack_limit 8 .purchase_gold_value 75 .sell_gold_value 0
inventory_item: .type "supply" .id "skeleton_key" .base_stack_limit 6 .purchase_gold_value 200
inventory_item: .type "gold" .id "" .base_stack_limit 1750
'''
EXTRA = b'extra_stack_limit: .id "torch_extra" .item_type "supply" .item_id "torch" .amount 4\n'
LOOT = {"loot_tables": [
    {"id": "A", "difficulty": 1, "dungeon": "crypts", "entries": [
        {"type": "item", "chances": 3, "data": {"type": "supply", "id": "torch", "amount": 2}},
        {"type": "trinket", "chances": 1, "data": {"rarity": "uncommon"}}]},
    {"id": "J", "difficulty": 0, "dungeon": "", "entries": [
        {"type": "journal_page", "chances": 1, "data": {"min_page_index": 0, "max_page_index": 1}}]}]}
PROVISION = {"default_store_inventory_item_lists": [[{"type": "supply", "id": "torch", "amount": 12}]],
    "raid_starting_length_inventory_item_lists": [[{"type": "supply", "id": "torch", "amount": 1}]]}
NARRATION = {"filters": [], "entries": [{"id": "combat_start", "tone": "neutral", "chance": 1,
    "audio_events": [{"audio_event": "/vo/ruin", "chance": 0.5, "tags": ["crypts"], "max_raid_occurrences": 0, "filter": ""},
        {"audio_event": "/vo/silent"}, {"audio_event": ""}]}]}
LOC = '''<?xml version="1.0" encoding="UTF-8"?><root><language id="english">%s</language><language id="koreana">
<entry id="combat_skill_name_crusader_smite"><![CDATA[강타]]></entry></language></root>''' % "".join(
    f'<entry id="{k}"><![CDATA[{v}]]></entry>' for k, v in {
        "combat_skill_name_crusader_smite": "Smite", "camping_skill_name_pep_talk": "Pep Talk",
        "camping_skill_selection_individual": "One companion", "str_monster_skill_axe_strike": "Axe Strike",
        "str_affliction_name_fearful": "Fearful", "str_affliction_description_fearful": "Runs away.",
        "str_afflicted_fearful": "I must flee!", "str_virtue_name_stalwart": "Stalwart",
        "str_inventory_title_supplytorch": "Torch", "str_inventory_description_supplytorch": "Light.",
        "str_vo_intro_0": "Once,", "str_vo_intro_1": "long ago.", "str_vo_ruin_0": "Ruin has come", "str_vo_ruin_1": "to our family.",
        "journal_page_title_0": "First", "journal_page_text_0": "Dear reader", "journal_page_title_1": "Second",
        "journal_page_title_10": "Tenth", "str_media_intro": "The Intro"}.items())


def dump(value):
    return json.dumps(value).encode()


def codex_files(root):
    put(root, "heroes/crusader/crusader.info.darkest", HERO)
    put(root, "effects/base.effects.darkest", EFFECTS)
    put(root, "shared/buffs/base.buffs.json", dump(BUFFS))
    put(root, "raid/camping/default.camping_skills.json", dump(CAMP))
    put(root, "shared/trait/base.trait_library.json", dump(TRAITS))
    put(root, "inventory/base.inventory.items.darkest", ITEMS)
    put(root, "inventory/base.inventory.extra_stack_limits.darkest", EXTRA)
    put(root, "loot/base.loot.json", dump(LOOT))
    put(root, "campaign/provision/default.provision.json", dump(PROVISION))
    put(root, "audio/narration.json", dump(NARRATION))
    put(root, "audio/base.load_order.json", dump({"banks": ["audio/master.bank", "audio/town.bank"]}))
    put(root, "audio/town.bank", b"x" * 2048)
    put(root, "video/intro.ogv", b"x")
    put(root, "video/intro.sub", b"x")
    put(root, "campaign/town/statue_media_info.json", dump({"videos": [{"name": "a", "category": "c", "video_name": "intro"}]}))
    put(root, "curios/curio_type_library.csv", CURIO_LIBRARY)
    put(root, "shared/quirk/base.quirk_library.json", dump({"quirks": [{"id": "greedy", "is_positive": False, "is_disease": False,
        "buffs": ["brave"], "curio_tag": "treasure", "curio_tag_chance": 0.2}]}))
    put(root, "raid/camping/skill_icons/camp_skill_pep_talk.png", _png())
    put(root, "dlc/1_x/features/y/panels/icons_equip/gold/inv_gold+_0.png", _png())
    put(root, "panels/icons_equip/supply/inv_supply+torch_1.png", _png())
    put(root, "panels/icons_equip/supply/inv_supply+torch_0.png", _png())
    put(root, "localization/codex.string_table.xml", LOC.encode())


def codex_source(tmp):
    s = scope(tmp / "game_files", SourceType.BASE_GAME)
    codex_files(s.root)
    return s


def setup(tmp_path, *more):
    store, scopes = index(tmp_path, codex_source, *more)
    return store, scopes, CatalogService(store), tuple(s.ref.source_id for s in scopes)


def listing(catalog, allowed, category, language="english", text=None):
    result = catalog.list(Query("catalog." + category, language, text=text), allowed_sources=allowed)
    assert result.status is ResultStatus.OK, result.errors
    return result.data.items


def opened(catalog, allowed, category, data_id, source=None, language="english"):
    ref = catalog.find(category, data_id, allowed_sources=allowed, source_id=source)[0]
    result = catalog.detail(ref, allowed_sources=allowed, language=language)
    assert result.status is ResultStatus.OK, result.errors
    return result.data, {s.title_key.rsplit(".", 1)[-1]: s for s in result.data.sections}


def ids(section):
    return [l.data_id for l in section.links]


def test_position_text():
    assert read.position_text("~12") == ("enemy", "all", "1 2")
    assert read.position_text("@4321") == ("ally", "one", "1 2 3 4")
    assert read.position_text("?1234") == ("enemy", "random", "1 2 3 4")
    assert read.position_text("") == ("self", None, "")
    assert read.position_text("1@2") is None and read.position_text("5") is None and read.position_text("@") is None


def test_skill_list_names_order_and_search(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    items = listing(catalog, allowed, "skill")
    kinds = [i.data_id.split(":")[0] for i in items]
    assert kinds == sorted(kinds, key=("hero", "camp", "monster").index)
    named = {i.data_id: (i.name, i.name_status) for i in items}
    assert named["hero:crusader:smite"] == ("Smite", "OK")
    assert named["hero:crusader:heal"] == ("heal", "MISSING")
    assert named["camp:pep_talk"] == ("Pep Talk", "OK")
    # The monster is in another source than the localization table.
    assert named["monster:skeleton_defender_A:axe_strike"] == ("Axe Strike", "FALLBACK_SOURCE")
    assert [i.data_id for i in listing(catalog, allowed, "skill", text="pep")] == ["camp:pep_talk"]
    assert next(i.name for i in listing(catalog, allowed, "skill", "koreana") if i.data_id.endswith(":smite")) == "강타"


def test_hero_camp_and_monster_skill_details(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    detail, s = opened(catalog, allowed, "skill", "hero:crusader:smite")
    assert detail.name == "Smite" and detail.files == ("heroes/crusader/crusader.info.darkest",)
    assert dict(s["basic"].rows) == {"Hero": "crusader", "Type": "melee", "Position": "1 2 rank", "Target": "Enemy 1 2 rank · all"}
    assert s["levels"].rows == (("Level 0", "atk 85%"), ("Level 1", "atk 90%"))
    assert ("dmg", "0%") in s["values"].rows
    assert ids(s["effects"]) == ["Stun 1"]
    detail, s = opened(catalog, allowed, "skill", "camp:pep_talk")
    assert s["effects"].rows == (("1", "One companion · buff · brave · 1 · Chance 75% · Condition afflicted"),)
    assert detail.image_path == "raid/camping/skill_icons/camp_skill_pep_talk.png"
    assert ids(s["effects"]) == ["brave"] and s["upgrade_cost"].rows == (("0", "gold 1000"),)
    detail, s = opened(catalog, allowed, "skill", "monster:skeleton_defender_A:shield_bash")
    assert ids(s["basic"]) == ["skeleton_defender_A"] and ("2", "Push 1A") in s["effects"].rows


def test_camping_effect_sentences():
    """Sentences and amounts as observed in the original game's files."""
    say = lambda text, **effect: read.camping_effect_text(read.readable(text), effect)
    assert say("{colour_start|stressNOT1}Stress{colour_end} -%d", type="stress_heal_amount", amount=25) == "Stress -25"
    assert say("Stress %+d", type="stress_damage_amount", amount=5) == "Stress +5"
    assert say("Heal %d%% HP", type="health_heal_max_health_percent", amount=0.15) == "Heal 15% HP"
    assert say("Cures disease", type="remove_disease", amount=0) == "Cures disease"
    assert say("Buff +%d%%", type="buff", amount=-0.15) is None
    assert say("Creates %s", type="item", amount=1) is None and say("Stress -%d", type="x") is None


def test_affliction_and_virtue(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    assert {(i.data_id, i.name, i.summary) for i in listing(catalog, allowed, "affliction")} == {
        ("fearful", "Fearful", "Affliction"), ("stalwart", "Stalwart", "Virtue")}
    detail, s = opened(catalog, allowed, "affliction", "fearful")
    assert detail.description == "Runs away." and ids(s["buffs"]) == ["brave"]
    assert dict(s["basic"].rows)["Curio chance"] == "50%"
    assert s["turn_acts"].rows == (("stress", "Chance 3 · number_value 0 · string_value Fear"),)
    assert ids(s["turn_acts"]) == ids(s["reactions"]) == ["Fear"]
    assert ids(s["tagged_curios"]) == ["discarded_pack"]
    assert s["barks"].rows == (("1", "I must flee!"),)


def test_items(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    assert {i.data_id for i in listing(catalog, allowed, "item")} == {"supply:torch", "supply:skeleton_key", "gold"}
    detail, s = opened(catalog, allowed, "item", "supply:torch")
    assert detail.name == "Torch" and detail.description == "Light."
    assert detail.image_path == "panels/icons_equip/supply/inv_supply+torch_0.png"
    assert dict(s["basic"].rows) == {"Type": "Supply", "Stack limit": "8", "Buy price": "75", "Sell price": "0"}
    assert s["extra_stack"].rows == (("torch_extra", "4"),)
    assert [r[1] for r in s["provision"].rows] == ["Amount 12", "Amount 1"]
    assert s["loot"].rows == (("A · Difficulty 1 · Dungeon crypts", "Weight 3/4 · Amount 2 · base_game"),)
    _, s = opened(catalog, allowed, "item", "supply:skeleton_key")
    assert ids(s["used_on_curios"]) == ["discarded_pack"]
    detail, _ = opened(catalog, allowed, "item", "gold")
    assert detail.image_path == "dlc/1_x/features/y/panels/icons_equip/gold/inv_gold+_0.png"


def test_narration_and_lines(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    items = listing(catalog, allowed, "narration")
    assert [i.data_id for i in items] == ["entry:combat_start", "line:vo_intro", "line:vo_ruin", "line:vo_silent"]
    assert items[0].summary == "Situation · Combat start · Lines 2"
    assert items[2].name == "Ruin has come" and items[3].name_status == "MISSING"
    _, s = opened(catalog, allowed, "narration", "entry:combat_start")
    assert s["lines"].rows == (("vo_ruin", "Ruin has come to our family."), ("vo_silent", ""))
    assert ids(s["lines"]) == ["line:vo_ruin", "line:vo_silent"]
    detail, s = opened(catalog, allowed, "narration", "line:vo_ruin")
    assert detail.description == "Ruin has come to our family." and ids(s["said_when"]) == ["entry:combat_start"]
    assert s["said_when"].rows == (("Combat start", "Chance 0.5 · tags crypts"),)
    assert detail.files == ("audio/narration.json",)


def test_journal_pages(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    assert [i.data_id for i in listing(catalog, allowed, "journal")] == ["0", "1", "10"]      # numeric order
    detail, s = opened(catalog, allowed, "journal", "0")
    assert detail.name == "First" and detail.description == "Dear reader"
    assert ids(s["near_pages"]) == ["1"] and s["loot"].rows[0][0] == "J · Difficulty 0"
    assert "loot" not in opened(catalog, allowed, "journal", "10")[1]


def test_media(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    assert {i.name for i in listing(catalog, allowed, "media")} == {"town.bank", "The Intro"}
    _, s = opened(catalog, allowed, "media", "audio/town.bank")
    assert dict(s["basic"].rows)["Size"] == "2.0 KB" and s["basic"].note_key.endswith("bank_playback")
    assert s["load_order"].rows == (("audio/base.load_order.json", "2"),)
    detail, s = opened(catalog, allowed, "media", "video/intro.ogv")
    assert detail.files == ("video/intro.ogv", "video/intro.sub", "campaign/town/statue_media_info.json")
    assert ("category", "c") in s["ancestor_statue"].rows
    assert s["play"].links[0].address.startswith("dd1://tools.resource_manager?path=video")
    assert "play" not in opened(catalog, allowed, "media", "audio/town.bank")[1]       # FMOD banks are not decoded
    assert detail.description == "Once, long ago."


def test_dlc_folders_and_event_names():
    assert read.voice_line("/vo/load/crypts_01") == "vo_load_crypts_01" == read.voice_line("event:/vo/load/crypts_01")
    icon = "raid/camping/skill_icons/a.png"
    assert read.in_folder(icon, icon) and read.in_folder("dlc/1_x/features/y/" + icon, icon)
    assert not read.in_folder("mods/x/" + icon, icon) and not read.in_folder("dlc/1_x/q" + icon, icon)


def test_extra_sections_on_existing_categories(tmp_path):
    _, _, catalog, allowed = setup(tmp_path)
    _, s = opened(catalog, allowed, "buff", "brave")
    assert ids(s["used_by_traits"]) == ["fearful"] and ids(s["used_by_camping"]) == ["camp:pep_talk"]
    _, s = opened(catalog, allowed, "effect", "Stun 1")
    assert ids(s["used_by_hero_skills"]) == ["hero:crusader:smite"]
    assert ids(opened(catalog, allowed, "effect", "Fear")[1]["used_by_traits"]) == ["fearful"]
    _, s = opened(catalog, allowed, "trinket", "sun_ring")
    assert s["loot"].rows[0][1].startswith("Weight 1/4")
    _, s = opened(catalog, allowed, "quirk", "greedy")
    assert ids(s["tagged_curios"]) == ["discarded_pack"] and ("curio_tag_chance", "0.2") in s["values"].rows


def test_mod_source_compare_repeat_and_scope(tmp_path):
    def mod(tmp):
        s = scope(tmp / "mod", SourceType.LOCAL_MOD)
        put(s.root, "inventory/a.inventory.items.darkest", b'inventory_item: .type "supply" .id "torch" .base_stack_limit 20\n')
        put(s.root, "inventory/b.inventory.items.darkest", b'inventory_item: .type "supply" .id "torch" .base_stack_limit 30\n')
        put(s.root, "localization/m.string_table.xml", b'<root><language id="english"><entry id="journal_page_title_0"><![CDATA[Changed]]></entry></language></root>')
        return s
    store, scopes, catalog, allowed = setup(tmp_path, mod)
    mod_id = scopes[-1].ref.source_id
    rows = [i for i in listing(catalog, allowed, "item") if i.data_id == "supply:torch"]
    assert sorted((i.ref.source.value, i.name, i.name_status) for i in rows) == [
        ("base_game", "Torch", "OK"), ("local_mod", "Torch", "FALLBACK_SOURCE")]
    detail, s = opened(catalog, allowed, "item", "supply:torch", mod_id)
    assert ("base_stack_limit", "8 → 20") in s["compare_base"].rows
    assert s["repeated"].rows == (("File", "inventory/b.inventory.items.darkest"),)
    assert detail.files == ("inventory/a.inventory.items.darkest", "inventory/b.inventory.items.darkest")
    assert [parse_address(l.address).param("source") for l in detail.other_sources] == [str(scopes[1].ref.source_id)]
    _, s = opened(catalog, allowed, "journal", "0", mod_id)
    assert ("journal_page_title_0", "First → Changed") in s["compare_base"].rows
    # A source outside the selected scope is neither listed, linked nor opened.
    assert catalog.detail(detail.ref, allowed_sources=allowed[:-1], language="english").status is ResultStatus.ERROR
    assert len(catalog.find("item", "supply:torch", allowed_sources=allowed[:-1])) == 1


def test_unreadable_files_and_stale_rows(tmp_path):
    def broken(tmp):
        s = scope(tmp / "broken", SourceType.LOCAL_MOD)
        put(s.root, "shared/trait/x.trait_library.json", b'{"traits": 3}')
        put(s.root, "loot/x.loot.json", b'[1, {"id": 2}]')
        put(s.root, "raid/camping/x.camping_skills.json", b'{"skills": [{"id": ""}, 4, {"id": "odd", "effects": [1, {"chance": 2}]}]}')
        put(s.root, "audio/narration.json", b'[]')
        return s
    store, scopes, catalog, allowed = setup(tmp_path, broken)
    detail, _ = opened(catalog, allowed, "skill", "camp:odd")
    assert detail.name == "odd"
    old = catalog.find("item", "gold", allowed_sources=allowed)[0]
    from dataclasses import replace
    result = catalog.detail(replace(old, record_revision=old.record_revision + 1), allowed_sources=allowed, language="english")
    assert result.status is ResultStatus.ERROR and result.errors[0].message_key == "alpha.catalog.revision_changed"
    assert catalog.find("item", "nope", allowed_sources=allowed) == ()

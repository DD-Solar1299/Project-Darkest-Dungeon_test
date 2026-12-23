"""V2 hero template: catalog, plan, check, guarded write (synthetic data only)."""
import hashlib
import json

import pytest

from dd_viewer.backend.parser.formats import parse_darkest, parse_json, parse_xml
from dd_viewer.backend.services.modding import hero_template as ht
from dd_viewer.shared.models.hero_template import CATALOG, REQUIRED_KEYS


def _codes(findings):
    return {f["code"] if isinstance(f, dict) else f.code for f in findings}


def test_catalog_matches_survey_table():
    assert len(CATALOG) == 17
    assert set(REQUIRED_KEYS) == {"info", "art", "anim", "icons", "upgrades", "camping", "loc"}
    cat = ht.catalog()
    assert {c["key"] for c in cat["components"]} == {c.key for c in CATALOG}
    json.dumps(cat, ensure_ascii=False)  # JSON-able for IPC/MCP


@pytest.mark.parametrize("hero_id,code", [("Crusader", "invalid_id"), ("crusader", "base_id"),
                                          ("falconer", "known_mod_id"), ("x", "invalid_id")])
def test_hero_id_rules(hero_id, code):
    assert code in _codes(ht.check_hero_id(hero_id))


def test_skeleton_plan_files_parse_and_follow_output_rule():
    p = ht.plan("tinker", mod_title="Tinker", display_name="Tinker")
    assert p.ok
    paths = {f.path for f in p.files}
    assert "heroes/tinker/tinker.info.darkest" in paths
    assert "raid/camping/tinker.camping_skills.json" in paths
    assert "localization/tinker.string_table.xml" in paths
    assert not paths & set(ht.SHARED_OVERWRITE_PATHS)
    for f in p.files:
        if f.content is None:
            assert f.origin in ("resource", "guide")
            continue
        if f.path.endswith(".darkest"):
            nodes, errors = parse_darkest(f.content, effect_name_boundary=f.path.endswith(".effects.darkest"))
            assert nodes and not errors, f.path
        elif f.path.endswith(".json"):
            parse_json(f.content)
        elif f.path.endswith(".xml"):
            parse_xml(f.content)
    assert "skeleton_unverified" in _codes(p.findings)
    # Every new data file is in a new id folder or carries the hero id as suffix-file name.
    for f in p.files:
        if f.content is not None and f.path not in ("project.xml", ht.CHECKLIST_NAME):
            assert "tinker" in f.path


def test_generated_bundle_passes_its_own_check():
    p = ht.plan("tinker", components=[c.key for c in CATALOG])
    files = {f.path: f.content for f in p.files if f.content is not None}
    report = ht.check("tinker", files)
    missing = {r["key"] for r in report["components"] if not r["present"]}
    # Only art/sound resources remain for the author to supply.
    assert missing == {"anim", "skins", "icons", "fx", "audio", "town"}
    codes = _codes(report["findings"])
    assert "parse_error" not in codes and "skill_without_art" not in codes and "foreign_tree_id" not in codes
    assert "mode_upgrades_missing" not in codes


def test_required_skipped_warning():
    p = ht.plan("tinker", components=["info"])
    assert p.ok and "required_skipped" in _codes(p.findings)
    assert "unknown_component" in _codes(ht.plan("tinker", components=["nope"]).findings)


BASE_INFO = ('weapon: .name "crusader_weapon_0" .atk 0% .dmg 6 12 .crit 3% .spd 1\n'
             'combat_skill: .id "smite" .level 0 .type "melee" .atk 85% .dmg 0% .crit 0% .launch 21 .target 12\n')
BASE_ART = 'combat_skill: .id "smite" .anim "attack_sword" .icon "one"\n'
BASE_UP = json.dumps({"trees": [{"id": "crusader.smite", "requirements": []}, {"id": "crusader.weapon", "requirements": []}]})
BASE_CAMP = json.dumps({"skills": [{"id": "zealous_speech", "hero_classes": ["crusader"]},
                                   {"id": "encourage", "hero_classes": ["crusader", "vestal"]},
                                   {"id": "first_aid", "hero_classes": []}]})


def test_plan_from_base_hero_renames_ids_only():
    texts = {"heroes/crusader/crusader.info.darkest": BASE_INFO,
             "heroes/crusader/crusader.art.darkest": BASE_ART,
             "upgrades/heroes/crusader.upgrades.json": BASE_UP,
             "raid/camping/default.camping_skills.json": BASE_CAMP}
    p = ht.plan("fcrusader_x", base_id="crusader", base_texts=texts)
    by = {f.path: f for f in p.files}
    info = by["heroes/fcrusader_x/fcrusader_x.info.darkest"]
    assert info.origin == "base:crusader" and '"fcrusader_x_weapon_0"' in info.content and '"smite"' in info.content
    up = json.loads(by["upgrades/heroes/fcrusader_x.upgrades.json"].content)
    assert [t["id"] for t in up["trees"]] == ["fcrusader_x.smite", "fcrusader_x.weapon"]
    camp = json.loads(by["raid/camping/fcrusader_x.camping_skills.json"].content)
    # own skill renamed, shared skill kept with the new class (Fire's Edge pattern), unrelated skill dropped
    assert [s["id"] for s in camp["skills"]] == ["fcrusader_x_zealous_speech", "encourage"]
    assert all(s["hero_classes"] == ["fcrusader_x"] for s in camp["skills"])
    report = ht.check("fcrusader_x", {k: v.content for k, v in by.items()})
    assert "foreign_tree_id" not in _codes(report["findings"])


def test_derived_hero_gets_its_own_index():
    texts = {"heroes/crusader/crusader.info.darkest": BASE_INFO + "id_index: .index 0\n",
             "heroes/crusader/crusader.art.darkest": BASE_ART, "upgrades/heroes/crusader.upgrades.json": BASE_UP}
    info = next(f for f in ht.plan("tinker", base_id="crusader", base_texts=texts).files if f.path.endswith("info.darkest"))
    assert f"id_index: .index {ht.id_index('tinker')}\n" in info.content and ht.id_index("tinker") >= 4000


def test_rename_respects_identifier_boundaries():
    assert ht._rename("fcrusader crusader_a crusader.x crusaders", "crusader", "zz") == "fcrusader zz_a zz.x crusaders"


def test_base_errors_and_fallback():
    assert "unknown_base" in _codes(ht.plan("tinker", base_id="falconer").findings)
    p = ht.plan("tinker", base_id="crusader", base_texts={})
    assert p.ok and "base_incomplete" in _codes(p.findings)
    assert ht.base_hero_paths("vestal")[0] == "heroes/vestal/vestal.info.darkest"


def test_check_flags_risky_mod_layout():
    files = {
        "heroes/hawk/hawk.info.darkest": 'combat_skill: .id "peck" .level 0\ncombat_skill: .id "dive" .level 0\n',
        "heroes/hawk/hawk.art.darkest": 'combat_skill: .id "peck" .anim "a"\n',
        "upgrades/heroes/hawk.upgrades.json": json.dumps({"trees": [{"id": "crusader.peck"}]}),
        "shared/trait/trait_library.json": "{}",
        "Shared/Buffs/hawk.buffs.json": "{not json",
        "heroes/crusader/crusader.art.darkest": "x: .a 1\n",
    }
    original = {"heroes/crusader/crusader.art.darkest": hashlib.sha256(b"x: .a 1\n").hexdigest()}
    report = ht.check("hawk", files, original_hashes=original)
    codes = _codes(report["findings"])
    assert {"shared_overwrite", "skill_without_art", "foreign_tree_id", "parse_error",
            "identical_copy", "missing_required", "mode_upgrades_missing"} <= codes
    assert report["exclude"] == ["heroes/crusader/crusader.art.darkest"]
    json.dumps(report, ensure_ascii=False)


def test_write_is_guarded(tmp_path):
    p = ht.plan("tinker")
    game = tmp_path / "game"
    (game / "mods").mkdir(parents=True)
    with pytest.raises(ht.WriteRefused) as e:
        ht.write(p, game / "mods" / "tinker", protected_roots=[game])
    assert e.value.reason == "protected_overlap"
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "keep.txt").write_text("x")
    with pytest.raises(ht.WriteRefused) as e:
        ht.write(p, busy)
    assert e.value.reason == "destination_not_empty"
    with pytest.raises(ht.WriteRefused):
        ht.write(ht.plan("crusader"), tmp_path / "bad")
    out = tmp_path / "workspace" / "tinker"
    eff = next(f for f in p.files if f.path.endswith(".effects.darkest"))
    result = ht.write(p, out, protected_roots=[game],
                      original_hashes={eff.path: hashlib.sha256(eff.content.encode()).hexdigest()})
    assert eff.path in result["skipped_identical"] and not (out / eff.path).exists()
    assert (out / "heroes/tinker/tinker.info.darkest").is_file()
    assert (out / ht.CHECKLIST_NAME).read_text(encoding="utf-8").startswith("# 영웅 제작 체크리스트")
    assert "heroes/tinker/anim/tinker.sprite.combat.skel" in result["resources_to_supply"]
    assert not (out / "heroes/tinker/anim").exists()


def test_commands_are_registered_once(tmp_path):
    from dd_viewer.backend.services.modding import hero_template_io as hio
    assert set(hio.COMMANDS) == {"mod.hero_template.catalog", "mod.hero_template.check_id", "mod.hero_template.plan",
                                 "mod.hero_template.check", "mod.hero_template.write"}
    assert hio.COMMANDS["mod.hero_template.write"]["access"] == "approved_write"
    assert all(v["access"] == "read" for k, v in hio.COMMANDS.items() if k != "mod.hero_template.write")
    svc = hio.HeroTemplateService()
    out = hio.COMMANDS["mod.hero_template.plan"]["handler"](svc, hero_id="tinker")
    assert out["ok"] and json.dumps(out, ensure_ascii=False)
    made = hio.COMMANDS["mod.hero_template.write"]["handler"](svc, hero_id="tinker", output=str(tmp_path / "o"))
    assert made["refused"] is None and json.dumps(made, ensure_ascii=False)
    report = hio.COMMANDS["mod.hero_template.check"]["handler"](svc, hero_id="tinker", folder=str(tmp_path / "o"))
    assert not [f for f in report["findings"] if f["level"] == "error"]
    again = svc.write(hero_id="tinker", output=str(tmp_path / "o"))
    assert again["refused"] == "destination_not_empty"


def test_game_folder_and_steam_library_are_protected(tmp_path):
    from dd_viewer.backend.services.modding import hero_template_io as hio
    game = tmp_path / "steamapps" / "common" / "DarkestDungeon"
    (game / "mods").mkdir(parents=True)
    svc = hio.HeroTemplateService()
    assert svc.write(hero_id="tinker", output=str(game / "mods" / "x"), game=str(game))["refused"] == "protected_overlap"
    ws = tmp_path / "steamapps" / "workshop" / "content" / "262060" / "new"
    assert svc.write(hero_id="tinker", output=str(ws), game=str(game))["refused"] == "protected_overlap"


def test_camping_skill_id_reuse():
    text = json.dumps({"skills": [{"id": "encourage", "hero_classes": ["hawk"]}, {"id": "hawk_rest", "hero_classes": ["hawk"]}]})
    files = {"raid/camping/hawk.camping_skills.json": text}
    codes = [f["code"] for f in ht.check("hawk", files)["findings"]]
    assert codes.count("camping_id_unprefixed") == 1
    report = ht.check("hawk", files, original_camping_ids=["encourage", "first_aid"])
    hits = [f for f in report["findings"] if f["code"] == "camping_shared_skill"]
    assert len(hits) == 1 and "encourage" in hits[0]["message"] and hits[0]["level"] == "info"


def test_skeleton_follows_observed_hero_mod_shape():
    p = ht.plan("tinker")
    by = {f.path: f.content for f in p.files}
    up = json.loads(by["upgrades/heroes/tinker.upgrades.json"])
    weapon = up["trees"][0]
    assert weapon["is_instanced"] and weapon["tags"] == ["weapon", "first_level_not_upgrade"]
    assert weapon["requirements"][1]["prerequisite_requirements"][0] == {"tree_id": "tinker.weapon", "requirement_code": "0"}
    assert "deaths_door: .buffs deathsdoorACCDebuff" in by["heroes/tinker/tinker.info.darkest"]
    assert 'weapon: .name "tinker_weapon_0" .icon "eqp_weapon_0.png"' in by["heroes/tinker/tinker.art.darkest"]
    assert "configuration" in json.loads(by["raid/camping/tinker.camping_skills.json"])
    assert any(f.path == "heroes/tinker/tinker_A/anim/tinker.sprite.sk1.png" for f in p.files)


def test_check_tolerates_continuation_lines_and_mixed_case_ids():
    info = 'combat_skill: .id "a" .level 0\ndeaths_door: .buffs x\n//note\n.enter_effects "e1"\n'
    art = 'combat_skill: .id "a" .anim "sk1"\n'
    report = ht.check("Hawk", {"heroes/Hawk/Hawk.info.darkest": info, "heroes/Hawk/Hawk.art.darkest": art,
                               "upgrades/heroes/Hawk.upgrades.json": json.dumps({"trees": [{"id": "Hawk.a"}]}),
                               "heroes/Hawk/x.info.darkest": 'combat_skill: .effect "e".other "f"\n'})
    codes = _codes(report["findings"])
    assert "mixed_case_id" in codes and "foreign_tree_id" not in codes
    assert "syntax_warning" not in codes and "attached_field" in codes
    assert report["components"][0]["present"]


def test_patch_only_and_unread_trait_name():
    report = ht.check("hawk", {"heroes/hawk/hawk.info.darkest": 'combat_skill: .id "a"\n',
                               "shared/trait/hawk.trait_library.override.json": '{"traits": []}'})
    codes = _codes(report["findings"])
    assert {"info_only_patch", "unread_name"} <= codes


def test_borrowed_art_is_renamed_and_never_overwrites(tmp_path):
    base = {
        "heroes/crusader/crusader.info.darkest": b"x",
        "heroes/crusader/anim/crusader.sprite.idle.atlas": b"\ncrusader.sprite.idle.png\nsize: 2,2\n",
        "heroes/crusader/anim/crusader.sprite.idle.skel": b"\x00\x01",
        "heroes/crusader/crusader_A/anim/crusader.sprite.idle.png": b"png",
        "heroes/fcrusader/x.png": b"no",
    }
    base["raid/camping/skill_icons/camp_skill_stand_tall.png"] = b"icon"
    mapping = ht.borrow_map("crusader", "testknight", base, ["stand_tall", "zealous_vigil"])
    dsts = {d for _, d, _ in mapping}
    assert dsts == {"raid/camping/skill_icons/camp_skill_testknight_stand_tall.png","heroes/testknight/anim/testknight.sprite.idle.atlas",
                    "heroes/testknight/anim/testknight.sprite.idle.skel",
                    "heroes/testknight/testknight_A/anim/testknight.sprite.idle.png"}
    p = ht.plan("testknight", components=["info", "art", "anim"])
    out = tmp_path / "out"
    res = ht.write(p, out, borrowed=mapping, read_base=base.__getitem__, base_id="crusader")
    atlas = (out / "heroes/testknight/anim/testknight.sprite.idle.atlas").read_text()
    assert "testknight.sprite.idle.png" in atlas and "crusader" not in atlas
    assert (out / "heroes/testknight/anim/testknight.sprite.idle.skel").read_bytes() == b"\x00\x01"
    assert set(res["borrowed_art"]) == dsts
    assert "heroes/testknight/anim/testknight.sprite.idle.skel" not in res["resources_to_supply"]
    with pytest.raises(ht.WriteRefused):
        ht.write(p, out, borrowed=mapping, read_base=base.__getitem__, base_id="crusader")
    with pytest.raises(ht.WriteRefused):
        ht.write(p, tmp_path / "o2", borrowed=[("a", "../evil", False)], read_base=lambda r: b"",
                 base_id="crusader")


def test_base_sound_events_and_bloodmoon_dlc_path():
    art = 'combat_skill: .id "smite" .anim "attack_sword"\nact_out_display: .attack_friendly_anim "attack_sword" .attack_friendly_sfx "/char/ally/crusader_smite"\n'
    bm = "dlc/580100_crimson_court/features/crimson_court/modes/bloodmoon/upgrades/heroes/crusader.upgrades.json"
    assert bm in ht.base_hero_paths("crusader")
    texts = {"heroes/crusader/crusader.info.darkest": BASE_INFO, "heroes/crusader/crusader.art.darkest": art,
             "upgrades/heroes/crusader.upgrades.json": BASE_UP, bm: BASE_UP}
    keys = ["info", "art", "anim", "upgrades", "mode_upgrades"]
    by = {f.path: f for f in ht.plan("tk", base_id="crusader", base_texts=texts, components=keys).files}
    assert '"/char/ally/crusader_smite"' in by["heroes/tk/tk.art.darkest"].content  # no own bank yet
    assert by["modes/bloodmoon/upgrades/heroes/tk.upgrades.json"].origin == "base:crusader"
    assert "heroes/tk/anim/tk.sprite.attack_sword.skel" in by  # anim list follows the art file
    by = {f.path: f for f in ht.plan("tk", base_id="crusader", base_texts=texts, components=keys + ["audio"]).files}
    assert '"/char/ally/tk_smite"' in by["heroes/tk/tk.art.darkest"].content


def test_camping_icon_paths_follow_derived_ids():
    texts = {"raid/camping/default.camping_skills.json": BASE_CAMP}
    assert ht.base_own_camping_ids(BASE_CAMP, "crusader") == ["zealous_speech"]
    paths = {f.path for f in ht.plan("tk", base_id="crusader", base_texts=texts).files}
    assert "raid/camping/skill_icons/camp_skill_tk_zealous_speech.png" in paths
    assert not any("<" in p for p in paths)


BASE_LOC = """<?xml version="1.0" encoding="UTF-8"?>
<root>
  <language id="english">
    <entry id="hero_class_name_crusader"><![CDATA[Crusader]]></entry>
    <entry id="combat_skill_name_crusader_smite"><![CDATA[Smite]]></entry>
    <entry id="crusader_weapon_0"><![CDATA[Longsword]]></entry>
    <entry id="camping_skill_name_zealous_speech"><![CDATA[Zealous Speech]]></entry>
    <entry id="camping_skill_name_encourage"><![CDATA[Encourage]]></entry>
    <entry id="crusader+str_bark_hobby"><![CDATA[bark]]></entry>
    <entry id="hero_class_name_vestal"><![CDATA[Vestal]]></entry>
  </language>
  <language id="koreana">
    <entry id="hero_class_name_crusader"><![CDATA[성전사]]></entry>
    <entry id="combat_skill_name_crusader_smite"><![CDATA[강타]]></entry>
  </language>
</root>
"""


def test_loc_keys_follow_game_names_and_loc2_is_written(tmp_path):
    p = ht.plan("tk", components=["info", "upgrades", "loc"])
    xml = next(f.content for f in p.files if f.component == "loc")
    for key in ("hero_class_name_tk", "combat_skill_name_tk_move", "tk_weapon_0", "tk_armour_4",
                "upgrade_tree_name_tk.weapon"):
        assert f'id="{key}"' in xml, key
    assert "str_inventory_title_" not in xml
    res = ht.write(p, tmp_path / "o")
    assert {"localization/tk_english.loc2", "localization/tk_koreana.loc2"} <= set(res["written"])
    from dd_viewer.backend.localization.loc2 import key_hash, read_loc2
    stored = read_loc2((tmp_path / "o/localization/tk_koreana.loc2").read_bytes())
    assert key_hash("hero_class_name_tk") in stored


def test_loc_from_base_copies_own_strings_only():
    texts = {"heroes/crusader/crusader.info.darkest": BASE_INFO, "heroes/crusader/crusader.art.darkest": BASE_ART,
             "raid/camping/default.camping_skills.json": BASE_CAMP, ht.BASE_LOC: BASE_LOC}
    assert ht.BASE_LOC in ht.base_hero_paths("crusader")
    p = ht.plan("tk", display_name="Test Knight", base_id="crusader", base_texts=texts,
                components=["info", "art", "camping", "loc"])
    loc = next(f for f in p.files if f.component == "loc")
    assert loc.origin == "base:crusader"
    import xml.etree.ElementTree as ET
    rows = ET.fromstring(loc.content.encode("utf-8"))
    text = loc.content
    assert 'id="combat_skill_name_tk_smite"><![CDATA[Smite]' in text and "강타" in text
    assert 'id="tk_weapon_0"' in text and 'id="camping_skill_name_tk_zealous_speech"' in text
    assert "hero_class_name_tk\"><![CDATA[Test Knight]" in text and "성전사" not in text
    assert "encourage" not in text and "+str_" not in text and "vestal" not in text
    assert rows is not None

"""Black Reliquary while making a mod: the check, the missing list and the supplement mod. Synthetic data only."""
from datetime import datetime, timezone
import json
from types import SimpleNamespace

import pytest

from dd_viewer.backend.localization.loc2 import read_loc2
from dd_viewer.backend.services.modding import br_compat as co
from tests.unit.test_br_convert import ABBEY, DD1, LIBRARY, MOD, RELIQUARY_GAME, j
from tests.unit.test_mod_builder import put, snapshot

ALTAR = (",9,Skull Altar\n,,ID STRING,,RESULT TYPES,WEIGHT,%,RESULT 1,W,%,RESULT 2\n,,skull_altar,,Nothing,1\n"
         ",,,,Quirk,1,5%,kleptomaniac,1,,negative\n,,,,Loot,1,5%,ALTAR&A,1\n,,,,Effect,1,5%,Altar Curse,1\n")
MONSTER = ('display: .size 1\nskill: .id "claw" .effect "Known" .effect "Rot 1"\n    .launch 1234\nloot: .code "HAGLOOT" .count 1\n'
           'monster_brain: .id "hag_brain"\n')
ORIGINAL = {
    **DD1,
    "shared/quirk/quirk_library.json": j({"quirks": [
        {"id": "kleptomaniac", "random_chance": 1, "is_positive": False, "is_disease": False, "buffs": ["klepto_buff", "shared_buff"],
         "incompatible_quirks": ["brave", "gloomy"]},
        {"id": "gloomy", "random_chance": 1, "is_positive": False, "buffs": []}, {"id": "brave", "random_chance": 1, "buffs": []},
        {"id": "tetanus", "random_chance": 1, "is_disease": True, "buffs": []}]}),
    "shared/buffs/base.buffs.json": j({"buffs": [{"id": "klepto_buff", "amount": 1}, {"id": "shared_buff", "amount": 2}, {"id": "rot_buff", "amount": 3}]}),
    "effects/base.effects.darkest": 'effect: .name "Rot 1" .target "target"\n    .buff_ids rot_buff .disease tetanus\n'
                                    'effect: .name "Known" .target "target"\neffect: .name "Altar Curse" .target "performer"\neffect: .name "Unused" .target "target"\n',
    "loot/base.loot.json": j({"loot_tables": [
        {"id": "HAGLOOT", "difficulty": 1, "entries": [{"type": "table", "chances": 1, "data": {"table_id": "ALTAR"}}]},
        {"id": "HAGLOOT", "difficulty": 3, "entries": [{"type": "item", "data": {"type": "trinket", "id": "old_ring"}}]},
        {"id": "ALTAR", "entries": [{"type": "item", "data": {"type": "gold", "amount": 5}}]}, {"id": "A", "entries": []}]}),
    "curios/curio_type_library.csv": "Curios,,\n" + LIBRARY + ALTAR,
    "curios/curio_props.csv": "Curio Prop Name,Sprite Reference,Curio Type\nold_altar,altar_art,skull_altar\n",
    "props/crypts/curios/altar_art/altar_art.png": b"altar",
    "raid/ai/base.monster_brains.json": j({"monster_brains": [{"id": "hag_brain", "desires": []}, {"id": "other", "desires": []}]}),
    "trinkets/base.entries.trinkets.json": j({"entries": [{"id": "old_ring"}]}),
    "monsters/hag/hag_A/hag_A.info.darkest": MONSTER,
    "dlc/580100_crimson_court/features/crimson_court/monsters/fly/fly_A/fly_A.info.darkest": "display: .size 1\n",
    "dlc/580100_crimson_court/features/crimson_court/monsters/fly/fly.skel": b"skeleton" * 90,
    "dlc/580100_crimson_court/features/crimson_court/monsters/fly/fly_A/fly_A.art.darkest": "art",
    "localization/a.string_table.xml": '<root><language id="english"><entry id="str_quirk_name_kleptomaniac"><![CDATA[Kleptomaniac]]></entry>'
        '<entry id="str_quirk_name_gloomy"><![CDATA[Gloomy]]></entry><entry id="str_monstername_hag_A"><![CDATA[Hag]]></entry>'
        '<entry id="str_curio_content_skull_altar_nothing"><![CDATA[Bones]]></entry></language>'
        '<language id="koreana"><entry id="str_quirk_name_kleptomaniac"><![CDATA[도벽]]></entry></language></root>',
}
BR = {**RELIQUARY_GAME,
      "shared/buffs/BR.buffs.json": j({"buffs": [{"id": "shared_buff", "amount": 9}]}),
      "effects/BR.effects.darkest": 'effect: .name "Known" .target "target"\n', "loot/BR.loot.json": j({"loot_tables": [{"id": "A", "entries": []}]}),
      "curios/BR2_curio_type_library.csv": ",3,Urn\n,,ID STRING,,RESULT TYPES,WEIGHT,%,RESULT 1,W\n,,urn,,Nothing,1\n,,,,Quirk,,,,,\n",
      "curios/BR_curio_props.csv": "Curio Prop Name,Sprite Reference,Curio Type\nurn1,urn,urn\n"}
CLOCK = lambda: datetime(2026, 12, 24, 1, 2, 3, tzinfo=timezone.utc)  # noqa: E731


@pytest.fixture
def world(tmp_path):
    common = tmp_path / "steamapps" / "common"
    w = SimpleNamespace(br=put(common / "Black Reliquary", BR), dd1=put(common / "DarkestDungeon", ORIGINAL), app=tmp_path / "app", tmp=tmp_path)
    w.app.mkdir()
    w.service = co.BrCompatService(w.app)
    w.games = {"br": str(w.br), "dd1": str(w.dd1)}
    before = [snapshot(p) for p in (w.br, w.dd1)]
    yield w
    assert [snapshot(p) for p in (w.br, w.dd1)] == before


def look(w, files, **games):
    answer = w.service.check({"files": files}, **{**w.games, **games})
    assert answer["refused"] is None, answer
    return answer["report"]


def make(w, picks, **options):
    answer = w.service.supplement_plan(picks, **w.games, **options)
    assert answer["refused"] is None, answer
    done = w.service.supplement_write(picks, answer["plan"]["digest"], accepted=True, clock=CLOCK, **w.games, **options)
    assert done["refused"] is None, done
    out = w.app / "exports" / "20261224-010203_br_supplement"
    assert str(out.resolve()) == done["folder"]
    return answer["plan"], done["names"], snapshot(out)


def test_a_mod_with_only_shared_things_fits(world):
    assert look(world, {"curios/x_curio_props.csv": "Curio Prop Name,Sprite Reference,Curio Type\nx,x,vase\n"})["fits"]
    new = look(world, {"monsters/newt/newt_A/newt_A.info.darkest": 'skill: .effect "Known" "my own"\n'})
    assert new["fits"]                                  # pictures of a new monster are the author's, an unknown name may be theirs


def test_the_check_names_what_is_missing_and_what_to_use(world):
    report = look(world, {**{k: v for k, v in MOD.items() if k != "project.xml"},
                          "monsters/newt/newt_A/newt_A.info.darkest": 'skill: .effect "Rot 1"\nloot: .code "HAGLOOT" .count 1\n'})
    rows = {(r["kind"], r["id"]): r for r in report["references"]}
    klepto = rows["quirk", "kleptomaniac"]
    assert (klepto["to"], klepto["by"], klepto["supplement"]) == ("thieving_habits", "table", True)
    assert rows["curio_type", "skull_altar"]["supplement"] and not rows["curio_type", "nowhere"]["supplement"]
    assert rows["effect", "Rot 1"]["by"] == "unchecked" and ("loot_table", "HAGLOOT") in rows and ("effect", "Known") not in rows
    assert ABBEY in report["overlap"] and report["programs"] == ["rats.dll"] and report["art"] == ["hag_A"] and not report["fits"]


def test_the_check_without_the_original_and_from_other_places(world, tmp_path):
    report = look(world, {"loot/x.loot.json": MOD["loot/x.loot.json"]}, dd1=None)
    assert [r["id"] for r in report["references"]] == ["signet"] and not report["dd1"]
    mod = put(tmp_path / "m", MOD)
    assert world.service.check({"folder": str(mod)}, **world.games)["report"]["programs"] == ["rats.dll"]
    assert world.service.check({"saved": "x"}, **world.games)["refused"] == "saved_missing"
    assert world.service.check({"files": {}}, br=None)["refused"] == "no_reliquary"
    assert world.service.check({"files": {}}, br=str(world.dd1))["refused"] == "not_reliquary"


def test_the_setting_is_kept(world):
    assert not world.service.enabled()
    world.service.set_enabled(True)
    assert co.BrCompatService(world.app).enabled()
    world.service.set_enabled(False)
    assert not co.BrCompatService(world.app).enabled()


def test_the_missing_list_and_the_trial_set(world):
    answer = world.service.missing(**world.games)
    rows = {(r["kind"], r["id"]): r["makes"] for r in answer["rows"]}
    assert rows["quirk", "kleptomaniac"] and rows["disease", "tetanus"] and rows["curio", "old_altar"] and rows["monster", "fly_A"]
    assert rows["trinket", "old_ring"] is False
    assert ("quirk", "brave") not in rows
    assert answer["test"] == ["curio_type skull_altar", "quirk kleptomaniac", "monster hag_B"]
    assert world.service.missing(br=str(world.br))["refused"] == "no_dd1"


def test_the_supplement_brings_what_an_entry_needs_and_nothing_reliquary_has(world):
    plan, [name], files = make(world, ["quirk kleptomaniac", "curio old_altar", "monster hag_A"])
    data = {p.split("/", 1)[1]: raw for p, raw in files.items() if p.startswith(name + "/")}
    quirks = {q["id"]: q for q in json.loads(data["shared/quirk/ddsupp.quirk_library.json"])["quirks"]}
    assert set(quirks) == {"kleptomaniac", "tetanus"} and all(q["random_chance"] == 0 for q in quirks.values())
    assert quirks["kleptomaniac"]["incompatible_quirks"] == ["brave"]
    assert [b["id"] for b in json.loads(data["shared/buffs/ddsupp.buffs.json"])["buffs"]] == ["klepto_buff", "rot_buff"]
    effects = data["effects/ddsupp.effects.darkest"].decode()
    assert "Rot 1" in effects and ".buff_ids rot_buff" in effects and "Altar Curse" in effects and "Known" not in effects and "Unused" not in effects
    tables = json.loads(data["loot/ddsupp.loot.json"])["loot_tables"]
    assert [t["id"] for t in tables] == ["HAGLOOT", "HAGLOOT", "ALTAR"] and "old_ring" not in json.dumps(tables)
    library = data["curios/ddsupp_curio_type_library.csv"].decode()
    assert library.startswith("Curios,,\r\n,9,Skull Altar") and "bones" not in library
    assert data["curios/ddsupp_curio_props.csv"].decode().splitlines()[1] == "old_altar,altar_art,skull_altar"
    assert data["props/crypts/curios/altar_art/altar_art.png"] == b"altar"
    assert [b["id"] for b in json.loads(data["raid/ai/ddsupp.monster_brains.json"])["monster_brains"]] == ["hag_brain"]
    assert data["monsters/hag/hag_A/hag_A.info.darkest"].decode() == MONSTER and data["monsters/hag/hag.skel"] == b"s"
    assert not [p for p in data if "hag_B" in p]
    texts = data["localization/ddsupp.string_table.xml"].decode()
    assert "도벽" in texts and "Hag" in texts and "Bones" in texts and "Gloomy" not in texts
    assert read_loc2(data["localization/ddsupp_koreana.loc2"])
    assert not {p.lower() for p in data} & {p.lower() for p in BR} and b"dont_submit" in data["project.xml"]
    assert {"kind": "disease", "id": "tetanus", "needed": True} in plan["made"] and {f["code"] for f in plan["findings"]} == {"not_random", "trinkets_dropped"}


def test_the_supplement_answers_the_check(world, tmp_path):
    from dd_viewer.backend.services.modding import mod_check as mc
    make(world, ["quirk kleptomaniac", "curio_type skull_altar"])
    out = world.app / "exports" / "20261224-010203_br_supplement" / "DD1_Supplement"
    mod = co.Draft({"curios/r_curio_props.csv": "Curio Prop Name,Sprite Reference,Curio Type\naltar,altar,skull_altar\n".encode()})
    br = co.bc._open(world.service.reader, str(world.br), co.SourceType.BASE_GAME)

    def problems(*mods):
        run = mc._Run(list(mods), br, lambda: False, {})
        run.wrong_game()
        return run.findings()
    assert problems(mod) and not problems(mod, co.bc.open_mod(world.service.reader, str(out)))


def test_the_trial_has_a_second_mod_that_calls_the_missing_ids(world):
    picks = world.service.missing(**world.games)["test"] + ["monster fly_A"]
    plan, names, files = make(world, picks, test=True)
    assert names == ["DD1_Supplement_Test", "DD1_Supplement_Caller"]
    assert files["DD1_Supplement_Caller/curios/ddprobe_curio_props.csv"].decode().splitlines()[1] == "ddprobe_0,urn,skull_altar"
    library = files["DD1_Supplement_Caller/curios/ddprobe_curio_type_library.csv"].decode()
    assert "kleptomaniac" in library and "urn" not in library and "ddprobe_1" in library
    # Black Reliquary's own quirk lines are empty, as in the real game: the caller fills one in.
    assert ",,,,Quirk,1,100%,kleptomaniac,1,100%" in library
    assert [f["paths"] for f in plan["findings"] if f["code"] == "not_called"] == [["monster hag_B", "monster fly_A"]]
    guide = files["README_검은성물.txt"].decode("utf-8-sig")
    assert "맨 아래" in guide and "시험 순서" in guide and "공유하거나" in guide
    assert "still_missing" not in {f["code"] for f in plan["findings"]}
    assert "DD1_Supplement_Test/monsters/fly/fly_A/fly_A.info.darkest" in files and "DD1_Supplement_Test/monsters/fly/fly.skel" in files
    assert json.loads(files["manifest.json"])["confirmed_in_game"] is False


def test_refusals_write_nothing(world):
    s, g = world.service, world.games
    assert s.supplement_plan(["quirk brave"], **g)["plan"]["ok"] is False        # Black Reliquary has it
    assert s.supplement_plan(["trinket old_ring"], **g)["refused"] == "bad_choice"
    digest = s.supplement_plan(["quirk kleptomaniac"], **g)["plan"]["digest"]
    write = lambda *a, **k: s.supplement_write(*a, **{**g, **k})["refused"]  # noqa: E731
    assert write(["quirk kleptomaniac"], digest) == "not_confirmed"
    assert write(["quirk kleptomaniac"], "x", accepted=True) == "changed_since_preview"
    assert write(["quirk brave"], digest, accepted=True) == "has_errors"
    assert write(["quirk kleptomaniac"], digest, accepted=True, destination=str(world.br)) in ("source_or_program_folder", "steam_library")
    assert not (world.app / "exports").exists()


def test_an_install_with_mode_monsters_and_add_ons(world):
    """Seen in a real install: a monster under modes/, an add-on DLC folder and a tool's folder."""
    court = "dlc/580100_crimson_court/features/crimson_court"
    dd1 = put(world.tmp / "installed" / "DarkestDungeon", {
        **ORIGINAL,
        f"{court}/modes/bloodmoon/monsters/sapper/sapper_D/sapper_D.info.darkest": "display: .size 1\n",
        "dlc/000000_fan_hero/shared/quirk/fan.quirk_library.json": j({"quirks": [{"id": "fan_quirk"}]}),
        "ddmodloader/x/shared/quirk/tool.quirk_library.json": j({"quirks": [{"id": "tool_quirk"}]})})
    answer = world.service.missing(br=str(world.br), dd1=str(dd1))
    names = {r["id"] for r in answer["rows"]}
    assert answer["refused"] is None and answer["test"][-1] == "monster hag_B"
    assert {"hag_A", "fly_A", "kleptomaniac"} <= names and not names & {"sapper_D", "fan_quirk", "tool_quirk"}


def test_monsters_linked_by_folder_come_along(world):
    """life_link and companion name a monsters/ folder, not an ID (seen in the real files)."""
    links = {f"monsters/reed/reed_{t}/reed_{t}.info.darkest": 'life_link: .base_class "croc"\ncompanion: .monster_class rat\n' for t in "AB"}
    dd1 = put(world.tmp / "installed" / "DarkestDungeon", {
        **ORIGINAL, **links, "monsters/croc/croc_A/croc_A.info.darkest": "display: .size 1\n", "monsters/croc/croc_B/croc_B.info.darkest": "display: .size 1\n",
        "monsters/rat/rat_D/rat_D.info.darkest": "captor_empty: .captor_full_monster_class rat_full_D\n",
        "monsters/rat_full/rat_full_D/rat_full_D.info.darkest": "display: .size 1\n"})
    plan = world.service.supplement_plan(["monster reed_B"], br=str(world.br), dd1=str(dd1))["plan"]
    assert {r["id"] for r in plan["made"]} == {"reed_B", "croc_B", "rat_D", "rat_full_D"}


def test_the_games_built_in_curio_types_are_not_missing(world):
    rows = "Curio Prop Name,Sprite Reference,Curio Type\ncrates,crates,quest_gather\nward,ward,quest_activate_with\n"
    assert look(world, {"curios/x_curio_props.csv": rows})["fits"]


def test_what_a_kept_effect_needs_comes_along_and_corpses_need_no_pictures(world):
    """Black Reliquary still has the effect "Rabies" without its disease; the original's corpses have no .skel (seen in the real files)."""
    br = put(world.tmp / "other" / "Black Reliquary", {**BR, "effects/kept.effects.darkest": 'effect: .name "Bite" .disease tetanus .riposte_effect "Bite"\n'})
    dd1 = put(world.tmp / "installed" / "DarkestDungeon", {
        **ORIGINAL, "monsters/dog/dog_A/dog_A.info.darkest": 'skill: .effect "Bite"\ndeath_class: .monster_class_id body_A\n',
        "monsters/dog/dog_A/dog_A.art.darkest": "art", "monsters/dog/dog.skel": b"s",
        "monsters/body/body_A/body_A.info.darkest": "display: .size 1\n", "monsters/body/body_A/body_A.art.darkest": "art"})
    plan = world.service.supplement_plan(["monster dog_A"], br=str(br), dd1=str(dd1))["plan"]
    assert {r["id"] for r in plan["made"]} == {"dog_A", "body_A", "tetanus"}
    assert {f["code"] for f in plan["findings"]} == {"not_random"}

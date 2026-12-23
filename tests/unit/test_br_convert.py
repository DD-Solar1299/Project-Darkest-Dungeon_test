"""Black Reliquary conversion: repaired references, joined files, the written copy and refusals. Synthetic data only."""
from datetime import datetime, timezone
import json
from types import SimpleNamespace

import pytest

from dd_viewer.backend.services.modding import br_convert as bc
from tests.unit.test_mod_builder import put, snapshot
from tests.unit.test_mod_check_dll_br import RELIQUARY, TYPES, goal
from tests.unit.test_mod_manager import project

ABBEY = "campaign/town/buildings/abbey/abbey.building.json"
PLOTS = "campaign/quest/x.quest.plot_quests.json"
GENERATION = "campaign/quest/quest.generation.json"
NOW = datetime(2026, 12, 23, 1, 2, 3, tzinfo=timezone.utc)
CLOCK = lambda: NOW  # noqa: E731


def j(value):
    return json.dumps(value)


def quest(name, goals, after=""):
    return {"id": name, "plot_quest_dependency": after, "quest": {"goal_ids": goals}}


DD1 = {
    "_windows/Darkest.exe": b"MZ", "heroes/crusader/crusader.info.darkest": "x",
    ABBEY: j({"id": "abbey", "cost": 1, "slots": 3}),
    "fx/same.png": b"old", "shared/rules.json": j({"a": 1}),
    "shared/quirk/quirk_library.json": j({"quirks": [{"id": "lucky", "is_positive": True}, {"id": "gloomy", "is_positive": False}]}),
    "monsters/hag/hag.skel": b"s", "monsters/hag/hag_A/hag_A.info.darkest": "x", "monsters/hag/hag_A/hag_A.art.darkest": "art",
    "monsters/hag/hag_B/hag_B.info.darkest": "x", "monsters/hag/hag_B/hag_B.art.darkest": "art b", "monsters/hag/anim/hag.png": b"p",
}
RELIQUARY_GAME = {
    **RELIQUARY, "_windows/Darkest.exe": b"MZ",
    ABBEY: j({"id": "abbey", "cost": 5, "slots": 3, "new": True}), "fx/same.png": b"other game", "shared/rules.json": j({"a": 1}),
    "curios/BR_curio_type_library.csv": ",1,Vase\n,,ID STRING,,RESULT TYPES\n,,vase,,Nothing\n,2,Altar\n,,ID STRING,,RESULT TYPES\n,,crude_altar,,Nothing\n",
    "shared/quirk/BR_quirks.quirk_library.json": j({"quirks": [{"id": "brave"}, {"id": "thieving_habits"}, {"id": "rabies_h", "is_disease": True}]}),
}
LIBRARY = (",1,Bones\n,,ID STRING,,RESULT TYPES,WEIGHT,%,RESULT 1,W,%,RESULT 2\n,,bones,,Nothing\n"
           ",,,,Quirk,1,5%,kleptomaniac,1,,brave\n,,,,Quirk,1,5%,lucky,1,,gloomy\n,,,,Disease,1,5%,rabies,1,,tetanus\n")
MOD = {
    "project.xml": project("Rats &amp; Co"), "modfiles.txt": "x", "rats.dll": b"MZ", "readme.zip": b"z",
    ABBEY: j({"id": "abbey", "cost": 2, "slots": 4}), "fx/same.png": b"mod picture", "shared/rules.json": j({"a": 7}),
    "curios/r_curio_type_library.csv": LIBRARY,
    "curios/r_curio_props.csv": "Curio Prop Name;Sprite Reference;Curio Type\r\nheap;heap;bones\r\naltar;altar;skull_altar\r\nodd;odd;nowhere\r\n",
    "campaign/quest/x.quest.types.json": j({
        "goals": [goal("kill_a", monster_class_ids=["necromancer_A"]), goal("kill_b", monster_class_ids=["necromancer_A", "Ghoul_A"]),
                  goal("lone", monster_class_ids=["necromancer_A"])],
        "types": [{"id": "kill", "goal_lists": [{"dungeon": "crypts", "goals": [["kill_a"], ["kill_b"]]}, {"dungeon": "weald", "goals": [["lone"]]}]}]}),
    PLOTS: j({"plot_quests": [quest("one", ["kill_b"]), quest("two", ["kill_a"], "one"), quest("three", ["cache"], "two")]}),
    GENERATION: j({"dungeons": [{"dungeon": "weald", "generated_quest_table": [[{"type": "kill"}, {"type": "explore"}]]}]}),
    "loot/x.loot.json": j({"loot_tables": [{"id": "T", "entries": [{"type": "item", "data": {"type": "trinket", "id": "signet"}},
                                                                   {"type": "item", "data": {"type": "trinket", "id": "ring"}}]},
                                           {"id": "U", "entries": [{"type": "item", "data": {"type": "trinket", "id": "signet"}}]}]}),
    "dungeons/crypts/crypts.1.mash.darkest": "// list\nhall: .chance 1 .types ghoul_A hag_A\nhall: .chance 1 .types ghoul_A necromancer_A\n",
    "monsters/hag/hag_A/hag_A.info.darkest": "changed",
}


@pytest.fixture
def world(tmp_path):
    common = tmp_path / "steamapps" / "common"
    w = SimpleNamespace(mod=put(tmp_path / "123", MOD), br=put(common / "Black Reliquary", RELIQUARY_GAME),
                        dd1=put(common / "DarkestDungeon", DD1), app=tmp_path / "app")
    w.app.mkdir()
    w.service = bc.BrConvertService(w.app)
    w.games = {"br": str(w.br), "dd1": str(w.dd1)}
    before = [snapshot(p) for p in (w.mod, w.br, w.dd1)]
    yield w
    assert [snapshot(p) for p in (w.mod, w.br, w.dd1)] == before      # never written to


def make(w, **options):
    options = {**w.games, **options}
    answer = w.service.plan(str(w.mod), **options)
    assert answer["refused"] is None, answer
    done = w.service.write(str(w.mod), answer["plan"]["digest"], accepted=True, clock=CLOCK, **options)
    assert done["refused"] is None, done
    out = w.app / "exports" / done["folder"].replace("\\", "/").rsplit("/", 1)[-1]
    return answer["plan"], out, snapshot(out / done["name"])


def codes(plan):
    return {f["code"]: f for f in plan["findings"]}


def data(files, path):
    return json.loads(files[path])


def test_every_missing_reference_is_replaced_or_taken_out(world):
    plan, _, files = make(world)
    how = {(r["kind"], r["id"]): (r["to"], r["by"]) for r in plan["references"]}
    assert how == {("monster", "necromancer_A"): (None, "removed"), ("curio_type", "skull_altar"): ("crude_altar", "table"),
                   ("curio_type", "nowhere"): (None, "removed"), ("quirk", "kleptomaniac"): ("thieving_habits", "table"),
                   ("quirk", "lucky"): ("positive", "any"), ("quirk", "gloomy"): ("negative", "any"),
                   ("disease", "rabies"): ("rabies_h", "similar"), ("disease", "tetanus"): ("random", "any"),
                   ("trinket", "signet"): (None, "removed")}
    assert files["curios/r_curio_props.csv"].decode() == \
        "Curio Prop Name;Sprite Reference;Curio Type\r\nheap;heap;bones\r\naltar;altar;crude_altar\r\n"
    library = files["curios/r_curio_type_library.csv"].decode()
    assert ",thieving_habits,1,,brave" in library and ",positive,1,,negative" in library and ",rabies_h,1,,random" in library
    tables = data(files, "loot/x.loot.json")["loot_tables"]
    assert [e["data"].get("id") for e in tables[0]["entries"]] == ["ring"] and tables[1]["entries"][0]["type"] == "nothing"
    assert files["dungeons/crypts/crypts.1.mash.darkest"].decode() == "// list\nhall: .chance 1 .types ghoul_A hag_A\n"
    assert not {"still_missing", "unreadable_data"} & codes(plan).keys()


def test_quests_without_a_target_go_with_everything_that_points_to_them(world):
    plan, _, files = make(world)
    types = data(files, "campaign/quest/x.quest.types.json")
    assert [g["id"] for g in types["goals"]] == ["kill_b"] and types["goals"][0]["data"]["monster_class_ids"] == ["Ghoul_A"]
    assert types["types"] == [{"id": "kill", "goal_lists": [{"dungeon": "crypts", "goals": [["kill_b"]]}]}]
    plots = data(files, PLOTS)["plot_quests"]
    assert [(q["id"], q["plot_quest_dependency"]) for q in plots] == [("one", ""), ("three", "one")]
    assert data(files, GENERATION)["dungeons"][0]["generated_quest_table"] == [[{"type": "explore"}]]
    assert codes(plan)["goals_removed"]["count"] == 2 and codes(plan)["plots_removed"]["count"] == 1


def test_files_both_games_use_are_joined_and_pictures_stay(world):
    plan, _, files = make(world)
    # Only what the mod changed is added; where both changed a value Black Reliquary's stays.
    assert data(files, ABBEY) == {"id": "abbey", "cost": 5, "slots": 4, "new": True} and plan["merged"] == [ABBEY]
    assert codes(plan)["reliquary_value_kept"]["paths"] == [ABBEY + " · cost"]
    assert "fx/same.png" not in files and {"path": "fx/same.png", "why": "reliquary_kept"} in plan["left_out"]
    assert data(files, "shared/rules.json") == {"a": 7}               # Black Reliquary left it as it was
    assert not {"rats.dll", "readme.zip", "modfiles.txt"} & files.keys() and codes(plan)["programs_left_out"]["count"] == 1


def test_without_darkest_dungeon_1_joined_files_are_left_out(world):
    plan, _, files = make(world, dd1=None)
    assert ABBEY not in files and ABBEY in codes(plan)["needs_dd1"]["paths"]
    assert "art_missing" in codes(plan) and ("quirk", "lucky", "negative") in {(r["kind"], r["id"], r["to"]) for r in plan["references"]}


def test_monster_pictures_only_when_asked(world):
    plan, _, files = make(world)
    assert codes(plan)["art_missing_can_borrow"]["paths"] == ["hag_a"] and "monsters/hag/hag.skel" not in files
    plan = world.service.plan(str(world.mod), borrow_art=True, **world.games)["plan"]
    assert codes(plan)["art_borrowed"]["paths"] == ["hag_a"] and not {"art_missing", "art_missing_can_borrow"} & codes(plan).keys()
    done = world.service.write(str(world.mod), plan["digest"], borrow_art=True, accepted=True, **world.games)
    files = snapshot(world.app / "exports" / done["folder"] / done["name"])
    assert files["monsters/hag/hag.skel"] == b"s" and files["monsters/hag/anim/hag.png"] == b"p"
    assert files["monsters/hag/hag_A/hag_A.info.darkest"] == b"changed" and not any("hag_B" in p for p in files)


def test_the_copy_is_a_new_mod_with_a_guide_and_a_record(world):
    plan, out, files = make(world)
    text = files["project.xml"].decode()
    assert "<Title>Rats &amp; Co (BR)</Title>" in text and "PublishedFileId" not in text and plan["title"] == "Rats & Co (BR)"
    assert out.name.startswith("20261223-010203_br_") and "mods" in (out / bc.GUIDE_NAME).read_text(encoding="utf-8-sig")
    record = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert record["kind"] == "br" and set(record["changed_sha256"]) == set(plan["changed"])
    assert not list((world.app / "exports").glob(".tmp-*"))
    again = world.service.plan(str(world.mod), **world.games)["plan"]
    assert again["digest"] == plan["digest"] and again["before"]["mod_changed"] is False


def test_an_updated_mod_or_game_is_converted_again_with_the_same_choices(world, tmp_path):
    chosen = {"trinket signet": "ring", "quirk kleptomaniac": "brave", "curio_type skull_altar": bc.REMOVE}
    _, _, files = make(world, choices=chosen)
    assert b"skull" not in files["curios/r_curio_props.csv"] and b"altar;" not in files["curios/r_curio_props.csv"]
    assert [e["data"]["id"] for e in data(files, "loot/x.loot.json")["loot_tables"][0]["entries"]] == ["ring", "ring"]
    newer = put(tmp_path / "newer", {**MOD, "heroes/rat/rat.info.darkest": "new"})
    service = bc.BrConvertService(world.app)
    plan = service.plan(str(newer), **world.games)["plan"]
    assert {(r["id"], r["to"]) for r in plan["references"] if r["by"] == "user"} == {("signet", "ring"), ("kleptomaniac", "brave"), ("skull_altar", None)}
    # None goes back to the program's own answer.
    plan = service.plan(str(newer), choices={"quirk kleptomaniac": None}, **world.games)["plan"]
    assert {r["to"] for r in plan["references"] if r["id"] == "kleptomaniac"} == {"thieving_habits"}
    # The game now has the trinket itself: nothing to repair there.
    game = put(tmp_path / "game", {**RELIQUARY_GAME, "trinkets/base.entries.trinkets.json": j({"entries": [{"id": "ring"}, {"id": "signet"}]})})
    assert "signet" not in {r["id"] for r in service.plan(str(newer), br=str(game), dd1=str(world.dd1))["plan"]["references"]}


def test_a_change_of_the_mod_is_noticed(tmp_path, world):
    mod = put(tmp_path / "own", MOD)
    first = world.service.plan(str(mod), **world.games)["plan"]
    assert world.service.write(str(mod), first["digest"], accepted=True, **world.games)["refused"] is None
    put(mod, {"heroes/rat/rat.info.darkest": "new"})
    assert world.service.write(str(mod), first["digest"], accepted=True, **world.games)["refused"] == "changed_since_preview"
    assert world.service.plan(str(mod), **world.games)["plan"]["before"]["mod_changed"] is True


def test_a_mod_that_fits_is_left_as_it_is(tmp_path, world):
    own = put(tmp_path / "own", {"project.xml": project("Own"), "heroes/rat/rat.info.darkest": "x"})
    plan = world.service.plan(str(own), **world.games)["plan"]
    assert plan["changed"] == ["project.xml"] and not plan["references"] and not plan["findings"]


def test_broken_data_is_reported_and_kept(tmp_path, world):
    mod = put(tmp_path / "own", {"campaign/quest/x.quest.types.json": '{"goals": [', "heroes/rat/rat.info.darkest": "x"})
    plan = world.service.plan(str(mod), **world.games)["plan"]
    assert plan["ok"] and "campaign/quest/x.quest.types.json" not in plan["changed"]


def test_games_are_found_from_either_one_or_a_mod(world):
    want = {"br": str(world.br), "dd1": str(world.dd1)}
    mod = world.dd1.parents[1] / "workshop" / "content" / "262060" / "1"
    assert world.service.games([str(world.dd1)]) == world.service.games([str(world.br / "mods" / "x")]) == world.service.games([str(mod)]) == want
    assert world.service.games([]) == {"br": None, "dd1": None}


def test_refusals(world, tmp_path):
    plan = lambda source, **kw: world.service.plan(str(source), **{**world.games, **kw})["refused"]  # noqa: E731
    (tmp_path / "empty").mkdir()
    assert plan(tmp_path / "none") == "folder_missing" and plan(tmp_path / "empty") == "not_a_mod" and plan(world.dd1) == "game_folder"
    assert plan(world.mod, br=None) == "no_reliquary" and plan(world.mod, br=str(world.dd1)) == "not_reliquary"
    assert plan(world.mod, dd1=str(world.br)) == "not_dd1" and plan(world.mod, choices={"x": "y"}) == "bad_choice"
    digest = world.service.plan(str(world.mod), **world.games)["plan"]["digest"]
    write = lambda **kw: world.service.write(str(world.mod), digest, **{**world.games, "accepted": True, **kw})["refused"]  # noqa: E731
    assert write(accepted=False) == "not_confirmed" and write(title="Other") == "changed_since_preview"
    assert write(destination=str(world.mod)) == "source_or_program_folder" and write(destination=str(world.br.parent)) != None  # noqa: E711
    library = tmp_path / "steamapps" / "other"
    library.mkdir()
    assert write(destination=str(library)) == "steam_library"
    assert bc.BrConvertService().write(str(world.mod), digest, accepted=True, **world.games)["refused"] == "no_app_data"
    assert not (world.app / "exports").exists()


def test_commands():
    assert {k: v["access"] for k, v in bc.COMMANDS.items()} == {"mod.br.games": "read", "mod.br.plan": "read", "mod.br.write": "approved_write"}

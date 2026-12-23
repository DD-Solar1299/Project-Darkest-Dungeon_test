"""Creation plans (checks, reviews, storage) and system recipes (files, refusals)."""
from base64 import b64decode
import json
import re
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from dd_viewer.backend.discovery.scanner import classify
from dd_viewer.backend.localization.loc2 import compile_string_table
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.save import dson
from dd_viewer.backend.services.creation import ai, plans, recipes, tools
from dd_viewer.backend.services.creation.service import COMMANDS, CreationService, create
from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage, PlanChanged
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SavedProject, SessionWorkspaceSaveStorage, now
from dd_viewer.backend.settings.workspace_export import export_project
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.models import creation as model
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.backend.workspace.serializer import LexicalSerializer
from tests.unit.test_catalog import index, put
from tests.unit.test_mod_builder import put as put_mod, snapshot

SRC = Path(plans.__file__).parents[3]
TEXTS = json.loads((SRC / "modules/creation.json").read_text(encoding="utf-8"))


def piece(key, type_id="scene", **values):
    return plans.new_piece(type_id, key=key, name=values.pop("name", key), **values)


def link(a, kind, b, condition=""):
    return {"from": a, "to": b, "kind": kind, "condition": condition}


def plan(pieces=(), links=(), **values):
    return plans.normal({**plans.new_plan("story", "계획"), "pieces": list(pieces), "links": list(links), **values})


def codes(checked, level=None):
    return {f["code"]: f["pieces"] for f in checked["findings"] if level in (None, f["level"])}


# ---------------------------------------------------------------- plans

def test_story_paths():
    p = plan([piece(k) for k in ("a", "b", "c", "d", "e", "f")],
             [link("a", "choice", "b", "이김"), link("a", "choice", "c"), link("b", "next", "a"), link("d", "next", "e"), link("e", "next", "d")])
    found = codes(plans.check(p))
    assert found["branch_without_condition"] == ["a", "c"] and found["ends"] == ["c"] and found["not_linked"] == ["f"]
    assert "paper_only" in found and found["no_start"] == ["a", "b", "c", "d", "e"]     # every scene is entered from another
    p["links"].append(link("f", "next", "a"))
    checked = plans.check(p)
    found = codes(checked)
    assert found["unreachable"] == ["d", "e"] and checked["ok"]                    # an intended loop is not an error
    assert sorted(f["pieces"] for f in checked["findings"] if f["code"] == "loop") == [["a", "b"], ["d", "e"]]
    one = plan([piece("a"), piece("b")], [link("a", "success", "b")])
    assert codes(plans.check(one))["one_outcome"] == ["a"]


def test_long_chain_and_self_link():
    keys = [f"k{i}" for i in range(300)]
    checked = plans.check(plan([piece(k) for k in keys], [link(a, "next", b) for a, b in zip(keys, keys[1:])] + [link("k9", "next", "k9", "다시")]))
    assert codes(checked)["loop"] == ["k9"] and codes(checked)["ends"] == ["k299"]


def test_needs():
    saved = {"kind": "saved", "id": plans.new_plan()["id"]}
    p = plan([piece("a", "quirk", output=saved), piece("b", "effect"), piece("c", "monster", intent="keep", data_id="m")],
             [link("a", "needs", "b"), link("b", "needs", "c")])
    assert codes(plans.check(p), "error") == {"needs_missing": ["a", "b"]}
    p["pieces"][1]["output"] = saved
    assert plans.check(p)["ok"]
    p["pieces"][2]["progress"] = "excluded"
    assert codes(plans.check(p), "error") == {"needs_missing": ["b", "c"]}
    p["links"].append(link("b", "needs", "a"))
    assert codes(plans.check(p), "error")["needs_loop"] == ["a", "b"]


def test_ids_support_and_outputs():
    known = {"quirk": ("tough",), "monster": ("ghoul",)}
    p = plan([piece("a", "quirk", data_id="Tough"), piece("b", "disease", data_id="gone", intent="modify"), piece("c", "monster", intent="modify"),
              piece("d", "monster", data_id="ghoul", intent="modify"), piece("e", "monster", data_id="ghoul", intent="extend"),
              piece("f", "event", support="engine", progress="made"), piece("g", "trinket", progress="made"), piece("h", "curio", data_id="x")])
    checked = plans.check(p, known, {"a": True})
    found = codes(checked)
    assert (found["id_exists"], found["id_missing"], found["which_record"], found["repeated"]) == (["a"], ["b"], ["c"], ["d", "e"])
    assert found["made_unsupported"] == ["f"] and found["made_without_output"] == ["f", "g"] and found["ids_unchecked"] == ["h"]
    n = checked["counts"]
    assert (n["active"], n["made"], n["output"], n["reviewed"]) == (8, 2, 0, 0) and n["domains"]["monster"] == 3
    assert set(n["domains"]) == set(model.DOMAINS)
    p["pieces"][0]["output"] = {"kind": "folder", "path": "/none"}
    assert codes(plans.check(p, known, {"a": False}))["output_gone"] == ["a"]


def test_needed_dlcs_and_mods():
    places = {"names": {"580100_crimson_court": "", "123": "Fog Isle"}, "only_in": {"quirk": {"vamp": ("580100_crimson_court",), "damp": ("123",)}}}
    p = plan([piece("a", "quirk", data_id="vamp", intent="keep"), piece("b", "quirk", data_id="damp", intent="modify"), piece("c", "quirk", data_id="vamp"),
              piece("d", "quirk", data_id="tough", intent="keep")], target="핏빛 궁정 DLC, 없는 모드")
    found = {f["code"]: (f["pieces"], f["detail"]) for f in plans.check(p, places=places)["findings"]}
    assert found["place_missing"] == ([], "없는 모드") and found["place_not_named"] == (["b"], "Fog Isle") and "places_unchecked" not in found
    p["target"] = "fog isle; Crimson Court"
    assert not {"place_missing", "place_not_named"} & codes(plans.check(p, places=places)).keys()
    assert "places_unchecked" in codes(plans.check(p))


def test_story_picture():
    p = plan([piece(k) for k in "abcdex"], [link("a", "next", "b"), link("b", "success", "c"), link("b", "fail", "d"), link("a", "choice", "d"), link("c", "next", "e"),
                                           link("d", "next", "b"), link("e", "next", "e"), link("x", "needs", "a")])
    made = plans.flow_layout(p)
    assert {k: c for k, (c, _) in made["nodes"].items()} == {"a": 0, "b": 1, "c": 2, "d": 2, "e": 3}        # "x" is in no order
    assert [(x["from"], x["to"]) for x in made["links"] if x["back"]] == [("d", "b"), ("e", "e")]
    long = next(x for x in made["links"] if (x["from"], x["to"]) == ("a", "d"))
    assert len(long["through"]) == 1 and tuple(long["through"][0]) not in made["nodes"].values() and len(set(made["nodes"].values())) == 5
    assert (made["columns"], made["rows"]) == (4, 2) and plans.flow_layout(plan())["nodes"] == {}
    keys = [f"k{i}" for i in range(300)]
    assert plans.flow_layout(plan([piece(k) for k in keys], [link(a, "next", b) for a, b in zip(keys, keys[1:])]))["columns"] == 300


def test_review_goes_stale_with_what_it_depends_on():
    p = plan([piece("a"), piece("b"), piece("c")], [link("a", "needs", "b")])
    p["pieces"][0]["reviewed"] = plans.review_mark(p, "a")
    state = lambda: plans.review_state(p, p["pieces"][0])
    assert state() == "done" and plans.review_state(p, p["pieces"][1]) == "none"
    p["pieces"][2]["note"] = "unrelated"
    assert state() == "done"
    p["pieces"][1]["note"] = "changed"
    assert state() == "stale" and codes(plans.check(p))["review_again"] == ["a"]
    p["pieces"][0]["reviewed"] = plans.review_mark(p, "a")
    p["setting"] = "새 규칙"
    assert state() == "stale"


@pytest.mark.parametrize("change", [{"kind": "x"}, {"extra": 1}, {"id": "../x"}, {"schema": 2}, {"title": "x" * 201}, {"pieces": [{"key": "a"}]},
    {"links": [link("a", "next", "b")]}, {"pieces": [piece("a"), piece("a")]}, {"pieces": [piece("a", output={"kind": "web"})]}, {"pieces": 3}])
def test_bad_plans_are_refused(change):
    with pytest.raises(plans.PlanError):
        plans.normal({**plans.new_plan(), **change})


def test_storage_keeps_every_revision(tmp_path):
    store = CreationPlanStorage(tmp_path / "app")
    first = store.save(plan(title="하나"))
    second = store.save({**first, "title": "둘"})
    assert store.revisions(first["id"]) == (2, 1) and store.get(first["id"], 1)["title"] == "하나"
    with pytest.raises(PlanChanged):
        store.save({**first, "title": "늦음"})
    assert store.get(first["id"]) == second
    other = store.save(plan(title="셋"))
    broken = tmp_path / "app/creation/plans" / other["id"] / "000001.json"
    broken.write_text("{", encoding="utf-8")
    (tmp_path / "app/creation/plans/notes").mkdir()
    listed, unreadable = store.list()
    assert [p["title"] for p in listed] == ["둘"] and unreadable == (other["id"],) and broken.read_text() == "{"
    memory = CreationPlanStorage()
    assert memory.save(plan())["revision"] == 1 and len(memory.list()[0]) == 1 and not memory.persistent


def test_brief_names_no_local_paths():
    p = plan([piece("a", "quirk", name="굶주림", data_id="hunger", note="줄1\n줄2", output={"kind": "folder", "path": "C:/secret"}), piece("b")],
             [link("a", "needs", "b", "늘")])
    text = plans.brief(p, lambda key: TEXTS["ko"]["alpha.creation." + key])
    assert "굶주림 (hunger)" in text and "  줄2" in text and "굶주림 → 필요 → b (늘)" in text and "secret" not in text


# ---------------------------------------------------------------- recipes

def make(recipe, mod_id="om", values=None, rows=None, known=None, samples=None):
    form = recipes.start(recipe)
    base = recipes.blank_row(model.RECIPE_BY_ID[recipe])
    rows = form["rows"] if rows is None else [{**base, **r} for r in rows]
    return recipes.build(recipe, mod_id, "제목", {**form["values"], **(values or {})}, rows, known, samples)


def files(built):
    return {f["path"]: f["content"] for f in built["files"]}


def levels(built, level):
    return [f["code"] or f["detail"] for f in built["findings"] if f["level"] == level]


NAMED = [{"name": f"{i}단계", "name_en": f"Stage {i}", "text": "설명", "stat": "damage", "amount": -10 * i, "stat2": "speed", "amount2": -i, "days_min": i, "days_max": i + 1}
         for i in (1, 2, 3)]


def test_progression_loop_with_infection_and_relief():
    built = make("progression", values={"ending": "loop", "relief_type": "estate", "relief_item": "the_blood"}, rows=NAMED)
    assert built["ok"], built["findings"]
    out = files(built)
    stages = json.loads(out["shared/quirk/om.quirk_library.json"])["quirks"]
    assert [s["id"] for s in stages] == ["om_stage1", "om_stage2", "om_stage3"]
    assert [s["evolution_class_id"] for s in stages] == ["om_stage2", "om_stage3", "om_stage1"]
    assert [(s["evolution_duration_min"], s["evolution_duration_max"]) for s in stages] == [(1, 2), (2, 3), (3, 4)]
    assert [s["random_chance"] for s in stages] == [1.0, 0.0, 0.0] and all(s["is_disease"] and not s["is_positive"] for s in stages)
    assert "use_item_changes" not in stages[0]
    assert stages[2]["use_item_changes"] == [{"item_type": "estate", "item_id": "the_blood", "change_quirk_class_id": "om_stage1"}]
    buffs = {b["id"]: b for b in json.loads(out["shared/buffs/om.buffs.json"])["buffs"]}
    assert set(stages[1]["buffs"]) <= set(buffs) and len(stages[1]["buffs"]) == 3
    assert {(b["stat_sub_type"], b["amount"]) for b in buffs.values() if b["id"].startswith("om_stage2_b1")} == {("damage_low", -.2), ("damage_high", -.2)}
    assert buffs["om_stage3_b2"]["amount"] == -3                       # speed is a plain number
    assert '.chance 30% .disease "om_stage1"' in out["effects/om.effects.darkest"]
    assert compile_string_table("localization/om.string_table.xml", out["localization/om.string_table.xml"].encode())
    assert [m["type"] for m in built["made"]] == ["disease"] * 3 + ["effect"] and "not_game_tested" in levels(built, "info")


def test_progression_endings_and_refusals():
    last = lambda ending: json.loads(files(make("progression", values={"ending": ending}, rows=NAMED))["shared/quirk/om.quirk_library.json"])["quirks"][-1]
    assert not any(k.startswith("evolution") and v for k, v in last("stay").items())
    assert last("death")["evolution_causes_death"] is True and not last("death").get("evolution_class_id")
    quirk = make("progression", values={"sort": "quirk", "natural": False}, rows=NAMED)
    first = json.loads(files(quirk)["shared/quirk/om.quirk_library.json"])["quirks"][0]
    assert not first["is_disease"] and not first["is_positive"] and "infect_quirk" in levels(quirk, "warning")
    assert "effects/om.effects.darkest" not in files(quirk)
    assert "days" in levels(make("progression", rows=[{**NAMED[0], "days_min": 5}, *NAMED[1:]]), "error")
    assert "relief_item" in levels(make("progression", values={"relief_item": "x"}, rows=NAMED), "error")
    assert "row_count" in levels(make("progression", rows=NAMED[:1]), "error")
    assert "bad_value" in levels(make("progression", rows=[{**NAMED[0], "amount": "많이"}, *NAMED[1:]]), "error")
    taken = make("progression", rows=NAMED, known={"quirk": ("om_stage1",)})
    assert not taken["ok"] and not taken["files"] and not taken["made"]


def test_conditional_bonuses():
    rows = [{"condition": "hpbelow", "value": "50%", "stat": "prot", "amount": 10}, {"condition": "has_quirk", "value": "tough", "stat": "crit", "amount": 5, "unless": True}]
    for carrier, path in (("quirk_good", "shared/quirk/om.quirk_library.json"), ("trinket", "trinkets/om.entries.trinkets.json"), ("effect", "effects/om.effects.darkest")):
        built = make("conditional", values={"carrier": carrier, "name": "이름"}, rows=rows, known={"quirk": ("tough",)})
        assert built["ok"], built["findings"]
        buffs = json.loads(files(built)["shared/buffs/om.buffs.json"])["buffs"]
        assert [(b["rule_type"], b["is_false_rule"], b["rule_data"]) for b in buffs] == \
            [("hpbelow", False, {"float": .5, "string": ""}), ("has_quirk", True, {"float": 0, "string": "tough"})]
        assert path in files(built) and all(b["id"] in files(built)[path] for b in buffs)
    assert '.duration 3' in files(built)["effects/om.effects.darkest"]
    bad = lambda **row: levels(make("conditional", rows=[{**rows[0], **row}]), "error")
    assert bad(value="") == ["condition_number"] and bad(value="120") == ["condition_number"] and bad(amount=0) == ["no_effect"]
    assert bad(condition="in_mode", value="") == ["condition_id"]


def test_events_and_economy():
    rows = [{"name": "축제", "name_en": "Fair", "text": "글", "week": 3, "action": "bonus_currency", "target": "gold", "amount": 500},
            {"action": "event_cost", "target": "crest", "amount": 2}, {"name": "세금", "week": 1, "action": "event_cost", "target": "gold", "amount": 200, "once": True}]
    built = make("economy", rows=rows)
    assert built["ok"], built["findings"]
    one, two = json.loads(files(built)["campaign/town_events/om.town_events.events.json"])["events"]
    assert (one["requirements"]["minimum_week"], [d["type"] for d in one["data"]], two["is_unique"]) == (3, ["bonus_currency", "event_cost"], True)
    assert "week_order" in levels(built, "warning") and {f["detail"] for f in built["findings"] if f["code"] == "money"} == {"gold: +500 / -200", "crest: +0 / -2"}
    assert built["resources"] == [f"campaign/town/town_event/town_event.image_om_event{i}.png" for i in (1, 2)]
    table = files(built)["localization/om.string_table.xml"]
    assert "town_event_title_om_event1" in table and "축제" in table and "Fair" in table
    assert "event_name" in levels(make("economy", rows=rows[1:]), "error")
    assert "unknown_id" in levels(make("economy", rows=rows, known={"currency": ("gold",)}), "error")
    assert "id_taken" in levels(make("events", rows=rows, known={"town_event": ("om_event2",)}), "error")
    assert "target_missing" in levels(make("events", rows=[{**rows[0], "target": ""}]), "error")
    assert "event_chance" in levels(make("events", rows=[{**rows[0], "chance": 0}]), "error")


@pytest.mark.parametrize("mod_id", ["", "A", "1a", "a/b", None, "../x"])
def test_bad_mod_id(mod_id):
    assert levels(make("events", mod_id=mod_id), "error") == ["mod_id"]


# ---------------------------------------------------------------- service

def test_recipes_saved_linked_and_combined(tmp_path):
    saves = FileWorkspaceSaveStorage(tmp_path / "app")
    service = CreationService(CreationPlanStorage(tmp_path / "app"), saves)
    mod = put_mod(tmp_path / "m", {"shared/quirk/x.quirk_library.json": '{"quirks":[{"id":"x"}]}'}, "Other")
    before = snapshot(mod)
    form = recipes.start("progression")
    made = service.save_mod("progression", "om", "질병", form["values"], NAMED)
    event = service.save_mod("economy", "ev", "경제", {}, [{**recipes.blank_row(model.RECIPE_BY_ID["economy"]), "name": "세금", "action": "event_cost", "target": "gold", "amount": 5}])
    assert made["refused"] is event["refused"] is None and len(saves.list()) == 2
    p = plan()
    for answer in (made, event):
        p["pieces"] += service.pieces_for(answer["built"], {"kind": "saved", "id": answer["workspace_id"]})
    p["pieces"].append(piece("z", "quirk", output={"kind": "folder", "path": str(mod)}))
    shown = service.combine(p)
    assert shown["refused"] is None and {"campaign/town_events/ev.town_events.events.json", "shared/quirk/x.quirk_library.json"} <= {f["path"] if isinstance(f, dict) else f[0] for f in shown["plan"]["files"]}
    done = service.save_combined(p, shown["plan"]["digest"])
    assert done["refused"] is None and len(saves.list()) == 3 and snapshot(mod) == before
    p["pieces"][0]["output"] = {"kind": "saved", "id": plans.new_plan()["id"]}
    assert service.combine(p)["refused"] == service.save_combined(p, shown["plan"]["digest"])["refused"] == "plan_has_errors"
    assert service.combine(plan([piece("a")]))["refused"] == "no_outputs"


def test_nothing_is_saved_when_refused(tmp_path):
    saves = FileWorkspaceSaveStorage(tmp_path / "app")
    form = recipes.start("progression")
    assert CreationService(saves=saves).save_mod("progression", "Bad", "", form["values"], form["rows"])["refused"] == "plan_has_errors"
    assert CreationService(saves=SessionWorkspaceSaveStorage()).save_mod("progression", "om", "", form["values"], NAMED)["refused"] == "no_app_data"
    assert not saves.list()
    service = CreationService()
    saved = service.save_plan(plan())["plan"]
    assert service.save_plan({**saved, "revision": 0})["refused"] == "plan_changed" and service.save_plan({"id": 1})["refused"] == "bad_plan"


def test_ids_from_registered_data(tmp_path):
    base = tmp_path / "base"
    put(base, "shared/quirk/x.quirk_library.json", b'{"quirks":[{"id":"tough","is_positive":true,"is_disease":false,"classification":"physical",'
        b'"buffs":[],"incompatible_quirks":[],"random_chance":1}]}')
    put(base, "campaign/town_events/x.town_events.events.json", b'{"events":[{"id":"fair","data":[]}]}')
    put(base, "effects/x.effects.darkest", ("\n".join(EFFECTS.values()) + '\neffect: .name "Plain" .target "target" .chance 100% .stun 1\n').encode())
    put(base, "campaign/quest/x.quest.plot_quests.json", json.dumps({"plot_quests": [QUEST]}).encode())
    put(base, "heroes/wolf/wolf.info.darkest", WOLF.encode())
    store, scopes = index(tmp_path)[:2]
    allowed = tuple(s.ref.source_id for s in scopes)
    result = create(store).read(Query("creation.ids", "english"), allowed_sources=allowed)
    assert "tough" in result.data["quirk"] and result.data["town_event"] == ("fair",) and "skeleton_defender_A" in result.data["monster"]
    samples = create(store).read(Query("creation.samples", "english"), allowed_sources=allowed, scopes=scopes).data
    assert dict(samples["effect"]).keys() >= EFFECTS.keys() and "Plain" not in samples["effect"] and json.loads(samples["quest"]["plot_old"]["text"]) == QUEST
    assert samples["hero"]["wolf"]["path"] == "heroes/wolf/wolf.info.darkest" and {"wolf/turn", "wolf/bite", "wolf/punch"} <= samples["hero_skill"].keys()
    assert make("modes", values={"hero": "wolf", "limit": ""}, rows=[{"skill": "wolf/punch", "form": "both"}], samples=samples)["ok"]
    assert make("combat", rows=[{"sample": n} for n in EFFECTS], samples=samples)["ok"]
    put(base, "dlc/580100_crimson_court/shared/quirk/c.quirk_library.json", b'{"quirks":[{"id":"vamp","is_positive":true,"is_disease":false,'
        b'"classification":"physical","buffs":[],"incompatible_quirks":[],"random_chance":1}]}')
    store, scopes = index(tmp_path)
    places = create(store).read(Query("creation.places", "english"), allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes).data
    assert "580100_crimson_court" in places["names"] and places["only_in"]["quirk"] == {"vamp": ("580100_crimson_court",)}
    assert create(store).read(Query("creation.nothing", "english"), allowed_sources=allowed).errors


# ---------------------------------------------------------------- effects and quests that start from game records

EFFECTS = {"Riposte 1": 'effect: .name "Riposte 1" .target "performer" .chance 100% .riposte 1 .duration 2 .on_hit true .on_miss true',
           "Call": 'effect: .name "Call" .target "performer" .chance 100% .summon_monsters bone_A .summon_count 1',
           "Beast": 'effect: .name "Beast" .target "performer" .chance 100% .set_mode "beast"'}
QUEST = {"id": "plot_old", "plot_quest_dependency": "x", "is_progression": True, "has_achievement": True, "post_raid_video": "epilog", "quest": {"dungeon": "crypts", "difficulty": 1,
         "map_name": "m", "completion_reward": {"resolve_xp": 2, "items_definition": {"items": {"0": {"type": "gold", "amount": 100}}}}}}
SAMPLES = {"effect": EFFECTS, "quest": {"plot_old": {"text": json.dumps(QUEST), "texts": [
    ("koreana", "town_quest_name_plot_old", "옛것"), ("english", "town_quest_name_plot_old", "Old"), ("koreana", "town_quest_description_plot_old", "옛 설명"),
    ("koreana", "town_quest_progress_plot_old", "옛것"), ("koreana", "str_embarked_on_plot_old", "{?hero_names}%s 출발")]}}}


def test_combat_effects_keep_the_rest_of_the_game_line():
    built = make("combat", rows=[{"sample": "Riposte 1", "percent": "80", "duration": "3", "skill_buff": "damage", "amount": 10},
                                 {"sample": "Call", "swap": "bone_B"}, {"sample": "Beast", "swap": "wolf"}], known={"monster": ("bone_A",)}, samples=SAMPLES)
    assert built["ok"], built["findings"]
    text = "\n".join(files(built).values())
    assert '.name "om combat 1" .target "performer" .chance 80% .riposte 1 .duration 3 .on_hit true .on_miss true .buff_ids "om_' in text
    assert '.summon_monsters bone_B .summon_count 1' in text and '.set_mode "wolf"' in text
    assert {"condition_unknown", "mode_needed"} <= set(levels(built, "warning")) and {"effect_order", "summon_unchecked"} <= set(levels(built, "info"))
    assert [m["id"] for m in built["made"]] == ["om combat 1", "om combat 2", "om combat 3"]


def test_combat_effect_goes_into_the_chosen_skill():
    rows = [{"sample": "Riposte 1", "skill": "knight/hit"}, {"sample": "Riposte 1", "skill": "knight/shout"}, {"sample": "Riposte 1", "skill": "wolf/bite"}, {"sample": "Riposte 1"}]
    built = make("combat", rows=rows, samples={**SAMPLES, **HEROES})
    assert built["ok"], built["findings"]
    lines, before = files(built)["heroes/knight/knight.info.darkest"].splitlines(), HERO.splitlines()
    assert [i for i, (a, b) in enumerate(zip(lines, before, strict=True)) if a != b] == [0, 1, 2, 3]
    assert lines[1].endswith('.effect "Stun 2" "om combat 1"') and lines[2] == before[2] + ' .effect "om combat 2"'
    assert '.effect "om combat 3"' in files(built)["heroes/wolf/wolf.info.darkest"]
    assert "effect_order" in levels(built, "info") and levels(built, "info").count("effect_added") == 3
    assert "mode_skill" in levels(make("combat", rows=[{"sample": "Riposte 1", "skill": "knight/no"}], samples={**SAMPLES, **HEROES}), "error")


@pytest.mark.parametrize("row, code", [({}, "no_sample"), ({"sample": "gone"}, "no_sample"), ({"sample": "Call", "duration": 2}, "no_field"),
    ({"sample": "Call", "swap": "a b\""}, "swap_id"), ({"sample": "Riposte 1", "percent": 0}, "chance"), ({"sample": "Riposte 1", "skill_buff": "damage"}, "no_effect")])
def test_combat_refusals(row, code):
    built = make("combat", rows=[row], samples=SAMPLES)
    assert not built["ok"] and code in levels(built, "error") and not built["files"]
    assert not make("combat", rows=[row])["ok"]             # nothing registered to start from


def test_quests_open_one_after_another():
    rows = [{"sample": "plot_old", "name": "첫째", "name_en": "First", "text": "설명", "gold": 500}, {"sample": "plot_old", "name": "둘째", "difficulty": 3}]
    built = make("quests", values={"after": "plot_old"}, rows=rows, samples=SAMPLES)
    assert built["ok"], built["findings"]
    made = json.loads(files(built)["campaign/quest/om.quest.plot_quests.json"])["plot_quests"]
    assert [(q["id"], q["plot_quest_dependency"], q["has_achievement"]) for q in made] == [("om_quest1", "plot_old", False), ("om_quest2", "om_quest1", False)]
    assert made[0]["quest"]["completion_reward"] == {"resolve_xp": 2, "items_definition": {"items": {"0": {"type": "gold", "amount": 500}}}}
    assert all("post_raid_video" not in q for q in made)
    assert made[1]["quest"]["difficulty"] == 3 and made[1]["quest"]["map_name"] == "m"
    names = files(built)["localization/om.string_table.xml"]
    assert 'town_quest_name_om_quest1' in names and "첫째" in names and "First" in names and "옛것" not in names and names.count("첫째") == 2 and "%s 출발" in names and "plot_old" not in names
    assert "quest_progression" in levels(built, "warning")
    assert "id_taken" in levels(make("quests", rows=rows, samples={"quest": {**SAMPLES["quest"], "om_quest1": SAMPLES["quest"]["plot_old"]}}), "error")


MAP = {"name": "안개", "name_en": "Fog", "sample": "plot_old", "hall_monsters": "bone_A bone_A", "hall_curio": "crate"}
ROOMS = [{"right": "battle"}, {"x": 2, "right": "trap", "up": "curio", "room": "battle_curio", "monsters": "bone_A, bone_B", "curio": "altar"}, {"x": 3}, {"x": 2, "y": 2}]


def test_map_is_a_file_the_reader_understands(tmp_path):
    built = make("map", values=MAP, rows=ROOMS, known={"monster": ("bone_A",), "curio": ("altar", "crate")}, samples=SAMPLES)
    assert built["ok"], built["findings"]
    assert [f["detail"] for f in built["findings"] if f["code"] == "condition_unknown"] == ["2: bone_B"]
    quest = json.loads(files(built)["campaign/quest/om.quest.plot_quests.json"])["plot_quests"][0]["quest"]
    assert quest["map_name"] == "om_map" and quest["dungeon"] == "crypts"
    assert files(built)["dungeons/crypts/om.crypts.1.mash.darkest"] == ("named: .name om_map_1 .chance 1 .types bone_A bone_A\n"
                                                                       "named: .name om_map_2 .chance 1 .types bone_A bone_B\n")
    raw = b64decode(next(f["data"] for f in built["files"] if f["path"] == "maps/om_map.dm"))
    whole = dson.decode(raw)
    root = whole["base_root"]["map"] if "base_root" in whole else whole["map"]
    fixed, live = root["static_dynamic"]["static_save"], root["static_dynamic"]["areas"]
    fixed = fixed.get("base_root", fixed)["areas"]
    assert list(fixed) == list(live) == ["rooA", "corA", "rooB", "corB", "rooC", "corC", "rooD"]
    assert root["entrance_id"] == fixed["rooA"]["id"] and fixed["rooA"]["door0"]["area_to"] == fixed["corA"]["id"] == fixed["rooB"]["door4"]["area_to"]
    assert live["rooB"]["tiles"]["tile0"]["content"] == 6 and live["rooB"]["tiles"]["tile0"]["mash_name"] == "om_map_2"
    assert fixed["rooB"]["tiles"]["tile0"]["curio_prop"] == dson.string_hash("altar")
    assert [t["content"] for t in live["corA"]["tiles"].values()] == [0, 0, 0, 1, 0, 0]
    saves = FileWorkspaceSaveStorage(tmp_path / "saves")
    values, blank = {**recipes.start("map")["values"], **MAP}, recipes.blank_row(model.RECIPE_BY_ID["map"])
    saved = CreationService(saves=saves, app_root=tmp_path).save_mod("map", "om", "O", values, [{**blank, **r} for r in ROOMS], None, SAMPLES)
    assert saved["refused"] is None
    kept = next(f for f in saves.get(UUID(saved["workspace_id"])).files if f.path.endswith(".dm"))
    assert kept.content == raw


@pytest.mark.parametrize("recipe, values, rows, samples", [("map", MAP, ROOMS, SAMPLES), ("modes", None, [{"skill": "knight/lance"}], None)])
def test_new_recipes_export_as_a_mod(tmp_path, recipe, values, rows, samples):
    built = make(recipe, values=values or FORM, rows=rows, samples=samples or HEROES)
    made = tuple(WorkspaceFile(uuid4(), f["path"], b64decode(f["data"]) if "data" in f else f["content"].encode()) for f in built["files"])
    out = export_project(tmp_path / "out", SavedProject(uuid4(), 1, now(), made), inspect=LexicalSerializer(classify=classify, parse=parse_bytes).inspect)
    assert not out.blocked and not out.loc2_skipped
    folder = Path(out.folder)
    assert all((folder / f.path).read_bytes() == f.content for f in made)


@pytest.mark.parametrize("values, rows, code", [({}, [{}, {"x": 9}], "map_place"), ({}, [{}, {}], "map_same_place"), ({}, [{"right": "open"}, {"y": 2}], "map_no_neighbour"),
    ({}, [{}, {"x": 2}], "map_unreachable"), ({"start": 5}, ROOMS, "map_start"), ({"hall": 2}, ROOMS, "map_hall"), ({"difficulty": 0}, ROOMS, "map_difficulty"),
    ({"hall_monsters": ""}, ROOMS, "map_monsters"), ({"hall_curio": "a b"}, ROOMS, "map_curio"), ({"sample": ""}, ROOMS, "no_sample")])
def test_map_refusals(values, rows, code):
    built = make("map", values={**MAP, **values}, rows=rows, samples=SAMPLES)
    assert not built["ok"] and code in levels(built, "error") and not built["files"]


HERO = """combat_skill: .id "hit" .level 0 .type "melee" .atk 85% .launch 21 .target 12 .effect "Stun 1"
combat_skill: .id "hit" .level 1 .type "melee" .atk 90% .launch 21 .target 12 .effect "Stun 2"
combat_skill: .id "shout" .level 0 .heal 1 1 .launch 1234 .target @1234
combat_skill: .id "shout" .level 1 .heal 2 2 .launch 1234 .target @1234
combat_skill: .id "lance" .level 0 .type "melee" .atk 85% .launch 34 .target 234
combat_move_skill: .id "move" .level 0 .type "move" .move 1 1 .launch 4321
armour: .name "knight_armour_0" .def 5% .prot 0 .hp 33 .spd 0
skill_selection: .can_select_combat_skills true .number_of_selected_combat_skills_max 4
generation: .is_generation_enabled true .number_of_random_combat_skills 4
"""
WOLF = """combat_skill: .id "turn" .level 0 .valid_modes human beast .human_effects to_beast .beast_effects to_human .per_battle_limit 2
combat_skill: .id "bite" .level 0 .atk 80% .valid_modes beast
combat_skill: .id "punch" .level 0 .atk 80% .valid_modes human
mode: .id human .is_raid_default true
mode: .id beast .stress_damage_per_turn 6
"""
HEROES = {"hero": {n: {"text": t, "path": f"heroes/{n}/{n}.info.darkest", "name": ""} for n, t in (("knight", HERO), ("wolf", WOLF))},
          "hero_skill": {k: {"name": ""} for k in ("knight/hit", "knight/shout", "knight/lance", "wolf/turn", "wolf/bite", "wolf/punch")}}
FORM = {"hero": "knight", "switch": "knight/shout", "name": "광전사", "name_en": "Berserk", "stress": "3", "stat": "crit", "amount": 5}


def test_second_form_for_a_hero():
    built = make("modes", values=FORM, rows=[{"skill": "knight/lance"}], samples=HEROES)
    assert built["ok"], built["findings"]
    lines, before = files(built)["heroes/knight/knight.info.darkest"].splitlines(), HERO.splitlines()
    assert lines[0] == before[0] + " .valid_modes om_base om_form" and lines[4].endswith(".valid_modes om_form") and lines[6] == before[6]
    turn = lines[3]
    assert '.level 1 ' in turn and ".heal" not in turn and ".om_base_effects om_to_form om_form_bonus .om_form_effects om_to_base" in turn and ".per_battle_limit 2" in turn
    assert ".can_select_combat_skills false .number_of_selected_combat_skills_max 3" in lines[7] and lines[8].endswith("skills 3")
    assert lines[-2:] == ["mode: .id om_base .is_raid_default true", "mode: .id om_form .battle_complete_combat_skill_id shout .stress_damage_per_turn 3"]
    effects = files(built)["effects/om.effects.darkest"]
    assert '.name "om_to_form" .target "performer" .set_mode om_form' in effects and '.buff_ids "om_form_buff" .duration 4' in effects
    buff = json.loads(files(built)["shared/buffs/om.buffs.json"])["buffs"][0]
    assert buff["rule_type"] == "in_mode" and buff["rule_data"]["string"] == "om_form"
    texts = files(built)["localization/om.string_table.xml"]
    assert "str_skill_mode_info_om_form" in texts and "combat_skill_name_knight_shout" in texts and "변신: 광전사" in texts
    assert {"mode_look", "mode_whole_file"} <= set(levels(built, "warning"))


def test_a_hero_that_already_transforms_keeps_its_forms():
    built = make("modes", values={"hero": "wolf", "limit": ""}, rows=[{"skill": "wolf/punch", "form": "both"}], samples=HEROES)
    assert built["ok"], built["findings"]
    lines, before = files(built)["heroes/wolf/wolf.info.darkest"].splitlines(), WOLF.splitlines()
    assert [i for i, (a, b) in enumerate(zip(lines, before, strict=True)) if a != b] == [2] and lines[2].endswith(".valid_modes human beast")
    assert set(files(built)) == {"project.xml", "heroes/wolf/wolf.info.darkest"} and "mode_look" not in levels(built, "warning")


@pytest.mark.parametrize("values, rows, code", [({"hero": ""}, [{}], "mode_hero"), ({"switch": "wolf/turn"}, [{}], "mode_skill"), ({"name": ""}, [{}], "mode_name"),
    ({}, [{"skill": "wolf/bite"}], "mode_skill"), ({}, [{"skill": "knight/hit"}] * 2, "mode_skill_twice"), ({}, [{"skill": "knight/shout"}], "mode_switch_row"),
    ({}, [{"skill": "knight/hit"}, {"skill": "knight/lance"}], "mode_no_skill"), ({"limit": 0}, [{}], "mode_limit"), ({"stress": -1}, [{}], "bad_value"),
    ({"amount": 0}, [{}], "no_effect"), ({"duration": 0}, [{}], "duration")])
def test_form_refusals(values, rows, code):
    built = make("modes", values={**FORM, **values}, rows=rows, samples=HEROES)
    assert not built["ok"] and code in levels(built, "error") and not built["files"]


# ---------------------------------------------------------------- outside AI

WORDS = lambda key, **values: TEXTS["ko"].get("alpha.creation." + key, key)


def answer(request, *items, **more):
    return json.dumps({"request_id": request["id"], "items": list(items), **more}, ensure_ascii=False)


def test_ai_request_holds_only_plan_words():
    p = plan([piece("a", note="메모", output={"kind": "folder", "path": "C:/Users/somebody/mod"}), piece("b", name="비밀")], title="섬")
    request = ai.new_request(p, "fill", ["a"], "짧게", "Hamlet = 영지", WORDS)
    assert "메모" in request["text"] and request["id"] in request["text"] and "Hamlet = 영지" in request["text"]
    assert "somebody" not in request["text"] and "비밀" not in request["text"] and not request["open"]
    system = ai.new_request(p, "system", [], "", "", WORDS, "combat", SAMPLES)
    assert "Riposte 1" in system["text"] and "ai." not in system["text"]


def test_ai_answers_are_checked_and_only_accepted_ones_used():
    p = plan([piece("a"), piece("b", name="섬")])
    request = ai.new_request(p, "ideas", ["a"], "", "Hamlet = 영지", WORDS)
    items = [{"kind": "piece", "ref": "n", "type": "trinket", "name": "등불", "data_id": "lamp", "note": "Hamlet의 등불"},
             {"kind": "piece", "type": "scene", "name": "섬", "data_id": "", "note": "{colour_start|notable}끝"},
             {"kind": "link", "from": "a", "relation": "needs", "to": "n", "condition": ""},
             {"kind": "link", "from": "a", "relation": "needs", "to": "gone", "condition": ""},
             {"kind": "remark", "target": "a", "text": "x"}, {"kind": "piece", "type": "rocket", "name": "x"}, 5]
    raw = "답입니다 {참고}\n```json\n" + answer(request, *items) + "\n```\n끝"
    got = ai.read_reply(request, raw)["request"]
    assert [c["kind"] for c in got["replies"][0]["items"]] == ["piece", "piece", "link", "link"] and len(got["replies"][0]["dropped"]) == 3
    assert ai.read_reply(got, raw)["refused"] == "reply_again"
    found = [[f["code"] for f in x] for x in ai.review(got, p, None, {"trinket": ("LAMP",)})["items"]]
    assert [sorted(x) for x in found] == [["ai_guess", "id_exists", "term"], ["ai_guess", "colour_marks", "same_name"], ["link_needs_piece"], ["target_gone"]]
    assert ai.apply(got, p)["count"] == 0
    first = ai.apply(ai.decide(got, 0, "accepted"), p)
    assert [x["name"] for x in first["plan"]["pieces"]] == ["a", "섬", "등불"] and first["plan"]["pieces"][2]["support"] == "unknown" and len(p["pieces"]) == 2
    later = ai.apply(ai.decide(first["request"], 2, "accepted"), first["plan"])         # accepted another day, still finds its piece
    assert later["plan"]["links"] == [{"from": "a", "to": first["plan"]["pieces"][2]["key"], "kind": "needs", "condition": ""}]
    assert ai.apply(later["request"], later["plan"])["count"] == 0                      # never twice
    assert ai.decide(later["request"], 0, "rejected")["replies"][0]["items"][0]["decision"] == "accepted"


def test_ai_answer_for_changed_or_missing_targets():
    p = plan([piece("a", note="원래"), piece("b")])
    request = ai.new_request(p, "lines", ["a", "b"], "", "", WORDS)
    got = ai.read_reply(request, answer(request, {"kind": "line", "target": "a", "speaker": "등대지기", "language": "koreana", "situation": "만남", "text": "누구냐"},
                                        {"kind": "line", "target": "z", "text": "x"}))["request"]
    assert ai.review(got, p, None)["missing"] == ["b"] and got["replies"][0]["dropped"] == ["2: target"]
    p["pieces"][0]["note"] = "바뀜"
    assert "target_changed" in [f["code"] for f in ai.review(got, p, None)["items"][0]]
    done = ai.apply(ai.decide(got, 0, "accepted"), p)["plan"]["pieces"][0]
    assert done["note"].startswith("바뀜\n") and "누구냐" in done["note"]


@pytest.mark.parametrize("raw, code", [("", "reply_no_json"), ("{" * 6000, "reply_no_json"), ('{"items": 3}', "reply_no_json"), ("x" * 400_001, "reply_too_long"),
    ('{"request_id": "other", "items": []}', "reply_other_request"), ('{"items":' + "[" * 100_000, "reply_no_json")])
def test_bad_ai_answers(raw, code):
    request = ai.new_request(plan([piece("a")]), "ideas", [], "", "", WORDS)
    assert ai.read_reply(request, raw)["refused"] == code


def test_ai_system_form_goes_through_the_recipe_checks():
    service, p = CreationService(), plan()
    request = service.new_request(p, "system", [], "", "", WORDS, "combat", SAMPLES)
    ask = lambda rows, values=None: service.read_reply(request, answer(request, {"kind": "system", "recipe": "combat", "values": values or {}, "rows": rows}))["request"]
    good = ask([{"sample": "Riposte 1", "percent": 50}])
    assert service.review_reply(good, p, None, SAMPLES)["items"] == [[]]
    bad = ask([{"sample": "nothing", "percent": [1], "swap": {"a": 1}, "skill_buff": None}])
    assert "error" in {f["level"] for f in service.review_reply(bad, p, None, SAMPLES)["items"][0]}
    assert not ask([{"sample": "Riposte 1", "code": "x"}])["replies"][0]["items"]        # a field the form does not have
    done = service.apply_accepted(service.decide(good, 0, "accepted"), p, ())
    assert done["systems"][0]["rows"] == [{"sample": "Riposte 1", "percent": 50}] and done["plan"] == p


def test_only_opened_requests_are_shown_outside(tmp_path):
    service = CreationService(app_root=tmp_path)
    saved = [service.save_request(service.new_request(plan(), "ideas", [], t, "", WORDS))["plan"] for t in ("하나", "둘")]
    assert service.save_request({**saved[1], "open": True})["refused"] is None
    from dd_viewer.modules import AppContext, app_context, set_app_context
    old = app_context()
    set_app_context(AppContext(tmp_path))
    try:
        shown = create(index(tmp_path)[0]).read(Query("creation.requests", "english"), allowed_sources=()).data["requests"]
    finally:
        set_app_context(old)
    assert [r["id"] for r in shown] == [saved[1]["id"]] and "둘" in shown[0]["text"]


# ---------------------------------------------------------------- own tools

def tool():
    form = recipes.start("progression")
    made = {**tools.new_tool("병 만들기"), "steps": [tools.step("progression", form["values"], form["rows"]), tools.step("combat", {}, [{"sample": "Riposte 1"}])]}
    made["inputs"] = [{"step": 0, "row": -1, "key": "infect_chance", "label": "확률"}, {"step": 1, "row": 0, "key": "sample", "label": ""}]
    return tools.normal(made)


def test_tool_runs_its_steps_as_one_mod():
    made = tool()
    built = tools.run(made, "fog", "안개", ["35", "Beast"], None, SAMPLES)
    assert built["ok"], built["findings"]
    paths = [f["path"] for f in built["files"]]
    text = "\n".join(f["content"] for f in built["files"])
    assert paths.count("project.xml") == 1 and len(paths) == len(set(paths)) and "35%" in text and "fog_2 combat 1" in text and "fog_stage1" in text
    assert made == tool() | {"id": made["id"]}                                    # the definition stays as it was
    wrong = tools.run(made, "fog", "안개", ["많이", "Beast"], None, SAMPLES)
    assert not wrong["ok"] and wrong["files"] == []


def test_tool_needs_review_before_it_makes_a_mod(tmp_path):
    saves = FileWorkspaceSaveStorage(tmp_path / "app")
    service, made = CreationService(saves=saves, app_root=tmp_path / "app"), tool()
    arguments = ("fog", "안개", ["35", "Beast"], None, SAMPLES)
    assert service.save_tool_mod(made, *arguments)["refused"] == "tool_not_reviewed" and not saves.list()
    made["reviewed"] = service.tool_digest(made)
    assert service.save_tool_mod(made, *arguments)["refused"] is None and len(saves.list()) == 1
    raw = service.export_tool(made)
    assert "reviewed" not in raw and made["id"] not in raw
    copy = service.import_tool(raw)["tool"]
    assert copy["id"] != made["id"] and copy["steps"] == made["steps"] and copy["reviewed"] == "" and not service.tool_list()["tools"]
    made["steps"][0]["rows"][0]["name"] = "다름"
    assert service.save_tool_mod(made, *arguments)["refused"] == "tool_not_reviewed"
    made["steps"][0]["form"] = "old"
    assert "tool_old_form" in [f["code"] for f in tools.check(made)]


@pytest.mark.parametrize("raw", ["", "[]", "{", '{"dd_viewer_creation_tool": 1}', "[" * 100_000, "x" * 500_001,
    '{"dd_viewer_creation_tool":1,"name":"a","purpose":"","steps":[],"inputs":[{"step":0,"row":0,"key":"a","label":""}]}',
    '{"dd_viewer_creation_tool":1,"name":"a","purpose":"","steps":[{"recipe":"combat","form":"","values":{"a":[1]},"rows":[]}],"inputs":[]}'])
def test_bad_tool_files(raw):
    assert tools.import_text(raw) == {"tool": None, "refused": "tool_file"}


# ---------------------------------------------------------------- words

def test_every_word_has_text():
    assert TEXTS["ko"].keys() == TEXTS["en"].keys()
    has = lambda *keys: [k for k in keys if "alpha.creation." + k not in TEXTS["ko"]]
    source = {n: (SRC / n).read_text(encoding="utf-8") for n in ("backend/services/creation/plans.py", "backend/services/creation/recipes.py",
        "backend/services/creation/ai.py", "backend/services/creation/tools.py", "backend/services/creation/service.py", "frontend/app/creation_panel.py",
        "frontend/app/creation_plan_view.py", "frontend/app/creation_system_view.py", "frontend/app/creation_ai_view.py", "frontend/app/creation_tools_view.py", "frontend/app/creation_map_view.py", "frontend/app/creation_flow_view.py")}
    found = re.findall(r'add\([^,]*?"(?:error|warning|info)"(?: if [^,]*)?, "(\w+)"', source["backend/services/creation/plans.py"])
    assert len(found) > 15 and not has(*(f"f.{c}" for c in {*found, "place_missing", "place_not_named", "support_engine", "support_external", "support_unknown", "ends", "no_end", "needs_missing"} - {"support_"}))
    built = re.findall(r'found\.add\("\w+", "(\w+)"', source["backend/services/creation/recipes.py"])
    assert len(built) > 25 and not has(*(f"b.{c}" for c in built))
    said = lambda name: re.findall(r'add\("\w+", "(\w+)"', source[f"backend/services/creation/{name}.py"])
    assert len(said("ai")) > 8 and not has(*(f"ai.f.{c}" for c in said("ai"))) and len(said("tools")) > 5 and not has(*(f"b.{c}" for c in said("tools")))
    refused = {c for text in source.values() for c in re.findall(r'"refused": "(\w+)"', text)}
    builder = json.loads((SRC / "modules/mod_builder.json").read_text(encoding="utf-8"))["ko"]       # its reasons are shown as they are
    assert len(refused) > 6 and not [k for k in has(*(f"refused_{c}" for c in refused)) if "alpha.modbuild." + k not in builder]
    asked = re.findall(r"words\([\"']([\w.]+)[\"']\)", source["backend/services/creation/ai.py"])
    assert len(asked) > 5 and not has(*asked)
    kinds = {f.kind for r in model.RECIPES for f in (*r.fields, *r.columns)}
    for prefix, values in (("ai.kind.", model.AI_KINDS), ("ai.head.", model.AI_KINDS), ("ai.item.", ai.FIELDS), ("ai.state.", (*model.DECISIONS, "applied")),
                           ("ai.do.", ("accepted", "rejected", "held")), ("ai.type.", kinds), ("tab_", model.VIEWS), ("k.", model.PLAN_KINDS), ("t.", model.TYPE_BY_ID), ("d.", model.DOMAINS), ("i.", model.INTENTS), ("p.", model.PROGRESS),
                           ("s.", model.SUPPORT), ("l.", model.LINK_KINDS), ("stat.", model.STATS), ("rule.", model.CONDITIONS), ("act.", model.ACTIONS),
                           ("carrier.", model.CARRIERS), ("tone.", model.TONES), ("recipe.", model.RECIPE_BY_ID), ("about.", model.RECIPE_BY_ID),
                           ("rows.", model.RECIPE_BY_ID), ("r.", ("none", "done", "stale")), ("sort.", ("disease", "quirk")), ("ending.", ("stay", "loop", "death")), ("room.", model.MAP_ROOMS), ("hall.", model.MAP_HALLS), ("form.", model.MODE_FORMS),
                           ("c.", {f.key for r in model.RECIPES for f in (*r.fields, *r.columns)})):
        assert not has(*(prefix + v for v in values))
    used = {k for n, text in source.items() if "frontend" in n for k in re.findall(r'(?:words|label|button|bind|field|select|_box)\((?:[\w.]+, )?"([\w.]+)"', text)}
    assert not [k for k in has(*used) if not k.endswith((".", "_"))]
    assert {name for name, spec in COMMANDS.items() if spec["access"] == "approved_write"} == {"mod.creation.save_plan", "mod.creation.save_mod", "mod.creation.save_combined",
        "mod.creation.save_request", "mod.creation.save_tool", "mod.creation.save_tool_mod", "mod.creation.write_tool"}


def test_outside_programs_can_read_but_not_save():
    from dd_viewer.api.methods import module_methods
    assert {m.name for m in module_methods() if "creation" in m.name} == {"creation.ids", "creation.plans", "creation.samples", "creation.requests", "creation.places"}

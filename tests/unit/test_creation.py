"""Creation plans (checks, reviews, storage) and system recipes (files, refusals)."""
import json
import re
from pathlib import Path

import pytest

from dd_viewer.backend.localization.loc2 import compile_string_table
from dd_viewer.backend.services.creation import plans, recipes
from dd_viewer.backend.services.creation.service import COMMANDS, CreationService, create
from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage, PlanChanged
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SessionWorkspaceSaveStorage
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.models import creation as model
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

def make(recipe, mod_id="om", values=None, rows=None, known=None):
    form = recipes.start(recipe)
    base = recipes.blank_row(model.RECIPE_BY_ID[recipe])
    rows = form["rows"] if rows is None else [{**base, **r} for r in rows]
    return recipes.build(recipe, mod_id, "제목", {**form["values"], **(values or {})}, rows, known)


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
    store, scopes = index(tmp_path)[:2]
    allowed = tuple(s.ref.source_id for s in scopes)
    result = create(store).read(Query("creation.ids", "english"), allowed_sources=allowed)
    assert "tough" in result.data["quirk"] and result.data["town_event"] == ("fair",) and "skeleton_defender_A" in result.data["monster"]
    assert create(store).read(Query("creation.nothing", "english"), allowed_sources=allowed).errors


# ---------------------------------------------------------------- words

def test_every_word_has_text():
    assert TEXTS["ko"].keys() == TEXTS["en"].keys()
    has = lambda *keys: [k for k in keys if "alpha.creation." + k not in TEXTS["ko"]]
    source = {n: (SRC / n).read_text(encoding="utf-8") for n in ("backend/services/creation/plans.py", "backend/services/creation/recipes.py",
        "frontend/app/creation_panel.py", "frontend/app/creation_plan_view.py", "frontend/app/creation_system_view.py")}
    found = re.findall(r'add\([^,]*?"(?:error|warning|info)"(?: if [^,]*)?, "(\w+)"', source["backend/services/creation/plans.py"])
    assert len(found) > 15 and not has(*(f"f.{c}" for c in {*found, "support_engine", "support_external", "support_unknown", "ends", "no_end", "needs_missing"} - {"support_"}))
    built = re.findall(r'found\.add\("\w+", "(\w+)"', source["backend/services/creation/recipes.py"])
    assert len(built) > 25 and not has(*(f"b.{c}" for c in built))
    for prefix, values in (("k.", model.PLAN_KINDS), ("t.", model.TYPE_BY_ID), ("d.", model.DOMAINS), ("i.", model.INTENTS), ("p.", model.PROGRESS),
                           ("s.", model.SUPPORT), ("l.", model.LINK_KINDS), ("stat.", model.STATS), ("rule.", model.CONDITIONS), ("act.", model.ACTIONS),
                           ("carrier.", model.CARRIERS), ("tone.", model.TONES), ("recipe.", model.RECIPE_BY_ID), ("about.", model.RECIPE_BY_ID),
                           ("rows.", model.RECIPE_BY_ID), ("r.", ("none", "done", "stale")), ("sort.", ("disease", "quirk")), ("ending.", ("stay", "loop", "death")),
                           ("c.", {f.key for r in model.RECIPES for f in (*r.fields, *r.columns)})):
        assert not has(*(prefix + v for v in values))
    used = {k for n, text in source.items() if "frontend" in n for k in re.findall(r'(?:words|label|button|bind|field|select|_box)\((?:[\w.]+, )?"([\w.]+)"', text)}
    assert not [k for k in has(*used) if not k.endswith((".", "_"))]
    assert {name for name, spec in COMMANDS.items() if spec["access"] == "approved_write"} == {"mod.creation.save_plan", "mod.creation.save_mod", "mod.creation.save_combined"}


def test_outside_programs_can_read_but_not_save():
    from dd_viewer.api.methods import module_methods
    assert {m.name for m in module_methods() if "creation" in m.name} == {"creation.ids", "creation.plans"}

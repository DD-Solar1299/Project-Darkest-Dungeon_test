"""Mod Builder: merge rules, repeated ids, one combined mod and the hand-over to Export. Synthetic data only."""
import json
import xml.etree.ElementTree as ET
from uuid import UUID

import pytest

from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.backend.services.modding import mod_merge as mm
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SessionWorkspaceSaveStorage

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 8


def put(root, files, title=None):
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode())
    if title:
        (root / "project.xml").write_text(f"<project><Title>{title}</Title></project>")
    return root


def game(tmp_path, files):
    return put(tmp_path / "game", {"_windows/Darkest.exe": b"MZ", **files})


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def folder(path):
    return {"kind": "folder", "path": str(path)}


def plan(base, mods, **options):
    return mb.build([mb.open_folder(m) for m in mods], original=mb.Original(base), **options)


# ------------------------------------------------------------------ merge rules

def test_json_changes_of_both_mods_survive_and_conflicts_are_listed():
    base = {"rules": [{"id": "a", "n": 1, "m": 1}, {"id": "b", "n": 5}], "per": [1, 2, 3]}
    one = {"rules": [{"id": "a", "n": 2, "m": 1}, {"id": "b", "n": 5}, {"id": "c", "n": 9}], "per": [1, 4, 3]}
    two = {"rules": [{"id": "a", "n": 4, "m": 7}], "per": [1, 6, 8]}  # lacks b
    merge = mm.Merge()
    out = json.loads(merge.json("x.json", base, [("one", one), ("two", two)]))
    assert out == {"rules": [{"id": "a", "n": 2, "m": 7}, {"id": "b", "n": 5}, {"id": "c", "n": 9}], "per": [1, 4, 8]}
    assert [c["place"] for c in merge.conflicts] == ["rules[a].n", "per[1]"]
    assert merge.conflicts[0]["numbers"] == {"max": 4, "min": 2, "sum": 5}
    assert merge.restored == [{"file": "x.json", "place": "rules[b]", "mods": ["two"]}]
    assert [r["id"] for r in json.loads(mm.Merge(keep_base=False).json("x.json", base, [("one", one), ("two", two)]))["rules"]] == ["a", "c"]


@pytest.mark.parametrize("choice,expected", [({"mod": "two"}, 4), ({"number": "sum"}, 5), ({"original": True}, 1),
                                             ({"value": 77}, 77), ({"mod": "gone"}, 2)])
def test_conflict_choices(choice, expected):
    merge = mm.Merge(choices={"x.json|n": choice})
    assert json.loads(merge.json("x.json", {"n": 1}, [("one", {"n": 2}), ("two", {"n": 4})])) == {"n": expected}
    assert merge.conflicts[0]["chosen"] is (choice != {"mod": "gone"})


def test_changed_entry_without_id_is_not_doubled():
    base = {"g": [{"event": "e1", "chance": 1, "min": 0}, {"event": "e2", "chance": 1, "min": 0}]}
    one = {"g": [{"event": "e1", "chance": 3, "min": 0}, {"event": "e2", "chance": 1, "min": 0}, {"event": "e2", "chance": 9, "min": 9}]}
    two = {"g": [*base["g"], {"event": "n", "chance": 5, "min": 5}]}
    out = json.loads(mm.Merge().json("x.json", base, [("one", one), ("two", two)]))["g"]
    assert sorted((r["event"], r["chance"]) for r in out) == [("e1", 3), ("e2", 1), ("e2", 9), ("n", 5)]


def test_booleans_are_not_numbers_and_table_length_is_a_conflict():
    merge = mm.Merge(numeric="max")
    out = json.loads(merge.json("x.json", {"a": 1, "t": [1, 2]}, [("one", {"a": True, "t": [1, 2, 3]}), ("two", {"a": 5, "t": [9, 9]})]))
    assert out == {"a": True, "t": [1, 2, 3]} and len(merge.conflicts) == 2 and not merge.conflicts[0]["numbers"]


def test_darkest_merges_fields_and_effect_lists():
    base = '// skills\ncombat_skill: .id "smite" .level 0 .dmg 0% .atk 85% .effect "Stun 1" "Old"\ncombat_skill: .id "smite" .level 1 .dmg 5%\nresistances: .stun 40% .poison 30%\n'
    one = base.replace(".dmg 0%", ".dmg 10%").replace('"Old"', '"Old" "Mine"').replace(".stun 40%", ".stun 60%")
    two = base.replace(".dmg 0%", ".dmg 20%").replace(".atk 85%", ".atk 95%").replace(' "Old"', ' "Yours"').replace(".poison 30%", ".poison 5%")
    merge = mm.Merge(numeric="max")
    out = merge.darkest("h.info.darkest", base, [("one", one), ("two", two)])
    assert out.splitlines()[0] == "// skills"
    assert 'combat_skill: .id "smite" .level 0 .dmg 20% .atk 95% .effect "Stun 1" "Mine" "Yours"' in out
    assert "resistances: .stun 60% .poison 5%" in out and ".level 1 .dmg 5%" in out
    assert len(merge.conflicts) == 1 and merge.conflicts[0]["numbers"]["sum"] == "30%" and len(merge.joined) == 1


def test_darkest_continued_records_and_lost_lines():
    base = 'colour: .id "burn" .rgba 1 2 3 4\ncolour: .id "bleed" .rgba 1 1 1 1\n'
    one = 'colour: .id "bleed"\n  .rgba 9 9 9 9\n'
    two = 'colour: .id "bleed" .rgba 1 1 1 1\ncolour: .id "new" .rgba 5 5 5 5 // "x" note\n'
    merge = mm.Merge()
    lines = merge.darkest("base.colours.darkest", base, [("one", one), ("two", two)]).splitlines()
    assert lines[0] == 'colour: .id "burn" .rgba 1 2 3 4' and lines[1].endswith(".rgba 9 9 9 9") and '"new"' in lines[2]
    assert merge.restored[0]["mods"] == ["one", "two"] and not merge.conflicts


def test_mash_takes_one_table_and_adds_lines_with_new_monsters():
    base = "hall: .chance 1 .types bone_a bone_b\n"
    one = "hall: .chance 5 .types bone_a bone_b\n"
    two = "hall: .chance 7 .types bone_a bone_b\nhall: .chance 2 .types ghoul_x bone_a\n"
    path = "dungeons/crypts/crypts.1.mash.darkest"
    out = mm.Merge().mash(path, base, [("one", one), ("two", two)])
    assert out.splitlines() == ["hall: .chance 5 .types bone_a bone_b", "hall: .chance 2 .types ghoul_x bone_a"]
    picked = mm.Merge(choices={path + "|": {"mod": "two"}}).mash(path, base, [("one", one), ("two", two)])
    assert picked == two


def test_string_tables_merge_by_key():
    def table(**rows):
        return mm.load_table('<root><language id="english">' + "".join(f'<entry id="{k}"><![CDATA[{v}]]></entry>' for k, v in rows.items()) + "</language></root>")
    out = mm.Merge().table("localization/a.string_table.xml", mm.MISSING, [("one", table(a="A <b>", c="1")), ("two", table(b="B", c="2"))])
    assert {e.get("id"): e.text for e in ET.fromstring(out.encode()).iter("entry")} == {"a": "A <b>", "c": "1", "b": "B"}


# ------------------------------------------------------------------ plan

def test_patch_holds_only_what_the_game_would_lose(tmp_path):
    g = game(tmp_path, {"scripts/a.json": '{"x":1,"y":1}', "scripts/raid_settings.json": '{"t":[{"key":"k","v":1}]}'})
    one = put(tmp_path / "m1", {"scripts/A.json": '{"x":2,"y":1,}', "scripts/raid_settings.json": '{"t":[{"key":"p","v":1}]}',
                                "scripts/same.json": "{}", "fx/a.png": PNG + b"1", "heroes/h/h.info.darkest": "hero:\n"}, "One & co")
    two = put(tmp_path / "m2", {"scripts/a.json": '{"x":1,"y":5}', "scripts/raid_settings.json": '{"t":[{"key":"q","v":1}]}',
                                "scripts/same.json": "{}", "fx/a.png": PNG + b"2"}, "Two")
    before = {f: snapshot(f) for f in (g, one, two)}
    made = plan(g, [one, two])
    assert sorted(made.files) == [mb.README, "project.xml", "scripts/a.json"]  # the game's own spelling of the path
    assert json.loads(made.files["scripts/a.json"]) == {"x": 2, "y": 5}
    assert {n["code"] for n in made.merge.notes} >= {"trailing_comma", "engine_merged"}
    assert ET.fromstring(made.files["project.xml"]).find("ItemDescription").text.endswith("Place it ABOVE: One & co, Two.")
    # The picture is a decision too: the top mod's is already used, the other one goes into the patch.
    [conflict] = [c for c in made.merge.conflicts if c["kind"] == "file"]
    chosen = plan(g, [one, two], choices={conflict["id"]: {"mod": "Two"}})
    assert chosen.files["fx/a.png"] == PNG + b"2" and not chosen.blocked
    assert {f: snapshot(f) for f in before} == before


def test_whole_mod_has_every_picked_feature_once(tmp_path):
    g = game(tmp_path, {"scripts/raid_settings.json": '{"t":[{"key":"k","v":1}]}', "shared/copy.json": '{"a":1}'})
    one = put(tmp_path / "m1", {"heroes/kn/kn.info.darkest": "hero: .id kn\n", "heroes/kn/icon.png": PNG,
                                "upgrades/heroes/kn.upgrades.json": '{"trees":[]}', "shared/copy.json": '{"a":1}',
                                "scripts/raid_settings.json": '{"t":[{"key":"p","v":1}]}', "README.txt": "x"}, "One")
    two = put(tmp_path / "m2", {"monsters/gh/gh.info.darkest": "info: .hp 5\n", "trinkets/t.entries.trinkets.json": '{"entries":[],}',
                                "scripts/raid_settings.json": '{"t":[{"key":"q","v":1}]}'}, "Two")
    made = plan(g, [one, two], mode="whole", title="합본")
    assert sorted(made.files) == [mb.README, "heroes/kn/icon.png", "heroes/kn/kn.info.darkest", "monsters/gh/gh.info.darkest",
                                  "project.xml", "scripts/raid_settings.json", "trinkets/t.entries.trinkets.json",
                                  "upgrades/heroes/kn.upgrades.json"]
    assert [r["key"] for r in json.loads(made.files["scripts/raid_settings.json"])["t"]] == ["p", "q"]
    assert not made.blocked and {"file": "trinkets/t.entries.trinkets.json", "code": "syntax_repaired"} in made.merge.notes
    less = plan(g, [one, two], mode="whole", excluded={"One": ["hero:kn"], "Two": ["trinket"]})
    assert sorted(p for p in less.files if "/" in p) == ["monsters/gh/gh.info.darkest", "scripts/raid_settings.json"]


def test_same_id_in_other_file_keeps_the_ingame_winner(tmp_path):
    g = game(tmp_path, {"effects/base.effects.darkest": 'effect: .name "B" .chance 1%\n'})
    top = put(tmp_path / "m1", {"effects/a.effects.darkest": 'effect: .name "X" .chance 10%\neffect: .name "B" .chance 50%\n',
                                "shared/buffs/a.buffs.json": '{"buffs":[{"id":"b","amount":1}]}'}, "Top")
    low = put(tmp_path / "m2", {"effects/z.effects.darkest": 'effect: .name "X" .chance 99%\n',
                                "shared/buffs/z.buffs.json": '{"buffs":[{"id":"b","amount":9},{"id":"c","amount":3}]}'}, "Low")
    made = plan(g, [top, low], mode="whole")
    # z.* is read after a.* inside one mod, so without alignment the lower mod would win.
    assert b'"X" .chance 10%' in made.files["effects/z.effects.darkest"]
    assert json.loads(made.files["shared/buffs/z.buffs.json"])["buffs"] == [{"id": "b", "amount": 1}, {"id": "c", "amount": 3}]
    assert {(a["id"], a["mod"]) for a in made.aligned} == {("X", "Top"), ("b", "Top")}
    # A patch lifts base.effects above "Top"; the entry nobody changed there must not undo Top's "B".
    one = put(tmp_path / "m3", {"effects/base.effects.darkest": 'effect: .name "B" .chance 1%\neffect: .name "N" .chance 2%\n'}, "N")
    two = put(tmp_path / "m4", {"effects/base.effects.darkest": 'effect: .name "B" .chance 1%\neffect: .name "M" .chance 2%\n'}, "M")
    patch = plan(g, [top, one, two])
    assert b'"B" .chance 50%' in patch.files["effects/base.effects.darkest"]


def test_broken_lines_of_the_original_game_do_not_block_the_result(tmp_path):
    odd = 'colour: .id "edit"  ".darkness\t0.4 .saturation 0.0\n.\n'
    g = game(tmp_path, {"colours/base.colours.darkest": odd})
    mods = [put(tmp_path / n, {"colours/base.colours.darkest": odd + f'colour: .id "{n}" .rgba 1 1 1 1\n'}, n) for n in ("a", "b")]
    made = plan(g, mods)
    lines = made.files["colours/base.colours.darkest"].decode().splitlines()
    assert not made.blocked and lines[0].split() == ["colour:", ".id", '"edit"', ".darkness", "0.4", ".saturation", "0.0"]
    assert [n["line"].split()[0] for n in made.merge.notes if n["code"] == "line_repaired"] == ["colour:", "."]
    assert mm.repair("x.darkest", "colour: .id a\nstray words\n") == ("colour: .id a\n// stray words\n", ["stray words"])


def test_records_switched_off_with_block_comments_stay_off(tmp_path):
    text = ('effect: .name "a" .chance 1\n/* off for now\neffect: .name "a" .chance 9\n*/\n'
            'effect: .name "b" .chance 2 /* was 5 */\n//**** title ****\n')
    fixed, changed = mm.repair("effects/x.effects.darkest", text)
    assert [k for k, _ in mm.darkest_lines(fixed) if k] == ["effect", "effect"] and ".chance 9" in fixed
    assert '// effect: .name "a" .chance 9' in fixed.splitlines() and changed == ["/* off for now", 'effect: .name "b" .chance 2 /* was 5 */']
    assert mm.without_blocks("/* never closed\neffect: .name a\n")[1] == []
    mod = put(tmp_path / "m", {"effects/x.effects.darkest": text}, "m")
    made = plan(None, [mod], mode="whole")
    assert not made.blocked
    assert mb._definitions("effect", made.files["effects/x.effects.darkest"])["a"].endswith(".chance 1")


def test_patch_for_one_mod_brings_back_missing_original_entries(tmp_path):
    quirks, other = "shared/quirk/quirk_library.json", "scripts/a.json"
    base = game(tmp_path, {quirks: '{"quirks":[{"id":"a"},{"id":"b"}]}', other: '{"x":1,"y":2}'})
    old = put(tmp_path / "old", {quirks: '{"quirks":[{"id":"a","n":1}]}', other: '{"x":3}'}, "Old, Mod")
    made = plan(base, [old])
    assert [r["path"] for r in made.rows] == [quirks]  # only shared lists: other files may leave entries out on purpose
    assert json.loads(made.files[quirks]) == {"quirks": [{"id": "a", "n": 1}, {"id": "b"}]}
    colours = "colours/base.colours.darkest"
    put(tmp_path / "game", {colours: "colour: .id a .rgba 1\ncolour: .id burn .rgba 2\n"})
    put(old, {colours: "colour: .id a .rgba 9"})
    assert plan(base, [old]).files[colours] == b"colour: .id a .rgba 9\ncolour: .id burn .rgba 2\n"
    whole = put(tmp_path / "ok", {quirks: '{"quirks":[{"id":"a","n":1},{"id":"b"}]}'}, "Fine")
    assert not plan(base, [whole]).files and not plan(base, [old], keep_base=False).files
    out = put(tmp_path / "patch", made.files)
    rows = mb.ModBuilderService().inspect_all([folder(old), folder(out), folder(tmp_path / "gone")])
    assert [(r["refused"], r["info"] and r["info"]["patch"]) for r in rows] == [(None, False), (None, True), ("folder_missing", None)]


def test_merged_texts_do_not_keep_the_old_loc2(tmp_path):
    table = '<root><language id="koreana"><entry id="{}"><![CDATA[x]]></entry></language></root>'
    mods = [put(tmp_path / n, {"localization/t.string_table.xml": table.format(n), "localization/t_koreana.loc2": n,
                               "localization/other_koreana.loc2": "same"}, n) for n in ("a", "b")]
    made = plan(None, mods, mode="whole")
    assert "localization/t_koreana.loc2" not in made.files and "localization/other_koreana.loc2" in made.files
    assert {"file": "localization/t_koreana.loc2", "code": "loc2_rebuilt"} in made.merge.notes
    alone = plan(None, mods[:1], mode="whole")
    assert "localization/t_koreana.loc2" in alone.files


def test_dlc_files_are_the_original_of_a_mod_that_changes_them(tmp_path):
    cc = "dlc/580100_crimson_court/features/crimson_court/"
    base = game(tmp_path, {"q/n.json": '{"n": 1}', cc + "q/N.json": '{"n": 1, "m": 2}', cc + "q/cc.json": '{"a": 1, "b": 1, "c": 1}',
                           "dlc/000000_fan_mod/q/fan.json": "{}", "scripts/raid_settings.json": '{"t": []}',
                           cc + "scripts/raid_settings.json": '{"u": []}'})
    original = mb.Original(base)
    assert original.read("q/cc.json")[0] == "q/cc.json" and original.read("q/n.json") == ("q/N.json", b'{"n": 1, "m": 2}')
    assert original.read("q/fan.json") == (None, None)
    assert original.read("scripts/raid_settings.json")[1] == b'{"t": []}'
    one = put(tmp_path / "one", {"q/cc.json": '{"a": 2, "b": 1, "c": 1}', "q/n.json": '{"n": 1}'}, "one")
    two = put(tmp_path / "two", {"q/cc.json": '{"a": 1, "b": 3}'}, "two")
    made = plan(base, [one, two], mode="whole")
    assert json.loads(made.files["q/cc.json"]) == {"a": 2, "b": 3, "c": 1} and not made.merge.conflicts
    # The base game's copy would lose to the DLC copy, so a mod that puts it back is not "unchanged".
    assert json.loads(made.files["q/N.json"]) == {"n": 1}


def test_unreadable_file_is_taken_whole_and_reported(tmp_path):
    one = put(tmp_path / "m1", {"scripts/a.json": "{broken"}, "One")
    two = put(tmp_path / "m2", {"scripts/a.json": '{"a":1}'}, "Two")
    made = plan(None, [one, two], mode="whole")
    assert made.blocked == [("scripts/a.json", "ERROR")] and made.merge.conflicts[0]["kind"] == "file"
    fixed = plan(None, [one, two], mode="whole", choices={"scripts/a.json|": {"mod": "Two"}})
    assert not fixed.blocked and fixed.files["scripts/a.json"] == b'{"a":1}'


def test_inputs_that_are_refused(tmp_path):
    g = game(tmp_path, {"scripts/a.json": "{}"})
    mods = put(tmp_path / "mods", {"m/scripts/a.json": "{}"})
    service = mb.ModBuilderService()
    m = put(tmp_path / "m", {"scripts/a.json": "{}"}, "M")
    for sources, options, reason in (([folder(g), folder(m)], {}, "game_folder"), ([folder(mods), folder(m)], {}, "not_a_mod"),
                                     ([folder(m)], {}, "mod_count"), ([folder(m), folder(m)], {}, "same_name"),
                                     ([folder(tmp_path / "none")], {}, "folder_missing"),
                                     ([folder(m)], {"mode": "whole", "game": str(m)}, "not_the_game"),
                                     ([folder(m)], {"mode": "whole", "choices": {"a|b": {"value": "x\ny"}}}, "bad_choice"),
                                     ([{"kind": "saved", "id": "nope"}], {}, "saved_missing")):
        assert service.plan(sources, **options)["refused"] == reason


# ------------------------------------------------------------------ hand-over to Export

def test_saved_result_is_exported_and_can_be_combined_again(tmp_path):
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.settings.workspace_export import export_project
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    events = "campaign/town_events/x.town_events.events.json"
    one = put(tmp_path / "m1", {"heroes/kn/kn.info.darkest": "hero: .id kn\n", "heroes/kn/icon.png": PNG, events: "{}"}, "One")
    two = put(tmp_path / "m2", {"monsters/gh/gh.info.darkest": "info: .hp 5\n"}, "Two")
    saves = FileWorkspaceSaveStorage(tmp_path / "app")
    service = mb.ModBuilderService(saves)
    sources, options = [folder(one), folder(two)], {"mode": "whole", "title": "Both"}
    digest = service.plan(sources, **options)["plan"]["digest"]
    assert service.save(sources, "0" * 64, **options)["refused"] == "changed_since_preview" and not saves.list()
    done = service.save(sources, digest, **options)
    assert done["refused"] is None and done["next"] == "dd1://data.export"
    project = saves.get(UUID(done["workspace_id"]))
    out = export_project(tmp_path / "app", project, inspect=LexicalSerializer(classify=classify, parse=parse_bytes).inspect)
    assert not out.blocked
    made = snapshot(tmp_path / "app" / "exports")
    manifest = json.loads(next(v for k, v in made.items() if k.endswith("manifest.json")))
    assert {r["path"]: r["checked"] for r in manifest["files"]}["heroes/kn/icon.png"] is False
    assert any(k.endswith("heroes/kn/icon.png") for k in made)
    [row] = service.saved_copies()
    again = service.inspect({"kind": "saved", "id": row["id"]})
    assert row["title"] == "Both" and [f["key"] for f in again["features"]] == ["event", "hero:kn", "monster:gh"]
    assert mb.ModBuilderService(SessionWorkspaceSaveStorage()).save(sources, digest, **options)["refused"] == "no_app_data"


def test_export_still_blocks_unknown_and_fake_files(tmp_path):
    from uuid import uuid4
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.settings.workspace_export import file_problem
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.shared.models.workspace import WorkspaceFile
    inspect = LexicalSerializer(classify=classify, parse=parse_bytes).inspect
    check = lambda path, raw: file_problem(inspect, uuid4(), WorkspaceFile(uuid4(), path, raw))
    assert check("a.dll", b"MZ") == ("UNSUPPORTED", False) and check("a.png", b"no") == ("ERROR", False)
    assert check("a.png", PNG) == (None, False) and check("a.json", b"{}") == (None, True)

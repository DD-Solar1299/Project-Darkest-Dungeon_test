"""Hamlet service and town mod maker on synthetic town files (layouts follow observed formats)."""
import json
import re
import struct
import zlib
from pathlib import Path

import pytest

from dd_viewer.backend.services.hamlet import json_text, mod_maker
from dd_viewer.backend.services.hamlet.service import COMMANDS, HamletService, dialogue_group
from dd_viewer.backend.services.hamlet.tables import read_layout
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.hamlet import SCREENS
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import index, put, scope

TAVERN = b'''{
\t"on_start_town_visit_priority" : 2,
\t"requirements": { "number_of_quests_finished": 1, "highest_dungeon_level": 0 },
\t"custom_unknown": "keep me",
\t"data": { "activities": [ { "id": "bar", "data": {
\t\t"cost_upgrades": [ { "amount": 1000 }, { "amount":  900, "upgrade_tree_id": "tavern.bar", "upgrade_requirement_code": "a" } ],
\t\t"slot_upgrades": [ { "number_of_slots": 1 } ] } } ] }
}'''
UPGRADES = b'''{ "trees": [ { "id": "tavern.bar", "is_instanced": false, "tags": [], "requirements": [
  { "code": "a", "currency_cost": [ { "type": "deed", "amount": 3 } ], "prerequisite_requirements": [], "prerequisite_resolve_level": 0 } ] } ] }'''
EVENTS = b'''{
    "events": [
        { "id": "dry_week", "base_chance": 10.0, "cooldown": 3, "is_unique" : false,
          "requirements": { "minimum_week": 4, "hero_level_counts": [ { "level": 1, "count": 2 } ] },
          "tone": "bad", "sprite": "town_event_dry", "sprite_attachment": "statue",
          "data": [ { "type": "activity_lock", "string_data": "bar", "number_data": 0.0 } ] },
        { "id": "new_blood", "base_chance": 5.0, "requirements": {}, "tone": "good",
          "data": [ { "type": "bonus_recruit", "string_data": "crusader", "number_data": 1.0 } ] }
    ]
}'''
DISTRICTS = b'''{ "enabled": true, "buildings": [ { "name": "bank",
  "render_data": { "sprite_paths": [ "fx/town_district_bank/town_district_bank.sprite.skel", "fx/gone/gone.sprite.skel" ], "town_priority": 1 },
  "currency_cost": [ { "type": "deed", "amount": 30 } ],
  "buff_list": [ { "type": "DistrictHeroBuffData", "name": "calm", "hero_type_tags": [], "buff_list": [ "bank_calm" ] } ] } ] }'''
LAYOUT = b'''town_screen_layout:
\t.roster_list_pos\t1600 0
    .camera_position 960 540 -1000
tavern_layout:
    .pos3d\t100 200 0
\t.bbox_offset\t10 -20
\t.bbox_size\t300 100
statue_layout: .pos3d 960 540 1000 .bbox_offset 0 0 .bbox_size 200 100
sky_layout:
\t.pos1 0.0 -25
'''
RENDER = b'''{ "display_states": [ { "name": "regular", "background_texture": "campaign/town/town_bg.png" } ] }'''
LOC = '''<?xml version="1.0" encoding="UTF-8"?>
<root><language id="english">
<entry id="town_name_tavern"><![CDATA[Tavern]]></entry>
<entry id="town_event_title_dry_week"><![CDATA[Dry Week]]></entry>
<entry id="town_event_description_dry_week"><![CDATA[No drinks.]]></entry>
<entry id="str_bank_title"><![CDATA[Bank]]></entry>
<entry id="str_bank_buff_calm"><![CDATA[Calmer heroes]]></entry>
</language><language id="koreana">
<entry id="town_name_tavern"><![CDATA[여관]]></entry>
<entry id="building_verbose_tavern"><![CDATA[쉬는 곳]]></entry>
<entry id="str_tavern_idle"><![CDATA[어서 오시오]]></entry>
<entry id="str_bar_committed"><![CDATA[한 잔 하지]]></entry>
<entry id="str_barbarian_idle"><![CDATA[관계없는 글]]></entry>
<entry id="str_vo_town_upgrade_tavern_01_0"><![CDATA[내레이션 글]]></entry>
</language></root>'''.encode()


def png(width=4, height=2, color=10):
    chunk = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    rows = b"".join(b"\0" + bytes((color, 20, 30)) * width for _ in range(height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def town(root):
    put(root, "campaign/town/buildings/tavern/tavern.building.json", TAVERN)
    put(root, "upgrades/town/tavern.upgrades.json", UPGRADES)
    put(root, "campaign/town_events/base.town_events.events.json", EVENTS)
    put(root, "campaign/town/districts/base.districts.json", DISTRICTS)
    put(root, "campaign/town/town.layout.darkest", LAYOUT)
    put(root, "campaign/town/town_render_data.json", RENDER)
    put(root, "campaign/town/town_bg.png", png())
    put(root, "campaign/town/buildings/tavern/tavern.character.png", png())
    put(root, "campaign/town/town_event/town_event.image_dry_week.png", png())
    put(root, "fx/town_district_bank/town_district_bank.sprite.skel", b"skel")
    put(root, "localization/town.string_table.xml", LOC)


def base_town(tmp):
    s = scope(tmp / "town")
    town(s.root)
    return s


def town_mod(tmp):
    s = scope(tmp / "town_mod", SourceType.LOCAL_MOD)
    put(s.root, "campaign/town/buildings/tavern/com.tavern.building.json", TAVERN.replace(b"900", b"500"))
    put(s.root, "wrapped/campaign/town_events/extra.events.json", EVENTS.replace(b"dry_week", b"odd_week"))
    put(s.root, "campaign/town/districts/empty.districts.json", b"")
    put(s.root, "campaign/town/buildings/tavern/tavern.character.png", png(color=200))
    return s


@pytest.fixture
def hamlet(tmp_path):
    store, scopes = index(tmp_path, base_town, town_mod)
    service, ids = HamletService(store), tuple(s.ref.source_id for s in scopes)

    def read(screen, text=None, language="koreana", allowed=ids, **filters):
        return service.read(Query("hamlet." + screen, language, text=text, filters=filters), allowed_sources=allowed, scopes=scopes)
    read.scopes = scopes
    return read


def sections(detail):
    out = {}
    for s in detail.sections:
        out.setdefault(s.title_key.split("alpha.hamlet.")[1], s)
    return out


def test_layout_reader_accepts_multi_line_and_single_line_blocks():
    layout = read_layout(LAYOUT.decode())
    assert layout["tavern_layout"] == {"pos3d": "100 200 0", "bbox_offset": "10 -20", "bbox_size": "300 100"}
    assert layout["statue_layout"]["bbox_size"] == "200 100"
    assert layout["sky_layout"] == {"pos1": "0.0 -25"}


def test_list_shows_every_source_and_uses_the_folder_as_building_id(hamlet):
    data = hamlet("viewer").data
    taverns = [i for i in data.items if i.data_id == "tavern"]
    assert len(taverns) == 2 and {i.name for i in taverns} == {"여관"}
    assert {i.name_status for i in taverns} == {"OK", "FALLBACK_SOURCE"}
    assert {i.kind for i in data.items} == {"town", "building", "district", "event"}
    assert [i.data_id for i in hamlet("viewer", text="dry").data.items] == ["dry_week"]
    assert {i.kind for i in hamlet("viewer", kind="district").data.items} == {"district"}
    assert hamlet("viewer", allowed=()).data.items == ()
    assert hamlet("nope").status is ResultStatus.ERROR
    assert hamlet("viewer", kind="event", id="missing").status is ResultStatus.ERROR


def test_viewer_building_shows_costs_and_links(hamlet):
    detail = hamlet("viewer", kind="building", id="tavern").data
    s = sections(detail)
    assert ("number_of_quests_finished", "1") in s["section.unlock"].rows
    assert ("cost_upgrades[2]", "amount 900  ← tavern.bar a") in s["section.facility"].rows
    assert ("code a", "deed 3") in s["section.tree"].rows
    assert parse_address(s["section.events"].links[0].address).param("id") == "dry_week"
    assert detail.description == "쉬는 곳"
    assert "keep me" in detail.documents[0].text
    assert any(l.address.startswith("dd1://hamlet.settings?kind=building&id=tavern") for l in detail.links)


def test_mod_building_compares_with_base_and_old_file_name_address_still_opens(hamlet):
    mod = str(hamlet.scopes[2].ref.source_id)
    detail = hamlet("viewer", id="com.tavern", source=mod).data
    assert detail.item.data_id == "tavern"
    assert [v for _, v in sections(detail)["section.compare"].rows] == ["900 → 500"]
    assert len(detail.other_sources) == 1


def test_viewer_event_and_district(hamlet):
    event = sections(hamlet("viewer", kind="event", id="new_blood").data)["section.actions"]
    assert event.rows == (("bonus_recruit", "crusader · 1.0"),)
    assert parse_address(event.links[0].address).param("q") == "crusader"
    lock = sections(hamlet("viewer", kind="event", id="dry_week").data)["section.actions"]
    assert parse_address(lock.links[0].address).param("id") == "tavern"
    bank = sections(hamlet("viewer", kind="district", id="bank").data)
    assert bank["section.cost"].rows == (("deed", "30"),)
    assert ("text", "Calmer heroes") in bank["section.district_effect"].rows


def test_problem_files_are_flagged_not_hidden(hamlet):
    odd = hamlet("viewer", kind="event", id="odd_week").data
    assert [k.rsplit(".", 1)[1] for k, _ in odd.warnings] == ["nested", "file_name"]
    mod = str(hamlet.scopes[2].ref.source_id)
    whole = hamlet("viewer", kind="town", id="town", source=mod).data
    assert ("alpha.hamlet.warn.unreadable", "campaign/town/districts/empty.districts.json") in whole.warnings


def test_map_is_projected_from_placement(hamlet):
    data = hamlet("list", id="tavern").data.town_map
    boxes = {b.building_id: b for b in data.boxes}
    assert (boxes["tavern"].x, boxes["tavern"].y, boxes["tavern"].w, boxes["tavern"].h) == (110, 800, 300, 100)
    assert (boxes["statue"].x, boxes["statue"].w) == (960, 100)          # twice as far, half as large
    assert boxes["tavern"].name == "여관" and data.background.status == "PNG_READY" and not data.borrowed
    mod = str(hamlet.scopes[2].ref.source_id)
    assert hamlet("list", id="tavern", source=mod).data.town_map.borrowed


def test_build_reports_missing_look_files(hamlet):
    rows = dict(sections(hamlet("build", kind="district", id="bank").data)["section.looks"].rows)
    assert rows["fx/gone/gone.sprite.skel"] == "✕"
    assert rows["fx/town_district_bank/town_district_bank.sprite.skel"] != "✕"
    whole = sections(hamlet("build", kind="town", id="town", source=str(hamlet.scopes[1].ref.source_id)).data)
    assert "tavern" in dict(whole["section.placements"].rows)


def test_codex_groups_dialogue_and_matches_whole_words(hamlet):
    s = sections(hamlet("codex", kind="building", id="tavern").data)
    assert ("str_tavern_idle", "어서 오시오") in s["dialogue.idle"].rows
    assert ("str_bar_committed", "한 잔 하지") in s["dialogue.status"].rows
    assert "dialogue.narration" in s
    assert "관계없는 글" not in str(s)
    found = sections(hamlet("codex", kind="building", id="tavern", text="어서").data)
    assert "dialogue.idle" in found and "dialogue.status" not in found
    assert dialogue_group("abbot+str_bar_rejection") == "rejection"


def test_skin_loads_pictures_and_compares_with_base(hamlet):
    event = hamlet("skin", kind="event", id="dry_week").data
    assert [(i.group, i.image.status) for i in event.images] == [("alpha.hamlet.image.event", "PNG_READY")]
    mod = hamlet("skin", kind="building", id="tavern", source=str(hamlet.scopes[2].ref.source_id)).data.images[0]
    assert mod.base_state == "changed" and mod.base_image.status == "PNG_READY"


def test_every_screen_answers_for_every_listed_record(hamlet):
    for screen in SCREENS:
        for item in hamlet(screen).data.items:
            result = hamlet(screen, kind=item.kind, id=item.data_id, source=item.source_id)
            assert result.status is ResultStatus.OK, (screen, item)
    assert all(c["access"] == "read" for c in COMMANDS.values())


# -- lexical JSON ---------------------------------------------------------

def test_edit_changes_only_the_value():
    text = TAVERN.decode()
    out = mod_maker.edit(text, "set", ("data", "activities", 0, "data", "cost_upgrades", 1, "amount"), "750")
    assert out == text.replace("900", "750")
    for bad in ("abc", "", "1e999", "01", "NaN"):
        with pytest.raises(ValueError):
            mod_maker.edit(text, "set", ("on_start_town_visit_priority",), bad)
    quoted = mod_maker.edit(text, "set", ("custom_unknown",), 'a "b"\n')
    assert json.loads(quoted)["custom_unknown"] == 'a "b"\n'


def test_copy_and_remove_items_keep_valid_json():
    text = EVENTS.decode()
    twice = json_text.copy_item(text, ("events", 0))
    assert [e["id"] for e in json.loads(twice)["events"]] == ["dry_week", "dry_week", "new_blood"]
    for i, left in ((0, ["new_blood"]), (1, ["dry_week"])):
        assert [e["id"] for e in json.loads(json_text.remove_item(text, ("events", i)))["events"]] == left
    only = json_text.remove_item(text, ("events", 0, "data", 0))
    assert json.loads(only)["events"][0]["data"] == []
    with pytest.raises(ValueError):
        json_text.remove_item(text, ("events", 0, "id"))


@pytest.mark.parametrize("bad", ['{"a":1,}', '{"a":1 "b":2}', "[1", '{"a":1,"a":2}', "{} x", "", '{"a":01}'])
def test_scan_refuses_broken_json(bad):
    with pytest.raises(ValueError):
        json_text.scan(bad)


# -- mod maker ------------------------------------------------------------

def documents(detail, **edits):
    return [{"path": d.path, "pointer": d.pointer, "original": d.text, "current": d.text} for d in detail.documents]


def test_override_keeps_the_path_and_every_other_byte(hamlet, tmp_path):
    detail = hamlet("settings", kind="building", id="tavern").data
    docs = documents(detail)
    assert [d["path"] for d in docs] == ["campaign/town/buildings/tavern/tavern.building.json", "upgrades/town/tavern.upgrades.json"]
    known = dict(detail.known)
    assert not mod_maker.plan("building", "tavern", "override", docs, known=known)["ok"]      # nothing changed
    docs[1]["current"] = mod_maker.edit(docs[1]["current"], "set", ("trees", 0, "requirements", 0, "currency_cost", 0, "amount"), "1")
    made = mod_maker.plan("building", "tavern", "override", docs, texts={"koreana": {"title": "새 여관"}}, known=known)
    assert made["ok"], made["findings"]
    service = mod_maker.HamletModService()
    result = service.write(made, str(tmp_path / "out"))
    assert result["refused"] is None
    assert sorted(result["written"]) == ["localization/tavern.string_table.xml", "project.xml", "upgrades/town/tavern.upgrades.json"]
    assert (tmp_path / "out/upgrades/town/tavern.upgrades.json").read_bytes() == UPGRADES.replace(b'"amount": 3', b'"amount": 1')
    assert "town_name_tavern" in (tmp_path / "out/localization/tavern.string_table.xml").read_text("utf-8")
    assert service.write(made, str(tmp_path / "out"))["refused"] == "not_empty"


def test_unknown_references_and_negative_values_block(hamlet):
    detail = hamlet("settings", kind="event", id="dry_week").data
    known, docs = dict(detail.known), documents(detail)
    docs[0]["current"] = mod_maker.edit(docs[0]["current"], "set", ("events", 0, "data", 0, "string_data"), "casino")
    made = mod_maker.plan("event", "dry_week", "override", docs, known=known)
    assert not made["ok"] and any(f["key"].endswith("unknown_activity") and f["level"] == "error" for f in made["findings"])
    made = mod_maker.plan("event", "dry_week", "override", docs, known={**known, "base": ()})  # base game not read
    assert made["ok"] and any(f["key"].endswith("unknown_activity") and f["level"] == "warning" for f in made["findings"])
    docs = documents(detail)
    docs[0]["current"] = mod_maker.edit(docs[0]["current"], "set", ("events", 0, "cooldown"), "-1")
    assert not mod_maker.plan("event", "dry_week", "override", docs, known=known)["ok"]


def test_new_event_and_district_are_read_back_by_the_service(hamlet, tmp_path):
    root = tmp_path / "made"
    for kind, old, new in (("event", "dry_week", "wet_week"), ("district", "bank", "vault")):
        detail = hamlet("settings", kind=kind, id=old).data
        source = detail.documents[0]
        path, text, pointer = mod_maker.start_new(kind, new, source.text, source.pointer)
        made = mod_maker.plan(kind, new, "new", [{"path": path, "pointer": pointer, "original": None, "current": text}],
                              texts={"english": {"title": "Made"}}, known=dict(detail.known))
        assert made["ok"], made["findings"]
        assert mod_maker.write(made, root / kind)["refused"] is None

    def made_scope(name):
        def build(tmp):
            return scope(root / name, SourceType.LOCAL_MOD)
        return build
    store, scopes = index(tmp_path / "again", made_scope("event"), made_scope("district"))
    read = HamletService(store).read(Query("hamlet.settings", "english"), allowed_sources=[s.ref.source_id for s in scopes], scopes=scopes)
    assert {("event", "wet_week", "Made"), ("district", "vault", "Made")} <= {(i.kind, i.data_id, i.name) for i in read.data.items}
    detail = hamlet("settings", kind="event", id="dry_week").data
    assert mod_maker.check_id("event", "DRY", ())[0]["level"] == "error"
    assert mod_maker.check_id("event", "dry_week", dict(detail.known)["event"])
    assert mod_maker.check_id("building", "inn")[0]["key"].endswith("new_kind")
    json.loads(mod_maker.start_new("event", "blank_one")[1])


def test_write_refuses_unsafe_targets_and_cleans_up(tmp_path, monkeypatch):
    made = {"ok": True, "files": [{"path": "a/b.json", "content": "{}"}, {"path": "c.json", "content": "{}"}]}
    game = tmp_path / "game"
    put(game, "Darkest.exe", b"")
    assert mod_maker.write(made, game / "mods" / "x")["refused"] == "game_folder"
    assert mod_maker.write(made, tmp_path / "steamapps" / "x")["refused"] == "steam_library"
    assert mod_maker.write(made, "relative")["refused"] == "not_absolute"
    assert mod_maker.write(made, tmp_path / "app" / "x", protected=(tmp_path / "app",))["refused"] == "source_or_program_folder"
    assert mod_maker.write({"ok": True, "files": [{"path": "../up.json", "content": ""}]}, tmp_path / "o")["refused"] == "unsafe_path"
    assert mod_maker.write({**made, "ok": False}, tmp_path / "o")["refused"] == "plan_has_errors"
    broken = {"ok": True, "files": [*made["files"], {"path": "c.json", "content": "again"}]}      # second open fails
    assert mod_maker.write(broken, tmp_path / "o")["refused"] == "io_error"
    assert not (tmp_path / "o").exists()


def test_every_ui_key_used_by_the_hamlet_files_exists():
    root = Path(mod_maker.__file__).parents[3]
    strings = json.loads((root / "modules/hamlet.json").read_text("utf-8"))
    assert strings["ko"].keys() == strings["en"].keys()
    files = ["frontend/app/hamlet_panel.py", "frontend/app/hamlet_settings.py", "shared/models/hamlet.py",
             *(f"backend/services/hamlet/{n}.py" for n in ("service", "tables", "mod_maker"))]
    text = "\n".join((root / f).read_text("utf-8") for f in files)
    used = {k for k in re.findall(r'"(alpha\.hamlet\.[a-z_0-9.]+)"', text) if not k.endswith((".", "_"))}
    used |= {"alpha.hamlet.section." + k for k in re.findall(r'_S \+ "([a-z_]+)"\s*[,)]', text)}
    used |= {"alpha.hamlet.note." + k for k in re.findall(r'_N \+ "([a-z_]+)"', text)}
    used |= {"alpha.hamlet.make." + k for k in re.findall(r'_finding\("\w+", "([a-z_]+)"', text) if not k.endswith((".", "_"))}
    used |= {"alpha.hamlet.make." + k for k in re.findall(r'self\.say\("([a-z_]+)"', (root / files[1]).read_text("utf-8")) if not k.endswith((".", "_"))}
    prefixes = ("alpha.hamlet", "alpha.hamlet.f", "alpha.hamlet.make", "alpha.hamlet.base", "alpha.hamlet.go")
    assert {k for k in used if k not in strings["ko"] and k not in prefixes} == set()

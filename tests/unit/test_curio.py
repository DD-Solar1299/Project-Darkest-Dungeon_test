"""Curio service and curio mod planner. Synthetic files in the observed layout; no game files."""
import csv
import io

import pytest

from dd_viewer.backend.localization.loc2 import encode_text, key_hash, read_loc2
from dd_viewer.backend.services.common.curio import COMMANDS, create
from dd_viewer.backend.services.modding import curio_mod as cm
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models import curio as m
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import _png, index, put, scope


def _row(**cells):
    row = [""] * m.COLUMNS
    for column, value in cells.items():
        row[int(column[1:])] = value
    return row


def _block(number, title, alignment, curio_id, tags, results, items):
    """The 16-row block of the base library: fixed result rows, then four item rows."""
    rows = [_row(c1=str(number), c2=title, c4=alignment),
        _row(c2="ID STRING", c4="RESULT TYPES", c5="WEIGHT", c6="% CHANCE", c7="RESULT 1", c17="STRING", c18="NOTES")]
    heads = {2: (curio_id, ""), 3: ("REGION FOUND", ""), 4: ("ALL", ""), 5: ("FULL CURIO?", ""), 6: ("Yes", ""),
        7: ("TAGS", ""), 8: tuple((*tags, "", ""))[:2], 9: tuple((*tags, "", "", "", ""))[2:4]}
    for i, kind in enumerate(m.RESULT_KINDS[:8], 2):
        rows.append(_row(c2=heads[i][0], c3=heads[i][1], c4=kind, **results.get(kind, {})))
    rows += [_row(), _row(c2="Item Interactions", c4="ITEM", c5="RESULT TYPE"), *[_row(**i) for i in items]]
    return rows + [_row() for _ in range(16 - len(rows))]


CHEST = _block(1, "Old Chest", "Mixed", "old_chest", ("Treasure", "All"), {
    "Nothing": dict(c5="1", c6="16.67%", c7="N/A", c8="N/A", c9="N/A", c17="It is empty."),
    "Loot": dict(c5="3", c6="50.00%", c7="A", c8="2", c9=m.DRAWS, c12=m.DRAWS),
    "Effect": dict(c5="1", c6="20.00%", c7="Blight 1", c8="1", c9="50.00%", c10="Gone 1", c11="1", c12="50.00%", c17="A trap, sadly."),
    "Quirk": dict(c5="1", c6="16.67%", c7="positive", c8="1", c9="50.00%", c10="hoarder", c11="1", c12="50.00%")},
    [dict(c4="skeleton_key", c5="Loot", c7="A", c8="3", c9=m.DRAWS, c16="loot", c17="It opens."),
     dict(c4="shovel", c5="Nothing")])
TABLE = _block(2, "Table", "Good", "dinner_table", ("Food",), {"Loot": dict(c5="1", c6="100.00%", c7="A", c8="1", c9=m.DRAWS)}, [])
PROPS = [list(cm.PROP_HEADER), ["old_chest", "chest_art", "old_chest", "old_chest", "chest_audio"],
    ["chest_in_hall", "chest_art", "old_chest", "old_chest", "chest_audio"], ["dinner_table", "no_art", "dinner_table", "feast", "x"]]
LOOT = b'''{"loot_tables":[{"id":"A","difficulty":1,"dungeon":"","entries":[{"type":"nothing","chances":1,"data":{}},
 {"type":"table","chances":4,"data":{"table":"C"}}]},{"id":"A","difficulty":3,"dungeon":"crypts","entries":[]},
 {"id":"C","difficulty":0,"dungeon":"","entries":[{"type":"item","chances":2,"data":{"type":"gold","id":"","amount":50}}]}]}'''
QUIRKS = b'''{"quirks":[{"id":"hoarder","is_positive":false,"is_disease":false,"curio_tag":"Treasure","curio_tag_chance":0.3,"buffs":[],"incompatible_quirks":[]},
 {"id":"picky","is_positive":false,"is_disease":false,"curio_tag":"Food","curio_tag_chance":0.1,"buffs":[],"incompatible_quirks":[]},
 {"id":"plain","is_positive":true,"is_disease":false,"curio_tag":"","curio_tag_chance":0,"buffs":[],"incompatible_quirks":[]}]}'''
EFFECT = b'effect: .name "Blight 1" .target "target" .curio_result_type "negative" .chance 100% .dotPoison 1 .duration 3\n'
LOC = '''<?xml version="1.0" encoding="UTF-8"?><root><language id="english">
<entry id="str_curio_title_old_chest"><![CDATA[Ancient Chest]]></entry><entry id="str_curio_title_feast"><![CDATA[Feast Table]]></entry>
<entry id="str_curio_content_old_chest"><![CDATA[A chest.]]></entry><entry id="str_curio_old_chest_skeleton_key_loot"><![CDATA[The lock gives way.]]></entry>
<entry id="str_inventory_title_supplyskeleton_key"><![CDATA[Skeleton Key]]></entry></language></root>'''.encode()
ATLAS = b"\nchest.png\nsize: 2,2\nformat: RGBA8888\nfilter: Linear,Linear\nrepeat: none\nlid\n  rotate: false\n  xy: 0, 0\n  size: 1, 1\n  orig: 1, 1\n  offset: 0, 0\n  index: -1\n"


def library(*blocks):
    return cm._csv([[""] * m.COLUMNS] * 2 + [r for b in blocks for r in b]).encode()


def curio_files(root):
    put(root, "curios/curio_type_library.csv", library(CHEST, TABLE))
    put(root, "curios/curio_props.csv", cm._csv(PROPS).encode())
    put(root, "loot/loot.json", LOOT)
    put(root, "shared/quirk/quirk_library.json", QUIRKS)
    put(root, "effects/base.effects.darkest", EFFECT)
    put(root, "localization/curios.string_table.xml", LOC)
    put(root, "dungeons/weald/weald.props.darkest", b"hall_curios: .chance 1 .types chest_in_hall\n")
    for name, raw in (("chest.png", _png()), ("chest_art.atlas", ATLAS), ("chest_art.skel", b"x")):
        put(root, "props/shared/curios/chest_art/" + name, raw)


def original(tmp):
    s = scope(tmp / "original")
    curio_files(s.root)
    return s


def mod(tmp):
    s = scope(tmp / "mod", SourceType.LOCAL_MOD)
    chest = [list(r) for r in CHEST]
    chest[3][m.WEIGHT] = "5"
    put(s.root, "curios/mod_curio_type_library.csv", library(chest))
    return s


@pytest.fixture
def data(tmp_path):
    store, scopes = index(tmp_path, original, mod)
    service, allowed = create(store), tuple(s.ref.source_id for s in scopes)

    def read(name, text=None, allowed=allowed, **filters):
        return service.read(Query(name, "english", text=text, filters=filters), allowed_sources=allowed, scopes=tuple(scopes))
    read.scopes = scopes
    return read


def test_list_filters_names_and_scope(data):
    listing = data("curio.list").data
    assert [(c.data_id, c.name, c.name_status, c.source_label.split(" ")[0]) for c in listing.items] == [
        ("old_chest", "Ancient Chest", "OK", "base_game"), ("old_chest", "Ancient Chest", "FALLBACK_SOURCE", "local_mod"),
        ("dinner_table", "Feast Table", "UI_STRING", "base_game")]
    assert listing.items[0].tags == ("Treasure", "All") and listing.items[0].dungeons == ("weald",)
    facets = dict(listing.facets)
    assert facets["item"] == ("shovel", "skeleton_key") and facets["alignment"] == ("Good", "Mixed")
    ids = lambda **f: [c.data_id for c in data("curio.list", **f).data.items]
    assert ids(tag="Food") == ["dinner_table"] and ids(kind="Quirk") == ["old_chest"] * 2
    assert ids(dungeon="weald", item="shovel") == ["old_chest"] * 2 and ids(kind="Summon") == []
    assert ids(text="feast") == ["dinner_table"]
    assert data("curio.list", allowed=()).data.items == ()
    assert data("curio.viewer", id="nope").status is ResultStatus.ERROR
    assert data("curio.viewer", id="old_chest", allowed=()).status is ResultStatus.ERROR
    assert data("curio.other").status is ResultStatus.ERROR and all(c["access"] == "read" for c in COMMANDS.values())


def test_viewer_keeps_the_different_chances_apart(data):
    d = data("curio.viewer", id="old_chest").data
    results = {r.kind: r for r in d.results}
    assert (results["Loot"].share, results["Loot"].chance_status) == (50.0, "MATCH")
    assert results["Effect"].chance_status == "DIFFERS"              # written 20.00%, weights say 16.67%
    loot = results["Loot"].outcomes[0]
    assert (loot.result, loot.weight, loot.share, loot.status) == ("A", "2", None, "FOUND")      # draws, no share
    assert [(o.result, o.share, o.status) for o in results["Effect"].outcomes] == [
        ("Blight 1", 50.0, "FOUND"), ("Gone 1", 50.0, "NOT_FOUND")]
    assert [o.status for o in results["Quirk"].outcomes] == ["SPECIAL", "FOUND"]
    key = d.items[0]
    assert (key.item_name, key.text, key.text_source, key.tracker) == ("Skeleton Key", "The lock gives way.", "LOCALIZATION", "loot")
    assert results["Nothing"].text_source == "FILE" and d.texts == (("str_curio_content_old_chest", "A chest."),)
    assert d.props == (("chest_in_hall", "chest_art"), ("old_chest", "chest_art"))
    assert [parse_address(x.address).param("id") for x in d.dungeons] == ["weald"]
    assert d.comparison is None and len(d.other_sources) == 1


def test_codex_lists_only_declared_relations(data):
    d = data("curio.codex", id="old_chest").data
    assert [(q.quirk_id, q.tag, q.chance) for q in d.quirks] == [("hoarder", "Treasure", "0.3")]
    assert [(t.table_id, t.difficulty, t.dungeon) for t in d.loot] == [("A", "1", ""), ("A", "3", "crypts"), ("C", "0", "")]
    assert d.loot[0].entries[1] == ("table", "table: C", "4")
    assert [parse_address(x.address).param("id") for x in d.loot[0].shared_with] == ["dinner_table"]
    assert d.effects[0].name == "Blight 1" and ("chance", "100%") in d.effects[0].fields
    changed = data("curio.codex", id="old_chest", source=str(data.scopes[2].ref.source_id)).data
    assert any("5" in value for _, value in changed.comparison)


def test_skin_finds_art_by_sprite_and_atlas(data, tmp_path):
    skins = data("curio.skin", id="old_chest").data
    assert [i.status for i in skins.images] == ["COMPLETE"] * 2
    image = skins.images[0]
    assert image.pages == (("chest.png", True),) and image.image.status == "PNG_READY"
    assert [i.status for i in data("curio.skin", id="dinner_table").data.images] == ["MISSING"]


def plan_rows(plan, end="library.csv"):
    text = next(f.content for f in plan.files if f.path.endswith(end))
    return list(csv.reader(io.StringIO(text, newline="")))


def test_plan_changes_only_edited_cells(data):
    source = data("curio.source", id="old_chest").data
    edit = cm.edit_from(source)
    untouched = cm.plan(source, edit)
    assert [code for _, code, _ in untouched.findings if code != "result_not_found"] == ["nothing_changed"] and not untouched.files
    next(r for r in edit["results"] if r["kind"] == "Loot")["weight"] = "7"
    edit["items"] = [i for i in edit["items"] if i["item"] != "shovel"] + [
        {"item": "skeleton_key2", "kind": "Quirk", "outcomes": [["positive", "1"], ["hoarder", "3"]]}]
    plan = cm.plan(source, edit)
    assert plan.ok and ("Loot · weight", "3", "7") in plan.changes
    assert ("warning", "item_not_seen", "skeleton_key2") in plan.findings
    prologue, blocks = m.split_library(plan_rows(plan))
    assert len(prologue) == 2 and len(blocks) == 1 and len(blocks[0]) == 16
    block = m.read_block(blocks[0])
    assert {r.kind: r.chance for r in block.results} == {"Nothing": "10.00%", "Loot": "70.00%", "Effect": "10.00%", "Quirk": "10.00%"}
    assert next(r for r in block.results if r.kind == "Effect").text == "A trap, sadly."
    assert [(i.item, i.text, i.tracker) for i in block.items] == [("skeleton_key", "It opens.", "loot"), ("skeleton_key2", "", "")]
    assert [o[2] for o in block.items[1].outcomes] == ["25.00%", "75.00%"]
    assert {f.path for f in plan.files} == {"curios/my_old_chest_curio_type_library.csv", "project.xml"}


def test_plan_new_curio_with_summon_and_tags(data):
    source = data("curio.source", id="old_chest").data
    edit = {**cm.edit_from(source), "mode": "new", "id": "trap_chest", "prefix": "traps", "title": "Trap Chest",
        "tags": ["Treasure", "All", "Food"], "names": {"koreana": "함정 상자"}}
    edit["results"] = [{"kind": "Summon", "weight": "1", "outcomes": [["summon_x", "1"]]},
        {"kind": "Loot", "weight": "1", "outcomes": [["A", "1"]]}]
    plan = cm.plan(source, edit)
    assert plan.ok, plan.findings
    block = m.read_block(m.split_library(plan_rows(plan))[1][0])
    assert block.curio_id == "trap_chest" and block.tags == ("Treasure", "All", "Food")
    assert [(r.kind, r.chance) for r in block.results] == [("Loot", "50.00%"), ("Summon", "50.00%")]
    assert plan_rows(plan, "props.csv")[1] == ["trap_chest", "chest_art", "trap_chest", "trap_chest", "chest_audio"]
    text = next(f.content for f in plan.files if f.path.endswith(".xml") and "localization" in f.path)
    assert "함정 상자" in text and 'id="str_curio_trap_chest_skeleton_key_loot"' in text
    assert "place_in_dungeon" in {c for _, c, _ in plan.findings}


@pytest.mark.parametrize("change, code", [
    ({"mode": "new", "id": "dinner_table"}, "id_exists"),
    ({"mode": "new", "id": "Bad Id"}, "bad_id"),
    ({"id": "other"}, "id_changed"),
    ({"prefix": "../x"}, "bad_prefix"),
    ({"results": []}, "zero_total"),
    ({"results": [{"kind": "Loot", "weight": "x", "outcomes": [["A", "1"]]}]}, "bad_weight"),
    ({"results": [{"kind": "Loot", "weight": "nan", "outcomes": [["A", "1"]]}]}, "bad_weight"),
    ({"results": [{"kind": "Quirk", "weight": "1", "outcomes": [["not_a_quirk", "1"]]}]}, "result_not_found"),
    ({"results": [{"kind": "Loot", "weight": "1", "outcomes": []}]}, "outcome_missing"),
    ({"items": [{"item": "shovel", "kind": "Nothing", "outcomes": []}] * 2}, "duplicate_item"),
    ({"tags": ["a", "b", "c", "d", "e", "f", "g", "h", "i"]}, "too_many_tags"),
])
def test_plan_errors_block_writing(data, tmp_path, change, code):
    source = data("curio.source", id="old_chest").data
    plan = cm.plan(source, {**cm.edit_from(source), **change})
    assert not plan.ok and code in {c for level, c, _ in plan.findings if level == "error"}
    made = cm.create().write(source, {**cm.edit_from(source), **change}, tmp_path / "out")
    assert made["refused"] == "plan_has_errors" and not (tmp_path / "out").exists()


def test_write_only_into_a_new_folder_outside_sources(data, tmp_path):
    source = data("curio.source", id="old_chest").data
    edit = {**cm.edit_from(source), "title": "Changed"}
    before = {p: p.read_bytes() for s in data.scopes for p in s.root.rglob("*") if p.is_file()}
    service = cm.create((tmp_path / "app",))
    for folder in (data.scopes[1].root / "new", data.scopes[2].root, tmp_path, tmp_path / "app" / "x", tmp_path / "steamapps" / "x"):
        assert service.write(source, edit, folder)["refused"], folder
    assert service.write(source, edit, "relative")["refused"] == "not_absolute"
    out = tmp_path / "out"
    made = service.write(source, edit, out)
    assert sorted(made["result"]["written"]) == ["curios/my_old_chest_curio_type_library.csv", "project.xml"]
    assert service.write(source, edit, out)["refused"] == "destination_not_empty"
    assert before == {p: p.read_bytes() for s in data.scopes for p in s.root.rglob("*") if p.is_file()}


def test_written_mod_reads_back_as_the_same_curio(data, tmp_path):
    source = data("curio.source", id="old_chest").data
    edit = cm.edit_from(source)
    edit["results"][0]["weight"] = "4"
    assert cm.create().write(source, edit, tmp_path / "again" / "made")["result"]

    def made(_):
        return scope(tmp_path / "again" / "made", SourceType.LOCAL_MOD)
    store, scopes = index(tmp_path / "second", original, made)
    d = create(store).read(Query("curio.viewer", "english", filters={"id": "old_chest", "source": str(scopes[2].ref.source_id)}),
        allowed_sources=tuple(s.ref.source_id for s in scopes)).data
    assert d.results[0].weight == "4" and d.results[0].chance_status == "MATCH" and d.comparison


def test_shapes_seen_in_the_installed_game_and_mods(tmp_path):
    """No block number, an effect under Disease, joined loot tables, an outcome without weight, a doubled folder."""
    key_chest = _block("", "Key Chest", "Good", "key_chest", (), {"Loot": dict(c5="5", c6="125.00%", c7="A&C", c8="1"),
        "Disease": dict(c5="1", c7="Blight 1", c8="1"), "Effect": dict(c5="1", c7="Blight 1")}, [])
    raw = library(CHEST, key_chest)

    def install(tmp):
        root = tmp / "install"
        put(root, "dlc/1_a/curios/a_curio_type_library.csv", raw)
        put(root, "dlc/dlc/1_a/curios/a_curio_type_library.csv", raw)
        put(root, "loot/loot.json", LOOT)
        put(root, "effects/base.effects.darkest", EFFECT)
        return scope(root)
    store, scopes = index(tmp_path, install)
    source = scopes[-1]
    service, allowed = create(store), (source.ref.source_id,)
    read = lambda name, **filters: service.read(Query(name, "english", filters=filters), allowed_sources=allowed, scopes=(source,)).data
    cards = read("curio.list")
    assert sorted(c.data_id for c in cards.items) == ["key_chest", "old_chest"] and cards.total == 2
    assert [r.kind for r in read("curio.viewer", id="old_chest").results] == ["Nothing", "Loot", "Quirk", "Effect"]
    detail = read("curio.codex", id="key_chest")
    by_kind = {r.kind: r for r in detail.results}
    assert by_kind["Loot"].outcomes[0].status == "FOUND" and {t.table_id for t in detail.loot} == {"A", "C"}
    assert by_kind["Disease"].outcomes[0].status == "FOUND" and by_kind["Disease"].outcomes[0].link
    plan_source = read("curio.source", id="key_chest")
    edit = cm.edit_from(plan_source)
    edit["results"][0]["weight"] = "7"
    assert cm.plan(plan_source, edit).ok
    edit["results"][-1]["outcomes"] = [["Blight 1", "x"]]
    assert not cm.plan(plan_source, edit).ok


def test_written_names_come_with_the_compiled_files_the_game_reads(data, tmp_path):
    source = data("curio.source", id="old_chest").data
    edit = {**cm.edit_from(source), "names": {"english": "Oak Chest", "koreana": "참나무 상자"}}
    made = cm.create().write(source, edit, tmp_path / "named")
    assert made["refused"] is None
    for language, text in edit["names"].items():
        path = f"localization/my_old_chest_{language}.loc2"
        assert path in made["result"]["written"]
        found = read_loc2((tmp_path / "named" / path).read_bytes())[key_hash("str_curio_title_old_chest")]
        assert [s.raw for s in found] == [encode_text(text)]


@pytest.mark.parametrize("text", ["a\x01b", "a\ud800b"])
def test_a_name_the_game_files_cannot_hold_stops_before_writing(data, tmp_path, text):
    source = data("curio.source", id="old_chest").data
    made = cm.create().write(source, {**cm.edit_from(source), "names": {"english": text}}, tmp_path / "bad")
    assert made["refused"] == "plan_has_errors" and "loc2_failed" in {code for _, code, _ in made["plan"].findings}
    assert not (tmp_path / "bad").exists()

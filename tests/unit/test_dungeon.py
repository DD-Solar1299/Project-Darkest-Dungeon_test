"""Dungeon read service and dungeon mod maker with synthetic files in the observed layouts."""
import struct
import zlib
import pytest
from dd_viewer.backend.services.common.dungeon import DungeonService, COMMANDS, mash_label
from dd_viewer.backend.services.modding.dungeon_mod import DungeonModService, json_spans, json_values, load_json
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.dungeon import VIEWS, dungeon_address, difficulties, place_cards
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.parsed import ParseStatus
from tests.unit.test_catalog import put, scope, index

MASH_1 = (b"hall: .chance 4 .types skeleton_defender_A corpse_A \r\nroom: .chance 1.5 .types skeleton_defender skeleton_defender\r\n"
    b"boss: .chance 1 .types ghost_A .limit 1 // note\r\n")
SHARED = b"hall: .chance 0.00 .types corpse_A .darkness_range 0 0 .limit 1 .can_be_ambush false\n"
PLOT = b'''{ "plot_quests": [
  { "id": "plot_kill_a", "dungeon_level": 1, "plot_quest_dependency": "plot_first", "extra": {"kept": [1, 2.50]},
    "quest": { "type": "kill_boss", "dungeon": "crypts", "difficulty": 3, "length": 2, "map_name": "m1", "goal_ids": ["kill_a"],
      "completion_reward": { "resolve_xp": 4, "items_definition": { "items": { "0": {"id": "", "type": "gold", "amount": 4500} } } } },
    "additional_trinket_completion_rewards": [ {"rarity": "rare", "amount": 1} ] },
  { "id": "plot_other", "quest": { "type": "explore", "dungeon": "cove", "goal_ids": [] } } ] }'''
TYPES = b'''{ "goals": [ {"id": "kill_a", "type": "kill_monster", "data": {"monster_class_ids": ["skeleton_defender_A"], "amount": 1}},
    {"id": "all_rooms", "type": "explore_room", "data": {"percentage": 0.9}} ],
  "types": [ {"id": "explore", "goal_lists": [ {"dungeon": "all", "goals": [["all_rooms"]]} ]} ] }'''
GENERATION = b'''{ "generation": { "dungeon": { "generated_dungeons": [ {"id": "crypts", "required_number_of_quests_finished": 1} ] },
  "type": { "available_quests_table": [ {"dungeon": "crypts", "generated_quest_table": [ [ {"type": "explore", "chance": 2, "length": 1} ] ]} ] } } }'''


def png(width, height, shade=0):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    rows = b"".join(b"\0" + bytes((shade, 40, 80)) * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def dungeon_files(root):
    put(root, "dungeons/crypts/crypts.1.mash.darkest", MASH_1)
    put(root, "dungeons/_shared/conditional.1.mash.darkest", SHARED)
    put(root, "dungeons/crypts/crypts.corridor_bg.png", png(8, 4))
    put(root, "dungeons/crypts/crypts.corridor_wall.01.png", png(8, 4))
    put(root, "campaign/quest/quest.plot_quests.json", PLOT)
    put(root, "campaign/quest/quest.types.json", TYPES)
    put(root, "campaign/quest/quest.generation.json", GENERATION)


def dlc_mod(tmp):
    s = scope(tmp / "mod", SourceType.LOCAL_MOD)
    put(s.root, "dungeons/crypts/cc.crypts.conditional.5.mash.darkest", b"hall: .chance 3 .types corpse_A\n")
    put(s.root, "dungeons/crypts/crypts.1.mash.darkest", MASH_1.replace(b"chance 4", b"chance 9"))
    put(s.root, "dungeons/crypts/crypts.corridor_bg.png", png(8, 4, 90))
    put(s.root, "dungeons/crypts/crypts.new.png", png(8, 4))
    return s


@pytest.fixture
def loaded(tmp_path):
    from tests.unit.test_catalog import base_fixture  # noqa: F401  (index() writes it)
    root = tmp_path / "base"
    root.mkdir()
    dungeon_files(root)
    store, scopes = index(tmp_path, dlc_mod)
    return store, tuple(scopes)


def read(loaded, view, service=None, **filters):
    store, scopes = loaded
    return (service or DungeonService(store)).read(Query(view if "." in view else "dungeon." + view, "english", filters=filters),
        allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes)


def cells(page, table):
    return [r.cells for r in page.table(table).rows]


def test_file_names_and_addresses():
    assert mash_label("dungeons/crypts/crypts.3.mash.darkest") == ("3", "")
    assert mash_label("dlc/1_x/dungeons/warrens/cc.warrens.conditional.5.mash.darkest") == ("5", "cc conditional")
    assert mash_label("dungeons/darkestdungeon/quest_1/a.wavemash.darkest") == ("", "quest_1 a wave")
    address = parse_address(dungeon_address("viewer", "crypts", "s1"))
    assert address.route_id == "dungeon.viewer" and dict(address.params) == {"id": "crypts", "source": "s1"}
    assert set(COMMANDS) == {"dungeon." + v for v in VIEWS} | {"dungeon.image"}


def test_prefixed_files_belong_to_their_folder(loaded):
    store, scopes = loaded
    refs = store.list_refs(source_id=scopes[1].ref.source_id, data_type="dungeon_mash")
    assert {r.data_id for r in refs} == {"crypts"}
    assert {store.get(r).parsed_data["variant"] for r in refs} == {"1", "cc.conditional.5"}


def test_every_view_reads_and_defaults_to_the_base_game(loaded):
    for view in VIEWS:
        result = read(loaded, view)
        assert result.status is ResultStatus.OK, view
        page = result.data
        assert (page.view, page.dungeon_id, page.name, page.is_base) == (view, "crypts", "Ruins", True)
        assert [c.dungeon_id for c in page.choices] == ["crypts", "crypts"] and len(page.others) == 1
    assert read(loaded, "viewer", id="nope").status is ResultStatus.ERROR
    assert read(loaded, "nothing").status is ResultStatus.ERROR


def test_viewer_groups_rows_by_place(loaded):
    page = read(loaded, "viewer").data
    assert difficulties(page) == ("1",)
    cards = {c.place: c for c in place_cards(page, "1")}
    assert cards["hall"].groups == 1 and cards["hall"].weight == "4"
    assert cards["hall"].monsters == (("Bone Defender", 1), ("corpse_A", 1))
    assert cards["hall"].props == (("hall_curios", ("discarded_pack",)),)
    assert cards["boss"].monsters == (("ghost_A", 1),)
    assert [i.group for i in page.images] == ["corridor_bg", "corridor_wall"] and page.images[0].image.status == "PNG_READY"


def test_build_quests_and_reference_check(loaded):
    page = read(loaded, "build").data
    boss = next(r for r in page.table("encounters").rows if r.cells[0] == "boss")
    assert boss.cells[3] == "1" and boss.cells[6] == "limit 1" and (boss.path, boss.line) == ("dungeons/crypts/crypts.1.mash.darkest", 3)
    room = next(r for r in page.table("encounters").rows if r.cells[0] == "room" and r.cells[1] == "1")
    assert dict(parse_address(room.links[0].address).params) == {"q": "skeleton_defender"}      # species → search
    assert {r[1] for r in cells(page, "unresolved") if r[0] == "monster"} >= {"ghost_A", "ghoul"}
    assert cells(page, "shared_encounters")[0][6] == "darkness_range 0 0 · limit 1 · can_be_ambush false"
    quest = cells(page, "plot_quests")
    assert len(quest) == 1 and quest[0][:7] == ("plot_kill_a", "kill_boss", "3", "2", "kill_a", "XP 4, gold ×4500, trinket rare ×1", "m1")
    assert cells(page, "generated_quests")[0][:4] == ("0", "explore", "2", "1")
    goals = {r.cells[1]: r for r in page.table("goals").rows}
    assert goals["kill_a"].links[0].data_id == "skeleton_defender_A" and goals["all_rooms"].cells[0] == "explore"
    assert [r[:2] for r in cells(page, "unlock")] == [("generated", "required_number_of_quests_finished 1"), ("plot_kill_a", "plot_first")]


def test_codex_lists_monsters_and_bosses(loaded):
    page = read(loaded, "codex").data
    assert ("Bone Defender", "skeleton_defender_A", "1", "hall, room") in cells(page, "monsters")
    assert {r[1] for r in cells(page, "bosses")} == {"ghost_A", "skeleton_defender_A"}


def test_mod_is_compared_with_the_original(loaded):
    source = str(loaded[1][1].ref.source_id)
    page = read(loaded, "build", id="crypts", source=source).data
    assert not page.is_base
    changes = cells(page, "compare")
    assert [c[0] for c in changes] == ["new_file", "removed", "added"]
    assert ".chance 4" in changes[1][2] and ".chance 9" in changes[2][2]
    images = {i.path.rsplit("/", 1)[-1]: i for i in read(loaded, "skin", id="crypts", source=source).data.images}
    assert images["crypts.corridor_bg.png"].base_state == "changed" and images["crypts.corridor_bg.png"].base_image.status == "PNG_READY"
    assert images["crypts.new.png"].base_state == "added"
    assert next(i for i in read(loaded, "skin").data.images if i.group == "corridor_bg").replaced_by
    one = read(loaded, "dungeon.image", path="dungeons/crypts/crypts.new.png", source=source)
    assert one.data.image.png == png(8, 4)
    assert read(loaded, "dungeon.image", path="../x.png", source=source).status is ResultStatus.ERROR


def test_changed_file_is_reported_not_shown_as_current(loaded):
    path = loaded[1][0].root / "dungeons/crypts/crypts.1.mash.darkest"
    path.write_bytes(b"hall: .chance 1 .types corpse_A\n")
    page = read(loaded, "build").data
    assert any("crypts.1.mash.darkest" in p for p in page.problems)


# ------------------------------------------------------------------ mod maker

def settings(loaded):
    return read(loaded, "settings").data


def values(page, *edits, mod_id="my_mod", **more):
    return {"mod_id": mod_id, "dungeon_id": page.dungeon_id, "documents": page.documents, "edits": list(edits),
        "known_monsters": [k for k, _ in page.known_monsters], "known_props": [k for k, _ in page.known_props], **more}


def codes(plan, level="error"):
    return {f.code for f in plan.findings if f.level == level}


def files(plan):
    return {f.path: f.content for f in plan.files}


def test_json_spans_match_values():
    data = PLOT.decode()
    spans = json_spans(data)
    found = dict(json_values(load_json(PLOT)))
    assert set(spans) == set(found)
    start, end = spans["/plot_quests/0/extra/kept/1"]
    assert data[start:end] == "2.50"


def test_added_group_goes_to_a_new_file(loaded):
    page = settings(loaded)
    plan = DungeonModService().plan(**values(page, {"op": "add_encounter", "kind": "hall", "difficulty": "3", "weight": "2",
        "types": ["corpse_A", "skeleton_defender_A"]}))
    assert plan.ok
    assert files(plan)["dungeons/crypts/my_mod.crypts.3.mash.darkest"] == "hall: .chance 2 .types corpse_A skeleton_defender_A\n"
    assert not any(f.origin == "overwrite" for f in plan.files)


def test_row_edits_keep_every_other_byte(loaded):
    page, path = settings(loaded), "dungeons/crypts/crypts.1.mash.darkest"
    plan = DungeonModService().plan(**values(page, {"op": "set_row", "path": path, "line": 3, "weight": "5", "types": ["corpse_A"]},
        {"op": "remove_row", "path": path, "line": 2}))
    assert plan.ok and codes(plan, "info") == {"overwrites"}
    assert files(plan)[path].encode() == (b"hall: .chance 4 .types skeleton_defender_A corpse_A \r\n"
        b"boss: .chance 5 .types corpse_A .limit 1 // note\r\n")
    # A row that already names a monster this index lacks may still change its weight.
    weight_only = DungeonModService().plan(**values(page, {"op": "set_row", "path": path, "line": 3, "weight": "2", "types": ["ghost_A"]}))
    assert weight_only.ok and "boss: .chance 2 .types ghost_A .limit 1 // note" in files(weight_only)[path]


def test_json_value_edit_and_shared_warning(loaded):
    page, path = settings(loaded), "campaign/quest/quest.plot_quests.json"
    row = next(r for r in page.table("values").rows if r.key.endswith("/amount") and r.cells[2] == "4500")
    assert row.cells[0] == "plot_kill_a" and not any("/plot_quests/1" in r.key for r in page.table("values").rows)
    plan = DungeonModService().plan(**values(page, {"op": "set_value", "path": path, "pointer": row.key, "value": "9000"}))
    assert plan.ok and codes(plan, "warning") == {"shared_file"}
    assert files(plan)[path].encode() == PLOT.replace(b"4500", b"9000")
    bad = DungeonModService().plan(**values(page, {"op": "set_value", "path": path, "pointer": row.key, "value": "many"}))
    assert codes(bad) == {"bad_value"}


@pytest.mark.parametrize("edit,code", [
    ({"op": "add_encounter", "kind": "hall", "difficulty": "1", "weight": "1", "types": ["nobody_A"]}, "missing_reference"),
    ({"op": "add_encounter", "kind": "hall", "difficulty": "1", "weight": "-1", "types": ["corpse_A"]}, "bad_weight"),
    ({"op": "add_encounter", "kind": "hall", "difficulty": "1", "weight": "1", "types": ["corpse_A"] * 5}, "too_many"),
    ({"op": "add_encounter", "kind": "hall", "difficulty": "1", "weight": "1", "types": ["corpse_A .limit 1"]}, "bad_types"),
    ({"op": "set_row", "path": "../secret", "line": 1, "weight": "1", "types": []}, "unknown_file"),
    ({"op": "image", "path": "dungeons/crypts/../../x.png", "png": png(8, 4)}, "unsafe_path"),
    ({"op": "image", "path": "dungeons/crypts/a.png", "png": b"text"}, "not_png"),
    ({"op": "image", "path": "dungeons/crypts/a.png", "png": png(9, 4), "size": (8, 4)}, "image_size"),
    ({"op": "new_dungeon", "id": "crypts", "id_index": "9"}, "bad_dungeon_id"),
    ({"op": "new_dungeon", "id": "abyss", "id_index": "1", "used_indexes": ["1"]}, "used_index"),
    ({"op": "delete_everything"}, "unknown_edit"),
])
def test_bad_edits_block_the_mod(loaded, tmp_path, edit, code):
    page, out = settings(loaded), tmp_path / "out"
    assert code in codes(DungeonModService().plan(**values(page, edit)))
    made = DungeonModService().write(str(out), **values(page, edit))
    assert made["refused"] == "plan_has_errors" and not out.exists()


def test_new_dungeon_starts_from_the_selected_one(loaded):
    page = settings(loaded)
    assert page.used_indexes == ("1",)
    plan = DungeonModService().plan(**values(page, {"op": "new_dungeon", "id": "abyss", "id_index": "9", "name_ko": "심연", "name_en": "Abyss"}))
    made = files(plan)
    assert plan.ok and codes(plan, "warning") == {"new_dungeon_incomplete"}
    assert made["dungeons/abyss/abyss.dungeon.json"] == '{ "id_index": 9, "is_released": true, "requires_quest_to_display": false }'
    assert made["dungeons/abyss/abyss.1.mash.darkest"].encode() == MASH_1
    assert '<entry id="dungeon_name_abyss"><![CDATA[심연]]>' in made["localization/abyss_dungeon.string_table.xml"]
    assert not any("_shared" in p or "crypts" in p for p in made)


def test_write_creates_one_new_folder_and_never_touches_sources(loaded, tmp_path):
    page, roots = settings(loaded), [s.root for s in loaded[1]]
    before = {p: p.read_bytes() for r in roots for p in r.rglob("*") if p.is_file()}
    service = DungeonModService(lambda: roots)
    edits = ({"op": "add_prop", "kind": "hall_curios", "weight": "3", "types": ["heirloom_chest"]},
        {"op": "image", "path": "dungeons/crypts/crypts.corridor_bg.png", "png": png(8, 4, 200), "size": (8, 4)})
    out = tmp_path / "out"
    made = service.write(str(out), **values(page, *edits))
    assert made["refused"] is None
    assert (out / "my_mod/dungeons/crypts/crypts.props.darkest").read_text().endswith("hall_curios: .chance 3 .types heirloom_chest\n")
    assert (out / "my_mod/dungeons/crypts/crypts.corridor_bg.png").read_bytes() == png(8, 4, 200)
    assert service.write(str(out), **values(page, *edits))["refused"] == "destination_not_empty"
    assert service.write(str(roots[0]), **values(page, *edits))["refused"] == "source_or_program_folder"
    assert service.write("relative", **values(page, *edits))["refused"] == "not_absolute"
    assert {p: p.read_bytes() for r in roots for p in r.rglob("*") if p.is_file()} == before


def test_made_mod_is_readable_by_the_program(loaded, tmp_path):
    """The written folder goes through the same scanner, parser and dungeon service."""
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.shared.models.file_ref import FileRef
    from uuid import uuid4
    page = settings(loaded)
    made = DungeonModService().write(str(tmp_path / "out"), **values(page, {"op": "new_dungeon", "id": "abyss", "id_index": "9"},
        {"op": "add_encounter", "kind": "room", "difficulty": "1", "weight": "1", "types": ["corpse_A"]}))
    root = tmp_path / "out/my_mod"
    for path in made["result"]["written"]:
        if path.endswith((".darkest", ".json")):
            kind, _ = classify(path)
            result = parse_bytes(FileRef(path, source_id=uuid4(), source=SourceType.LOCAL_MOD), kind, (root / path).read_bytes())
            assert result.status is ParseStatus.OK, (path, result.diagnostics)


def test_new_dungeon_name_is_compiled_for_the_game(loaded, tmp_path):
    from dd_viewer.backend.localization.loc2 import compile_string_table, read_loc2
    page = settings(loaded)
    edit = {"op": "new_dungeon", "id": "abyss", "id_index": "9", "name_ko": "심연", "name_en": "Abyss"}
    plan = DungeonModService().plan(**values(page, edit))
    listed = [f.path for f in plan.files if f.origin == "compiled"]
    assert listed == ["localization/abyss_dungeon_english.loc2", "localization/abyss_dungeon_koreana.loc2"]
    made = DungeonModService().write(str(tmp_path / "out"), **values(page, edit))
    assert made["refused"] is None and set(listed) <= set(made["result"]["written"])
    folder = tmp_path / "out/my_mod"
    raw = {path: (folder / path).read_bytes() for path in listed}
    table = "localization/abyss_dungeon.string_table.xml"
    assert raw == dict(compile_string_table(table, (folder / table).read_bytes()))
    for path, name in zip(listed, ("Abyss", "심연")):
        (strings,) = read_loc2(raw[path]).values()
        assert strings[0].raw.decode("utf-8") == name
    assert "localization.exe" not in (folder / "DUNGEON_MOD_CHECKLIST.md").read_text(encoding="utf-8")


def test_name_that_cannot_be_compiled_stops_the_plan(loaded, tmp_path):
    page, edit = settings(loaded), {"op": "new_dungeon", "id": "abyss", "id_index": "9", "name_ko": "a\x01b", "name_en": "Abyss"}
    assert codes(DungeonModService().plan(**values(page, edit))) == {"loc2_failed"}
    out = tmp_path / "out"
    assert DungeonModService().write(str(out), **values(page, edit))["refused"] == "plan_has_errors" and not out.exists()

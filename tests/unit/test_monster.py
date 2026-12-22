"""Monster screens' read service and Monster Settings packages. Synthetic data only."""
import struct
import zlib
from dataclasses import replace

import pytest

from dd_viewer.backend.services.common.monster import COMMANDS, MonsterService
from dd_viewer.backend.services.modding import monster_template as mt
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.monster import read_ranks
from tests.unit.test_catalog import index, put, scope

BOSS = b'''display: .size 2
enemy_type: .id "unholy"
stats: .hp 90 .def 10% .prot 0.1 .spd 3
skill: .id "wail" .type "ranged" .atk 90% .dmg 1 2 .crit 0% .effect "Stress 2" "Missing Effect" .launch 43 .target ~1234
skill: .id "call" .type "ranged" .atk 0% .dmg 0 0 .crit 0% .effect "Stress 2" .launch 4 .target @12
tag: .id "boss"
monster_brain: .id ghoul_brain
'''
MASH3 = b'''hall: .chance 3 .types skeleton_defender_A skeleton_defender_B
hall: .chance 1 .types ghoul_king_A
boss: .chance 1 .types ghoul_king_A
'''
CONDITIONAL = b"hall: .chance 0.5 .types skeleton_defender_B ghoul_king_A .limit 1\n"
BRAINS = b'{"monster_brains":[{"id":"other","x":1},{"id":"ghoul_brain","skills":[{"skill":"wail","base_chance":2.0}],"tags":["a","b"]}]}'
EFFECTS = b'effect: .name "Stress 2" .target "target" .chance 100% .stress 15\n'


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\x40\x80\xc0\xff" * width for _ in range(height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


ATLAS = b"skeleton_defender.sprite.idle.png\nsize: 8,4\nformat: RGBA8888\nbody\n  rotate: false\n  xy: 0, 0\n  size: 4, 4\n"


def monsters(tmp):
    """A mod with more monsters, art files, an AI brain and mash files; changes a base monster."""
    s = scope(tmp / "mod", SourceType.LOCAL_MOD)
    base = "monsters/skeleton_defender/"
    from tests.unit.test_catalog import ART_A, MONSTER_A
    put(s.root, base + "skeleton_defender_A/skeleton_defender_A.info.darkest", MONSTER_A.replace(b".hp 15", b".hp 22"))
    put(s.root, base + "skeleton_defender_A/skeleton_defender_A.art.darkest", ART_A)
    put(s.root, base + "skeleton_defender_B/skeleton_defender_B.info.darkest", MONSTER_A.replace(b".hp 15", b".hp 30"))
    put(s.root, base + "skeleton_defender_A/anim/skeleton_defender.sprite.idle.png", png(8, 4))
    put(s.root, base + "skeleton_defender_B/anim/skeleton_defender.sprite.idle.png", png(6, 6))
    put(s.root, base + "anim/skeleton_defender.sprite.idle.atlas", ATLAS)
    put(s.root, "monsters/ghoul_king/ghoul_king_A/ghoul_king_A.info.darkest", BOSS)
    put(s.root, "dungeons/crypts/crypts.3.mash.darkest", MASH3)
    put(s.root, "dungeons/crypts/cc.crypts.conditional.3.mash.darkest", CONDITIONAL)
    put(s.root, "raid/ai/x.monster_brains.json", BRAINS)
    put(s.root, "effects/x.effects.darkest", EFFECTS)
    return s


@pytest.fixture
def world(tmp_path):
    store, scopes = index(tmp_path, monsters)
    service = MonsterService(store)
    allowed = tuple(s.ref.source_id for s in scopes)

    def ask(name, text=None, language="english", **filters):
        return service.read(Query("monster." + name, language, text=text, filters=filters), allowed_sources=allowed, scopes=scopes)

    ask.mod = str(scopes[1].ref.source_id)
    ask.base = str(scopes[0].ref.source_id)
    ask.scopes, ask.service = scopes, service
    yield ask
    store.close()


def ok(result):
    assert result.status is ResultStatus.OK, result.errors
    return result.data


def test_ranks_keep_marks_and_reject_other_text():
    assert read_ranks("~1234").ranks == (1, 2, 3, 4) and read_ranks("~1234").all_ranks
    assert read_ranks("@21").own_side and read_ranks("@21").ranks == (1, 2)
    assert read_ranks("").ranks == () and read_ranks("").readable
    assert not read_ranks("15").readable


def test_list_filters_and_boss_evidence(world):
    data = ok(world("list"))
    assert data.total == 5 and len(data.rows) == 5
    assert data.facets.species == ("corpse", "ghoul_king", "skeleton_defender")
    assert data.facets.dungeons == ("crypts",)   # cc.crypts.conditional.3 belongs to crypts
    boss = ok(world("list", boss="yes")).rows
    assert [(r.data_id, r.boss) for r in boss] == [("ghoul_king_A", "tag+mash")]
    assert {r.data_id for r in ok(world("list", species="corpse")).rows} == {"corpse_A"}
    assert len(ok(world("list", text="bone")).rows) == 2   # base and mod definition, both kept
    by_status = {(r.source_label.split(" ")[0], r.name_status) for r in ok(world("list", text="bone")).rows}
    assert len(by_status) == 2 and {s for _, s in by_status} == {"OK", "FALLBACK_SOURCE"}


def test_viewer_resolves_only_written_relations(world):
    data = ok(world("viewer", id="ghoul_king_A"))
    wail = data.skills[0]
    assert [(e.data_id, e.found) for e in wail.effects] == [("Stress 2", True), ("Missing Effect", False)]
    assert ("stress", "15") in wail.effects[0].facts
    assert data.ai_status == "OK" and dict(data.ai) == {"skills[1].skill": "wail", "skills[1].base_chance": "2.0", "tags": "a, b"}
    assert data.dungeon_links[0].label == "Ruins (crypts)"
    detail = ok(world("viewer", id="skeleton_defender_A", source=world.mod))
    assert [link.label for link in detail.links] == ["corpse_A"]
    assert [link.label for link in detail.siblings] == ["skeleton_defender_B"]
    assert len(detail.other_sources) == 1
    assert parse_address(detail.links[0].address).route_id == "monster.viewer"
    assert detail.skills[0].art[0] == ("anim", "attack_axe")
    assert detail.image.dimensions == (8, 4)
    assert ok(world("viewer", id="skeleton_defender_A")).ai_status == "NOT_FOUND"
    assert ok(world("viewer", id="corpse_A")).ai_status == "NONE"


def test_build_compares_variants_and_shares_weights_per_file(world):
    data = ok(world("build", id="skeleton_defender_A", source=world.mod))
    assert [c.data_id for c in data.columns] == ["skeleton_defender_A", "skeleton_defender_B"]
    assert dict(data.stats)["hp"] == ("22", "30")
    assert data.launch_counts == (2, 2, 0, 0) and data.target_counts == (2, 2, 0, 0)
    shares = {(e.file, e.slot, e.chance): e.share for e in data.encounters}
    assert shares[("crypts.3", "hall", "3")] == "75.0%"
    ghoul = ok(world("build", id="ghoul_king_A", compare=("corpse_A",)))
    assert [c.data_id for c in ghoul.columns] == ["ghoul_king_A", "corpse_A"]
    conditional = [e for e in ghoul.encounters if e.conditional]
    assert [(e.dungeon, e.share) for e in conditional] == [("crypts", "")]
    assert ghoul.target_counts == (1, 1, 1, 1)     # the @ skill aims at its own side
    assert dict(ghoul.companions) == {"skeleton_defender_B": 1}


def test_codex_groups_by_species_dungeon_and_type(world):
    assert [g.key for g in ok(world("codex")).groups] == ["corpse", "ghoul_king", "skeleton_defender"]
    dungeon = ok(world("codex", group="dungeon"))
    assert [g.key for g in dungeon.groups] == ["crypts"] and dungeon.ungrouped == 0
    assert world("codex", group="nope").status is ResultStatus.ERROR


def test_skin_files_and_exact_image(world):
    data = ok(world("skin", id="skeleton_defender_A", source=world.mod))
    assert [(f.kind, f.place) for f in data.files] == [("PNG", "variant"), ("ATLAS", "shared"), ("PNG", "other_variant")]
    assert data.files[0].detail == "8×4" and data.files[1].detail == "skeleton_defender.sprite.idle.png 8×4"
    image = ok(world("image", id="skeleton_defender_A", source=world.mod, path=data.files[0].file.path))
    assert image.status == "PNG_READY" and image.dimensions == (8, 4)
    outside = world("image", id="ghoul_king_A", path=data.files[0].file.path)
    assert outside.errors[0].code is ErrorCode.NOT_FOUND     # only files of the monster's own folder


def test_errors_and_scope(world):
    assert world("viewer", id="nope").errors[0].code is ErrorCode.NOT_FOUND
    assert world("viewer").errors[0].code is ErrorCode.INVALID_INPUT
    assert world("nothing").errors[0].code is ErrorCode.UNSUPPORTED
    assert world.service.read(Query("monster.list", "english"), allowed_sources=()).data.rows == ()
    cancelled = world.service.read(Query("monster.list", "english"), allowed_sources=(world.scopes[0].ref.source_id,), cancelled=lambda: True)
    assert cancelled.status is ResultStatus.CANCELLED
    assert all(c["access"] == "read" for c in COMMANDS.values())


# -- settings ------------------------------------------------------------

def draft(world, **kw):
    return ok(world("settings", id="skeleton_defender_A", source=world.mod, **kw))


def test_edit_changes_only_the_value(world):
    source = draft(world)
    values = {(a, b, c): v for a, b, c, v in mt.editable_values(source.info_text)}
    assert values[("stats", None, "hp")] == "22" and values[("skill", "shield_bash", "effect")] == "Stun 1\nPush 1A"
    plan = mt.plan(source, kind="edit", edits=(mt.Edit("stats", "hp", "40"), mt.Edit("skill", "dmg", "5 9", "axe_strike"),
        mt.Edit("skill", "effect", "Stun 1\nBleed 1", "shield_bash"), mt.Edit("skill", "move", "0 1", "axe_strike")))
    assert plan.ok and len(plan.changes) == 4
    new = next(f for f in plan.files if f.component == "info")
    assert new.path == source.info_path
    expected = source.info_text.replace(".hp 22", ".hp 40").replace(".dmg 3 5", ".dmg 5 9") \
        .replace('"Push 1A"', '"Bleed 1"').replace(".launch 21 .target 12\nskill", ".launch 21 .target 12 .move 0 1\nskill")
    assert new.content == expected


@pytest.mark.parametrize("edit,code", [
    (mt.Edit("stats", "hp", "0"), "bad_value"), (mt.Edit("stats", "hp", "5 .spd 9"), "bad_value"),
    (mt.Edit("skill", "target", "15", "axe_strike"), "bad_value"), (mt.Edit("skill", "effect", 'a" .x', "axe_strike"), "bad_effect"),
    (mt.Edit("skill", "atk", "5%", "nope"), "missing_line"), (mt.Edit("loot", "code", "A"), "not_editable"),
    (mt.Edit("stats", "hp", "22"), "no_change")])
def test_bad_edits_are_refused(world, edit, code):
    plan = mt.plan(draft(world), kind="edit", edits=(edit,))
    assert not plan.ok and code in {f.code for f in plan.findings}


def test_duplicate_line_is_not_guessed(world):
    source = draft(world)
    source = replace(source, info_text=source.info_text + "stats: .hp 5\n")
    plan = mt.plan(source, kind="edit", edits=(mt.Edit("stats", "hp", "9"),))
    assert "ambiguous_line" in {f.code for f in plan.findings}


def test_new_monster_package(world, tmp_path):
    source = draft(world, borrow=True)
    assert {r.path.rsplit("/", 1)[-1] for r in source.resources} == {"skeleton_defender.sprite.idle.png", "skeleton_defender.sprite.idle.atlas"}
    mash = mt.MashEntry("crypts", "3", "hall", "2", ("", "corpse_A"))
    plan = mt.plan(source, kind="new", new_id="bone_guard", name="Bone Guard", edits=(mt.Edit("stats", "hp", "33"),), mash=mash)
    assert plan.ok, plan.findings
    service = mt.MonsterTemplateService()
    out = tmp_path / "out"
    written = service.write(source, plan, str(out))["result"]
    assert (out / "monsters/bone_guard/bone_guard_A/bone_guard_A.info.darkest").read_text().count(".hp 33") == 1
    assert (out / "dungeons/crypts/bone_guard.crypts.3.mash.darkest").read_text() == "hall: .chance 2 .types bone_guard_A corpse_A\n"
    assert (out / "monsters/bone_guard/anim/bone_guard.sprite.idle.atlas").read_text().startswith("bone_guard.sprite.idle.png")
    assert (out / "monsters/bone_guard/bone_guard_A/anim/bone_guard.sprite.idle.png").is_file()
    assert "localization/bone_guard.string_table.xml" in written["written"]
    # The game's compiled name files are written too, so the note must not send the user to build them.
    assert {"localization/bone_guard_english.loc2", "localization/bone_guard_koreana.loc2"} <= set(written["written"])
    assert "localization.exe" not in "".join(f.message for f in plan.findings)
    # The package is a source this program reads back as one new monster.
    from dd_viewer.shared.models.identity import SourceType as T
    store, scopes = index(tmp_path / "again", lambda _: scope(out, T.USER_CUSTOM))
    try:
        rows = MonsterService(store).read(Query("monster.list", "english", text="bone guard"),
            allowed_sources=(scopes[1].ref.source_id,)).data.rows
        assert [(r.data_id, r.dungeons) for r in rows] == [("bone_guard_A", ("crypts",))]
    finally:
        store.close()
    assert service.write(source, plan, str(out))["refused"] == "destination_not_empty"


def test_name_with_hidden_characters_is_refused_before_writing(world):
    plan = mt.plan(draft(world), kind="new", new_id="bone_guard", name="Bone\x01Guard")
    assert not plan.ok and "bad_name" in [f.code for f in plan.findings]


def test_new_monster_refuses_used_ids_and_unknown_groups(world):
    source = draft(world)
    codes = lambda **kw: {f.code for f in mt.plan(source, kind="new", **kw).findings if f.level == "error"}
    assert codes(new_id="Bad Id") == {"invalid_id"}
    assert codes(new_id="ghoul_king") == {"used_id"}
    assert codes(new_id="fresh", mash=mt.MashEntry("moon", "x", "roof", "-1", ("", "ghost"))) == {
        "unknown_dungeon", "bad_level", "bad_slot", "bad_chance", "unknown_monster"}


def test_write_stays_out_of_sources_and_game_folders(world, tmp_path):
    source = draft(world)
    plan = mt.plan(source, kind="new", new_id="fresh")
    service = mt.MonsterTemplateService()
    assert service.write(source, plan, str(tmp_path / "mod" / "new"))["refused"] == "source_or_program_folder"
    assert service.write(source, plan, str(tmp_path / "steamapps" / "x"))["refused"] == "steam_library"
    assert not (tmp_path / "mod" / "new").exists()

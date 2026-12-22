"""Codex Settings: record text editing, reference and ID checks, additive files and safe writing."""
import json
import pytest
from dd_viewer.backend.normalization import codex_library as read
from dd_viewer.backend.services.common.codex_drafts import CodexDraftService
from dd_viewer.backend.services.modding.codex_template import references, CodexTemplateService, DraftError, format_key, full_id, path_label, plan, rows, set_value
from dd_viewer.backend.parser.formats import parse_darkest
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, DRAFT_TYPES, Draft, settings_address
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import index, put, scope
from tests.unit.test_codex_library import codex_source

TRINKET, EFFECT, ITEM, CAMP, TRAIT = (DRAFT_BY_ID[k] for k in ("trinket", "effect", "item", "camping", "affliction"))
KNOWN = (("trinket", ("sun_ring",)), ("buff", ("brave",)), ("hero", ("crusader",)), ("rarity", ("common",)))


def codes(result, level=None):
    return [f.code for f in result.findings if level in (None, f.level)]


def content(result, path):
    return next(f.content for f in result.files if f.path == path)


def new_trinket(name="my_ring", **values):
    return json.dumps({**json.loads(TRINKET.template), "id": name, **values})


def test_every_template_is_readable_and_editable():
    for kind in DRAFT_TYPES:
        paths = [p for p, _ in rows(kind, kind.template)]
        assert kind.id_field in [path_label(p) for p in paths]
        id_path = next(p for p in paths if path_label(p) == kind.id_field)
        text = set_value(kind, kind.template, id_path, "my_new")
        assert full_id(kind, text) == ("supply:my_new" if kind is ITEM else "my_new")
        # Only that value changed.
        assert [p for (p, a), (_, b) in zip(rows(kind, kind.template), rows(kind, text)) if a != b] == [id_path]


def test_set_value_keeps_types_and_rejects_bad_text():
    text = set_value(TRINKET, TRINKET.template, ("price",), "2500")
    text = set_value(TRINKET, text, ("buffs",), "a, b")
    assert json.loads(text)["price"] == 2500 and json.loads(text)["buffs"] == ["a", "b"]
    for path, bad in ((("price",), "many"), (("price",), "NaN"), (("price",), "true")):
        with pytest.raises(DraftError):
            set_value(TRINKET, TRINKET.template, path, bad)
    with pytest.raises(DraftError):
        set_value(TRAIT, TRAIT.template, ("is_generated",), "maybe")
    with pytest.raises(DraftError):
        set_value(TRAIT, TRAIT.template, ("reaction_act_outs",), "x")
    camp = set_value(CAMP, CAMP.template, ("effects", 0, "chance", "amount"), "0.5")
    assert json.loads(camp)["effects"][0]["chance"]["amount"] == 0.5
    line = 'effect: .name "A" .target "target" .chance 100% .buff_ids "x" "y" .buff_ids "z"'
    changed = set_value(EFFECT, line, ("buff_ids", 1), "p, q")
    assert changed == 'effect: .name "A" .target "target" .chance 100% .buff_ids "x" "y" .buff_ids "p" "q"'
    for bad in ('a" .kill 1', "a // b"):
        with pytest.raises(DraftError):
            set_value(EFFECT, line, ("name", 0), bad)
    with pytest.raises(DraftError):
        set_value(EFFECT, line, ("chance", 0), "50% .kill 1")
    for text in ("[1]", "{", '{"id": "a", "id": "b"}'):
        with pytest.raises(DraftError):
            rows(TRINKET, text)
    with pytest.raises(DraftError):
        rows(EFFECT, 'effect: .name "A"\neffect: .name "B"')


def test_new_records_share_additive_files_and_names():
    buff = DRAFT_BY_ID["buff"]
    drafts = (Draft("trinket", new_trinket(buffs=["my_buff"]), names=(("koreana", "내 반지", "설명 & 더"), ("english", "My Ring", ""))),
        Draft("trinket", new_trinket("my_ring2"), names=(("english", "Two", ""),)),
        Draft("buff", set_value(buff, buff.template, ("id",), "my_buff")))
    result = plan(drafts, mod_id="my_mod", title="A & B", known=KNOWN)
    assert result.ok and "unknown_reference" not in codes(result) and "unchecked" in codes(result, "info")
    entries = json.loads(content(result, "trinkets/my_mod.entries.trinkets.json"))["entries"]
    assert [e["id"] for e in entries] == ["my_ring", "my_ring2"]
    assert json.loads(content(result, "shared/buffs/my_mod.buffs.json"))["buffs"][0]["id"] == "my_buff"
    table = content(result, "localization/my_mod.string_table.xml")
    assert '<entry id="str_inventory_title_trinketmy_ring"><![CDATA[내 반지]]></entry>' in table and "설명 & 더" in table
    assert "A &amp; B" in content(result, "project.xml")
    assert [f.path for f in result.files if f.content is None] == [
        "panels/icons_equip/trinket/inv_trinket+my_ring.png", "panels/icons_equip/trinket/inv_trinket+my_ring2.png"]
    # Every made file is one the program itself reads back as that kind.
    roles = {"camping": "camping", "affliction": "trait", "item": "item"}
    for type_id, role in roles.items():
        assert read.file_role(DRAFT_BY_ID[type_id].output.format(mod="my_mod")) == role


def test_darkest_files_and_icons_with_item_type():
    item = set_value(ITEM, ITEM.template, ("id", 0), "my_oil")
    effect = set_value(EFFECT, EFFECT.template, ("name", 0), "My Stun 1")
    result = plan((Draft("item", item), Draft("effect", effect)), mod_id="mm", known=KNOWN)
    assert result.ok
    nodes, errors = parse_darkest(content(result, "inventory/mm.inventory.items.darkest"))
    assert not errors and len(nodes) == 1
    assert "panels/icons_equip/supply/inv_supply+my_oil.png" in [f.path for f in result.files]
    assert content(result, "effects/mm.effects.darkest").startswith('effect: .name "My Stun 1"')


def test_checks():
    old = new_trinket("sun_ring")
    same = plan((Draft("trinket", old, "sun_ring", old),), mod_id="mm", known=KNOWN)
    assert codes(same, "error") == ["no_change"]
    text = set_value(TRINKET, old, ("price",), "9")
    edited = plan((Draft("trinket", text, "sun_ring", old),), mod_id="mm", known=KNOWN)
    assert edited.ok and edited.changes == (("sun_ring · price", "1000", "9"),) and "redefines" in codes(edited)
    assert not [f for f in edited.files if f.content is None]           # the original icon stays in use
    renamed = plan((Draft("trinket", old, "sun_ring", old, (("english", "New name", ""),)),), mod_id="mm", known=KNOWN)
    assert renamed.ok
    assert "used_id" in codes(plan((Draft("trinket", new_trinket("Sun_Ring")),), mod_id="mm", known=KNOWN), "error")
    assert "invalid_id" in codes(plan((Draft("trinket", new_trinket("a b")),), mod_id="mm", known=KNOWN), "error")
    assert "invalid_mod_id" in codes(plan((Draft("trinket", new_trinket()),), mod_id="../x", known=KNOWN), "error")
    assert "repeated" in codes(plan((Draft("trinket", new_trinket()),) * 2, mod_id="mm", known=KNOWN), "error")
    assert codes(plan((), mod_id="mm"), "error") == ["empty"]
    assert "syntax" in codes(plan((Draft("trinket", "{"),), mod_id="mm"), "error")
    assert "bad_text" in codes(plan((Draft("trinket", new_trinket(), names=(("english", "a]]>b", ""),)),), mod_id="mm", known=KNOWN), "error")
    missing = plan((Draft("trinket", new_trinket(buffs=["nope"], rarity="odd", hero_class_requirements=["nobody"])),), mod_id="mm", known=KNOWN)
    assert missing.ok and codes(missing).count("unknown_reference") == 3
    # A quirk and a disease with one ID would end up in the same file.
    quirk = DRAFT_BY_ID["quirk"]
    twice = plan((Draft("quirk", set_value(quirk, quirk.template, ("id",), "q")), Draft("disease", set_value(DRAFT_BY_ID["disease"], DRAFT_BY_ID["disease"].template, ("id",), "q"))), mod_id="mm")
    assert "repeated" in codes(twice, "error")


def test_none_is_no_curio_tag():
    text = set_value(DRAFT_BY_ID["affliction"], DRAFT_BY_ID["affliction"].template, ("curio_tag",), "none")
    assert not [r for r in references(DRAFT_BY_ID["affliction"], text) if r[0] == "curio_tag"]


def test_write_is_only_into_a_new_folder_outside_sources(tmp_path):
    service = CodexTemplateService((tmp_path / "program",))
    made = plan((Draft("trinket", new_trinket()),), mod_id="mm", known=KNOWN)
    source = tmp_path / "game"
    source.mkdir()
    assert service.write(made, str(source / "out"), (source,)) == {"refused": "source_or_program_folder"}
    assert service.write(made, str(tmp_path / "program" / "x"))["refused"] == "source_or_program_folder"
    assert service.write(made, "relative")["refused"] == "not_absolute"
    out = tmp_path / "out"
    done = service.write(made, str(out), (source,))["result"]
    assert sorted(done["written"]) == ["project.xml", "trinkets/mm.entries.trinkets.json"]
    assert service.write(made, str(out), (source,)) == {"refused": "destination_not_empty"}
    assert not list(source.iterdir())


def test_names_are_written_as_the_files_the_game_reads(tmp_path):
    draft = lambda name: Draft("trinket", new_trinket(), names=(("english", "Sun Ring", "Warm."), ("koreana", name, "")))
    made = plan((draft("태양 반지"),), mod_id="mm", known=KNOWN)
    note = next(f for f in made.findings if f.code == "loc_build")
    assert "mm_english.loc2, mm_koreana.loc2" in note.message
    done = CodexTemplateService().write(made, str(tmp_path / "out"))["result"]
    assert {"localization/mm.string_table.xml", "localization/mm_english.loc2", "localization/mm_koreana.loc2"} <= set(done["written"])
    from dd_viewer.backend.localization.loc2 import key_hash, read_loc2
    stored = read_loc2((tmp_path / "out/localization/mm_koreana.loc2").read_bytes())
    key = format_key(DRAFT_BY_ID["trinket"], DRAFT_BY_ID["trinket"].name_key, new_trinket())
    assert stored[key_hash(key)][0].raw == "태양 반지".encode()
    # Text the compiled format cannot hold stops the plan, not the writing.
    for name in ("a\ue00db", "a\x01b"):
        assert "bad_text" in codes(plan((draft(name),), mod_id="mm", known=KNOWN), "error")


def test_read_service_choices_records_and_known_ids(tmp_path):
    def mod(tmp):
        s = scope(tmp / "mod", SourceType.LOCAL_MOD)
        put(s.root, "inventory/a.inventory.items.darkest", b'inventory_item: .type "supply" .id "torch" .base_stack_limit 20\n')
        put(s.root, "inventory/b.inventory.items.darkest", b'inventory_item: .type "supply" .id "torch" .base_stack_limit 30\n')
        return s
    store, scopes = index(tmp_path, codex_source, mod)
    service, allowed = CodexDraftService(store), tuple(s.ref.source_id for s in scopes)
    def ask(what, **filters):
        text = filters.pop("text", None)
        return service.read(Query("codex." + what, "english", text=text, filters=filters), allowed_sources=allowed, scopes=scopes, cancelled=lambda: False)
    for kind, one in (("trinket", "sun_ring"), ("quirk", "greedy"), ("buff", "brave"), ("effect", "Stun 1"), ("camping", "pep_talk"),
            ("affliction", "fearful"), ("item", "supply:torch")):
        data = ask("choices", type=kind).data
        assert one in [c.data_id for c in data.items], kind
        record = ask("record", type=kind, id=one).data
        assert full_id(DRAFT_BY_ID[kind], record.text) == one, kind
        # An unchanged original round-trips to "no change", so the text really is the same record.
        result = plan((Draft(kind, record.text, one, record.text),), mod_id="mm", known=data.known)
        assert codes(result, "error") == ["no_change"], (kind, result.findings)
    assert data.source_roots == tuple(str(s.root) for s in scopes)
    known = dict(data.known)
    assert known["camping"] == ("pep_talk",) and "Treasure" in known["curio_tag"]
    assert ask("record", type="affliction", id="fearful").data.names[1] == ("english", "Fearful", "Runs away.")
    assert [c.data_id for c in ask("choices", type="item", text="torch").data.items] == ["supply:torch"] * 2
    # The later file of one source is the one the game uses.
    assert "30" in ask("record", type="item", id="supply:torch", source=str(allowed[-1])).data.text
    assert ask("record", type="item", id="nope").status is ResultStatus.ERROR
    assert ask("choices", type="hero").status is ResultStatus.ERROR
    assert settings_address("effect", "Stun 1") == "dd1://codex.settings?type=effect&id=Stun%201"

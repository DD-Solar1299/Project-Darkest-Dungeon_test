"""Names when a mod's XML text table is broken or missing, and how screens name a source."""
from types import SimpleNamespace

from dd_viewer.backend.localization.loc2 import build_loc2, encode_text, plain_text
from dd_viewer.bootstrap import create_read_session
from dd_viewer.frontend.app.source_text import source_text
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.models.identity import SourceType

LOCAL = (SourceType.LOCAL_MOD,)
INFO = 'display: .size 1\nenemy_type: .id "beast"\nstats: .hp 10 .def 5% .prot 0 .spd 3\n'


def names(root, language):
    session = create_read_session()
    run = lambda command: session.execute(command, lambda: False)
    try:
        token = run(ReadCommand(R.PREVIEW, path=str(root), source_type=LOCAL[0])).data.token
        ref = run(ReadCommand(R.REGISTER, token=token, confirmed=True)).data.refresh_ref
        run(ReadCommand(R.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True))
        items = run(ReadCommand(R.CATALOG_LIST, query=Query("catalog.monster", language), source_types=LOCAL)).data.items
        return {i.data_id: i.name for i in items}
    finally:
        session.close()


def mod(root, xml, **tables):
    for name in ("wolf_A", "bear_A"):
        folder = root / "monsters" / name[:-2] / name
        folder.mkdir(parents=True)
        (folder / (name + ".info.darkest")).write_text(INFO, encoding="utf-8")
    (root / "localization").mkdir()
    (root / "localization" / "beasts.string_table.xml").write_text(xml, encoding="utf-8")
    for language, entries in tables.items():
        (root / "localization" / f"123_{language}.loc2").write_bytes(build_loc2(entries))


def test_names_come_from_loc2_when_the_xml_is_broken(tmp_path):
    broken = '<root><language id="koreana"><entry id="str_monstername_wolf_A"><![CDATA[x]]></enntry></language></root>'
    mod(tmp_path / "mod", broken, koreana=[("str_monstername_wolf_A", "{colour_start|notable}늑대{colour_end}")],
        english=[("str_monstername_wolf_A", "Wolf"), ("str_monstername_bear_A", "Bear")])
    assert names(tmp_path / "mod", "koreana") == {"wolf_A": "늑대", "bear_A": "Bear"}


def test_readable_xml_wins_over_loc2(tmp_path):
    xml = '<root><language id="english"><entry id="str_monstername_wolf_A"><![CDATA[New wolf]]></entry></language></root>'
    mod(tmp_path / "mod", xml, english=[("str_monstername_wolf_A", "Old wolf"), ("str_monstername_bear_A", "Bear")])
    (tmp_path / "mod" / "localization" / "bad_english.loc2").write_bytes(b"not a table")
    assert names(tmp_path / "mod", "english") == {"wolf_A": "New wolf", "bear_A": "Bear"}


def test_plain_text_drops_colour_marks():
    assert plain_text(encode_text("a {colour_start|harmful}붉은{colour_end} %d")) == "a 붉은 %d"


def test_source_text():
    row = SimpleNamespace(ref=SimpleNamespace(source_id=7), path="C:\\mods\\선워드")
    shell = SimpleNamespace(ui=lambda key: ui_text("koreana", key), read_panel=SimpleNamespace(rows=(row,)))
    assert source_text(shell, "local_mod", 7) == "로컬 모드 · 선워드"
    assert source_text(shell, "local_mod · nm_1", 7) == "로컬 모드 · nm_1"
    assert source_text(shell, "base_game", 7) == "기본 게임"
    assert source_text(shell, "My own label") == "My own label"


def test_monster_skill_names_are_read_from_the_mod(tmp_path):
    root = tmp_path / "mod"
    mod(root, "<root></root>", koreana=[("str_monster_skill_bite", "물기")])
    info = root / "monsters/wolf/wolf_A/wolf_A.info.darkest"
    info.write_text(INFO + 'skill: .id "bite" .type "melee" .atk 80% .dmg 1 2 .crit 0% .launch 12 .target 12\n'
        'skill: .id "howl" .type "ranged" .atk 0% .dmg 0 0 .crit 0% .launch 34 .target 12\n', encoding="utf-8")
    session = create_read_session()
    run = lambda command: session.execute(command, lambda: False)
    try:
        token = run(ReadCommand(R.PREVIEW, path=str(root), source_type=LOCAL[0])).data.token
        ref = run(ReadCommand(R.REGISTER, token=token, confirmed=True)).data.refresh_ref
        run(ReadCommand(R.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True))
        page = run(ReadCommand(R.MODULE_READ, query=Query("monster.viewer", "koreana", filters={"id": "wolf_A"}), source_types=LOCAL)).data
        assert [(s.data_id, s.name) for s in page.skills] == [("bite", "물기"), ("howl", "")]
    finally:
        session.close()

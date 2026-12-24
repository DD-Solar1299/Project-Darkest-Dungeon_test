"""Ids explained, .loc2 back to XML, broken tables, tone guide and the exchange with an AI."""
from dataclasses import replace
import json
import pytest
from dd_viewer.backend.localization.key_info import explain
from dd_viewer.backend.localization.loc2 import build_loc2, key_hash, read_loc2, table_entries
from dd_viewer.backend.localization.loc2_import import UNKNOWN_KEY, colour_names, import_loc2, name_parts, name_with_hash, write_table
from dd_viewer.backend.localization.recover_ids import known_ids, tokens_of
from dd_viewer.backend.localization.xml_repair import needs_repair, repair_table
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import SavedResourceService
from dd_viewer.backend.services.texttools.desk import TextDesk
from dd_viewer.backend.services.texttools.guide import GuideError, GuideStorage
from dd_viewer.shared.models.glossary import Term
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage


@pytest.fixture
def desk(tmp_path):
    saved = SavedResourceService(FileWorkspaceSaveStorage(tmp_path / "saves"))
    return TextDesk(saved, SavedBookService(saved), tmp_path / "app")


def test_ids_are_explained(desk):
    about = desk.about("str_monster_skill_groping_hands", "koreana")
    assert "groping_hands" in about and "몬스터" in about and "스킬" in about
    assert "monster" in desk.about("str_monster_skill_groping_hands", "english").casefold()
    assert "crusader" in repr(explain("combat_skill_name_crusader_smite")) and "smite" in desk.about("combat_skill_name_crusader_smite", "koreana")
    assert desk.about("zz_something_else", "koreana")                      # an unknown form still says so


def test_loc2_becomes_xml_that_builds_the_same_file():
    texts = [("str_monster_skill_groping_hands", "사기 증진"), ("my_own_id", "A {colour_start|notable}b{colour_end}\nc %d"), ("bark", "1"), ("bark", "2")]
    raw = build_loc2(texts)
    table = import_loc2(raw, "koreana", known_ids((), (), tokens_of(b'skill: .id "groping_hands"'), ()), colour_names(("notable",)))
    keys = {t.key for t in table.texts}
    assert "str_monster_skill_groping_hands" in keys and sum(k.startswith(UNKNOWN_KEY) for k in keys) == 2
    content = write_table({"koreana": [(t.key, t.text) for t in table.texts]})
    again = table_entries(content)["koreana"]
    # The file changes only in the order of its texts: every id still finds the same ones.
    assert read_loc2(build_loc2(again)) == read_loc2(raw)
    assert key_hash(next(k for k, t in again if "colour_start|notable" in t)) == key_hash("my_own_id")
    assert key_hash(name_with_hash(0xDEADBEEF, UNKNOWN_KEY)) == 0xDEADBEEF
    assert name_parts("localization/my_mod_koreana.loc2") == ("localization", "my_mod", "koreana")


def test_ids_of_hero_lines_and_numbered_texts_are_found():
    other = ("str_prisoner_damage_full", "trigger_curio_quirk_tapeworm")
    known = known_ids((), other, {"nun_love_1", "nun_love_2"}, {"nun"}, {"sleepy"})
    for key in ("nun+str_bark_hobby_sleepy", "nun+str_comment_move_disease_vampire_crave", "nun+str_prisoner_damage_full",
            "nun+trigger_curio_quirk_tapeworm", "quirk_transition_nun_love_1_to_nun_love_2", "journal_page_text_119"):
        assert known.get(key_hash(key)) == key


def test_broken_table_is_written_again():
    broken = ('<?xml version="1.0" encoding="utf-8"?>\n<root>\n<language id="koreana">\n<entry id="a"><![CDATA[하나]]></entry>\n'
        '<entry id="b"><![CDATA[둘</entry>\n<entry id="c">셋 & 넷</entry>\n<entry id="d"><![CDATA[다섯]]>\n<entry id="e"><![CDATA[여섯]]></entry>\n').encode()
    assert needs_repair(broken)
    repair = repair_table(broken)
    assert dict(table_entries(repair.content)["koreana"]) == {"a": "하나", "b": "둘", "c": "셋 & 넷", "d": "다섯", "e": "여섯"}
    assert {"NO_CDATA_END", "SPECIAL_CHARACTER", "NO_ENTRY_END"} <= {code for code, _, _ in repair.fixes} and repair.fixes_total >= 3
    healthy = write_table({"english": [("a", "x & y")]})
    assert not needs_repair(healthy) and not repair_table(healthy).fixes_total


def test_guide_is_kept_and_chosen_by_text(tmp_path, desk):
    guides = desk.guides
    mine = {**desk.default_guide("koreana"), "speakers": {"crusader": "근엄한 하오체"}}
    guides.save("koreana", mine)
    assert GuideStorage(tmp_path / "app").get("koreana") == mine
    with pytest.raises(GuideError):
        guides.save("koreana", {**mine, "common": "x" * 60_001})
    assert any("하오체" in rule for _, rule in desk.rules("crusader+str_bark_stress", "koreana", "koreana"))
    assert not any("하오체" in rule for _, rule in desk.rules("vestal+str_bark_stress", "koreana", "koreana"))
    path = tmp_path / "app" / "translation" / "guide.json"
    path.write_text("{", encoding="utf-8")
    broken = GuideStorage(tmp_path / "app")
    assert broken.get("koreana") == desk.default_guide("koreana") and broken.unreadable
    broken.save("koreana", mine)
    assert [p.read_text() for p in path.parent.glob("guide.unreadable-*.json")] == ["{"]
    (tmp_path / "rules.md").write_text("짧게", encoding="utf-8");(tmp_path / "bad.txt").write_bytes(b"\xb0\xa1")
    assert desk.read_guide_file(tmp_path / "rules.md") == "짧게" and desk.read_guide_file(tmp_path / "bad.txt") is None


def test_request_and_answer(desk):
    desk.terms = lambda *pair: (Term(*pair, "stress", "스트레스", True), Term(*pair, "hero", "영웅"))
    texts = {("english", "str_monster_skill_a"): ("Deal %d stress",), ("english", "bark"): ("one", "two\\nlines"),
        ("koreana", "bark"): ("하나",), ("english", "done"): ("Done",), ("koreana", "done"): ("끝",)}
    page = desk.book_page(texts, "english", "koreana", label="book")
    assert [(r.key, r.occurrence, r.status) for r in page.rows][-1:] == [("str_monster_skill_a", 0, "MISSING")] and page.total == 4
    assert desk.book_page(texts, "english", "koreana", "UNTRANSLATED").total == 2 and desk.book_page(texts, "english", "koreana", text="끝").total == 1
    asks = desk.asks((r, r.target_text) for r in page.rows)
    request = desk.request(asks, "english", "koreana", "koreana")
    assert "stress = 스트레스" in request and "hero = 영웅" not in request and '"id": "str_monster_skill_a"' in request
    answer = "Here:\n```json\n" + "\n".join(json.dumps(x, ensure_ascii=False) for x in (
        {"n": 4, "text": "압박을 준다"}, {"n": 2, "text": "둘\n줄"}, {"n": 99, "text": "?"})) + "\n```"
    reply = desk.reply(asks, "english", "koreana", answer)
    assert reply.missing == (1, 3) and reply.dropped == 1
    second, first = reply.candidates
    assert first.warnings == ("TOKENS", ("TERM", "stress", "스트레스")) and second.text == "둘\\n줄" and not second.warnings
    assert desk.reply(asks, "english", "koreana", "sorry") is None
    # A repeating id takes its other texts along.
    change = desk.check_lines(None, None, "koreana", asks, {2: second.text}, "Mod")
    view = desk.apply(change)
    assert [(t.key, t.texts) for t in desk.lines.texts(view.copy_id)] == [("bark", ("하나", "둘\\n줄"))]
    many = [replace(asks[3], key=f"id_{i}") for i in range(120)]
    assert max(map(len, desk.batches(many))) <= 40 and sum(map(len, desk.batches(many))) == len(many)

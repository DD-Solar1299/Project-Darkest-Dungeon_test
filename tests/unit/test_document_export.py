"""Document Export: what is read for a document, and the four files made from it (reopened here)."""
from datetime import datetime
from io import BytesIO
import struct
import zlib
import pytest
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.document_build import COMPARE, DocumentService
from dd_viewer.backend.services.common.document_files import COLUMN_LINES, DocumentFileService, cards, render
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.document_export import SCOPE_BUILD, SCOPE_LIST, DocEntry, DocSection, Document, DocumentFormat, RankText
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import base_fixture, put, scope
from tests.unit.test_combat_simulation import HERO

WORDS = {w: w for w in ("overview", "details", "about", "number", "name", "info", "description", "section", "item", "value", "continued")}


def png(width=4, height=4):
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress((b"\0" + b"\x30\x60\x90" * width) * height)) + chunk(b"IEND", b""))


def reader(store, scopes):
    service = DocumentService(store)

    def read(scope=SCOPE_BUILD, language="english", text=None, **filters):
        return service.read(Query(scope, language, text=text, filters=filters), allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes)
    return read


def two_heroes(tmp_path):
    """The same crusader in both folders; the mod's vestal hits harder."""
    scopes = scope(tmp_path / "base", SourceType.BASE_GAME), scope(tmp_path / "mod", SourceType.LOCAL_MOD)
    store = IndexStore()
    for one, atk in zip(scopes, (b"85%", b"95%")):
        put(one.root, "heroes/crusader/crusader.info.darkest", HERO)
        put(one.root, "heroes/vestal/vestal.info.darkest", HERO.replace(b"crusader", b"vestal").replace(b".atk 85% .dmg 0% .crit 0%", b".atk " + atk + b" .dmg 0% .crit 0%"))
        put(one.root, "heroes/vestal/vestal_A/vestal_portrait_roster.png", png(85, 85))
        assert IndexService(ScannerService(), ParserService(), store).refresh(one, expected_revision=0, generation=0)[1]
    return store, scopes


@pytest.fixture
def heroes(tmp_path):
    store, scopes = two_heroes(tmp_path)
    return reader(store, scopes), [str(s.ref.source_id) for s in scopes]


def test_heroes_are_listed_and_compared_with_the_original(heroes):
    read, (base, mod) = heroes
    items = read(SCOPE_LIST, category="hero").data.items
    assert {(i.data_id, i.source_id) for i in items} == {(h, s) for h in ("crusader", "vestal") for s in (base, mod)}
    assert len(read(SCOPE_LIST, category="hero", text="vest").data.items) == 2
    guide = read(category="hero", type="guide", records=((mod, "vestal"), (mod, "crusader"))).data
    vestal, crusader = guide.entries
    rows = {s.title.rsplit(".", 1)[1]: dict(s.rows) for s in vestal.sections}
    assert rows["equipment"]["2"] == "atk 0% · dmg 7 14 · crit 4% · spd 1" and "hp " in rows["equipment"]["1"]
    assert rows["combat_skills"]["smite (Lv 2)"] == "type melee · atk 90% · dmg 0% · crit 1% · launch 12 · target 12"
    assert vestal.image == png(85, 85) and crusader.image is None and crusader.image_status == "MISSING" and not vestal.files
    chosen = ((mod, "vestal"), (mod, "crusader"), (base, "vestal"))
    compare = read(category="hero", type="compare", records=chosen).data
    assert [e.data_id for e in compare.entries] == ["vestal"] and compare.skipped == 2       # crusader is the same in both
    assert [s.title for s in compare.entries[0].sections] == [COMPARE] and "atk 95%" in str(compare.entries[0].sections[0].rows)
    check = read(category="hero", type="check", records=chosen).data
    assert len(check.entries) == 3 and all(e.name_status == "MISSING" and not e.sections for e in check.entries)
    detail = read(category="hero", type="detail", records=((mod, "vestal"),)).data.entries[0]
    assert detail.files and "smite (Lv 1)" in dict(next(s for s in detail.sections if s.title.endswith("combat_skills")).rows)


def test_catalog_records_and_wrong_requests(tmp_path):
    one = scope(tmp_path / "game")
    base_fixture(one.root)
    store = IndexStore()
    assert IndexService(ScannerService(), ParserService(), store).refresh(one, expected_revision=0, generation=0)[1]
    read, source = reader(store, (one,)), str(one.ref.source_id)
    entry = read(category="monster", type="guide", records=((source, "skeleton_defender_A"),)).data.entries[0]
    assert entry.name == "Bone Defender" and any("15" in row for s in entry.sections for row in s.rows)
    assert read(category="monster", type="guide", records=((source, "nobody"),)).status is ResultStatus.ERROR
    for filters in ({"category": "nothing"}, {"category": "monster", "type": "guide"}, {"category": "monster", "type": "x", "records": ((source, "a"),)}):
        assert read(**filters).errors[0].message_key == "alpha.document.error.request"


DOCUMENT = Document("공략 =1+1", ("출처: 원본",), (
    DocEntry("십자군", "ID: crusader", "첫 줄\n둘째 줄", (DocSection("기본", (("HP", "33"), ("수식", "=1+1"), ("", "목록")), note="쓰인 그대로"),), png()),
    DocEntry("긴 항목", sections=(DocSection("스킬", tuple((f"스킬 {i}", "가" * 60) for i in range(60))),)),
    DocEntry("표", "", "설명", (DocSection("", tuple((f"줄 {i}", "@x") for i in range(30)), ("이름", "값")),))))


def test_every_format_holds_the_same_text():
    from docx import Document as Word
    from openpyxl import load_workbook
    from pptx import Presentation
    wanted = ("십자군", "ID: crusader", "둘째 줄", "33", "=1+1", "목록", "스킬 59", "줄 29", "@x", "출처: 원본")
    text = render(DOCUMENT, DocumentFormat.TXT, WORDS).decode("utf-8")
    word = Word(BytesIO(render(DOCUMENT, DocumentFormat.DOCX, WORDS)))
    words = "\n".join([p.text for p in word.paragraphs] + [c.text for t in word.tables for c in t._cells])
    book = load_workbook(BytesIO(render(DOCUMENT, DocumentFormat.XLSX, WORDS)))
    cells = [c for page in book for row in page for c in row if c.value is not None]
    deck = Presentation(BytesIO(render(DOCUMENT, DocumentFormat.PPTX, WORDS)))
    shapes = [s for page in deck.slides for s in page.shapes]
    slides = "\n".join([s.text_frame.text for s in shapes if s.has_text_frame] + [c.text_frame.text for s in shapes if s.has_table
        for row in s.table.rows for c in row.cells])
    for part in wanted:
        assert part in text and part in words and part in slides and any(part in str(c.value) for c in cells), part
    assert all(c.data_type != "f" for c in cells) and any(c.value == 33 for c in cells)
    assert len(word.inline_shapes) == 1 and len([s for s in shapes if s.shape_type == 13]) == 1
    assert all(s.top + s.height <= deck.slide_height and s.left + s.width <= deck.slide_width for s in shapes)


def test_long_entries_continue_and_nothing_is_lost():
    pages = cards(DOCUMENT.entries[1])
    assert len(pages) > 2 and all(len(p) <= COLUMN_LINES for p in pages)
    assert [label for p in pages for _, label, _ in p if label] == [f"스킬 {i}" for i in range(60)]
    huge = DocEntry("x", description="나" * 5000)
    assert "".join(t for p in cards(huge) for _, _, t in p) == "나" * 5000


def test_files_are_new_and_protected_folders_are_refused(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    service = DocumentFileService(tmp_path / "app", (game,))
    clock = lambda: datetime(2026, 12, 23, 9, 0, 0)
    paths = [service.save(DOCUMENT, "txt", WORDS, clock=clock)["path"] for _ in range(2)]
    assert paths[0] != paths[1] and sorted(str(p) for p in (tmp_path / "app").rglob("*") if p.is_file()) == sorted(paths)
    assert service.save(DOCUMENT, "txt", WORDS, folder=str(game)) == {"path": None, "refused": "source_or_program_folder"}
    (game / "inside").mkdir()
    assert DocumentFileService(None).save(DOCUMENT, "txt", WORDS, folder=str(game / "inside"), forbidden=(str(game),))["refused"]
    (game / "inside").rmdir()
    assert DocumentFileService(None).save(DOCUMENT, "txt", WORDS, folder=str(tmp_path), forbidden=(str(game),))["path"]      # beside it is fine
    assert service.save(DOCUMENT, "txt", WORDS, folder=str(tmp_path / "gone"))["refused"] == "no_folder"
    assert not list(game.iterdir()) and DocumentFileService(None).save(DOCUMENT, "txt", WORDS)["refused"] == "no_folder"


def pages_of(entry):
    return {n: [s.title.rsplit(".", 1)[-1] for s in entry.sections if s.page == n] for n in sorted({s.page for s in entry.sections})}


def test_page_templates_of_monster_dungeon_and_town(tmp_path):
    from tests.unit.test_dungeon import dungeon_files
    from tests.unit.test_hamlet import town
    one = scope(tmp_path / "game", SourceType.BASE_GAME)
    base_fixture(one.root)
    dungeon_files(one.root)
    town(one.root)
    store = IndexStore()
    assert IndexService(ScannerService(), ParserService(), store).refresh(one, expected_revision=0, generation=0)[1]
    read, source = reader(store, (one,)), str(one.ref.source_id)

    def entry(category, data_id, kind="guide"):
        return read(category=category, type=kind, records=((source, data_id),)).data.entries[0]
    monster = entry("monster", "skeleton_defender_A")
    pages = pages_of(monster)
    assert pages[1] == ["basic", "stats", "resists", "skills"] and "encounters" in pages[2] and set(pages) == {1, 2}
    met = dict(next(s for s in monster.sections if s.title.endswith("encounters")).rows)
    assert any("(4)" in v for v in met.values()) and all("alpha.dungeon.kind." in k for k in met)
    dungeon = entry("dungeon", "crypts")
    pages = pages_of(dungeon)
    assert "unlock" in pages[1] and pages[2] == ["monsters", "encounters", "props"] and {"bosses", "plot_quests", "goals"} <= set(pages[3])
    assert dungeon.image and "gold ×4500" in str(dungeon.sections)
    assert {i.data_id for i in read(SCOPE_LIST, category="event").data.items} == {"dry_week", "new_blood"}
    whole = entry("town", read(SCOPE_LIST, category="town").data.items[0].data_id)
    text = str(whole.sections)
    assert set(pages_of(whole)) == {1, 2, 3} and whole.image and "deed 3" in text and "No drinks." in text and "Bank" in text
    assert "deed" in str(entry("district", "bank").sections) and entry("event", "dry_week").description == "No drinks."
    assert read(category="town", type="compare", records=((source, "town"),)).data.skipped == 1


def test_each_template_page_starts_on_its_own_slide():
    from docx import Document as Word
    from pptx import Presentation
    entry = DocEntry("십자군", "정보", "", tuple(DocSection(f"묶음 {n}", ((f"값 {n}", "1"),), page=n) for n in (1, 2, 3)), png())
    plain = DocEntry("카드", "정보")
    document = Document("제목", (), (entry, plain, plain))
    deck = Presentation(BytesIO(render(document, DocumentFormat.PPTX, WORDS)))
    texts = ["\n".join(s.text_frame.text for s in page.shapes if s.has_text_frame) for page in deck.slides]
    assert len(texts) == 5 and [f"{n}/3" in texts[n] and f"묶음 {n}" in texts[n] for n in (1, 2, 3)] == [True] * 3
    assert texts[4].count("카드") == 2
    word = Word(BytesIO(render(document, DocumentFormat.DOCX, WORDS)))
    assert [p.text for p in word.paragraphs if p.paragraph_format.page_break_before] == ["묶음 2", "묶음 3"]


def test_skill_tables_carry_icons_and_long_tables_continue_inside_the_slide():
    from openpyxl import load_workbook
    from pptx import Presentation
    columns, rows = ("스킬", "명중", "효과"), tuple((f"스킬 {i}", "90%", "기절 " * (i * 4)) for i in range(40))
    section = DocSection("전투 스킬", tuple((a, b) for a, b, _ in rows), page=1, grid=(columns, rows), icons=(png(),) * 40, note="메모")
    entries = tuple(DocEntry(f"영웅 {n}", sections=(section,)) for n in range(5))
    deck = Presentation(BytesIO(render(Document("제목", (), entries), "pptx", WORDS)))
    shapes = [s for page in deck.slides for s in page.shapes]
    names = [row.cells[0].text_frame.text for s in shapes if s.has_table for row in s.table.rows]
    assert [n for n in names if n.startswith("스킬 ")] == [f"스킬 {i}" for i in range(40)] * 5 and names.count("스킬") > 5
    assert sum(s.shape_type == 13 for s in shapes) == 200
    assert all(s.top + s.height <= deck.slide_height and s.left + s.width <= deck.slide_width for s in shapes)
    contents = "\n".join(s.text_frame.text for s in deck.slides[1].shapes if s.has_text_frame)
    first = next(n for n, page in enumerate(deck.slides, 1) if n > 2 and any(s.has_text_frame and "영웅 3" in s.text_frame.text for s in page.shapes))
    assert f"{first}   영웅 3" in contents
    book = load_workbook(BytesIO(render(Document("제목", (), entries), "xlsx", WORDS)))
    assert book["전투 스킬"].max_row == 201 and [c.value for c in book["전투 스킬"][1]] == ["number", "name", *columns] and "details" not in book.sheetnames


def test_small_cards_share_a_slide():
    from pptx import Presentation
    entries = tuple(DocEntry(f"장신구 {n}", sections=(DocSection("기본", (("희귀도", "흔함"),)),)) for n in range(8))
    deck = Presentation(BytesIO(render(Document("제목", (), entries), "pptx", WORDS)))
    assert len(deck.slides) == 3                    # cover, contents, one slide of cards


def test_hero_skill_icons_come_from_the_art_file(tmp_path):
    one = scope(tmp_path / "game", SourceType.BASE_GAME)
    put(one.root, "heroes/crusader/crusader.info.darkest", HERO + b'tag: .id "heavy"\ncrit: .effects "on_crit"\n')
    put(one.root, "heroes/crusader/crusader.art.darkest", b'combat_skill: .id "smite" .icon "two" .anim "a"\ncombat_skill: .id "holy_lance" .icon "nine"\n'
        b'weapon: .name "crusader_weapon_1" .icon "eqp_weapon_1.png"\narmour: .name "crusader_armour_0" .icon "eqp_armour_0.png"\n')
    put(one.root, "heroes/crusader/crusader.ability.two.png", png(8, 8))
    put(one.root, "heroes/crusader/icons_equip/eqp_weapon_1.png", png(6, 12))
    put(one.root, "heroes/crusader/icons_equip/eqp_armour_0.png", png(5, 10))
    store = IndexStore()
    assert IndexService(ScannerService(), ParserService(), store).refresh(one, expected_revision=0, generation=0)[1]
    read, source = reader(store, (one,)), str(one.ref.source_id)
    entry = read(category="hero", type="guide", records=((source, "crusader"),)).data.entries[0]
    found = {s.title.rpartition(".")[2]: s for s in entry.sections}
    skills = found["combat_skills"]
    assert skills.codes[0] == "smite" and entry.origin == "heroes/crusader/crusader.info.darkest"
    assert found["hero_basic"].rows == (("tag", "heavy"),) and found["hero_special"].rows == (("crit.effects", "on_crit"),)
    assert dict(zip((a for a, _ in found["equipment"].rows), found["equipment"].icons))["2"] == (png(6, 12),) and found["equipment"].icons[0] == (png(5, 10),)
    assert dict(zip((a for a, _ in skills.rows), skills.icons)) == {"smite (Lv 2)": png(8, 8), "stunning_blow (Lv 1)": None, "holy_lance (Lv 1)": None,
        "battle_heal (Lv 1)": None, "bulwark (Lv 1)": None}
    assert "effect Stun 1, Self Buff" in str(skills.rows)


def test_a_file_may_go_beside_protected_folders_but_not_inside(tmp_path):
    downloads, program = tmp_path / "Downloads", tmp_path / "Downloads" / "DD Viewer"
    (downloads / "game").mkdir(parents=True)
    (downloads / "game" / "Darkest.exe").write_bytes(b"")
    program.mkdir()
    service = DocumentFileService(tmp_path / "app", (program,), downloads)
    assert service.default_folder() == downloads
    assert service.save(DOCUMENT, "txt", WORDS)["path"].startswith(str(downloads))
    assert DocumentFileService(tmp_path / "app", (downloads,), downloads).default_folder() == tmp_path / "app" / "exports"
    for inside in (program, downloads / "game"):
        assert service.save(DOCUMENT, "txt", WORDS, folder=str(inside))["refused"]
        assert DocumentFileService(tmp_path / "app", (program,), inside).default_folder() == tmp_path / "app" / "exports"


def slide_words(page):
    return "\n".join([s.text_frame.text for s in page.shapes if s.has_text_frame] + [c.text_frame.text for s in page.shapes if s.has_table
        for row in s.table.rows for c in row.cells])


def test_slide_looks_hold_every_word_and_stay_inside_the_slide():
    from pptx import Presentation
    columns, squares = ("스킬", "대상 위치"), RankText.of("적 1·2열 전체", (1, 2), False, "전체")
    groups = tuple((str(n), ("해골 병사", "a_very_long_monster_name_" * 3, f"몬스터 {n}", "뼈 궁수")) for n in range(40))
    sections = (
        DocSection("능력치", tuple((f"값 {n}", f"{n}%") for n in range(9)), page=1, look="tiles"),
        DocSection("기본", (("종", "해골"),), page=1, look="side"),
        DocSection("긴 기본", tuple((f"줄 {n}", "긴 값 " * 20) for n in range(9)), page=1, look="side"),        # too much for the side: a table
        DocSection("긴 능력치", (("이름", "너무 긴 값 " * 30),), page=1, look="tiles"),
        DocSection("스킬", (("베기", str(squares)),), page=1, grid=(columns, (("베기", squares),)), codes=("slash_id",)),
        DocSection("조합", (("복도", "글"),), note="메모", page=2, look="chips", parts=(("복도", groups),)),
        DocSection("퀘스트", (("퀘스트 1", "글"),), page=3, look="panels", parts=(("퀘스트 1", (("길이", "2"), ("", "덧붙임"))),)),
        DocSection("건물", (("여관", "글"),), page=3, look="boxes", parts=tuple((f"여관 {n}", (("조건", str(n)), ("", "쉬는 곳"))) for n in range(9))))
    entry = DocEntry("해골", "ID: bone", "설명", sections, png(), "bone", "원본 · monsters/bone.info.darkest", ((1, "능력치와 스킬"), (2, "출현"), (3, "그 밖")))
    curio = DocEntry("상자", "", "", (DocSection("결과", (("전리품 75.00%", "A ×2"), ("25.00%", "없음"))),), png())
    deck = Presentation(BytesIO(render(Document("몬스터", (), (entry, curio), "monster", "몬스터 / 공략"), "pptx", WORDS)))
    words = "\n".join(map(slide_words, deck.slides))
    for part in ("값 8", "해골", "줄 8", "너무 긴 값", "slash_id", "전체", "몬스터 39", "a_very_long_monster_name_" * 3, "메모", "퀘스트 1", "덧붙임", "여관 8",
            "원본 · monsters/bone.info.darkest", "해골  /  출현", "DARKEST DUNGEON / 몬스터 / 공략", "75.00%", "전리품: A ×2"):
        assert part in words, part
    assert all(s.left >= 0 and s.top >= 0 and s.top + s.height <= deck.slide_height and s.left + s.width <= deck.slide_width for page in deck.slides for s in page.shapes)
    text = render(Document("몬스터", (), (entry,)), "txt", WORDS).decode("utf-8")
    assert "베기: 적 1·2열 전체" in text


def test_a_list_of_records_with_short_values_is_a_table():
    from pptx import Presentation
    entries = tuple(DocEntry(f"물건 {n}", "", "", (DocSection("기본", (("종류", "보급품"), ("가격", str(n * 10)))[:2 if n else 1], look="tiles"),), None, f"item_{n}")
        for n in range(20))
    deck = Presentation(BytesIO(render(Document("아이템", (), entries, "item"), "pptx", WORDS)))
    rows = [[c.text_frame.text for c in row.cells] for page in deck.slides for s in page.shapes if s.has_table for row in s.table.rows]
    assert rows[0] == ["", "name", "ID", "종류", "가격"] and [r[1] for r in rows if r[0]] == [e.name for e in entries]
    for number, name, code, *_ in (r for r in rows if r[0]):
        assert name in slide_words(deck.slides[int(number) - 1]) and code.startswith("item_")

"""Pictures of the Resource Manager by menu, owner and plate: synthetic files only."""
import pytest

from dd_viewer.backend.services.common.resource_browser import ResourceBrowserService
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.resource_browser import category_of
from dd_viewer.shared.models.resource_gallery import LARGE, SMALL, owner_of, picture_key, skin_of, to_skin
from tests.unit.test_catalog import index, put, scope
from tests.unit.test_resource_browser import atlas, png, skel
from tests.unit.test_saved_resources import make

HERO = "heroes/crusader/"
TEXTS = ('<?xml version="1.0" encoding="utf-8"?><root><language id="koreana"><entry id="hero_class_name_crusader">'
    "<![CDATA[성전사]]></entry></language></root>")


@pytest.fixture
def made(tmp_path):
    def mods(tmp):
        base = tmp / "base"
        put(base, HERO + "crusader.info.darkest", b"id_index: .index 1\n")
        put(base, "localization/heroes.string_table.xml", TEXTS.encode())
        for pose in ("walk", "idle"):
            put(base, HERO + f"anim/crusader.sprite.{pose}.skel", skel())
            put(base, HERO + f"anim/crusader.sprite.{pose}.atlas", atlas(f"crusader.sprite.{pose}.png"))
            for i, skin in enumerate("AB"):
                put(base, HERO + f"crusader_{skin}/anim/crusader.sprite.{pose}.png", png(8, 8, 10 + i))
        for i, skin in enumerate("AB"):
            put(base, HERO + f"crusader_{skin}/crusader_portrait_roster.png", png(6, 6, 20 + i))
        for i, name in enumerate(("two", "one")):
            put(base, HERO + f"crusader.ability.{name}.png", png(4, 4, 30 + i))
        put(base, "props/shared/curios/crate/crate.png", png(4, 4, 40))
        put(base, "panels/hero_panel.png", png(4, 4, 50))
        mod = scope(tmp / "mod", SourceType.LOCAL_MOD)          # another sheet for skin A, the same portrait
        put(mod.root, HERO + "crusader_A/anim/crusader.sprite.idle.png", png(8, 8, 99))
        put(mod.root, HERO + "crusader_A/crusader_portrait_roster.png", png(6, 6, 20))
        mover = scope(tmp / "mover", SourceType.LOCAL_MOD)      # another movement, and no sheet
        put(mover.root, HERO + "anim/crusader.sprite.walk.skel", skel(b"2.1.08"))
        return mod, mover
    # index() takes one extra scope per builder; the first call writes every folder.
    found = []
    def first(tmp):
        found.extend(mods(tmp))
        return found[0]
    store, scopes = index(tmp_path, first, lambda _tmp: found[1])
    return ResourceBrowserService(store), scopes


def ask(made, text=None, source=None, **filters):
    svc, scopes = made
    kind = "resource.pictures" if "looks" in filters else "resource.gallery"
    return svc.read(Query(kind, "koreana", text=text, filters=filters, source_filter=(source,) if source else None),
        allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes, cancelled=lambda: False)


def test_paths_say_whose_picture_it_is():
    assert category_of("props/shared/curios/crate/crate.png") == "curio" and category_of("props/crypts/door.png") == "dungeon"
    assert owner_of("dlc/9_x/features/f/heroes/Flagellant/anim/a.png") == ("hero", "flagellant")
    assert owner_of("panels/icons_equip/trinket/a.png") == ("codex", "trinket") and owner_of("panels/x.png") == ("shared", "panels")
    assert picture_key("dlc/9_x/features/f/heroes/f/f_B/a.png", "f") == picture_key("heroes/f/f_A/a.png", "f") == "heroes/f/*/a.png"
    assert skin_of(HERO + "Crusader_B/x.png", "crusader") == "B" and skin_of(HERO + "x_b/x.png", "crusader") == ""
    assert to_skin(HERO + "crusader_A/anim/x.png", "crusader", "C") == HERO + "crusader_C/anim/x.png"
    assert to_skin(HERO + "x.png", "crusader", "C") == HERO + "x.png"


def test_contents_and_plates(made):
    page = ask(made, category="hero", owner="crusader").data
    assert dict(page.shelves) == {"hero": 6, "curio": 1, "shared": 1}
    hero = page.owners[0]
    assert (hero.owner, hero.name, hero.count) == ("crusader", "성전사", 6) and "idle" in hero.cover.path
    # Portraits by skin, then movements and skills in the game's own order; sheets are not pictures of their own.
    assert [(p.section, p.name, p.skin) for p in page.plates] == [("PORTRAIT", "portrait_roster", "A"), ("PORTRAIT", "portrait_roster", "B"),
        ("POSE", "idle", ""), ("POSE", "walk", ""), ("ABILITY", "ability.one", ""), ("ABILITY", "ability.two", "")]
    portrait, idle, walk = page.plates[1], page.plates[2], page.plates[3]
    assert [look.skin for look in portrait.looks] == ["B", "A"]         # the mod's equal portrait is not listed again
    assert [(look.base, look.skin) for look in idle.looks] == [(True, "A"), (True, "B"), (False, "A")]
    modded = idle.looks[2]
    assert [p.rpartition(".")[2] for _, p in modded.files] == ["skel", "atlas", "png"] and len(modded.copies) == 1
    moved = [look for look in walk.looks if not look.base]              # only the movement differs: drawn on the game's sheets
    assert {look.skin for look in moved} == {"A", "B"} and all(len(look.copies) == 1 and look.copies[0][1].endswith(".skel") for look in moved)


def test_search_and_source(made):
    _, scopes = made
    assert [p.name for p in ask(made, "성전사").data.plates] and ask(made, "성전사").data.total == 6
    assert {p.name for p in ask(made, "idle").data.plates} == {"idle"}
    mod = ask(made, source=scopes[1].ref.source_id, category="hero", owner="crusader").data
    assert {(p.section, p.name) for p in mod.plates} == {("POSE", "idle")} and not mod.plates[0].looks[0].base
    assert ask(made, category="nothing").status is ResultStatus.ERROR


def test_small_pictures(made):
    page = ask(made, category="hero", owner="crusader").data
    portrait, idle = page.plates[0].looks[0], page.plates[2].looks[0]
    done = ask(made, looks=(portrait.files, idle.files, ((portrait.source_id, "gone.png"),)), size=SMALL).data.items
    assert done[0][0] == portrait.files and done[0][1].dimensions == (6, 6)
    assert done[1][1].dimensions == (8, 8)              # the fixture's skeleton holds no figure: its sheet is shown
    assert done[2][1] is None
    assert ask(made, looks=(portrait.files,), size=77).status is ResultStatus.ERROR
    put(made[1][0].root, portrait.path, png(6, 6, 200))
    assert ask(made, looks=(portrait.files,), size=LARGE).data.items[0][1] is None      # changed since it was registered


def test_use_replaces_and_warns(tmp_path):
    resources = make(tmp_path)[1]
    books = SavedBookService(resources)
    path = HERO + "crusader_A/crusader_portrait_roster.png"
    view = books.apply(books.check_use(None, None, ((path, png(6, 6, 1)),), "기사단", sizes={path: (6, 6)}))
    again = books.check_use(view.copy_id, view.token, ((path, png(9, 6, 2)),), sizes={path: (6, 6)}, shared=True)
    assert [k for k, _ in again.warnings] == ["REPLACED", "OTHER_SIZE", "SHARED_POSE"] and again.title == "기사단"
    after = books.apply(again)
    assert [c for _, c in books.contents(view.copy_id)] == [png(9, 6, 2)]
    with pytest.raises(Refused):
        books.check_use(view.copy_id, after.token, ((path, png(9, 6, 2)),))         # already there
    with pytest.raises(Refused):
        books.check_use(view.copy_id, after.token, (), failed=(path,))
    undone = resources.undo(view.copy_id, after.token)
    assert undone.files and books.contents(view.copy_id)[0][1] == png(6, 6, 1)

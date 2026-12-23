"""Books of the Resource Manager: synthetic files only."""
from uuid import uuid4
import pytest
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, title_of
from dd_viewer.shared.models.image_edit import ImageEdit
from tests.unit.test_resource_browser import atlas, png
from tests.unit.test_saved_resources import refused


@pytest.fixture
def ready(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    saves = FileWorkspaceSaveStorage(root)
    resources = SavedResourceService(saves)
    return tmp_path, saves, resources, SavedBookService(resources)


def paths(view):
    return [p.row.path for p in view.pages]


def test_new_book_collects_files_of_any_kind(ready):
    _, saves, resources, books = ready
    items = (("panels/a.png", png(8, 8)), ("audio/x.bank", b"bank"), ("panels/a.png", png(4, 4)), ("bad.png", b"no image"))
    change = books.check_add(None, None, items, "  My   <book> ", failed=("gone.png",))
    assert change.count == 2 and dict(change.warnings) == {"EXISTS": ("panels/a.png",), "NOT_ADDED": ("gone.png", "bad.png")}
    assert not saves.list()                                                # checking never writes
    stored = books.apply(change)
    view = books.open(stored.copy_id)
    assert view.title == stored.title == title_of(saves.get(view.copy_id)) == "My <book>"
    assert paths(view) == ["audio/x.bank", "panels/a.png"]                 # project.xml is not a page
    assert view.pages[1].image.png == items[0][1] and view.pages[0].image is None
    refused(lambda: books.check_add(view.copy_id, view.token, items[:1]), "nothing_added")
    refused(lambda: books.check_add(view.copy_id, "old", items), "changed")
    for title in ("", " ", "x" * 81):
        refused(lambda: books.check_new(title), "no_title")


def test_change_many_and_undo(ready):
    _, saves, resources, books = ready
    items = (("fx/a.png", png(8, 8)), ("fx/b.png", png(8, 8, 9)), ("fx/a.atlas", atlas("a.png")))
    copy = books.apply(books.check_add(None, None, items, "book")).copy_id
    view = books.open(copy)
    change = books.check_recolour(copy, view.token, ["fx/a.png", "fx/b.png"], ImageEdit(brightness=50))
    assert change.count == 2
    books.apply(change)
    dark = {p.row.path: p.image.png for p in books.open(copy).pages if p.image}
    assert all(dark[p] != raw for p, raw in items[:2])
    resources.undo(copy, books.open(copy).token)
    view = books.open(copy)
    assert {p.row.path: p.image.png for p in view.pages if p.image} == dict(items[:2])
    change = books.check_remove(copy, view.token, ["fx/a.png"])
    assert dict(change.warnings) == {"ATLAS_USES": ("fx/a.atlas",)}
    books.apply(change)
    view = books.open(copy)
    assert paths(view) == ["fx/a.atlas", "fx/b.png"]
    refused(lambda: books.check_remove(copy, view.token, ["fx/gone.png"]), "file_missing")
    refused(lambda: books.check_remove(copy, view.token, ["project.xml"]), "file_missing")
    books.apply(books.check_rename(copy, view.token, "A & B"))
    assert books.open(copy).title == "A & B" and paths(books.open(copy)) == ["fx/a.atlas", "fx/b.png"]


def test_files_from_the_pc(ready):
    tmp, _, _, books = ready
    copy = books.apply(books.check_new("book")).copy_id
    (tmp / "me.png").write_bytes(png(8, 8))
    view = books.open(copy)
    assert view.pages == ()
    change = books.check_pick(copy, view.token, [tmp / "me.png", tmp / "gone.png"], "\\panels\\own/")
    assert dict(change.warnings) == {"OWN_PATH": ("panels/own/me.png",), "NOT_ADDED": ("gone.png",)}
    books.apply(change)
    assert paths(books.open(copy)) == ["panels/own/me.png"]
    refused(lambda: books.check_pick(copy, books.open(copy).token, [tmp / "me.png"], "../up"), "nothing_added")
    refused(lambda: books.open(uuid4()), "copy_missing")

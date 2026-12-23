"""Text colours: reading loose files, and changing them in a saved copy. Synthetic lines only."""
import pytest
from dd_viewer.backend.parser.colours import read, rgba_of, with_colour, without_colour
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_colours import SavedColourService
from dd_viewer.backend.services.modding.saved_resources import SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.shared.models.text_colours import resolve
from tests.unit.test_saved_resources import refused

ODD = b"""colour: .id "one" .rgba #0f8 .saturation 1.0
colour: .id "two" .rgba 10 20 30 40   // remark
colour: .id "three" .shared_id two
colour: .id "dim" ".darkness 0.4 .saturation 0.0
.
// colour: .id "off" .rgba 1 1 1 1
/* colour: .id "off2" .rgba 1 1 1 1
colour: .id "off3" .rgba 1 1 1 1 */
colour: .id "one" .rgba #010203
colour: .id "lost" .shared_id "typo\"
"""


@pytest.fixture
def ready(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    resources = SavedResourceService(FileWorkspaceSaveStorage(root))
    return resources, SavedBookService(resources), SavedColourService(resources)


def test_loose_file_is_read_as_it_stands():
    found = {d.name: d for d in read(ODD, "x")}
    assert list(found) == ["one", "two", "three", "dim", "lost"]
    assert found["one"].rgba == (1, 2, 3, 255) and found["dim"].kind == "EFFECT"      # the last definition counts
    assert resolve("three", found) == (10, 20, 30, 40) and resolve("lost", found) is None and resolve("dim", found) is None
    assert [rgba_of(t) for t in ("#fff", "#01020304", "1 2 3", "1 2 300")] == [(255,) * 4, (1, 2, 3, 4), (1, 2, 3, 255), None]
    loop = {d.name: d for d in read(b'colour: .id a .shared_id b\ncolour: .id b .shared_id a\n')}
    assert resolve("a", loop) is None


def test_only_the_named_line_changes():
    new = with_colour(ODD, "two", (1, 2, 3, 4))
    assert new == ODD.replace(b"10 20 30 40", b"1 2 3 4")
    assert b'colour: .id "three" .rgba 9 9 9 9\n' in with_colour(ODD, "three", (9, 9, 9, 9))
    assert with_colour(ODD, "one", (5, 5, 5, 5)).count(b".rgba 5 5 5 5") == 2
    added = with_colour(b'colour: .id "a" .rgba #fff\r\ncolour: .id "b" .rgba #fff', "c", (1, 2, 3, 4))
    assert added.endswith(b'.rgba #fff\r\ncolour: .id "c" .rgba 1 2 3 4\r\n')
    assert without_colour(added, "c") + b"" == added[:added.index(b'colour: .id "c"')]


def test_change_add_and_reset_in_a_saved_copy(ready):
    resources, books, colours = ready
    view = colours.apply(colours.check_set(None, None, "notable", (1, 2, 3, 255), "My Mod"))
    path = "colours/my_mod_text.colours.darkest"
    assert [f.path for f in view.files] == [path, "project.xml"] and view.title == "My Mod"
    view = colours.apply(colours.check_set(view.copy_id, view.token, "my_new", (9, 8, 7, 255)))
    _, own = colours.colours(view.copy_id)
    assert {d.name: d.rgba for d in own} == {"notable": (1, 2, 3, 255), "my_new": (9, 8, 7, 255)} and {d.path for d in own} == {path}
    refused(lambda: colours.check_set(view.copy_id, view.token, "notable", (1, 2, 3, 255)), "same_content")
    refused(lambda: colours.check_set(view.copy_id, "old", "notable", (1, 2, 3, 0)), "changed")
    for name in ("", "a b", 'x"', "한글", "9x"):
        refused(lambda: colours.check_set(view.copy_id, view.token, name, (1, 2, 3, 0)), "bad_colour_name")
    view = colours.apply(colours.check_reset(view.copy_id, view.token, "my_new"))
    view = colours.apply(colours.check_reset(view.copy_id, view.token, "notable"))
    assert [f.path for f in view.files] == ["project.xml"]                 # an empty colour file does not stay
    view = resources.undo(view.copy_id, view.token)
    assert len(view.files) == 2
    refused(lambda: colours.check_reset(view.copy_id, view.token, "gone"), "file_missing")


def test_copy_with_the_whole_game_list(ready):
    _, books, colours = ready
    base = b'colour: .id "a" .rgba #ffffff\ncolour: .id "b" .shared_id "a"\n'
    view = books.apply(books.check_add(None, None, (("colours/base.colours.darkest", base),), "한글 이름"))
    view = colours.apply(colours.check_set(view.copy_id, view.token, "b", (1, 1, 1, 255)))
    assert len(view.files) == 2                                           # changed where it stands
    refused(lambda: colours.check_reset(view.copy_id, view.token, "b"), "colour_in_base")
    view = colours.apply(colours.check_set(view.copy_id, view.token, "new_one", (1, 1, 1, 255)))
    assert any(f.path.startswith("colours/mod_") for f in view.files)     # a title without latin letters

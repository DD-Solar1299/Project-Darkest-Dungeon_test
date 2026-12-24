"""Game UI layout files (CR-V2-RES-001 R004): synthetic files only."""
import pytest
from dd_viewer.backend.parser.layouts import read_fields, write_values
from dd_viewer.backend.services.modding.saved_layouts import SavedLayoutService
from dd_viewer.shared.models.game_layouts import is_layout, places
from tests.unit.test_saved_resources import make, refused

LAYOUT = ("\ufeff// 화면 .pos 1 1\r\nstatue_layout: .pos3d 960 540 1000 .bbox_offset -10 5\r\n\t.bbox_size 200 100 // size\r\n"
    "title:\r\n    .estate_pos 400\t70.50\r\n    .name_offset 5 6\r\n    .text_colour 200 100 0 255\r\n"
    "    .text_align left\r\n    .is_shown true\r\n    .font \"큰 글씨 // a\" .5\r\n").encode("utf-8")


def test_read_and_write():
    fields = read_fields(LAYOUT)
    assert [(f.element, f.name, f.kind) for f in fields] == [("statue_layout", "pos3d", "POSITION"), ("statue_layout", "bbox_offset", "POSITION"),
        ("statue_layout", "bbox_size", "SIZE"), ("title", "estate_pos", "POSITION"), ("title", "name_offset", "POSITION"),
        ("title", "text_colour", "COLOUR"), ("title", "text_align", "ALIGN"), ("title", "is_shown", "OTHER"), ("title", "font", "OTHER")]
    assert fields[5].rgb == (200, 100, 0) and [v.text for v in fields[8].values] == ['"큰 글씨 // a"', ".5"]
    assert [(p.field, p.x, p.y, p.width, p.height) for p in places(fields)] == [(0, 950, 545, 200, 100), (3, 400, 70.5, 0, 0)]
    out = write_values(LAYOUT, {(0, 0): "1", (3, 1): "-7.25", (6, 0): "right", (7, 0): "false", (8, 1): "10"})
    assert out == LAYOUT.replace(b"960", b"1").replace(b"70.50", b"-7.25").replace(b"left", b"right").replace(b"true", b"false").replace(b" .5\r", b" 10.0\r")     # a decimal stays one
    assert write_values(LAYOUT, {}) == LAYOUT
    for change in ({(0, 0): "1.5"}, {(0, 0): "x"}, {(6, 0): "a b"}, {(7, 0): "no"}, {(8, 0): "big"}, {(0, 9): "1"}, {(99, 0): "1"}):
        with pytest.raises(ValueError):
            write_values(LAYOUT, change)
    with pytest.raises(ValueError):
        read_fields(b"a\0b")
    assert is_layout("game_over/game_over.layout.darkest") and not is_layout("colours/base.colours.darkest")


def test_saved_copy(tmp_path):
    _, resources, copy_id = make(tmp_path)[:3]
    service, path = SavedLayoutService(resources), "game_over/game_over.layout.darkest"
    token = resources.open(copy_id).token
    count = len(resources.load(copy_id).files)
    refused(lambda: service.check(copy_id, token, path, LAYOUT, {(0, 0): "960"}), "same_content")
    refused(lambda: service.check(copy_id, token, path, LAYOUT, {(0, 0): "x"}), "bad_value")
    view = service.apply(service.check(copy_id, token, path, LAYOUT, {(0, 0): "10"}))
    mine = service.layouts(copy_id)[path][1]
    assert mine == LAYOUT.replace(b"960", b"10") and len(resources.load(copy_id).files) == count + 1
    refused(lambda: service.check(copy_id, view.token, path, LAYOUT, {(0, 1): "3"}), "changed")
    view = service.apply(service.check(copy_id, view.token, path, mine, {(0, 1): "3"}))
    assert b"10 3 1000" in service.layouts(copy_id)[path][1]
    view = service.apply(service.check_reset(copy_id, view.token, path))
    assert not service.layouts(copy_id) and len(resources.load(copy_id).files) == count
    refused(lambda: service.check_reset(copy_id, view.token, path), "file_missing")
    refused(lambda: service.check(copy_id, token, path, LAYOUT, {(0, 0): "10"}), "changed")

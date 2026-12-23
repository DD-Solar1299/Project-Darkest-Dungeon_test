from io import BytesIO
import pytest
from PIL import Image
from dd_viewer.backend.parser.bmfont import draw, read_font, with_pages
from dd_viewer.backend.services.common.game_fonts import read_definitions
from dd_viewer.backend.services.modding.saved_fonts import SavedFontService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage

DEFINITIONS = b'''font: .id "title" .file "fonts/title.fnt" .point_sample false
font: .id "small"  .file "fonts/small.fnt"
font_language_override: .language "russian" .font "title" .file "fonts/ru.fnt"
font_language_override: .language "koreana" .font "title" .append_to_font true .file "fonts/ko.fnt"
font_ref:\t.id "scroll_header"\t.font "title"
'''


def fnt(letters, pages=("p_0.tga",), face="Test"):
    lines = [f'info face="{face}" size=20 bold=0', "common lineHeight=20 base=16 scaleW=64 scaleH=64 pages=%d packed=0" % len(pages)]
    lines += [f'page id={i} file="{p}"' for i, p in enumerate(pages)]
    lines += [f"chars count={len(letters)}"]
    lines += [f"char id={ord(c)} x={(i % 6) * 10} y=0 width=8 height=12 xoffset=1 yoffset=4 xadvance=10 page={i % len(pages)} chnl=15"
        for i, c in enumerate(letters)]
    return "\r\n".join(lines).encode()


def tga(mode="RGBA", size=(64, 64)):
    data = BytesIO()
    Image.new(mode, size, (255,) * 4 if mode == "RGBA" else 255).save(data, "TGA")
    return data.getvalue()


def test_read_and_draw():
    fonts, overrides, places = read_definitions(DEFINITIONS)
    assert fonts == {"title": "fonts/title.fnt", "small": "fonts/small.fnt"} and places == {"title": ["scroll_header"]}
    assert overrides == {("russian", "title"): ("fonts/ru.fnt", False), ("koreana", "title"): ("fonts/ko.fnt", True)}
    font = read_font(fnt("ab가", ("p_0.tga", "p 1.tga")))
    assert font.letters == set("ab가") and font.pages == {0: "p_0.tga", 1: "p 1.tga"} and font.line_height == 20
    blank = fnt("ab").replace(b"width=8 height=12", b"width=1 height=1", 1)
    assert read_font(blank).letters == {"b"} and set(read_font(blank).glyphs) == {"a", "b"}
    renamed = read_font(with_pages(fnt("ab", ("p_0.tga", "p 1.tga")), ["x_0.tga", "x_1.tga"]))
    assert list(renamed.pages.values()) == ["x_0.tga", "x_1.tga"] and renamed.letters == set("ab")
    for mode in ("RGBA", "L"):
        image = Image.open(BytesIO(draw(((font, lambda name: tga(mode)),), "a?가")))
        assert image.size == (46, 28) and image.getpixel((12, 12))[3] == 255 and image.getpixel((23, 12))[3] == 0
    for bad in (b"BMF\x03", b"", fnt("a").replace(b"page id=0", b"page id=1"), fnt("a", ("../p.tga",)), fnt("a").replace(b"x=0", b"x=q")):
        with pytest.raises(ValueError):
            read_font(bad)


def test_saved_font(tmp_path):
    (tmp_path / "app").mkdir()
    pc = tmp_path / "pc"
    pc.mkdir()
    (pc / "mine.fnt").write_bytes(fnt("ab나", ("m_0.tga", "m_1.tga"), "Mine"))
    resources = SavedResourceService(FileWorkspaceSaveStorage(tmp_path / "app"))
    service = SavedFontService(resources)
    with pytest.raises(Refused) as lost:
        service.check_replace(None, None, "fonts/ko.fnt", pc / "mine.fnt", title="Fonts")
    assert (lost.value.reason, lost.value.detail) == ("font_page_missing", "m_0.tga")
    for i in range(2):
        (pc / f"m_{i}.tga").write_bytes(tga())
    change = service.check_replace(None, None, "fonts/ko.fnt", pc / "mine.fnt", needed="abc가", missing="나다", title="Fonts")
    assert (change.face, change.letters, change.lost, change.filled) == ("Mine", 3, "c가", 1)
    assert change.warnings == ("LOST_LETTERS", "LOAD_UNKNOWN", "RIGHTS")
    view = service.apply(change)
    assert {f.path for f in view.files if f.path.startswith("fonts/")} == {"fonts/ko.fnt", "fonts/ko_0.tga", "fonts/ko_1.tga"}
    assert service.fonts(view.copy_id)["fonts/ko.fnt"].pages == {0: "ko_0.tga", 1: "ko_1.tga"}
    assert service.sample(view.copy_id, "fonts/ko.fnt", "a나").startswith(b"\x89PNG")
    # A second font with fewer pages leaves none of the first one behind.
    (pc / "one.fnt").write_bytes(fnt("a", ("m_0.tga",)))
    view = service.apply(service.check_replace(view.copy_id, view.token, "fonts/ko.fnt", pc / "one.fnt"))
    assert {f.path for f in view.files if f.path.startswith("fonts/")} == {"fonts/ko.fnt", "fonts/ko_0.tga"}
    view = service.apply(service.check_reset(view.copy_id, view.token, "fonts/ko.fnt"))
    assert not any(f.path.startswith("fonts/") for f in view.files)
    with pytest.raises(Refused):
        service.check_reset(view.copy_id, view.token, "fonts/ko.fnt")
    (pc / "bad.fnt").write_bytes(b"BMF\x03xx")
    with pytest.raises(Refused) as bad:
        service.check_replace(view.copy_id, view.token, "fonts/ko.fnt", pc / "bad.fnt")
    assert bad.value.reason == "bad_font"

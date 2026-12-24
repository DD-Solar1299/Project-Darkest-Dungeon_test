"""Standing pictures made from idle animation files. Every file here is written by the test."""
from io import BytesIO
import struct

from PIL import Image
import pytest

from dd_viewer.backend.resources.hero_pose import HEIGHT, standing_png
from dd_viewer.backend.resources.skeleton_file import read_skeleton
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.query import PageRequest, Query
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.models.identity import SourceType

RED, GREEN, BLUE = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)


def n(value):
    out = bytearray()
    while value > 127:
        out.append(value & 127 | 128)
        value >>= 7
    return bytes(out + bytes((value,)))


def text(value):
    return n(0) if value is None else n(len(value.encode()) + 1) + value.encode()


f = lambda *values: struct.pack(f">{len(values)}f", *values)
WHITE = b"\xff" * 4


def skeleton(turn=0.0, version="2.1.27", ik=False, hide=False):
    """Two 10x20 pictures: "head" above "body". The first frame turns the head's bone by ``turn`` degrees."""
    bone = lambda name, parent, x, y: text(name) + n(parent) + f(x, y, 1, 1, 0, 0) + b"\0\0\1\1"
    slot = lambda name, bone, part: text(name) + n(bone) + WHITE + text(part) + b"\0"
    region = lambda slot, name: n(slot) + n(1) + text(name) + text(None) + b"\0" + text(None) + f(0, 0, 1, 1, 0, 10, 20) + WHITE
    mesh = (n(1) + n(1) + text("head") + text(None) + b"\2" + text(None) + n(8) + f(0, 0, 1, 0, 1, 1, 0, 1)
            + n(6) + struct.pack(">6H", 0, 1, 2, 0, 2, 3) + n(8) + f(-5, 10, 5, 10, 5, -10, -5, -10) + WHITE + n(4))
    slots = n(1) + n(1) + n(1) + b"\3" + n(1) + f(0) + text(None) if hide else n(0)
    turns = n(1) + n(1) + n(1) + b"\1" + n(2) + f(0, turn) + b"\0" + f(1, 90)
    return (text("hash") + text(version) + f(10, 40) + b"\0"
            + n(2) + bone("root", 0, 0, 0) + bone("neck", 1, 0, 20)
            + (n(1) + text("reach") + n(1) + n(1) + n(0) + f(1) + b"\1" if ik else n(0))
            + n(2) + slot("body", 0, "body") + slot("head", 1, "head")
            + n(2) + region(0, "body") + mesh + n(0) + n(0)
            + n(1) + text("idle") + slots + turns + n(0) * 4)


ATLAS = """
{0}
size: 30,20
format: RGBA8888
filter: Linear,Linear
repeat: none
body
  rotate: false
  xy: 0, 0
  size: 10, 20
  orig: 10, 20
  offset: 0, 0
  index: -1
head
  rotate: true
  xy: 10, 0
  size: 10, 20
  orig: 10, 20
  offset: 0, 0
  index: -1
"""


def sheet(body=BLUE, scale=1):
    """The head lies on its side, as the packer leaves it: its top (red) points left."""
    picture = Image.new("RGBA", (30, 20))
    picture.paste(body, (0, 0, 10, 20))
    picture.paste(RED, (10, 0, 20, 10))
    picture.paste(GREEN, (20, 0, 30, 10))
    out = BytesIO()
    picture.resize((30 * scale, 20 * scale), Image.Resampling.NEAREST).save(out, "PNG")
    return out.getvalue()


def look(skel, png, x, y):
    """Color at a share of the finished picture."""
    raw, size = standing_png(skel, ATLAS.format("a.png").encode(), {"a.png": png})
    picture = Image.open(BytesIO(raw))
    assert picture.size == size
    return picture.getpixel((int(x * size[0]), int(y * size[1])))


@pytest.mark.parametrize("scale", (1, 2))
def test_parts_are_placed_and_turned_upright(scale):
    raw, size = standing_png(skeleton(), ATLAS.format("a.png").encode(), {"a.png": sheet(scale=scale)})
    assert abs(size[1] - HEIGHT) <= 2 and abs(size[0] - HEIGHT / 4) <= 2
    assert [look(skeleton(), sheet(scale=scale), .5, y) for y in (.1, .4, .8)] == [RED, GREEN, BLUE]


def test_first_frame_is_used():
    # Turned half around at the first key: the head stands on its top.
    assert [look(skeleton(turn=180), sheet(), .5, y) for y in (.1, .4)] == [GREEN, RED]
    raw, size = standing_png(skeleton(hide=True), ATLAS.format("a.png").encode(), {"a.png": sheet()})
    assert Image.open(BytesIO(raw)).getpixel((size[0] // 2, size[1] // 4)) == BLUE


def test_unknown_or_damaged_files_are_refused():
    atlas = ATLAS.format("a.png").encode()
    good = skeleton()
    read_skeleton(good)
    for skel in (skeleton(version="3.8.99"), skeleton(ik=True), good + b"\0", b""):
        with pytest.raises(ValueError):
            standing_png(skel, atlas, {"a.png": sheet()})
    for end in range(len(good)):
        with pytest.raises(ValueError):
            read_skeleton(good[:end])
    for sheets in ({}, {"a.png": b"not a picture"}, {"a.png": sheet()[:60]}):
        with pytest.raises(ValueError):
            standing_png(good, atlas, sheets)


INFO = "id_index: .index 0"


def hero(root, *, anim=True, body=BLUE, portrait=True, table=None):
    folder = root / "heroes" / "alpha"
    (folder / "anim").mkdir(parents=True)
    (folder / "alpha.info.darkest").write_text(INFO, encoding="utf-8")
    if anim:
        (folder / "anim" / "alpha.sprite.idle.skel").write_bytes(skeleton())
        (folder / "anim" / "alpha.sprite.idle.atlas").write_text(ATLAS.format("alpha.sprite.idle.png"), encoding="utf-8")
    if body:
        (folder / "alpha_A" / "anim").mkdir(parents=True)
        (folder / "alpha_A" / "anim" / "alpha.sprite.idle.png").write_bytes(sheet(body))
    if portrait:
        (folder / "alpha_A").mkdir(exist_ok=True)
        (folder / "alpha_A" / "alpha_portrait_roster.png").write_bytes(sheet())
        (folder / "alpha_guild_header.png").write_bytes(sheet())
    if table:
        (root / "localization").mkdir()
        (root / "localization" / "heroes.string_table.xml").write_text(
            f'<root><language id="koreana"><entry id="hero_class_name_alpha">{table}</entry></language></root>', encoding="utf-8")
        # One unreadable table must not hide the names of the readable one.
        (root / "localization" / "koreana.loc2").write_bytes(b"unreadable")
    return root


def listing(*folders, kinds):
    session = create_read_session()
    run = lambda command: session.execute(command, lambda: False)
    try:
        for root, kind in folders:
            token = run(ReadCommand(R.PREVIEW, path=str(root), source_type=kind)).data.token
            ref = run(ReadCommand(R.REGISTER, token=token, confirmed=True)).data.refresh_ref
            run(ReadCommand(R.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True))
        ask = lambda **more: run(ReadCommand(R.VIEW_LIST, query=Query("hero_list", "koreana", page_request=PageRequest(24)),
                                             source_types=kinds, **more)).data.items
        assert all(row.images.standing.png is None for row in ask())        # other screens do not wait for pictures
        rows = ask(standing_preview=True)
        return rows
    finally:
        session.close()


def color(image):
    picture = Image.open(BytesIO(image.png))
    return picture.getpixel((picture.width // 2, picture.height * 4 // 5))


def test_mod_that_changes_a_game_hero_uses_the_game_for_the_rest(tmp_path):
    game = hero(tmp_path / "game", table="알파")
    for name in ("_windows", "shared", "effects", "campaign"):
        (game / name).mkdir()
    (game / "_windows" / "Darkest.exe").write_bytes(b"MZ")
    mod = hero(tmp_path / "mod", anim=False, body=GREEN, portrait=False)
    rows = listing((game, SourceType.BASE_GAME), (mod, SourceType.LOCAL_MOD), kinds=(SourceType.LOCAL_MOD,))
    assert [row.display_name for row in rows] == ["알파"] and rows[0].search_names == ("알파",)
    images = rows[0].images
    assert images.standing.reason == "IDLE_FIRST_FRAME" and color(images.standing) == GREEN
    assert images.guild_header.status == "PNG_READY" and images.guild_header.ref.source.value == "base_game"


def test_portrait_stands_in_when_no_picture_can_be_made(tmp_path):
    rows = listing((hero(tmp_path / "mod", anim=False), SourceType.LOCAL_MOD), kinds=(SourceType.LOCAL_MOD,))
    assert rows[0].display_name == "alpha"
    assert rows[0].images.standing.status == "PNG_READY" and rows[0].images.standing.reason == "ROSTER_PORTRAIT"

"""The shared list look: rows, columns that fold away, and pictures that arrive for the rows on screen."""
from io import BytesIO
import time

from PIL import Image
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
import pytest

from dd_viewer.bootstrap import create_read_session
from dd_viewer.frontend.app.list_pictures import ListPictures, picture_key
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.frontend.components.record_list import ROW, Column, Record, RecordList
from dd_viewer.frontend.components.theme import DARK
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import register
from tests.unit.test_catalog import base_fixture, put
from tests.unit.test_hero_pose import ATLAS, BLUE, RED, sheet, skeleton

app = QApplication.instance() or QApplication([])


def records(width, rows, **more):
    view = RecordList(lambda: DARK)
    view.set_titles("Name", (Column("HP", 60, True), Column("Speed", 60, True)), "Source")
    view.set_records(rows, **more)
    view.resize(width, 300)
    return view


def png(color, size=(40, 80)):
    out = BytesIO()
    Image.new("RGBA", size, color).save(out, "PNG")
    return out.getvalue()


def game(root):
    base_fixture(root)
    for name in ("heroes", "effects", "shared"):
        put(root, name + "/keep.txt", b"")
    anim = "monsters/skeleton_defender/anim/skeleton_defender.sprite.combat"
    put(root, anim + ".skel", skeleton())
    put(root, anim + ".atlas", ATLAS.format("skeleton_defender.sprite.combat.png").encode())
    put(root, anim + ".png", sheet())
    put(root, "panels/icons_equip/trinket/inv_trinket+sun_ring.png", png(RED))
    put(root, "dungeons/crypts/crypts.room_wall.altar.png", png(BLUE))
    return root


def test_a_row_is_the_name_and_the_id_only_when_needed():
    view = records(700, (Record("Bone Soldier", "Unholy", ("10", "5"), "Game", "bone_a"), Record("Bone Soldier", "Unholy", ("10", "5"), "Game", "bone_b"),
        Record("Bone Soldier", "Unholy", ("10", "5"), "Some mod", "bone_a"), Record("Ghoul", "", ("40", ""), "Game", "ghoul")))
    assert [view.item(i).text() for i in range(4)] == ["Bone Soldier"] * 3 + ["Ghoul"]
    assert [view.item(i).data(ROW).note for i in range(4)] == ["Unholy · bone_a", "Unholy · bone_b", "Unholy", ""]
    assert view.item(3).toolTip() == "Ghoul\nghoul\nGame"


def test_columns_fold_from_the_right_when_the_list_is_narrow():
    view = records(700, ())
    shown = lambda width: [i for _, _, i in view.places(QRect(0, 0, width, 56))[1]]
    assert shown(700) == [0, 1, 2] and shown(400) == [0, 1] and shown(230) == []
    name, places, folded = view.places(QRect(0, 0, 400, 56))
    assert [i for _, i in folded] == [2] and name.width() >= 190 and places[-1][0].right() <= 400
    assert not view.grab().isNull()


def ask(session, *keys):
    return session.execute(ReadCommand(R.MODULE_READ, query=Query("pictures.list", "english", filters={"keys": keys}),
        source_types=tuple(SOURCE_TYPES)), lambda: False)


def test_pictures_come_from_the_record_or_from_the_game_below_it(tmp_path):
    session = create_read_session()
    try:
        own = register(session, game(tmp_path / "game"), SourceType.BASE_GAME)
        mod = tmp_path / "mod"
        put(mod, "monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.info.darkest",
            (tmp_path / "game/monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.info.darkest").read_bytes())
        changed = register(session, mod)
        game_id, mod_id = str(own.source_id), str(changed.source_id)
        result = ask(session, ("monster", game_id, "skeleton_defender_A"), ("monster", mod_id, "skeleton_defender_A"),
            ("trinket", game_id, "sun_ring"), ("dungeon", game_id, "crypts"), ("monster", game_id, "corpse_A"), ("trinket", game_id, "none"))
        assert result.status is ResultStatus.OK
        images = [image for _, image in result.data.items]
        assert [i is not None for i in images] == [True, True, True, True, False, False]
        assert images[0].png == images[1].png and all(max(i.dimensions) <= 96 for i in images[:4])
        assert Image.open(BytesIO(images[2].png)).getpixel((5, 5)) == RED
        assert ask(session, ("wrong", game_id, "x")).status is ResultStatus.ERROR
        assert ask(session, *[("trinket", game_id, str(i)) for i in range(25)]).status is ResultStatus.ERROR
    finally:
        session.close()


def test_a_file_changed_after_reading_gives_no_picture(tmp_path):
    session = create_read_session()
    try:
        source = str(register(session, game(tmp_path / "game")).source_id)
        put(tmp_path / "game", "dungeons/crypts/crypts.room_wall.altar.png", png(RED))
        assert ask(session, ("dungeon", source, "crypts")).data.items[0][1] is None
    finally:
        session.close()


def wait(check, seconds=10):
    end = time.monotonic() + seconds
    while not check() and time.monotonic() < end:
        app.processEvents()
        time.sleep(.005)
    return check()


def test_rows_on_screen_get_pictures_and_clicks_go_first(tmp_path):
    game(tmp_path / "game")
    refs = []

    def session():
        made = create_read_session()
        refs.append(register(made, tmp_path / "game", SourceType.BASE_GAME))
        return made
    bridge = TaskBridge(session)
    window = QWidget()
    try:
        assert wait(lambda: refs)
        source = str(refs[0].source_id)
        view = RecordList(lambda: DARK, window)
        QVBoxLayout(window).addWidget(view)
        pictures = ListPictures(view, bridge)
        window.resize(600, 300)
        window.show()
        keys = [picture_key("trinket", source, "sun_ring" if i == 0 else f"none_{i}") for i in range(60)]
        view.set_records((Record(f"Trinket {i}", picture=k) for i, k in enumerate(keys)), pictures=True)
        assert wait(lambda: view.pixmaps.get(keys[0]) is not None)
        assert wait(lambda: keys[5] in view.pixmaps) and view.pixmaps[keys[5]] is None
        assert wait(lambda: pictures.asked is None and not pictures.timer.isActive()) and keys[40] not in view.pixmaps
        view.scrollToBottom()
        assert wait(lambda: keys[59] in view.pixmaps)
        # A quiet read does not make the program busy, and a click is taken at once.
        done = []
        bridge.completed.connect(lambda event, result: done.append(result.status))
        command = ReadCommand(R.MODULE_READ, query=Query("pictures.list", "english", filters={"keys": ()}), source_types=tuple(SOURCE_TYPES))
        assert bridge.submit_quiet(command) and bridge.accepting and not bridge.busy
        bridge.submit(ReadCommand(R.CATALOG_LIST, query=Query("catalog.trinket", "english"), source_types=(SourceType.BASE_GAME,)))
        assert not bridge.submit_quiet(command)
        assert wait(lambda: done == [ResultStatus.OK])
        with pytest.raises(ValueError):
            bridge.submit_quiet(ReadCommand(R.CATALOG_LIST, query=Query("catalog.trinket", "english"), source_types=(SourceType.BASE_GAME,)))
    finally:
        window.close()
        assert wait(bridge.shutdown)

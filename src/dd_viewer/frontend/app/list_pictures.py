"""Brings the pictures of a RecordList: only for the rows on screen, and only while nothing else is read."""
from PySide6.QtCore import QObject, QTimer

from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.pictures import SIZE, PictureKey

AT_ONCE = 6              # few enough that the first ones show quickly
SOON, LATER = 60, 400    # ms: after a scroll, and when the reader was busy
MAX_TRIES = 3            # a read that fails this often is left alone until the list is filled again


class ListPictures(QObject):
    def __init__(self, records, bridge):
        super().__init__(records)
        self.records, self.bridge = records, bridge
        self.asked, self.failures = None, 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.ask)
        if getattr(bridge, "submit_quiet", None) is None:
            return
        bridge.quiet_completed.connect(self.completed)
        records.moved.connect(self.wake)
        records.refilled.connect(self.refilled)

    def refilled(self):
        self.failures = 0
        self.wake()

    def wake(self, delay=SOON):
        if not self.timer.isActive():
            self.timer.start(delay)

    def ask(self):
        """``source_types`` is every type: the picture of a mod's record may lie in the base game."""
        if not self.records.pictures or not self.records.isVisible() or self.asked is not None or self.failures >= MAX_TRIES:
            return
        missing = dict.fromkeys(r.picture for r in self.records.rows_on_screen()
                                if r.picture is not None and r.picture not in self.records.pixmaps)
        if not missing:
            return
        keys = tuple((k.kind, k.source_id, k.data_id) for k in list(missing)[:AT_ONCE])
        command = ReadCommand(ReadOperation.MODULE_READ, query=Query("pictures.list", "english", filters={"keys": keys}),
            source_types=tuple(SOURCE_TYPES))
        if self.bridge.submit_quiet(command):
            self.asked = command
        else:
            self.wake(LATER)

    def completed(self, command, result):
        if command is not self.asked:
            return
        self.asked = None
        if result.status is ResultStatus.OK:
            for key, image in result.data.items:
                self.records.pixmaps[key] = preview(image, SIZE, SIZE)
            self.records.viewport().update()
            self.failures = 0
            self.wake(0)
        else:
            self.failures += result.status is not ResultStatus.CANCELLED
            self.wake(LATER)


def picture_key(kind, source_id, data_id):
    return PictureKey(kind, str(source_id), data_id)

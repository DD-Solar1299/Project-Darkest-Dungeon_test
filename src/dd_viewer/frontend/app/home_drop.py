"""Dropping mods on the main page: the message over the page, the queue behind it and the result note.

Each dropped path is one ADD_MODS task on the shared worker, then every added mod is read one after another.
Other screens keep using the worker in between; when it is busy the next step simply waits.
"""
from collections import deque
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.components.primitives import ActionButton, bind_label
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
from dd_viewer.shared.models.mod_manager import ModDropView

P = "alpha.homepage."
RETRY = 200          # ms between looks at a busy worker
NAMES = 5            # names written out before "and n more"
DROP_FILES = ("project.xml", "modfiles.txt")


def droppable(paths):
    """Whether a drop can be a mod at all: every item is a folder, a .zip or a mod's own project file."""
    return bool(paths) and all(p.is_dir() or p.suffix.casefold() == ".zip" or p.name.casefold() in DROP_FILES for p in paths)


class DropOverlay(QWidget):
    """Covers the page while files are dragged over it. It never takes the mouse itself."""

    def __init__(self, shell):
        super().__init__(shell)
        self.shell = shell
        self.setObjectName("homeDropOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 28)
        self.frame = QFrame()
        self.frame.setObjectName("homeDropFrame")
        box = QVBoxLayout(self.frame)
        self.title, self.hint = plain_label(), plain_label()
        self.title.setObjectName("homeDropTitle")
        self.hint.setProperty("tone", "muted")
        box.addStretch(1)
        for widget in (self.title, self.hint):
            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(widget)
        box.addStretch(1)
        root.addWidget(self.frame)
        self.hide()

    def present(self, ok):
        word = "drop.ok" if ok else "drop.bad"
        self.title.setText(self.shell.ui(P + word))
        self.hint.setText(self.shell.ui(P + word + "_hint"))
        for widget in (self.frame, self.title):
            widget.setProperty("refused", not ok)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        area = self.shell.home_purpose.window_area()
        self.setGeometry(area)
        self.show()
        self.raise_()


class DropNote(QFrame):
    """What happened to the dropped mods; stays until the person closes it."""

    def __init__(self):
        super().__init__()
        self.setObjectName("homeDropNote")
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 10, 12, 10)
        self.text = plain_label()
        self.button = ActionButton()
        row.addWidget(self.text, 1)
        row.addWidget(self.button, 0, Qt.AlignmentFlag.AlignTop)
        self.hide()

    def say(self, text, button, *, problem=False):
        self.text.setText(text)
        bind_label(self.button, button)
        self.setProperty("refused", problem)
        self.style().unpolish(self)
        self.style().polish(self)
        self.show()


class HomeDrop(QObject):
    def __init__(self, shell):
        super().__init__(shell)
        self.shell = shell
        self.overlay = DropOverlay(shell)
        self.note = DropNote()
        self.note.button.clicked.connect(self.close_or_stop)
        self.paths, self.reads = deque(), deque()        # reads: (SourceRef, name)
        self.task = self.current = None                  # running task id and what it works on
        self.running = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(RETRY)
        self.timer.timeout.connect(self.step)
        self._reset()
        shell.setAcceptDrops(True)
        shell.installEventFilter(self)
        if shell.bridge is not None:
            shell.bridge.completed.connect(self.completed)

    def _reset(self):
        self.total, self.done, self.stopped = 0, 0, False
        self.added, self.known, self.rejected, self.unread, self.failed = {}, [], [], [], []

    def word(self, key, **values):
        text = self.shell.ui(P + key)
        return text.format(**values) if values else text

    # -- drag ----------------------------------------------------------
    def eventFilter(self, watched, event):
        kind = event.type()
        if kind in (QEvent.Type.DragEnter, QEvent.Type.DragMove, QEvent.Type.Drop):
            data = event.mimeData()
            if self.shell.state.active_route != "home" or self.shell.bridge is None or not data.hasUrls():
                return super().eventFilter(watched, event)
            if kind == QEvent.Type.DragEnter:
                self.overlay.present(droppable(self.local(data)))
            # Copy only: a "move" would let the file manager delete the original after the drop.
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            if kind == QEvent.Type.Drop:
                self.overlay.hide()
                self.add(self.local(data))
            return True
        if kind == QEvent.Type.DragLeave:
            self.overlay.hide()
        return super().eventFilter(watched, event)

    @staticmethod
    def local(data):
        """Dropped local paths; a web address becomes an empty path, which is never a mod."""
        return [Path(u.toLocalFile()) if u.isLocalFile() else Path(u.toString().rsplit("/", 1)[-1] or "?") for u in data.urls()]

    # -- picking -------------------------------------------------------
    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self.shell, self.word("add.folder"))
        if path:
            self.add([Path(path)])

    def choose_zip(self):
        paths, _ = QFileDialog.getOpenFileNames(self.shell, self.word("add.zip"), "", "Zip (*.zip)")
        if paths:
            self.add([Path(p) for p in paths])

    # -- work ----------------------------------------------------------
    def add(self, paths):
        """Queue dropped or picked paths. What cannot be a mod is refused at once."""
        if not self.running:
            self._reset()
        for path in paths:
            if droppable([path]):
                self.paths.append(path)
            else:
                other = path.suffix.casefold() in (".7z", ".rar", ".tar", ".gz")
                self.rejected.append((path.name, "archive_type" if other else "not_mod"))
        self._start()

    def read(self, rows):
        """Read registered mods that were not read yet."""
        if not self.running:
            self._reset()
        queued = {ref.source_id for ref, _ in self.reads}
        for row in rows:
            if row.ref.source_id not in queued:
                self.reads.append((row.ref, Path(row.path).name))
                self.total += 1
        self._start()

    def _start(self):
        if not self.running:
            self.running = True
            self.step()

    def step(self):
        if not self.running or self.task is not None:
            return
        if not self.paths and not self.reads:
            self.finish()
            return
        panel, bridge = self.shell.read_panel, self.shell.bridge
        if panel is None or not bridge.accepting:
            self.note.say(self.word("drop.waiting"), self.word("drop.stop"))
            self.timer.start()
            return
        if self.paths:
            path = self.paths.popleft()
            self.current = ("add", path.name)
            self.note.say(self.word("drop.checking", name=path.name), self.word("drop.stop"))
            self.task = bridge.submit(ReadCommand(ReadOperation.ADD_MODS, path=str(path), confirmed=True)).operation_id
            return
        ref, name = self.reads.popleft()
        self.done += 1
        self.current = (ref.source_id, name)
        self.note.say(self.word("drop.reading", index=self.done, total=self.total, name=name), self.word("drop.stop"))
        if panel.submit(ReadCommand(ReadOperation.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True)):
            self.task = bridge.active.operation_id
        else:
            self.failed.append(name)
            self.current = None
            self.timer.start()

    def completed(self, event, result):
        if self.task is None or event.task.operation_id != self.task:
            return
        # The shared panel hears of the same task and updates its rows; look at them after that.
        QTimer.singleShot(0, lambda: self._settle(result))

    def _settle(self, result):
        (what, name), self.task, self.current = self.current, None, None
        if what == "add":
            data = result.data
            if isinstance(data, ModDropView):
                for ref, title in data.added:
                    self.added.setdefault(ref.source_type, []).append(title)
                    self.reads.append((ref, title))
                    self.total += 1
                self.known += data.known
                self.rejected += data.rejected
            elif not self.stopped:
                self.failed.append(name)
        elif not self.stopped and not any(r.ref.source_id == what and r.scan_state == "READY" for r in self.shell.read_panel.rows):
            self.unread.append(name)
        if self.stopped:
            self.paths.clear()
            self.reads.clear()
        self.step()

    def close_or_stop(self):
        if not self.running:
            self.note.hide()
            return
        self.stopped = True
        self.paths.clear()
        self.reads.clear()
        if self.task is not None:
            self.shell.bridge.cancel(self.task)
        else:
            self.finish()

    def names(self, names):
        text = ", ".join(names[:NAMES])
        return text + " " + self.word("drop.more", count=len(names) - NAMES) if len(names) > NAMES else text

    def finish(self):
        self.running = False
        self.timer.stop()
        lines = []
        for kind, names in self.added.items():
            lines.append(self.word("drop.added", kind=self.shell.read_panel.label_type(kind), count=len(names), names=self.names(names)))
        if self.known:
            lines.append(self.word("drop.known", names=self.names(self.known)))
        if self.unread:
            lines.append(self.word("drop.unread", names=self.names(self.unread)))
        if self.failed:
            lines.append(self.word("drop.failed", names=self.names(self.failed)))
        if self.rejected:
            lines.append(self.word("drop.bad"))
            lines += [f"{name}: {self.word('reason.' + reason)}" for name, reason in self.rejected[:NAMES]]
            if len(self.rejected) > NAMES:
                lines.append(self.word("drop.more", count=len(self.rejected) - NAMES))
        if self.stopped:
            lines.append(self.word("drop.stopped"))
        elif not self.added and self.done:
            read = self.done - len(self.unread) - len(self.failed)
            lines.insert(0, self.word("drop.read_done", count=read))
        self.note.say("\n".join(lines), self.word("drop.close"), problem=bool(self.rejected or self.unread or self.failed))
        self.shell.home_purpose.refresh_counts()

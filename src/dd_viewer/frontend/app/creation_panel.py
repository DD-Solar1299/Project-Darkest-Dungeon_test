"""Tools > Mod Builder > System & Overhaul Creation (tools.creation): the page with its tabs.

- plan tab (creation_plan_view): the pieces of a large mod, their links, the checks, one combined mod;
- system tab (creation_system_view): forms that write the files of one connected system;
- AI tab (creation_ai_view): requests to an outside AI and the answers the person pastes in;
- tools tab (creation_tools_view): saved forms with a few open inputs.

Screen only: every action calls a mod.creation command. Nothing here writes a game, mod or Save folder.
"""
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QThreadPool, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.app.creation_ai_view import AiView
from dd_viewer.frontend.app.creation_plan_view import PlanView
from dd_viewer.frontend.app.creation_system_view import SystemView
from dd_viewer.frontend.app.creation_tools_view import ToolsView
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, DetailTabs, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.creation import RECIPE_BY_ID, ROUTE, VIEWS
from dd_viewer.shared.models.identity import SourceType


def local_time(saved_at):
    """A saved UTC time as the clock of this computer shows it."""
    try:
        return f"{datetime.fromisoformat(saved_at).astimezone():%Y-%m-%d %H:%M}"
    except ValueError:
        return saved_at


class Form:
    """Widgets with translated texts, shared by both tabs. ``words(key)`` gives the text."""

    def __init__(self, words):
        self.words, self.bound = words, []

    def bind(self, setter, key):
        self.bound.append((setter, key))

    def translate(self):
        for setter, key in self.bound:
            setter(self.words(key))

    def label(self, key, wrap=True):
        widget = plain_label(wrap=wrap)
        self.bind(widget.setText, key)
        return widget

    def button(self, key, name, slot, role=None):
        button = ActionButton(role=role)
        button.setObjectName(name)
        button.clicked.connect(lambda *_: slot())
        self.bind(button.setText, key)
        self.bind(button.setAccessibleName, key)
        return button

    def field(self, key, name, changed=None, limit=200):
        field = TextField()
        field.setObjectName(name)
        field.setMaxLength(limit)
        self.bind(field.setAccessibleName, key)
        if changed is not None:
            field.textEdited.connect(changed)
        return field

    def select(self, key, name, changed=None, values=(), prefix=""):
        """``values`` become the item data; their texts are the keys ``prefix + value``."""
        box = SelectField()
        box.setObjectName(name)
        box.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(10)
        for i, value in enumerate(values):
            box.addItem("", value)
            self.bind(lambda text, at=i: box.setItemText(at, text), prefix + value)
        self.bind(box.setAccessibleName, key)
        if changed is not None:
            box.activated.connect(changed)
        return box

    @staticmethod
    def row(root, *widgets, wide=None):
        line = QHBoxLayout()
        for w in widgets:
            line.addWidget(w, 1 if w is wide else 0)
        if wide is None:
            line.addStretch(1)
        root.addLayout(line)


def choose(box, data):
    """Select the item with this data; the first one when there is none."""
    box.setCurrentIndex(next((i for i in range(box.count()) if box.itemData(i) == data), 0))


class CreationPanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, bridge, service):
        super().__init__()
        self.setObjectName("creationPanel")
        self.shell, self.bridge, self.service = shell, bridge, service
        self.known = None                   # {ID group: IDs}, None = not read
        self.samples = {}                   # {group: {ID: record}} the forms can start from
        self.places = None                  # registered DLCs and mods, None = not read
        self.reading = None                 # (scope, operation ID) of the running read
        self.unread = []                    # scopes still to read
        self.job = None
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.form = Form(self.words)
        root.addWidget(self.form.label("intro"))
        self.data_status = plain_label()
        self.data_status.setObjectName("creationData")
        root.addWidget(self.data_status)
        self.tabs = DetailTabs()
        self.tabs.setObjectName("creationTabs")
        self.plan_view, self.system_view = PlanView(self), SystemView(self)
        self.ai_view, self.tools_view = AiView(self), ToolsView(self)
        for page in (self.plan_view, self.system_view, self.ai_view, self.tools_view):
            self.tabs.addTab(page, "")
        root.addWidget(self.tabs, 1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        if isinstance(shell, QWidget):
            shell.installEventFilter(self)  # an unsaved plan is asked about before the window closes
        self.translate()
        self.hide()

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.creation." + key)
        return text.format(**values) if values else text

    def refusal(self, answer):
        key = "alpha.creation.refused_" + answer["refused"]
        text = self.shell.ui(key)
        if text == key:                     # the mod builder's own reasons
            key = "alpha.modbuild.refused_" + answer["refused"]
            text = self.shell.ui(key)
        detail = answer.get("detail")
        return (answer["refused"] if text == key else text) + (f" ({detail})" if detail else "")

    def translate(self):
        self.form.translate()
        for i, view in enumerate(VIEWS):
            self.tabs.setTabText(i, self.words("tab_" + view))
        self.render_data()
        self.plan_view.translate()
        self.system_view.translate()
        self.ai_view.translate()
        self.tools_view.translate()

    def render_data(self):
        if self.reading is not None:
            self.data_status.setText(self.words("data_reading"))
        else:
            self.data_status.setText(self.words("data_ready", count=sum(map(len, self.known.values()))) if self.known
                                     else self.words("data_none"))

    # ------------------------------------------------------------ address
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE:
            self.unread = ["creation.ids", "creation.samples", "creation.places"]
            self.read_next()
            self.plan_view.refresh()

    def open_params(self, route, params):
        """dd1://tools.creation?view=plan|system&plan=<id>&recipe=<id>"""
        params = dict(params)
        view, recipe = params.get("view"), params.get("recipe")
        if route != ROUTE or (view and view not in VIEWS) or (recipe and recipe not in RECIPE_BY_ID):
            return False
        if recipe:
            view = view or "system"
            self.system_view.open_recipe(recipe)
        if view:
            self.tabs.setCurrentIndex(VIEWS.index(view))
        return self.plan_view.open_plan(params["plan"]) if params.get("plan") else True

    def open_address(self, address):
        return self.shell.open_address(address).supported

    # ------------------------------------------------------------ registered data
    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        return tuple(panel.rows) if panel is not None else ()

    def game(self):
        return next((r.path for r in self.registered() if r.ref.source_type is SourceType.BASE_GAME), None)

    def mods(self):
        """((text, output), ...): saved copies made in this program, then registered mods."""
        rows = [(self.words("output_saved", title=r["title"], saved_at=local_time(r["saved_at"])),
                 {"kind": "saved", "id": r["id"]}) for r in self.service.saved_copies()]
        return rows + [(self.words("output_folder", title=Path(r.path).name), {"kind": "folder", "path": r.path})
                       for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]

    def read_next(self):
        if self.bridge is None or self.reading is not None or not self.unread:
            return
        if not self.bridge.accepting:
            return                          # completed() of the running task tries again
        settings = getattr(self.shell, "applied_settings", None)
        language = settings.game_language if settings is not None else self.shell.language
        scope = self.unread[0]
        try:
            task = self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ, query=Query(scope, language), source_types=tuple(SOURCE_TYPES)))
        except ValueError:
            return
        self.reading = (scope, task.operation_id)
        del self.unread[0]
        self.render_data()

    def completed(self, event, result):
        if self.reading is not None and event.task.operation_id == self.reading[1]:
            scope, self.reading = self.reading[0], None
            data = result.data if result.status is ResultStatus.OK and isinstance(result.data, Mapping) else {}
            before = self.known, self.samples, self.places
            if scope == "creation.ids":
                self.known = {k: v for k, v in data.items() if v} or None
            elif scope == "creation.places":
                self.places = data if data.get("names") or data.get("only_in") else None
            else:
                self.samples = {group: dict(records) for group, records in data.items()}
            self.render_data()
            if (self.known, self.samples, self.places) != before:        # a check against the same data still counts
                self.plan_view.stale()
                self.system_view.data_changed()
                self.ai_view.render()
                self.tools_view.data_changed()
        if self.unread and self.reading is None:
            QTimer.singleShot(0, self.read_next)

    # ------------------------------------------------------------ long commands
    def start(self, call, finish):
        """Run one command off the UI thread; reading several mods takes seconds."""
        if self.job is not None:
            return False
        self.job = finish

        def run():
            try:
                result, error = call(), None
            except Exception as exc:  # shown to the user; a worker must never end silently
                result, error = None, exc
            self._done.emit(result, error)
        self.pool.start(run)
        self.plan_view.update_buttons()
        return True

    def finished(self, result, error):
        finish, self.job = self.job, None
        finish({"plan": None, "workspace_id": None, "refused": "unreadable", "detail": error.__class__.__name__} if error else result)
        self.plan_view.update_buttons()

    # ------------------------------------------------------------ closing
    def eventFilter(self, watched, event):
        if watched is self.shell and event.type() == QEvent.Type.Close and (self.plan_view.dirty or self.tools_view.dirty) and \
                not confirm(self, self.words("unsaved_title"), self.words("unsaved")):
            event.ignore()
            return True
        return super().eventFilter(watched, event)

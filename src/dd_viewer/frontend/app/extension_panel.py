"""Links, add-ons and user guides: the Home section and the CFG-08 settings form (V3-NAV-017~022).

Nothing opens by itself. ``open_target`` is the only place that starts a browser, document or program,
it is only called from a button click, and it checks the target again right before opening.
"""
from pathlib import Path
from uuid import uuid4
from dataclasses import replace

from PySide6.QtCore import QProcess, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QListWidgetItem,
                               QSizePolicy, QVBoxLayout, QWidget)

from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.app.look_maker import LookMaker
from dd_viewer.frontend.app.request_addon import RequestDialog, RequestMaker
from dd_viewer.frontend.components.primitives import (ActionButton, ChoiceField, IntentToolButton, SegmentChoice, titled_card,
                                                      TextField, label as plain_label)
from dd_viewer.frontend.components.theme import look_problem
from dd_viewer.modules import load
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.extensions import (EXTERNAL, GUIDE, INTERNAL, KINDS, KNOWN_GROUPS, LINK, MAX_ITEMS,
                                                AddonError, ExtensionItem, preset_items)

COLUMNS = 3
P = "alpha.extensions."


def extension_service(shell):
    """One service per window, shared by Home and Settings."""
    if getattr(shell, "extension_service", None) is None:
        shell.extension_service = load("dd_viewer.backend.services.common.extensions:create")(shell.app_data_root)
    return shell.extension_service


def group_label(shell, group):
    if not group:
        return shell.ui(P + "group.none")
    return shell.ui(P + "group." + group) if group in KNOWN_GROUPS else group


def open_target(shell, kind, target):
    """Open one registered target after a user click. Returns None or a reason key."""
    reason = extension_service(shell).check(kind, target)
    if reason is not None:
        return reason
    if kind == EXTERNAL and not target.endswith(".app"):
        started = QProcess.startDetached(target, [], str(Path(target).parent))
        return None if (started[0] if isinstance(started, tuple) else started) else "failed"
    url = QUrl(target) if "://" in target else QUrl.fromLocalFile(target)
    return None if url.isValid() and QDesktopServices.openUrl(url) else "failed"


def short_target(target):
    """The site or file name; the full address is in the tooltip and the form."""
    if "://" in target:
        return QUrl(target).host().removeprefix("www.") or target
    return Path(target).name or target


def reason_text(shell, reason):
    return "" if reason == "failed" else shell.ui(P + "reason." + reason)


class ExtensionHomeSection(QWidget):
    """Hidden (no space) unless at least one item is on, shown and valid."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setObjectName("homeExtensions")
        self.buttons = {}        # item_id -> button (internal add-ons: (item_id, index))
        self.failed_target = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        fail = QHBoxLayout()
        self.status = plain_label()
        self.copy = ActionButton()
        self.copy.clicked.connect(self.copy_target)
        fail.addWidget(self.status, 1)
        fail.addWidget(self.copy)
        root.addLayout(fail)
        self.body = QVBoxLayout()
        root.addLayout(self.body)
        self.hide()

    def render(self):
        ui = self.shell.ui
        while self.body.count():
            widget = self.body.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self.buttons = {}
        self.status.hide()
        self.copy.hide()
        self.copy.setText(ui(P + "copy"))
        self.copy.setAccessibleName(ui(P + "copy"))
        shown = extension_service(self.shell).visible(ui)
        for kind, rows in shown.items():
            self.body.addWidget(self._card(kind, rows))
        self.setVisible(bool(shown))

    def _card(self, kind, rows):
        card, box = titled_card(plain_label(self.shell.ui(P + "kind." + kind)))
        card.setObjectName("homeExtension_" + kind)
        if kind == INTERNAL:
            for item, name, target, note in rows:
                self._addon(box, item, name, target, note)
            return card
        groups = {}
        for row in rows:
            groups.setdefault(row[0].group, []).append(row)
        for group, members in groups.items():
            if len(groups) > 1 or group:
                box.addWidget(plain_label(group_label(self.shell, group)))
            entries = []
            for item, name, target, note in members:
                button = self._button(name, target, lambda checked=False, k=kind, t=target: self.open(k, t))
                self.buttons[item.item_id] = button
                entries.append((button, note))
            box.addLayout(self._grid(entries))
        return card

    def _addon(self, box, item, name, target, note):
        try:
            addon = extension_service(self.shell).addon(target)
        except AddonError:      # changed since the visibility check
            return
        box.addWidget(plain_label(name + "  " + addon.version))
        if note or addon.description:
            box.addWidget(plain_label(note or addon.description))
        entries = []
        for index, (text, address) in enumerate(addon.buttons):
            button = self._button(text, address, lambda checked=False, a=address: self.shell.open_address(a))
            self.buttons[(item.item_id, index)] = button
            entries.append((button, ""))
        for index, request in enumerate(addon.requests, len(addon.buttons)):
            button = self._button(request.label, self.shell.ui(P + "request.press"), lambda checked=False, r=request: self.ask(r))
            self.buttons[(item.item_id, index)] = button
            entries.append((button, ""))
        box.addLayout(self._grid(entries))

    def ask(self, request):
        """Show an AI request; the user reads it and copies it."""
        RequestDialog(self.shell, extension_service(self.shell), request).exec()

    @staticmethod
    def _button(text, target, slot):
        button = IntentToolButton(text, slot)
        button.setToolTip(text + "\n" + target)
        button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        button.setMinimumWidth(80)
        return button

    @staticmethod
    def _grid(entries):
        grid = QGridLayout()
        for column in range(COLUMNS):
            grid.setColumnStretch(column, 1)
        for index, (button, note) in enumerate(entries):
            row, column = index // COLUMNS * 2, index % COLUMNS
            grid.addWidget(button, row, column)
            if note:
                text = plain_label(note)
                text.setObjectName("extensionNote")
                grid.addWidget(text, row + 1, column, Qt.AlignmentFlag.AlignTop)
        return grid

    def open(self, kind, target):
        reason = open_target(self.shell, kind, target)
        self.failed_target = target if reason else None
        self.status.setText(self.shell.ui(P + "open_failed") + target + "\n" + reason_text(self.shell, reason) if reason else "")
        self.status.setVisible(reason is not None)
        self.copy.setVisible(reason is not None)
        return reason

    def copy_target(self):
        if self.failed_target:
            QGuiApplication.clipboard().setText(self.failed_target)
            self.status.setText(self.shell.ui(P + "copied"))


class ExtensionSettings(QWidget):
    """Edits a draft; PreferencesPanel's Apply/Cancel saves or discards it (EL-15)."""

    def __init__(self, shell, changed):
        super().__init__()
        self.shell, self.changed = shell, changed
        self.service = extension_service(shell)
        self.draft = self.service.get()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.kind = SegmentChoice()
        for kind in KINDS:
            self.kind.addItem(kind, kind)
        self.kind.currentIndexChanged.connect(self.kind_changed)
        self.about = plain_label()
        self.enable = ChoiceField()
        self.enable.toggled.connect(self.enable_changed)
        self.list = ProjectionList()
        self.list.setMinimumHeight(170)
        self.list.currentItemChanged.connect(self.selection_changed)
        self.adding = False
        for widget in (self.kind, self.about, self.enable, self.list):
            root.addWidget(widget)
        order = QHBoxLayout()
        self.up = ActionButton()
        self.up.clicked.connect(lambda: self.move(-1))
        self.down = ActionButton()
        self.down.clicked.connect(lambda: self.move(1))
        self.remove_button = ActionButton()
        self.remove_button.clicked.connect(self.remove)
        self.test = ActionButton()
        self.test.clicked.connect(self.try_open)
        self.restore_button = ActionButton()
        self.restore_button.clicked.connect(self.restore)
        self.make_look = ActionButton()
        self.make_look.setObjectName("makeLook")
        self.make_look.clicked.connect(self.open_look_maker)
        self.make_request = ActionButton()
        self.make_request.setObjectName("makeRequest")
        self.make_request.clicked.connect(self.open_request_maker)
        self.new_button = ActionButton()
        self.new_button.clicked.connect(self.start_new)
        for widget in (self.new_button, self.up, self.down, self.remove_button, self.test, self.restore_button, self.make_look, self.make_request):
            order.addWidget(widget)
        order.addStretch(1)
        root.addLayout(order)
        self.form = QGroupBox()      # shown for the selected item or a new one only
        inside = QVBoxLayout(self.form)
        form = QGridLayout()
        self.name_label, self.target_label, self.note_label, self.group_label = (plain_label() for _ in range(4))
        self.name, self.target, self.note = TextField(), TextField(), TextField()
        self.browse = ActionButton()
        self.browse.clicked.connect(self.choose_file)
        self.group = QComboBox()
        self.group.setEditable(True)
        self.group.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.shown = ChoiceField()
        self.shown.setChecked(True)
        for row, (text, field) in enumerate(((self.name_label, self.name), (self.target_label, self.target),
                                             (self.note_label, self.note), (self.group_label, self.group))):
            text.setWordWrap(False)
            text.setBuddy(field)
            form.addWidget(text, row, 0)
            form.addWidget(field, row, 1)
        form.addWidget(self.browse, 1, 2)
        form.addWidget(self.shown, 4, 1)
        form.setColumnStretch(1, 1)
        inside.addLayout(form)
        actions = QHBoxLayout()
        self.add_button = ActionButton()
        self.add_button.clicked.connect(self.add)
        self.update_button = ActionButton()
        self.update_button.clicked.connect(self.update_item)
        actions.addWidget(self.add_button)
        actions.addWidget(self.update_button)
        actions.addStretch(1)
        inside.addLayout(actions)
        root.addWidget(self.form)
        self.status = plain_label()
        root.addWidget(self.status)
        self.translate()

    # -- draft --------------------------------------------------------
    def dirty(self):
        return self.draft != self.service.get()

    def discard(self):
        self.draft = self.service.get()
        self.status.clear()
        self.render()

    def apply(self):
        result = self.service.save(self.draft)
        ok = result.status is ResultStatus.OK
        self.status.setText("" if ok else self.shell.ui(result.errors[0].message_key))
        if ok:
            self.shell.refresh_look()
        self.changed()
        return ok

    def _set(self, items=None, enabled=None, select=None):
        self.draft = replace(self.draft, items=self.draft.items if items is None else tuple(items),
                             enabled=self.draft.enabled if enabled is None else frozenset(enabled))
        self.render(select)
        self.changed()

    # -- presentation -------------------------------------------------
    def translate(self):
        ui = self.shell.ui
        for index, kind in enumerate(KINDS):
            self.kind.setItemText(index, ui(P + "kind." + kind))
        self.kind.setAccessibleName(ui(P + "section"))
        self.list.setAccessibleName(ui(P + "list"))
        for widget, key in ((self.enable, "enable"), (self.shown, "shown"), (self.browse, "browse"), (self.up, "up"),
                            (self.down, "down"), (self.remove_button, "remove"), (self.test, "test"),
                            (self.restore_button, "restore"), (self.make_look, "make_look"), (self.make_request, "make_request"), (self.add_button, "add"), (self.update_button, "update")):
            widget.setText(ui(P + key))
            widget.setAccessibleName(ui(P + key))
        self.new_button.setText(ui("alpha.homepage.set.new"))
        self.new_button.setAccessibleName(self.new_button.text())
        self.name_label.setText(ui(P + "name"))
        self.group_label.setText(ui(P + "group"))
        self.note_label.setText(ui(P + "note"))
        self.note.setAccessibleName(ui(P + "note"))
        self.name.setAccessibleName(ui(P + "name"))
        self.group.setAccessibleName(ui(P + "group"))
        self.render(self.selected_id())

    def selected_id(self):
        item = self.list.currentItem()
        return item.data(256) if item is not None else None

    def selected(self):
        key = self.selected_id()
        return next((i for i in self.draft.items if i.item_id == key), None)

    def selection_changed(self, *_):
        self.adding = False
        self.load_fields()

    def start_new(self):
        """An empty form for a new item of this kind."""
        self.adding = True
        self.list.blockSignals(True)
        self.list.setCurrentRow(-1)
        self.list.clearSelection()
        self.list.blockSignals(False)
        self.status.clear()
        self.load_fields()
        self.name.setFocus()

    def kind_changed(self, *_):
        self.adding = False
        self.status.clear()
        self.render()

    def render(self, select=None):
        ui, kind = self.shell.ui, self.kind.currentData()
        self.about.setText(ui(P + "desc." + kind))
        self.target_label.setText(ui(P + "target." + kind))
        self.target.setAccessibleName(ui(P + "target." + kind))
        self.browse.setVisible(kind != LINK)
        self.test.setVisible(kind in (LINK, GUIDE))
        self.restore_button.setVisible(kind == LINK)
        self.make_look.setVisible(kind == INTERNAL)
        self.make_request.setVisible(kind == INTERNAL)
        looks = dict(self.service.looks(self.draft)) if kind == INTERNAL else {}
        used = next((key for key, look in looks.items() if look_problem(look) is None), None)
        self.enable.blockSignals(True)
        self.enable.setChecked(kind in self.draft.enabled)
        self.enable.blockSignals(False)
        self.list.blockSignals(True)
        self.list.clear()
        for item in self.draft.of(kind):
            name, target, _note = self.service.resolve(item, ui)
            text = name + "   ·   " + short_target(target)
            if item.group:
                text += "   ·   " + group_label(self.shell, item.group)
            if not item.shown:
                text += "  (" + ui(P + "hidden") + ")"
            reason = self.service.check(kind, target)
            if reason:
                text += "  — " + reason_text(self.shell, reason)
            elif item.item_id in looks:
                state = "look_used" if item.item_id == used else "look_waiting"
                text += "  — " + ui(P + ("reason.look_contrast" if look_problem(looks[item.item_id]) else state))
            row = QListWidgetItem(text)
            row.setData(256, item.item_id)
            row.setToolTip(target)
            self.list.addItem(row)
            if item.item_id == select:
                self.list.setCurrentItem(row)
        self.list.blockSignals(False)
        self.load_fields()

    def load_fields(self):
        ui, item = self.shell.ui, self.selected()
        name, target, note = self.service.resolve(item, ui) if item is not None else ("", "", "")
        self.name.setText(name)
        self.target.setText(target)
        self.note.setText(note)
        self.shown.setChecked(item.shown if item is not None else True)
        self.group.clear()
        extra = {i.group for i in self.draft.items} - set(KNOWN_GROUPS) - {""}
        for group in ("", *KNOWN_GROUPS, *sorted(extra)):
            self.group.addItem(group_label(self.shell, group), group)
        self.group.setCurrentIndex(self.group.findData(item.group if item is not None else ""))
        self.form.setVisible(item is not None or self.adding)
        self.form.setTitle(ui("alpha.homepage.set." + ("edit_title" if item is not None else "new_title")))
        self.add_button.setVisible(item is None)
        self.update_button.setVisible(item is not None)
        rows, row = self.list.count(), self.list.currentRow()
        self.up.setEnabled(item is not None and row > 0)
        self.down.setEnabled(item is not None and row < rows - 1)
        self.remove_button.setEnabled(item is not None and not item.preset)   # defaults are hidden, not deleted
        self.update_button.setEnabled(item is not None)
        self.test.setEnabled(item is not None)

    # -- edits --------------------------------------------------------
    def _fail(self, reason):
        self.status.setText(reason_text(self.shell, reason))
        return False

    def _values(self):
        text = self.group.currentText().strip()
        index = self.group.findText(text)
        group = self.group.itemData(index) if index >= 0 else text
        target = self.target.text().strip()
        return {"name": self.name.text().strip(), "target": target, "note": self.note.text().strip(),
                "group": group, "shown": self.shown.isChecked()}

    def add(self):
        if len(self.draft.items) >= MAX_ITEMS:
            return self._fail("too_many")
        return self._store(uuid4().hex, None)

    def update_item(self):
        item = self.selected()
        return item is not None and self._store(item.item_id, item)

    def _store(self, item_id, old):
        kind, values = self.kind.currentData(), self._values()
        same = old is not None and values["target"] == self.service.resolve(old, self.shell.ui)[1]
        if not same:      # a file that went missing must not block hiding or renaming its entry
            if not values["target"]:
                return self._fail("bad_text")
            reason = self.service.check(kind, values["target"])
            if reason:
                return self._fail(reason)
        if old is not None and old.preset:
            default = self.service.resolve(ExtensionItem(item_id, LINK, preset=True, note=None), self.shell.ui)
            for key, value, unset in zip(("name", "target", "note"), default, ("", "", None)):
                if values[key] == value:
                    values[key] = unset      # keep following the language default
        try:
            item = ExtensionItem(item_id, kind, preset=old is not None and old.preset, **values)
        except ValueError:
            return self._fail("bad_text")
        items = [item if i.item_id == item_id else i for i in self.draft.items] if old else [*self.draft.items, item]
        self.adding = False
        self._set(items, select=item_id)
        self.status.setText(self.shell.ui(P + "listed"))
        return True

    def remove(self):
        item = self.selected()
        if item is not None and not item.preset:
            self._set(i for i in self.draft.items if i is not item)
            self.status.setText(self.shell.ui(P + "listed"))

    def move(self, step):
        item = self.selected()
        if item is None:
            return
        same = self.draft.of(item.kind)
        position = same.index(item) + step
        if not 0 <= position < len(same):
            return
        items = list(self.draft.items)
        a, b = items.index(item), items.index(same[position])
        items[a], items[b] = items[b], items[a]
        self._set(items, select=item.item_id)

    def enable_changed(self, on):
        kind = self.kind.currentData()
        self._set(enabled=self.draft.enabled | {kind} if on else self.draft.enabled - {kind}, select=self.selected_id())

    def open_look_maker(self):
        dialog = LookMaker(self.shell, self.service)
        if not dialog.exec():
            self.shell.refresh_look()
            return
        self.use_look(dialog.name.text().strip(), dialog.saved_path)

    def open_request_maker(self):
        dialog = RequestMaker(self.shell, self.service)
        if dialog.exec():
            self.use_made(dialog.name.text().strip(), dialog.saved_path, "request.saved")

    def use_look(self, name, path):
        """Register a look made here at the top, so it is the one in use."""
        if len(self.draft.items) >= MAX_ITEMS:
            self.shell.refresh_look()
        return self.use_made(name, path, "look_saved")

    def use_made(self, name, path, saved):
        """Register an add-on file made here and, when nothing else is waiting for Apply, use it at once."""
        if len(self.draft.items) >= MAX_ITEMS:
            return self._fail("too_many")
        clean = not self.dirty()
        item = ExtensionItem(uuid4().hex, INTERNAL, name, path)
        self._set((item, *self.draft.items), self.draft.enabled | {INTERNAL}, item.item_id)
        if clean:
            self.apply()
            self.render(item.item_id)
        self.status.setText(self.shell.ui(P + (saved if clean else "listed")) + "\n" + path)
        return True

    def restore(self):
        """EL-14: defaults first; deleting the user's own links is a separate question."""
        if not confirm(self, self.shell.ui("common.confirm"), self.shell.ui(P + "restore_confirm")):
            return
        rest = [i for i in self.draft.items if not i.preset]
        if any(i.kind == LINK for i in rest) and confirm(self, self.shell.ui("common.confirm"), self.shell.ui(P + "restore_user")):
            rest = [i for i in rest if i.kind != LINK]
        self._set((*preset_items(), *rest))
        self.status.setText(self.shell.ui(P + "listed"))

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.shell.ui(P + "browse"))
        if path:
            self.target.setText(str(Path(path)))
            if not self.name.text().strip():
                self.name.setText(Path(path).stem[:80].strip())

    def try_open(self):
        item = self.selected()
        if item is not None and item.kind in (LINK, GUIDE):
            target = self.service.resolve(item, self.shell.ui)[1]
            reason = open_target(self.shell, item.kind, target)
            self.status.setText(self.shell.ui(P + "open_failed") + target + "\n" + reason_text(self.shell, reason) if reason else "")

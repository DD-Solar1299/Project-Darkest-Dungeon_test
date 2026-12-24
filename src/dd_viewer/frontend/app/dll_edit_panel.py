"""Tools > DLL Edit (tools.dll_edit): pick a DLL, see what it is, collect changes, make a changed copy.

Screen only: every action calls a mod.dll command. The DLL is only read, never loaded or run; files are
written to a new folder when the user presses a make button and confirms.
"""
from pathlib import Path
import sys

from PySide6.QtCore import Qt, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)

from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, DetailTabs, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.dll_edit import BYTES, DLL, LIST, NUMBERS, ROUTE, SEARCHABLE, TEXT, TEXT16
from dd_viewer.shared.models.identity import SourceType

MAX_LINES = 12
BUTTONS = {"pick_dll": "pick_dll", "find_dlls": "find_dlls", "search": "search_texts", "add_text": "add_text",
           "find_value": "find_value", "add_value": "add_value", "add_direct": "add_direct",
           "load_list": "load_list", "compare": "compare", "remove": "remove", "clear": "clear",
           "check": "check", "make": "make", "make_list": "make_list", "open_folder": "open_folder",
           "pick_target": "pick_folder", "default_target": "default_folder"}
TABLES = {"texts": ("text", "room", "position"), "values": ("position", "place", "around"),
          "edits": ("position", "kind", "old", "new")}
STRETCHED = {"texts": (0,), "values": (2,), "edits": (2, 3)}


class DllEditPanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, service):
        super().__init__()
        self.setObjectName("dllEditPanel")
        self.shell, self.service = shell, service
        self.dlls = []                      # [{"path", "name", "owner"}]
        self.path = self.info = self.plan = self.job = self.folder = None
        self.edits, self.rows = [], {"texts": [], "values": []}
        self.counts = {"texts": None, "values": None}
        self.destination = None             # None = app data exports folder
        self.message = None
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        self.labels, self.buttons, self.tables, self.fields = {}, {}, {}, {}
        for key, slot in BUTTONS.items():
            self.buttons[key] = button = ActionButton(role="primary" if key == "make" else None)
            button.setObjectName("dllEdit_" + key)
            button.clicked.connect(lambda *_, slot=slot: getattr(self, slot)())
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        for key in ("intro", "limits", "rights_note", "step1"):
            root.addWidget(self._label(key))
            if key == "limits" and sys.platform != "win32":
                root.addWidget(self._label("other_system"))
        self.source = self._select("dllEditSource")
        self.source.activated.connect(self.source_picked)
        self._row(root, self.source, "pick_dll", "find_dlls")
        self.about = self._report("dllEditAbout", 170)
        root.addWidget(self.about)
        root.addWidget(self._label("step2"))
        self.tabs = DetailTabs()
        self.tabs.setObjectName("dllEditTabs")
        for build in (self._text_tab, self._value_tab, self._direct_tab):
            page = QWidget()
            build(QVBoxLayout(page))
            self.tabs.addTab(page, "")
        root.addWidget(self.tabs)
        root.addWidget(self._label("step3"))
        self._row(root, None, "load_list", "compare", "remove", "clear")
        root.addWidget(self._table("edits", 170))
        root.addWidget(self._label("step4"))
        self._row(root, None, "check", "make", "make_list", "open_folder")
        self.target = plain_label()
        self._row(root, self.target, "pick_target", "default_target")
        self.status = plain_label()
        self.status.setObjectName("dllEditStatus")
        root.addWidget(self.status)
        self.report = self._report("dllEditReport", 200)
        root.addWidget(self.report)
        root.addStretch(1)
        self.translate()
        self.hide()

    # ------------------------------------------------------------ layout
    def _text_tab(self, box):
        box.addWidget(self._label("text_hint"))
        self.sentences = ChoiceField()
        self.sentences.setObjectName("dllEditSentences")
        self.sentences.setChecked(True)
        self.sentences.toggled.connect(lambda *_: self.search_texts())
        self._row(box, self._field("search"), self.sentences, "search")
        self.fields["search"].returnPressed.connect(self.search_texts)
        box.addWidget(self._table("texts", 200))
        self.found_texts, self.room = plain_label(), plain_label()
        box.addWidget(self.found_texts)
        self._row(box, self._field("new_text"), "add_text")
        self.fields["new_text"].textChanged.connect(self.show_room)
        box.addWidget(self.room)

    def _value_tab(self, box):
        box.addWidget(self._label("value_hint"))
        self.value_kind = self._select("dllEditValueKind")
        for kind in SEARCHABLE:
            self.value_kind.addItem("", kind)
        self._row(box, self.value_kind, self._field("value"), "find_value")
        self.fields["value"].returnPressed.connect(self.find_value)
        box.addWidget(self._table("values", 170))
        self.found_values = plain_label()
        box.addWidget(self.found_values)
        self._row(box, self._field("new_value"), "add_value")

    def _direct_tab(self, box):
        box.addWidget(self._label("direct_hint"))
        self.direct_kind = self._select("dllEditDirectKind")
        for kind in (BYTES, *NUMBERS, TEXT, TEXT16):
            self.direct_kind.addItem("", kind)
        self._row(box, self._field("position"), self.direct_kind, self._field("direct_new"), "add_direct")
        box.addStretch(1)

    def _label(self, key):
        self.labels[key] = plain_label()
        return self.labels[key]

    def _field(self, key):
        self.fields[key] = field = TextField()
        field.setObjectName("dllEdit_field_" + key)
        return field

    @staticmethod
    def _report(name, height):
        widget = ReadOnlyText()
        widget.setObjectName(name)
        widget.setMinimumHeight(height)
        return widget

    @staticmethod
    def _select(name):
        field = SelectField()
        field.setObjectName(name)
        field.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        return field

    def _table(self, key, height):
        self.tables[key] = table = QTreeWidget()
        table.setObjectName("dllEditTable_" + key)
        table.setRootIsDecorated(False)
        table.setUniformRowHeights(True)
        table.setMinimumHeight(height)
        table.setColumnCount(len(TABLES[key]))
        table.setTextElideMode(Qt.TextElideMode.ElideRight)
        if key == "edits":
            table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        header = table.header()
        header.setStretchLastSection(False)
        for i in range(len(TABLES[key])):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i in STRETCHED[key]
                                        else QHeaderView.ResizeMode.ResizeToContents)
        table.itemSelectionChanged.connect(self.text_chosen if key == "texts" else self.update_buttons)
        return table

    def _row(self, root, wide, *items):
        row = QHBoxLayout()
        if wide is not None:
            row.addWidget(wide, 1)
        for item in items:
            row.addWidget(self.buttons[item] if isinstance(item, str) else item)
        if wide is None:
            row.addStretch(1)
        root.addLayout(row)

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.dlledit." + key)
        return text.format(**values) if values else text

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.words(key))
        for key, button in self.buttons.items():
            button.setText(self.words(key))
            button.setAccessibleName(button.text())
        for key, field in self.fields.items():
            field.setPlaceholderText(self.words("field_" + key))
            field.setAccessibleName(field.placeholderText())
        self.sentences.setText(self.words("sentences"))
        for i, key in enumerate(("tab_text", "tab_value", "tab_direct")):
            self.tabs.setTabText(i, self.words(key))
        for field in (self.value_kind, self.direct_kind):
            for i in range(field.count()):
                field.setItemText(i, self.words("kind_" + field.itemData(i)))
            field.setAccessibleName(self.words("column_kind"))
        for key, table in self.tables.items():
            table.setHeaderLabels([self.words("column_" + c) for c in TABLES[key]])
            table.setAccessibleName(self.words("table_" + key))
        self.source.setAccessibleName(self.words("step1"))
        self.fill_sources()
        self.fill("texts")
        self.fill("values")
        self.fill_edits()
        self.render()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def refusal(self, code, detail=""):
        key = "alpha.dlledit.refused_" + code
        text = self.shell.ui(key)
        return (text if text != key else self.words("refused_other")) + (f" ({detail})" if detail else "")

    def render(self):
        self.target.setText(self.words("target", folder=self.destination or self.words("target_default")))
        key, values = self.message or (None, {})
        if key is None:
            self.status.clear()
        elif "refused" in values:
            self.status.setText(self.words(key, reason=self.refusal(*values["refused"])))
        else:
            self.status.setText(self.words(key, **values))
        self.about.setPlainText("\n".join(self.about_lines()))
        self.report.setPlainText("\n".join(self.report_lines()))
        for name, widget in (("texts", self.found_texts), ("values", self.found_values)):
            total = self.counts[name]
            widget.setText("" if total is None else self.words("found_more" if total > len(self.rows[name]) else "found",
                                                               count=total, shown=len(self.rows[name])))
        self.show_room()
        self.update_buttons()

    def fit_line(self, game):
        if game is None:
            return self.words("fit_no_game")
        if game["missing"]:
            return self.words("fit_missing", missing=len(game["missing"]), needed=game["needed"])
        if game["old_build"]:
            return self.words("fit_old_build")
        return self.words("fit_ok", needed=game["needed"]) if game["needed"] else self.words("fit_unknown")

    def about_lines(self):
        d = self.info
        if d is None:
            return
        yield self.words("about_file", name=d["name"], size=f"{d['size'] / 1024:,.0f}", bits=d["bits"])
        yield self.fit_line(d["game"])
        for key, value in d["version"].items():
            yield f"{key}: {value}"
        yield self.words("about_texts", texts=d["texts"], sentences=d["sentences"])
        if d["settings"]:
            yield self.words("about_settings", files=", ".join(d["settings"]))
        if d["signed"]:
            yield self.words("about_signed")
        for key in ("exports", "imports"):
            if d[key]:
                rest = len(d[key]) - MAX_LINES
                yield self.words("about_" + key, names=", ".join(d[key][:MAX_LINES]) + (f" +{rest}" if rest > 0 else ""))
        yield f"SHA-256: {d['sha256']}"

    def report_lines(self):
        plan = self.plan
        if plan is None:
            return
        yield self.words("summary", count=len(plan["edits"]), bytes=plan["bytes"])
        yield self.words("fit_before", state=self.fit_line(plan["game_before"]))
        yield self.words("fit_after", state=self.fit_line(plan["game_after"]))
        yield ""
        for level in ("error", "warning", "info"):
            for f in plan["findings"]:
                if f["level"] == level:
                    yield f"[{self.words('level_' + level)}] {self.words('found_' + f['code'], count=f['count'])}"
                    yield from ("    " + item for item in f["items"][:MAX_LINES])
                    if f["count"] > MAX_LINES:
                        yield "    " + self.words("more", count=f["count"] - MAX_LINES)
        yield self.words("not_in_game")

    # ------------------------------------------------------------ lists
    def fill(self, key):
        table = self.tables[key]
        table.clear()
        for r in self.rows[key]:
            cells = ([r["text"].replace("\n", " ⏎ ").replace("\r", ""), str(r["room"]), hex(r["at"])] if key == "texts" else
                     [hex(r["at"]), self.words("place_" + r["place"]), r["around"]])
            item = QTreeWidgetItem(table, cells)
            item.setToolTip(0 if key == "texts" else 2, cells[0 if key == "texts" else 2])

    def fill_edits(self):
        table = self.tables["edits"]
        table.clear()
        items = []
        for e in self.edits:
            cells = [hex(e["at"]), self.words("kind_" + e["kind"]), *(self.readable(e, side) for side in ("old", "new"))]
            items.append(QTreeWidgetItem(cells))
        table.addTopLevelItems(items)

    @staticmethod
    def readable(edit, side):
        shown = edit.get(side + "_shown")
        text = shown if shown is not None else bytes.fromhex(edit[side]).hex(" ")
        return text.replace("\n", " ⏎ ")[:200]

    def chosen(self, key):
        row = self.tables[key].indexOfTopLevelItem(self.tables[key].currentItem()) if self.tables[key].selectedItems() else -1
        return self.rows[key][row] if row >= 0 else None

    def text_chosen(self):
        row = self.chosen("texts")
        if row is not None:
            self.fields["new_text"].setText(row["text"].replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t"))
        self.show_room()
        self.update_buttons()

    def typed(self):
        return self.fields["new_text"].text().replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t")

    def show_room(self, *_):
        row = self.chosen("texts")
        if row is None:
            self.room.setText(self.words("room_none"))
            return
        used = len(self.typed().encode("utf-16-le" if row["kind"] == TEXT16 else "utf-8", "replace"))
        self.room.setText(self.words("room" if used <= row["room"] else "room_over", used=used, room=row["room"]))

    # ------------------------------------------------------------ inputs
    def show_route(self, route):
        self.setVisible(route == ROUTE)

    def open_params(self, route, params):
        """dd1://tools.dll_edit?mod=<source id> lists that mod's DLLs and opens the first (Mod Manager sends it)."""
        wanted = (dict(params).get("mod") or "").lower()
        found = [r for r in self.registered() if len(wanted) >= 8 and str(r.ref.source_id).startswith(wanted)
                 and r.ref.source_type is not SourceType.BASE_GAME]
        if len(found) != 1 or self.job is not None:
            return False
        path = found[0].path
        self.start(lambda: self.service.find_dlls([path]), lambda answer: self.dlls_found(answer, True), "looking")
        return True

    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        return tuple(panel.rows) if panel is not None else ()

    def game(self):
        return next((r.path for r in self.registered() if r.ref.source_type is SourceType.BASE_GAME), None)

    def fill_sources(self):
        self.source.clear()
        self.source.addItem(self.words("source_none"), None)
        for d in self.dlls:
            self.source.addItem(f"{d['name']} — {d['owner']}", d["path"])
        self.source.setCurrentIndex(max(0, self.source.findData(self.path)))

    def source_picked(self, *_):
        self.open_dll(self.source.currentData())

    def pick_dll(self):
        path, _ = QFileDialog.getOpenFileName(self, self.words("pick_dll"), "", "DLL (*.dll)")
        if path:
            self.remember(path)
            self.open_dll(path)

    def remember(self, path):
        if path not in [d["path"] for d in self.dlls]:
            self.dlls.append({"path": path, "name": Path(path).name, "owner": Path(path).parent.name})

    def find_dlls(self):
        mods = [r.path for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]
        game = self.game()
        self.start(lambda: self.service.find_dlls(mods, game), self.dlls_found, "looking")

    def dlls_found(self, answer, open_first=False):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        for d in answer["dlls"]:
            if d["path"] not in [k["path"] for k in self.dlls]:
                self.dlls.append(d)
        self.fill_sources()
        self.say("dlls_found" if answer["dlls"] else "dlls_none", count=len(answer["dlls"]))
        if open_first and answer["dlls"]:
            self.open_dll(answer["dlls"][0]["path"])

    def open_dll(self, path):
        """Another DLL: collected changes belong to the old one, so ask before they go."""
        if path == self.path and self.info is not None or self.job is not None or (
                self.edits and not confirm(self, self.words("switch_title"), self.words("switch_text", count=len(self.edits)))):
            self.fill_sources()
            return
        self.path, self.info, self.edits = path, None, []
        self.rows, self.counts = {"texts": [], "values": []}, {"texts": None, "values": None}
        self.fill_sources()
        self.fill("texts")
        self.fill("values")
        self.changed()
        if path is None:
            return
        game, search, only = self.game(), self.fields["search"].text(), self.sentences.isChecked()

        def read():
            answer = self.service.inspect(path, game=game)
            return answer if answer["refused"] else {**answer, "found": self.service.texts(path, text=search, sentences=only)}
        self.start(read, self.dll_read, "reading")

    def dll_read(self, answer):
        if answer["refused"]:
            self.path = None
            self.fill_sources()
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.info = answer["dll"]
        self.texts_found(answer["found"])

    # ------------------------------------------------------------ finding places
    def search_texts(self):
        if self.info is not None:
            path, text, only = self.path, self.fields["search"].text(), self.sentences.isChecked()
            self.start(lambda: self.service.texts(path, text=text, sentences=only), self.texts_found, "reading")

    def texts_found(self, answer):
        self.listed("texts", answer, answer.get("texts"))

    def find_value(self):
        if self.info is not None and self.fields["value"].text().strip():
            value = self.fields["value"].text()
            if "." in value and self.value_kind.currentData().startswith("int"):
                self.value_kind.setCurrentIndex(self.value_kind.findData("float"))   # a whole number has no point
            path, kind = self.path, self.value_kind.currentData()
            self.start(lambda: self.service.find_value(path, kind, value),
                       lambda answer: self.listed("values", answer, answer.get("found")), "reading")

    def listed(self, key, answer, rows):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.rows[key], self.counts[key] = rows, answer["total"]
        self.fill(key)
        self.say()

    # ------------------------------------------------------------ changes
    def changed(self):
        """The collected changes are different now: the old check no longer counts."""
        self.plan = self.folder = None
        self.fill_edits()
        self.say()

    def add_text(self):
        row = self.chosen("texts")
        if row is not None:
            self.add({"at": row["at"], "kind": row["kind"], "value": self.typed()})

    def add_value(self):
        row = self.chosen("values")
        if row is not None:
            self.add({"at": row["at"], "kind": row["kind"], "value": self.fields["new_value"].text()})

    def add_direct(self):
        text = self.fields["position"].text().strip()
        self.add({"at": text if text.lower().startswith("0x") else "0x" + text, "kind": self.direct_kind.currentData(),
                  "value": self.fields["direct_new"].text().replace("\\n", "\n")})

    def add(self, change):
        path = self.path
        self.start(lambda: self.service.edit(path, change), self.added, "reading")

    def added(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
        elif answer["same"]:
            self.say("same_value")
        elif answer["problems"]:
            self.say("not_done", refused=(answer["problems"][0], ""))
        else:
            edit = answer["edit"]
            size = len(edit["new"])
            self.edits = [e for e in self.edits if (e["at"], len(e["new"])) != (edit["at"], size)] + [edit]
            self.edits.sort(key=lambda e: e["at"])
            self.changed()
            self.say("added", position=hex(edit["at"]))

    def remove(self):
        gone = {self.tables["edits"].indexOfTopLevelItem(i) for i in self.tables["edits"].selectedItems()}
        self.edits = [e for n, e in enumerate(self.edits) if n not in gone]
        self.changed()

    def clear(self):
        if self.edits and confirm(self, self.words("clear"), self.words("clear_text", count=len(self.edits))):
            self.edits = []
            self.changed()

    def replaces(self):
        return not self.edits or confirm(self, self.words("replace_title"), self.words("replace_text", count=len(self.edits)))

    def load_list(self):
        path, _ = QFileDialog.getOpenFileName(self, self.words("load_list"), "", "JSON (*.json)")
        if path and self.replaces():
            source = self.path
            self.start(lambda: self.service.read_list(path, source=source), lambda a: self.edits_read(a, (a.get("list") or {}).get("edits")),
                       "reading")

    def compare(self):
        path, _ = QFileDialog.getOpenFileName(self, self.words("compare"), "", "DLL (*.dll)")
        if path and self.replaces():
            source = self.path
            self.start(lambda: self.service.compare(source, path), lambda a: self.edits_read(a, a.get("edits")), "reading")

    def edits_read(self, answer, edits):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.edits = edits
        self.changed()
        self.say("edits_read" if edits else "edits_none", count=len(edits))
        if edits:
            self.check()

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        """Run one command off the UI thread: reading the game program takes a moment."""
        if self.job is not None:
            return
        self.job = finish
        self.say(busy)

        def run():
            try:
                result, error = call(), None
            except Exception as exc:  # shown to the user; a worker must never end silently
                result, error = None, exc
            self._done.emit(result, error)
        self.pool.start(run)

    def finished(self, result, error):
        finish, self.job = self.job, None
        if error is not None:
            self.say("not_done", refused=("io", str(error)))
        else:
            finish(result)
        self.update_buttons()

    def check(self):
        path, edits, game = self.path, list(self.edits), self.game()
        self.plan = self.folder = None
        self.start(lambda: self.service.plan(path, edits, game=game), self.checked, "checking")

    def checked(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.plan = answer["plan"]
        if self.plan["edits"]:                       # the same changes, now with readable old and new values
            self.edits = list(self.plan["edits"])
            self.fill_edits()
        self.say("ready" if self.plan["ok"] else "blocked")

    def make(self):
        self.write(DLL)

    def make_list(self):
        self.write(LIST)

    def write(self, kind):
        """approved_write: only from these buttons, only the checked changes, only after the question."""
        if self.plan is None or not self.plan["ok"] or not confirm(self, self.words("confirm_title"),
                self.words("confirm_" + kind, name=self.plan["name"], count=len(self.plan["edits"]))):
            return
        path, edits, digest, target, game = self.path, list(self.edits), self.plan["digest"], self.destination, self.game()
        roots = tuple(r.path for r in self.registered())
        self.start(lambda: self.service.write(path, edits, digest, kind=kind, accepted=True, destination=target,
                                              forbidden=roots, game=game), self.made, "making")

    def made(self, answer):
        if answer["refused"]:
            if answer["refused"] == "changed_since_preview":
                self.plan = None
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.folder = answer["folder"]
        self.say("made_" + answer["kind"], folder=answer["folder"])

    # ------------------------------------------------------------ output folder
    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.words("pick_target"))
        if path:
            self.destination = path
            self.render()

    def default_folder(self):
        self.destination = None
        self.render()

    def open_folder(self):
        if self.folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def update_buttons(self):
        idle, read = self.job is None, self.info is not None
        for w in (self.source, self.sentences, *self.fields.values(), *self.buttons.values()):
            w.setEnabled(idle)
        ok = self.plan is not None and self.plan["ok"]
        for key, ready in (("search", read), ("add_text", self.chosen("texts") is not None), ("find_value", read),
                           ("add_value", self.chosen("values") is not None), ("add_direct", read), ("load_list", read),
                           ("compare", read), ("remove", bool(self.tables["edits"].selectedItems())), ("clear", bool(self.edits)),
                           ("check", read and bool(self.edits)), ("make", ok), ("make_list", ok),
                           ("open_folder", self.folder is not None), ("default_target", self.destination is not None)):
            self.buttons[key].setEnabled(idle and ready)

"""Tools > Mod Builder > Merge Mods: combine mods, pick features, settle conflicts.

Screen only: every action calls a Mod Builder command (mod.builder.saved_copies / inspect / plan /
save). Mod folders and the game folder are only read. "Save" is the approved_write step: it stores
the previewed result as a saved copy in the app's own data, and Data Files > Export Mod checks it
and writes the mod files.
"""
import json
from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_builder import (
    EXPORT_ROUTE,
    FEATURE_GROUPS,
    MODES,
    NUMERIC,
    RESOURCE_ROUTE,
    ROUTE,
    feature_group,
    feature_name,
)

MAX_ROWS = 500
MAX_LINES = 200
KEY = Qt.ItemDataRole.UserRole
CUSTOM = "custom"
REFUSALS = ("folder_missing", "game_folder", "not_a_mod", "not_the_game", "mod_count", "same_name", "empty_mod",
            "saved_missing", "too_many_files", "too_large", "blocked_files", "nothing_to_save", "changed_since_preview",
            "no_app_data", "not_saved", "unreadable")
NOTES = ("trailing_comma", "repeated_key", "unreadable", "engine_merged", "same_as_original", "syntax_repaired",
         "line_repaired", "mash_added", "loc2_rebuilt")


def short(value, limit=80):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit - 1] + "…"


class ModBuilderPanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, service):
        super().__init__()
        self.shell, self.service = shell, service
        self.setObjectName("modBuilderPanel")
        self.mods = []       # [{"source": {...}, "info": {...}}], highest priority first
        self.choices = {}    # conflict id -> choice
        self.plan = None     # last preview, None when an input changed since
        self.saved_id = None
        self.saved = None    # copy_state right after saving, to show later edits
        self.job = None      # what to do with the running command's result
        self.message = None  # (key, values) so that a language change can redraw it
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        root = QVBoxLayout(self)  # the shell page already scrolls
        root.setContentsMargins(0, 0, 0, 0)
        self.intro = plain_label()
        root.addWidget(self.intro)

        # 1. mods
        self.step1 = plain_label()
        root.addWidget(self.step1)
        row = QHBoxLayout()
        self.source = SelectField()
        self.source.setObjectName("modBuilderSource")
        self.source.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.add_button = self._button("modBuilderAdd", self.add_selected)
        self.folder_button = self._button("modBuilderFolder", self.add_folder)
        self.reload_button = self._button("modBuilderReload", self.load_sources)
        row.addWidget(self.source, 1)
        for w in (self.add_button, self.folder_button, self.reload_button):
            row.addWidget(w)
        root.addLayout(row)
        row = QHBoxLayout()
        self.list = QListWidget()
        self.list.setObjectName("modBuilderMods")
        self.list.setMinimumHeight(120)
        self.list.setMaximumHeight(180)
        self.list.currentRowChanged.connect(self.update_buttons)
        row.addWidget(self.list, 1)
        side = QVBoxLayout()
        self.up_button = self._button("modBuilderUp", lambda: self.move(-1))
        self.down_button = self._button("modBuilderDown", lambda: self.move(1))
        self.remove_button = self._button("modBuilderRemove", self.remove)
        for w in (self.up_button, self.down_button, self.remove_button):
            side.addWidget(w)
        side.addStretch(1)
        row.addLayout(side)
        root.addLayout(row)

        # 2. features
        self.step2 = plain_label()
        root.addWidget(self.step2)
        self.features = QTreeWidget()
        self.features.setObjectName("modBuilderFeatures")
        self.features.setHeaderHidden(True)
        self.features.setMinimumHeight(180)
        self.features.itemChanged.connect(self.invalidate)
        root.addWidget(self.features)

        # 3. how
        self.step3 = plain_label()
        root.addWidget(self.step3)
        row = QHBoxLayout()
        self.title_label = plain_label(wrap=False)
        self.title = TextField()
        self.title.setObjectName("modBuilderTitle")
        self.title.setMaxLength(80)
        self.title.textChanged.connect(self.invalidate)
        self.mode_label = plain_label(wrap=False)
        self.mode = SelectField()
        self.mode.setObjectName("modBuilderMode")
        for key in MODES:
            self.mode.addItem("", key)
        self.mode.currentIndexChanged.connect(self.invalidate)
        for w, stretch in ((self.title_label, 0), (self.title, 1), (self.mode_label, 0), (self.mode, 1)):
            row.addWidget(w, stretch)
        root.addLayout(row)
        row = QHBoxLayout()
        self.game_label = plain_label(wrap=False)
        self.game = TextField()
        self.game.setObjectName("modBuilderGame")
        self.game.textChanged.connect(self.invalidate)
        self.game_button = self._button("modBuilderGameChoose", self.choose_game)
        row.addWidget(self.game_label)
        row.addWidget(self.game, 1)
        row.addWidget(self.game_button)
        root.addLayout(row)
        row = QHBoxLayout()
        self.numeric_label = plain_label(wrap=False)
        self.numeric = SelectField()
        self.numeric.setObjectName("modBuilderNumeric")
        for key in NUMERIC:
            self.numeric.addItem("", key)
        self.numeric.currentIndexChanged.connect(self.invalidate)
        self.keep_base = ChoiceField()
        self.keep_base.setObjectName("modBuilderKeepBase")
        self.keep_base.setChecked(True)
        self.keep_base.toggled.connect(self.invalidate)
        row.addWidget(self.numeric_label)
        row.addWidget(self.numeric)
        row.addWidget(self.keep_base)
        row.addStretch(1)
        root.addLayout(row)

        # 4. preview and conflicts
        self.step4 = plain_label()
        root.addWidget(self.step4)
        row = QHBoxLayout()
        self.preview_button = self._button("modBuilderPreview", self.preview, role="primary")
        row.addWidget(self.preview_button)
        row.addStretch(1)
        root.addLayout(row)
        self.summary = plain_label()
        self.summary.setObjectName("modBuilderSummary")
        root.addWidget(self.summary)
        self.conflicts = self._table("modBuilderConflicts", 4)
        root.addWidget(self.conflicts)
        self.files_label = plain_label()
        root.addWidget(self.files_label)
        self.files = self._table("modBuilderFiles", 4)
        root.addWidget(self.files)
        self.notes = ReadOnlyText()
        self.notes.setObjectName("modBuilderNotes")
        self.notes.setMaximumHeight(160)
        root.addWidget(self.notes)

        # 5. save and hand over
        self.step5 = plain_label()
        root.addWidget(self.step5)
        self.rights_note = plain_label()
        self.rights_note.setObjectName("modBuilderRightsNote")
        root.addWidget(self.rights_note)
        row = QHBoxLayout()
        self.save_button = self._button("modBuilderSave", self.save, role="primary")
        self.export_button = self._button("modBuilderExport", self.open_export)
        row.addWidget(self.save_button)
        self.resource_button = self._button("modBuilderResources", self.open_resources)
        row.addWidget(self.resource_button)
        row.addWidget(self.export_button)
        row.addStretch(1)
        root.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("modBuilderStatus")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self.status)
        self.edits = plain_label()
        self.edits.setObjectName("modBuilderEdits")
        root.addWidget(self.edits)
        root.addStretch(1)
        self.translate()
        self.hide()

    @staticmethod
    def _button(name, slot, role=None):
        button = ActionButton(role=role)
        button.setObjectName(name)
        button.clicked.connect(lambda *_: slot())
        return button

    @staticmethod
    def _table(name, columns):
        table = QTableWidget(0, columns)
        table.setObjectName(name)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().hide()
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        table.setMinimumHeight(200)
        return table

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.modbuild." + key)
        return text.format(**values) if values else text

    def translate(self):
        u = self.words
        for widget, key in ((self.intro, "intro"), (self.step1, "step1"), (self.step2, "step2"), (self.step3, "step3"),
                            (self.step4, "step4"), (self.step5, "step5"), (self.rights_note, "rights_note"),
                            (self.title_label, "title"), (self.mode_label, "mode"),
                            (self.game_label, "game"), (self.numeric_label, "numeric"), (self.files_label, "files")):
            widget.setText(u(key))
        for button, key in ((self.add_button, "add"), (self.folder_button, "add_folder"), (self.reload_button, "reload"),
                            (self.up_button, "up"), (self.down_button, "down"), (self.remove_button, "remove"),
                            (self.game_button, "browse"), (self.preview_button, "preview"), (self.save_button, "save"),
                            (self.export_button, "open_export"), (self.resource_button, "open_resources"),
                            (self.keep_base, "keep_base")):
            button.setText(u(key))
            button.setAccessibleName(button.text())
        self.title.setPlaceholderText(u("title_hint"))
        self.game.setPlaceholderText(u("game_hint"))
        for i, key in enumerate(MODES):
            self.mode.setItemText(i, u("mode_" + key))
        for i, key in enumerate(NUMERIC):
            self.numeric.setItemText(i, u("numeric_" + key))
        self.conflicts.setHorizontalHeaderLabels([u("col_file"), u("col_place"), u("col_original"), u("col_choice")])
        self.files.setHorizontalHeaderLabels([u("col_file"), u("col_feature"), u("col_how"), u("col_mods")])
        self.load_sources()
        self.render_mods()
        self.render_plan()
        self.render_message()
        self.render_edits()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render_message()

    def render_message(self):
        if self.message is None:
            self.status.clear()
            return
        key, values = self.message
        self.status.setText(self.words(key, reason=self.refusal(*values["refused"])) if "refused" in values else self.words(key, **values))

    def refusal(self, code, detail=""):
        text = self.words("refused_" + code) if code in REFUSALS else code
        return f"{text} ({detail})" if detail else text

    def feature_text(self, key):
        group, name = feature_group(key), feature_name(key)
        text = self.words("feature_" + group) if group in FEATURE_GROUPS else group
        return f"{text}: {name}" if name else text

    # ------------------------------------------------------------ routing
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE:
            self.load_sources()
            self.render_edits()  # back from the Resource Manager
        self.update_buttons()

    def open_params(self, route, params):
        """dd1://tools.mod_builder?mods=<id>.<id> fills the list, highest first (Mod Manager sends it).

        An id is a registered source id, or its first 8 or more characters when that is unique."""
        wanted = [x for x in (dict(params).get("mods") or "").lower().split(".") if x]
        if not wanted or self.job is not None:
            return False
        rows = [r for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]
        sources, lost = [], 0
        for text in wanted:
            found = [r for r in rows if len(text) >= 8 and str(r.ref.source_id).startswith(text)]
            if len(found) == 1:
                sources.append({"kind": "folder", "path": found[0].path})
            else:
                lost += 1
        if not sources:
            self.say("handed_none")
            return False
        have = [{k: v for k, v in m["source"].items() if k != "name"} for m in self.mods]
        if have and have != sources and not confirm(self, self.words("handed_title"), self.words("handed_replace", count=len(have))):
            return False
        self.start(lambda: self.service.inspect_all(sources), lambda rows: self.handed(rows, lost), "reading")
        return True

    def handed(self, rows, lost):
        """Start over with the mods another screen sent. A merge patch already holds the others' content."""
        self.mods, self.choices, self.plan = [], {}, None
        self.features.clear()
        patches = 0
        for row in rows:
            if row["info"] is None:
                lost += 1
            elif row["info"]["patch"]:
                patches += 1
            else:
                self.append(row["source"], row["info"])
        self.mode.setCurrentIndex(self.mode.findData("patch"))
        self.render_mods(0 if self.mods else -1)
        self.invalidate()
        self.render_plan()
        self.say("handed", count=len(self.mods), patches=patches, lost=lost)

    # ------------------------------------------------------------ inputs
    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        return tuple(panel.rows) if panel is not None else ()

    def load_sources(self):
        """Saved copies made in this program and registered mods. Reads the app's own list only."""
        current = self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        for row in self.service.saved_copies():
            self.source.addItem(self.words("source_saved", title=row["title"], saved_at=row["saved_at"][:16].replace("T", " ")),
                                {"kind": "saved", "id": row["id"]})
        for row in self.registered():
            if row.ref.source_type is SourceType.BASE_GAME:
                if not self.game.text().strip():
                    self.game.setText(row.path)
            else:
                self.source.addItem(self.words("source_registered", title=Path(row.path).name), {"kind": "folder", "path": row.path})
        if self.source.count() == 0:
            self.source.addItem(self.words("source_none"), None)
        self.source.setCurrentIndex(max(0, next((i for i in range(self.source.count())
                                                 if self.source.itemData(i) == current), 0)))
        self.source.blockSignals(False)
        self.update_buttons()

    def add_selected(self):
        source = self.source.currentData()
        if source is not None:
            self.add(source)

    def add_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.words("add_folder"))
        if path:
            self.add({"kind": "folder", "path": path})

    def add(self, source):
        if any({k: v for k, v in m["source"].items() if k != "name"} == source for m in self.mods):
            self.say("already_added")
            return
        self.start(lambda: self.service.inspect(source), lambda info: self.added(source, info), "reading")

    def append(self, source, info):
        """Add one mod to the list under a name no other mod there has."""
        names = {m["source"]["name"] for m in self.mods}
        name, n = info["name"], 2
        while name in names:
            name, n = f"{info['name']} ({n})", n + 1
        self.mods.append({"source": {**source, "name": name}, "info": info})
        return name

    def added(self, source, info):
        self.say("added", name=self.append(source, info), count=info["files"])
        self.render_mods(len(self.mods) - 1)
        self.invalidate()

    def move(self, step):
        at = self.list.currentRow()
        to = at + step
        if 0 <= at < len(self.mods) and 0 <= to < len(self.mods):
            self.mods[at], self.mods[to] = self.mods[to], self.mods[at]
            self.render_mods(to)
            self.invalidate()

    def remove(self):
        at = self.list.currentRow()
        if 0 <= at < len(self.mods):
            del self.mods[at]
            self.render_mods(min(at, len(self.mods) - 1))
            self.invalidate()

    def choose_game(self):
        path = QFileDialog.getExistingDirectory(self, self.game_label.text(), self.game.text())
        if path:
            self.game.setText(path)

    def render_mods(self, select=None):
        select = self.list.currentRow() if select is None else select
        off = self.excluded()
        self.list.clear()
        for i, mod in enumerate(self.mods, 1):
            item = QListWidgetItem(self.words("mod_row", index=i, name=mod["source"]["name"], count=mod["info"]["files"]))
            item.setToolTip(mod["source"].get("path", ""))
            self.list.addItem(item)
        self.list.setCurrentRow(select)
        self.features.blockSignals(True)
        self.features.clear()
        order = {g: i for i, g in enumerate(FEATURE_GROUPS)}
        for mod in self.mods:
            name = mod["source"]["name"]
            parent = QTreeWidgetItem([name])
            parent.setData(0, KEY, name)
            parent.setFlags(parent.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
            self.features.addTopLevelItem(parent)
            rows = sorted(mod["info"]["features"], key=lambda f: (order.get(feature_group(f["key"]), 99), f["key"]))
            for f in rows:
                child = QTreeWidgetItem([self.words("feature_row", name=self.feature_text(f["key"]), count=f["files"])])
                child.setData(0, KEY, f["key"])
                child.setFlags(child.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                child.setCheckState(0, Qt.CheckState.Unchecked if f["key"] in off.get(name, ()) else Qt.CheckState.Checked)
                parent.addChild(child)
            parent.setExpanded(len(rows) <= 12)
        self.features.blockSignals(False)
        self.update_buttons()

    def excluded(self):
        out = {}
        for i in range(self.features.topLevelItemCount()):
            parent = self.features.topLevelItem(i)
            off = [parent.child(k).data(0, KEY) for k in range(parent.childCount())
                   if parent.child(k).checkState(0) == Qt.CheckState.Unchecked]
            if off:
                out[parent.data(0, KEY)] = off
        return out

    def options(self):
        return {"game": self.game.text().strip() or None, "mode": self.mode.currentData(), "title": self.title.text().strip(),
                "keep_base": self.keep_base.isChecked(), "numeric": self.numeric.currentData(),
                "choices": dict(self.choices), "excluded": self.excluded()}

    def sources(self):
        return [dict(m["source"]) for m in self.mods]

    def invalidate(self, *_):
        """An input changed: the preview stays readable but can no longer be saved."""
        if self.plan is not None:
            self.plan = {**self.plan, "stale": True}
        self.saved_id = None
        self.render_summary()
        self.render_edits()
        self.update_buttons()

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        """Run one command off the UI thread; big mods take seconds to read and merge."""
        if self.job is not None:
            return
        self.say(busy)
        self.job = finish
        self.update_buttons()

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
            self.say("not_done", refused=(getattr(error, "reason", "unreadable"), getattr(error, "detail", str(error))))
        else:
            finish(result)
        self.update_buttons()

    def preview(self):
        sources, options = self.sources(), self.options()
        self.start(lambda: self.service.plan(sources, **options), self.previewed, "merging")

    def previewed(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.plan = answer["plan"]
        self.saved_id = None
        self.say("previewed")
        self.render_plan()

    def save(self):
        """approved_write: only from this button press, and only the result that is on screen."""
        if self.plan is None or self.plan.get("stale"):
            return
        sources, options, digest = self.sources(), self.options(), self.plan["digest"]
        self.start(lambda: self.service.save(sources, digest, **options), self.stored, "saving")

    def stored(self, answer):
        if answer["refused"]:
            if answer["refused"] == "changed_since_preview":
                self.invalidate()
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.saved_id = answer["workspace_id"]
        self.saved = self.service.copy_state(self.saved_id)
        self.say("saved", title=answer["title"], count=answer["files"])
        report_content(self.shell, saved=self.saved_id)
        self.load_sources()
        self.render_edits()

    def open_resources(self):
        """Last edit of the combined mod's resources; that screen saves into the same copy."""
        result = self.shell.open_address(f"dd1://{RESOURCE_ROUTE}?copy={self.saved_id}")
        if not result.supported:
            self.say("resources_pending")

    def render_edits(self):
        """What was changed in the saved copy since it was made here."""
        state = self.service.copy_state(self.saved_id, self.saved["digests"]) if self.saved_id and self.saved else None
        if self.saved_id is None:
            self.edits.clear()
        elif state is None:
            self.saved_id = None
            self.edits.setText(self.words("copy_gone"))
        elif state["changed"] or state["added"] or state["removed"]:
            names = [*state["changed"], *state["added"], *state["removed"]]
            self.edits.setText(self.words("copy_edited", changed=len(state["changed"]), added=len(state["added"]),
                                       removed=len(state["removed"])) + "\n" + "\n".join(names[:10]) +
                               ("\n" + self.words("more_lines", count=len(names) - 10) if len(names) > 10 else ""))
        else:
            self.edits.setText(self.words("copy_as_made"))

    def open_export(self):
        panel = getattr(self.shell, "export_panel", None)
        result = self.shell.open_address(f"dd1://{EXPORT_ROUTE}")
        if panel is not None and result.supported:
            panel.refresh()  # the copy was saved after that screen last read its list

    # ------------------------------------------------------------ result
    def render_plan(self):
        plan = self.plan or {}
        self.render_summary()
        self.render_conflicts(plan.get("conflicts", ()))
        rows = plan.get("files", ())
        self.files.setRowCount(min(len(rows), MAX_ROWS))
        for i, f in enumerate(rows[:MAX_ROWS]):
            for col, text in enumerate((f["path"], self.feature_text(f["feature"]), self.words("how_" + f["how"]), ", ".join(f["mods"]))):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                self.files.setItem(i, col, item)
        self.files.setColumnWidth(0, 340)
        self.files.setColumnWidth(1, 140)
        self.notes.setPlainText("\n".join(self.note_lines(plan)))

    def render_summary(self):
        p = self.plan
        if p is None:
            self.summary.setText(self.words("no_preview"))
            return
        lines = [self.words("summary", files=len(p["files"]), conflicts=len(p["conflicts"]), restored=len(p["restored"]),
                         aligned=len(p["aligned"]), size=f"{p['size'] / 1048576:.1f}")]
        if p.get("stale"):
            lines.append(self.words("stale"))
        elif not p["files"]:
            lines.append(self.words("nothing_patch" if p["mode"] == "patch" else "nothing_whole"))
        if not p["original_used"]:
            lines.append(self.words("no_original"))
        if p["blocked"]:
            lines.append(self.words("blocked", count=len(p["blocked"])))
        if p["too_large"]:
            lines.append(self.refusal("too_large"))
        if len(p["conflicts"]) > MAX_ROWS:
            lines.append(self.words("more_conflicts", shown=MAX_ROWS))
        self.summary.setText("\n".join(lines))

    def note_lines(self, plan):
        lines = [self.words("line_blocked", file=b["file"], reason=b["reason"]) for b in plan.get("blocked", ())]
        for n in plan.get("notes", ()):
            text = self.words("note_" + n["code"]) if n["code"] in NOTES else n["code"]
            who = n.get("mod") or ", ".join(n.get("mods", ()))
            lines.append(f"{n['file']}: {text}" + (f" ({who})" if who else "") +
                         (f": {short(' '.join(n['line'].split()), 160)}" if "line" in n else ""))
        lines += [self.words("line_restored", file=r["file"], place=r["place"], mods=", ".join(r["mods"])) for r in plan.get("restored", ())]
        lines += [self.words("line_aligned", file=a["file"], id=a["id"], mod=a["mod"]) for a in plan.get("aligned", ())]
        lines += [self.words("line_joined", file=j["file"], place=j["place"], result=j["result"]) for j in plan.get("joined", ())]
        if len(lines) > MAX_LINES:
            lines = [*lines[:MAX_LINES], self.words("more_lines", count=len(lines) - MAX_LINES)]
        return lines

    def render_conflicts(self, conflicts):
        conflicts = conflicts[:MAX_ROWS]
        self.conflicts.clearContents()
        self.conflicts.setRowCount(len(conflicts))
        for row, c in enumerate(conflicts):
            place = c["place"] or self.words("place_" + c["kind"])
            original = short(c["original"]) if c["kind"] == "value" and c["has_original"] else self.words("yes" if c["has_original"] else "none")
            for col, text in enumerate((c["file"], place, original)):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                self.conflicts.setItem(row, col, item)
            self.conflicts.setCellWidget(row, 3, self.choice_field(c))
        self.conflicts.setColumnWidth(0, 260)
        self.conflicts.setColumnWidth(1, 240)
        self.conflicts.setColumnWidth(2, 120)

    def choice_field(self, c):
        combo = SelectField()
        combo.setObjectName("modBuilderChoice")
        combo.setAccessibleName(f"{c['file']} {c['place']}")
        value = c["kind"] == "value"
        for o in c["options"]:
            text = f"{o['mod']}: " + (self.words("deleted") if o["removed"] else short(o["value"])) if value else o["mod"]
            combo.addItem(text, {"mod": o["mod"]})
        for key, number in c["numbers"].items():
            combo.addItem(f"{self.words('numeric_' + key)}: {number}", {"number": key})
        if c["has_original"]:
            combo.addItem(self.words("use_original"), {"original": True})
        current = {"mod": {"mod": c["picked"]}, "number": {"number": c["picked"]}, "original": {"original": True},
                   "value": {"value": c["result"]}}[c["picked_by"]]
        if value:
            if c["picked_by"] == "value":
                combo.addItem(self.words("own_value", value=short(c["result"])), current)
            combo.addItem(self.words("type_value"), CUSTOM)
        index = next((i for i in range(combo.count()) if combo.itemData(i) == current), 0)
        combo.setCurrentIndex(index)
        combo.activated.connect(lambda i, c=c, combo=combo, before=index: self.choose(c, combo, i, before))
        return combo

    def choose(self, c, combo, index, before):
        choice = combo.itemData(index)
        if choice == CUSTOM:
            current = c["result"] if isinstance(c["result"], str) else json.dumps(c["result"], ensure_ascii=False)
            text, ok = QInputDialog.getText(self, self.words("type_value"), f"{c['file']}\n{c['place']}", text=current or "")
            value = self.typed(c, text) if ok else None
            if value is None:
                combo.setCurrentIndex(before)
                if ok:
                    self.say("bad_value")
                return
            choice = {"value": value}
            combo.setItemText(index, self.words("own_value", value=short(value)))
        self.choices[c["id"]] = choice
        self.invalidate()

    @staticmethod
    def typed(c, text):
        """The typed text as the kind of value the file has there, or None."""
        if not text.strip():
            return None
        if not c["file"].lower().endswith(".json") or any(isinstance(o["value"], str) for o in c["options"]):
            return text.strip()
        try:
            value = json.loads(text)
        except ValueError:
            return None
        return value if any(type(value) is type(o["value"]) or isinstance(value, (int, float)) and isinstance(o["value"], (int, float))
                            and not isinstance(value, bool) for o in c["options"]) else None

    def update_buttons(self, *_):
        idle, at = self.job is None, self.list.currentRow()
        for w in (self.folder_button, self.reload_button, self.game_button, self.list, self.features, self.title, self.mode,
                  self.game, self.numeric, self.keep_base, self.conflicts):
            w.setEnabled(idle)
        self.add_button.setEnabled(idle and self.source.currentData() is not None)
        self.up_button.setEnabled(idle and at > 0)
        self.down_button.setEnabled(idle and 0 <= at < len(self.mods) - 1)
        self.remove_button.setEnabled(idle and at >= 0)
        self.preview_button.setEnabled(idle and bool(self.mods))  # one mod alone: missing original entries
        p = self.plan
        self.save_button.setEnabled(idle and p is not None and not p.get("stale") and bool(p["files"]) and not p["blocked"]
                                    and not p["too_large"] and self.saved_id is None)
        self.resource_button.setVisible(self.shell.state.service.resolve_menu(RESOURCE_ROUTE).supported)
        self.resource_button.setEnabled(idle and self.saved_id is not None)
        self.export_button.setEnabled(idle and self.saved_id is not None)


def create(shell, bridge):
    """Screen-module entry: the service stores results where the Export screen reads them."""
    from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
    from dd_viewer.modules import app_context
    return ModBuilderPanel(shell, ModBuilderService(app_context().workspace_saves()))

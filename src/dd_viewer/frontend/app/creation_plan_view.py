"""Plan tab of System & Overhaul Creation: pieces, links, checks and the combined mod."""
from copy import deepcopy

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QAbstractItemView, QGridLayout, QGroupBox, QHeaderView, QPlainTextEdit, QScrollArea, QTableWidget,
                               QTableWidgetItem,                               QVBoxLayout, QWidget)

from dd_viewer.frontend.app.creation_flow_view import FlowView
from dd_viewer.frontend.components import dialogs
from dd_viewer.frontend.components.primitives import ReadOnlyText
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.creation import (DOMAINS, INTENTS, LINK_KINDS, MAX_LINKS, MAX_PIECES, MAX_TEXT, PIECE_TYPES, PLAN_KINDS,
                                              PROGRESS, SUPPORT, TYPE_BY_ID, piece_address)

PIECE_COLUMNS = ("type", "name", "data_id", "intent", "progress", "support", "review", "output")
LINK_COLUMNS = ("link_from", "link_kind", "link_to", "condition")


class NoteField(QPlainTextEdit):
    def __init__(self, name, changed):
        super().__init__()
        self.setObjectName(name)
        self.setTabChangesFocus(True)
        self.setFixedHeight(64)
        self.textChanged.connect(changed)


def table(name, columns, height, picked):
    widget = QTableWidget(0, columns)
    widget.setObjectName(name)
    widget.setMinimumHeight(height)
    widget.verticalHeader().hide()
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    widget.itemSelectionChanged.connect(picked)
    return widget


class PlanView(QWidget):
    def __init__(self, panel):
        super().__init__()
        from dd_viewer.frontend.app.creation_panel import Form, local_time
        self.panel, self.service, self.words = panel, panel.service, panel.words
        self.local_time = local_time
        self.form = Form(panel.words)
        self.plan = self.service.new_plan()
        self.dirty = self.filling = False
        self.checked = self.preview = self.saved_id = None
        self.message = None                 # (key, values) of the status line
        self.outputs = []                   # what the output box offers
        root = QVBoxLayout(self)
        self._build_plan(self._box(root, "box_plan"))
        self._build_pieces(self._box(root, "box_pieces"))
        self._build_links(self._box(root, "box_links"))
        self._build_check(self._box(root, "box_check"))
        self._build_combine(self._box(root, "box_combine"))
        root.addStretch(1)

    # ------------------------------------------------------------ widgets
    def _box(self, root, key):
        box = QGroupBox()
        self.form.bind(box.setTitle, key)
        root.addWidget(box)
        return QVBoxLayout(box)

    def _grid(self, root, rows):
        grid = QGridLayout()
        for i, (key, widget) in enumerate(rows):
            grid.addWidget(self.form.label(key, False), i, 0)
            grid.addWidget(widget, i, 1)
        grid.setColumnStretch(1, 1)
        root.addLayout(grid)

    def _build_plan(self, box):
        f = self.form
        self.plans = f.select("plans", "creationPlans")
        self.open_button = f.button("open", "creationOpen", self.open_picked)
        self.revision = f.select("revision", "creationRevision", self.open_revision)
        f.row(box, self.plans, self.open_button, f.button("new", "creationNew", self.new), f.label("revision", False), self.revision, wide=self.plans)
        self.kind = f.select("kind", "creationKind", self.plan_edited, PLAN_KINDS, "k.")
        self.title = f.field("title", "creationTitle", self.plan_edited)
        self.target = f.field("target", "creationTarget", self.plan_edited)
        self.goal = NoteField("creationGoal", self.plan_edited)
        self.setting = NoteField("creationSetting", self.plan_edited)
        for key in ("goal", "setting"):
            f.bind(getattr(self, key).setAccessibleName, key)
        f.bind(self.target.setPlaceholderText, "target_hint")
        self._grid(box, [(k, getattr(self, k)) for k in ("title", "kind", "target", "goal", "setting")])
        self.save_button = f.button("save", "creationSave", self.save, "primary")
        f.row(box, self.save_button, f.button("copy", "creationCopy", self.copy_text))
        self.status = plain_label()
        self.status.setObjectName("creationStatus")
        box.addWidget(self.status)

    def _build_pieces(self, box):
        f = self.form
        box.addWidget(f.label("pieces_hint"))
        self.pieces = table("creationPieces", len(PIECE_COLUMNS), 210, self.piece_picked)
        f.bind(self.pieces.setAccessibleName, "box_pieces")
        box.addWidget(self.pieces)
        self.new_type = f.select("type", "creationNewType", None, tuple(t.type_id for t in PIECE_TYPES), "t.")
        self.add_button = f.button("add_piece", "creationAddPiece", self.add_piece, "primary")
        self.remove_button = f.button("remove_piece", "creationRemovePiece", self.remove_piece)
        self.up_button = f.button("up", "creationUp", lambda: self.move_piece(-1))
        self.down_button = f.button("down", "creationDown", lambda: self.move_piece(1))
        f.row(box, self.new_type, self.add_button, self.remove_button, self.up_button, self.down_button)
        self.editor = QWidget()
        inner = QVBoxLayout(self.editor)
        inner.setContentsMargins(0, 0, 0, 0)
        self.name = f.field("name", "creationName", self.piece_edited)
        self.data_id = f.field("data_id", "creationDataId", self.piece_edited)
        self.intent = f.select("intent", "creationIntent", self.piece_edited, INTENTS, "i.")
        self.progress = f.select("progress", "creationProgress", self.piece_edited, PROGRESS, "p.")
        self.support = f.select("support", "creationSupport", self.piece_edited, SUPPORT, "s.")
        self.note = NoteField("creationNote", self.piece_edited)
        f.bind(self.note.setAccessibleName, "note")
        self.output = f.select("output", "creationOutput", self.piece_edited)
        self._grid(inner, [(k, getattr(self, k)) for k in ("name", "data_id", "intent", "progress", "support", "output", "note")])
        self.screen_button = f.button("open_screen", "creationOpenScreen", self.open_screen)
        self.review_button = f.button("mark_reviewed", "creationReviewed", self.mark_reviewed)
        f.row(inner, self.screen_button, self.review_button)
        box.addWidget(self.editor)

    def _build_links(self, box):
        f = self.form
        box.addWidget(f.label("links_hint"))
        self.links = table("creationLinks", len(LINK_COLUMNS), 130, lambda: self.update_buttons())
        f.bind(self.links.setAccessibleName, "box_links")
        box.addWidget(self.links)
        self.link_from = f.select("link_from", "creationLinkFrom")
        self.link_kind = f.select("link_kind", "creationLinkKind", None, LINK_KINDS, "l.")
        self.link_to = f.select("link_to", "creationLinkTo")
        self.condition = f.field("condition", "creationCondition")
        f.bind(self.condition.setPlaceholderText, "condition_hint")
        f.row(box, self.link_from, self.link_kind, self.link_to, self.condition, wide=self.condition)
        self.add_link_button = f.button("add_link", "creationAddLink", self.add_link)
        self.remove_link_button = f.button("remove_link", "creationRemoveLink", self.remove_link)
        f.row(box, self.add_link_button, self.remove_link_button)
        self.flow_title = f.label("flow_hint")
        box.addWidget(self.flow_title)
        self.flow = FlowView()
        self.flow.picked.connect(self.pick_piece)
        self.flow_area = QScrollArea()
        self.flow_area.setWidget(self.flow)
        box.addWidget(self.flow_area)

    def _build_check(self, box):
        f = self.form
        f.row(box, f.button("check", "creationCheck", self.check, "primary"))
        self.report = ReadOnlyText()
        self.report.setObjectName("creationReport")
        self.report.setMinimumHeight(180)
        f.bind(self.report.setAccessibleName, "box_check")
        box.addWidget(self.report)

    def _build_combine(self, box):
        f = self.form
        box.addWidget(f.label("combine_hint"))
        self.preview_button = f.button("combine_preview", "creationCombine", self.combine)
        self.save_mod_button = f.button("combine_save", "creationCombineSave", self.save_combined, "primary")
        self.resources_button = f.button("to_resources", "creationToResources", lambda: self.panel.open_address(f"dd1://tools.resource_manager?copy={self.saved_id}"))
        self.export_button = f.button("to_export", "creationToExport", lambda: self.panel.open_address("dd1://data.export"))
        f.row(box, self.preview_button, self.save_mod_button, self.resources_button, self.export_button)
        self.combined = ReadOnlyText()
        self.combined.setObjectName("creationCombined")
        self.combined.setMinimumHeight(110)
        f.bind(self.combined.setAccessibleName, "box_combine")
        box.addWidget(self.combined)
        rights = plain_label()              # the same words as on the Mod Builder screen
        rights.setObjectName("creationRightsNote")
        f.bind(lambda _: rights.setText(self.panel.shell.ui("alpha.modbuild.rights_note")), "box_combine")
        box.addWidget(rights)

    # ------------------------------------------------------------ drawing
    def translate(self):
        self.form.translate()
        self.pieces.setHorizontalHeaderLabels([self.words(c) for c in PIECE_COLUMNS])
        self.links.setHorizontalHeaderLabels([self.words(c) for c in LINK_COLUMNS])
        self.refresh()

    def refresh(self):
        """Lists that other screens change: saved plans and the mods a piece can point to."""
        found = self.service.plans()
        self.plans.clear()
        for plan in found["plans"]:
            self.plans.addItem(f"{plan['title'].strip() or self.words('untitled')} · {self.words('k.' + plan['kind'])} · "
                               f"{self.local_time(plan['saved_at'])}", plan["id"])
        self._choose(self.plans, self.plan["id"])
        if found["unreadable"] and self.message is None:
            self.message = ("plans_unreadable", {"count": len(found["unreadable"])})
        self.outputs = self.panel.mods()
        self.render()

    @staticmethod
    def _choose(box, data):
        from dd_viewer.frontend.app.creation_panel import choose
        choose(box, data)

    def label_of(self, key):
        piece = next(p for p in self.plan["pieces"] if p["key"] == key)
        return piece["name"].strip() or piece["data_id"].strip() or self.words("t." + piece["type"])

    def output_text(self, output):
        if output is None:
            return self.words("output_none")
        return next((text for text, data in self.outputs if data == output), self.words("output_gone"))

    def render(self, piece=None, link=None):
        """Everything from self.plan. ``piece``/``link`` = row to select; None keeps the current one."""
        self.filling = True
        piece = self.pieces.currentRow() if piece is None else piece
        link = self.links.currentRow() if link is None else link
        self._choose(self.kind, self.plan["kind"])
        for key in ("title", "target"):
            if getattr(self, key).text() != self.plan[key]:
                getattr(self, key).setText(self.plan[key])
        for key in ("goal", "setting"):
            if getattr(self, key).toPlainText() != self.plan[key]:
                getattr(self, key).setPlainText(self.plan[key])
        self.revision.clear()
        for number in self.service.revisions(self.plan["id"]):
            self.revision.addItem(str(number), number)
        self._choose(self.revision, self.plan["revision"])
        self.pieces.setRowCount(len(self.plan["pieces"]))
        for i in range(len(self.plan["pieces"])):
            self._piece_row(i)
        self._select(self.pieces, piece)
        self.links.setRowCount(len(self.plan["links"]))
        for i, x in enumerate(self.plan["links"]):
            for c, text in enumerate((self.label_of(x["from"]), self.words("l." + x["kind"]), self.label_of(x["to"]), x["condition"])):
                self.links.setItem(i, c, QTableWidgetItem(text))
        self._select(self.links, link)
        self._fill_ends()
        self._fill_editor()
        self.filling = False
        self.render_status()
        self.render_report()
        self.render_combined()
        self.update_buttons()

    def draw_flow(self):
        layout, piece = self.service.flow_layout(self.plan), self.picked()
        for widget in (self.flow_title, self.flow_area):
            widget.setVisible(bool(layout["nodes"]))
        words = lambda x: x["condition"].strip() or ("" if x["kind"] == "next" else self.words("l." + x["kind"]))
        self.flow.show_flow(layout, {k: self.label_of(k) for k in layout["nodes"]}, words, piece["key"] if piece else None, self.words("flow_picture"))
        self.flow_area.setFixedHeight(min(420, self.flow.height()) + self.flow_area.horizontalScrollBar().sizeHint().height() + 2 * self.flow_area.frameWidth())

    def pick_piece(self, key):
        self.pieces.selectRow(next(i for i, p in enumerate(self.plan["pieces"]) if p["key"] == key))

    @staticmethod
    def _select(widget, row):
        if widget.rowCount():
            widget.selectRow(max(0, min(row, widget.rowCount() - 1)))

    def _piece_row(self, i):
        p = self.plan["pieces"][i]
        texts = (self.words("t." + p["type"]), p["name"], p["data_id"], self.words("i." + p["intent"]), self.words("p." + p["progress"]),
                 self.words("s." + p["support"]), self.words("r." + self.service.review_state(self.plan, p)), self.output_text(p["output"]))
        for c, text in enumerate(texts):
            item = QTableWidgetItem(text)
            item.setToolTip(text)
            self.pieces.setItem(i, c, item)

    def _fill_ends(self):
        for box in (self.link_from, self.link_to):
            current = box.currentData()
            box.clear()
            for p in self.plan["pieces"]:
                box.addItem(f"{self.words('t.' + p['type'])} · {self.label_of(p['key'])}", p["key"])
            self._choose(box, current)

    def picked(self):
        row = self.pieces.currentRow()
        return self.plan["pieces"][row] if 0 <= row < len(self.plan["pieces"]) else None

    def _fill_editor(self):
        piece = self.picked()
        self.editor.setVisible(piece is not None)
        if piece is None:
            return
        for key in ("name", "data_id"):
            if getattr(self, key).text() != piece[key]:
                getattr(self, key).setText(piece[key])
        if self.note.toPlainText() != piece["note"]:
            self.note.setPlainText(piece["note"])
        for key in ("intent", "progress", "support"):
            self._choose(getattr(self, key), piece[key])
        self.output.clear()
        self.output.addItem(self.words("output_none"), None)
        for text, data in self.outputs:
            self.output.addItem(text, data)
        if piece["output"] is not None and piece["output"] not in [d for _, d in self.outputs]:
            self.output.addItem(self.words("output_gone"), piece["output"])  # kept until the user picks another
        self._choose(self.output, piece["output"])

    def render_status(self):
        parts = []
        if self.message:
            key, values = self.message
            parts.append(self.panel.refusal(values) if key == "refused" else self.words(key, **values))
        if self.dirty:
            parts.append(self.words("not_saved_yet"))
        self.status.setText(" ".join(parts))

    def finding_text(self, f):
        names = ", ".join(self.label_of(k) for k in f["pieces"][:8]) + (" …" if len(f["pieces"]) > 8 else "")
        return f"[{self.words('level_' + f['level'])}] {self.words('f.' + f['code'])}" + (f" · {names}" if names else "") + \
            (f" ({f['detail']})" if f["detail"] else "")

    def render_report(self):
        if self.checked is None:
            self.report.setPlainText(self.words("check_first"))
            return
        n = self.checked["counts"]
        lines = [self.words("counts", **{k: n[k] for k in ("active", "made", "output", "reviewed", "excluded")}),
                 self.words("domains", text=", ".join(f"{self.words('d.' + d)} {n['domains'][d]}" for d in DOMAINS)), self.words("game_unchecked"), ""]
        found = sorted(self.checked["findings"], key=lambda f: ("error", "warning", "info").index(f["level"]))
        self.report.setPlainText("\n".join([*lines, *(self.finding_text(f) for f in found)]))

    def render_combined(self):
        if self.preview is None:
            self.combined.setPlainText("")
            return
        if self.preview["refused"]:
            self.combined.setPlainText(self.panel.refusal(self.preview))
            return
        plan = self.preview["plan"]
        lines = [self.words("combined", title=plan["title"], mods=", ".join(map(str, plan["mods"])), files=len(plan["files"]), size=f"{plan['size'] / 1048576:.1f}")]
        if plan["conflicts"]:
            lines.append(self.words("combined_conflicts", count=len(plan["conflicts"])))
        lines += [self.words("combined_blocked", path=b["file"]) for b in plan["blocked"][:10]]
        if plan["too_large"]:
            lines.append(self.panel.refusal({"refused": "too_large"}))
        if self.saved_id:
            lines.append(self.words("combined_saved"))
        self.combined.setPlainText("\n".join(lines))

    def update_buttons(self):
        self.draw_flow()
        idle, piece = self.panel.job is None, self.picked()
        self.setEnabled(idle)               # the plan must not change under a running command
        row = self.pieces.currentRow()
        self.open_button.setEnabled(self.plans.count() > 0)
        self.add_button.setEnabled(len(self.plan["pieces"]) < MAX_PIECES)
        self.remove_button.setEnabled(piece is not None)
        self.up_button.setEnabled(piece is not None and row > 0)
        self.down_button.setEnabled(piece is not None and row < len(self.plan["pieces"]) - 1)
        self.screen_button.setEnabled(piece is not None and piece_address(piece) is not None)
        self.add_link_button.setEnabled(bool(self.plan["pieces"]) and len(self.plan["links"]) < MAX_LINKS)
        self.remove_link_button.setEnabled(0 <= self.links.currentRow() < len(self.plan["links"]))
        self.preview_button.setEnabled(any(p["output"] is not None and p["progress"] != "excluded" for p in self.plan["pieces"]))
        made = self.preview["plan"] if self.preview else None
        self.save_mod_button.setEnabled(made is not None and not made["blocked"] and not made["too_large"] and self.saved_id is None)
        for button in (self.resources_button, self.export_button):
            button.setEnabled(self.saved_id is not None)

    # ------------------------------------------------------------ editing
    def stale(self):
        """The plan or the data under it changed: the last check and preview no longer count."""
        self.checked = self.preview = self.saved_id = None
        self.render_report()
        self.render_combined()
        self.update_buttons()

    def changed(self):
        self.dirty, self.message = True, None
        self.render_status()
        self.stale()
        self.panel.ai_view.plan_changed()

    def plan_edited(self, *_):
        if self.filling:
            return
        before = {k: self.plan[k] for k in ("title", "target", "goal", "setting", "kind")}
        self.plan.update(title=self.title.text(), target=self.target.text(), goal=self.goal.toPlainText()[:MAX_TEXT],
                         setting=self.setting.toPlainText()[:MAX_TEXT], kind=self.kind.currentData())
        if any(self.plan[k] != v for k, v in before.items()):
            self.changed()
            self._review_cells()

    def _review_cells(self):
        for i in range(len(self.plan["pieces"])):
            self._piece_row(i)

    def piece_picked(self):
        if not self.filling:
            self.filling = True
            self._fill_editor()
            self.filling = False
            self.update_buttons()

    def piece_edited(self, *_):
        piece = self.picked()
        if self.filling or piece is None:
            return
        before = dict(piece)
        piece.update(name=self.name.text(), data_id=self.data_id.text(), note=self.note.toPlainText()[:MAX_TEXT], intent=self.intent.currentData(),
                     progress=self.progress.currentData(), support=self.support.currentData(), output=self.output.currentData())
        if piece == before:
            return
        self.changed()
        self.filling = True
        self._review_cells()
        self._fill_ends()
        for i, x in enumerate(self.plan["links"]):
            for c, end in ((0, "from"), (2, "to")):
                self.links.item(i, c).setText(self.label_of(x[end]))
        self.filling = False

    def add_piece(self):
        self.plan["pieces"].append(self.service.new_piece(self.new_type.currentData()))
        self.changed()
        self.render(piece=len(self.plan["pieces"]) - 1)
        self.name.setFocus()

    def add_pieces(self, pieces):
        """Pieces from another tab, with the saved mod that holds them."""
        self.outputs = self.panel.mods()
        self.plan["pieces"] += pieces
        self.changed()
        self.render(piece=len(self.plan["pieces"]) - 1)

    def take(self, plan):
        """The same plan with accepted AI candidates in it. It stays unsaved until the person saves."""
        self.plan = plan
        self.changed()
        self.render(piece=len(self.plan["pieces"]) - 1)

    def remove_piece(self):
        piece = self.picked()
        self.plan["pieces"].remove(piece)
        self.plan["links"] = [x for x in self.plan["links"] if piece["key"] not in (x["from"], x["to"])]
        self.changed()
        self.render()

    def move_piece(self, step):
        row, pieces = self.pieces.currentRow(), self.plan["pieces"]
        pieces[row], pieces[row + step] = pieces[row + step], pieces[row]
        self.changed()
        self.render(piece=row + step)

    def mark_reviewed(self):
        piece = self.picked()
        piece["reviewed"] = self.service.review_mark(self.plan, piece["key"])
        self.changed()
        self.render()

    def open_screen(self):
        if not self.panel.open_address(piece_address(self.picked())):
            self.message = ("screen_missing", {})
            self.render_status()

    def add_link(self):
        link = {"from": self.link_from.currentData(), "to": self.link_to.currentData(), "kind": self.link_kind.currentData(),
                "condition": self.condition.text()}
        if any({**x, "condition": ""} == {**link, "condition": ""} and x["condition"].strip() == link["condition"].strip() for x in self.plan["links"]):
            self.message = ("link_exists", {})
            self.render_status()
            return
        self.plan["links"].append(link)
        self.condition.clear()
        self.changed()
        self.render(link=len(self.plan["links"]) - 1)

    def remove_link(self):
        del self.plan["links"][self.links.currentRow()]
        self.changed()
        self.render()

    # ------------------------------------------------------------ plans
    def leave(self):
        return not self.dirty or dialogs.confirm(self, self.words("unsaved_title"), self.words("unsaved"))

    def show_plan(self, plan):
        self.plan, self.dirty, self.message = plan, False, None
        self.checked = self.preview = self.saved_id = None
        self.refresh()
        self.panel.ai_view.plan_changed(opened=True)

    def new(self):
        if self.leave():
            self.show_plan(self.service.new_plan(self.kind.currentData()))

    def open_picked(self):
        return self.open_plan(self.plans.currentData())

    def open_plan(self, plan_id, revision=None):
        if not self.leave():
            return False
        plan = self.service.get_plan(plan_id, revision)
        if plan is None:
            self.message = ("plan_missing", {})
            self.render_status()
            return False
        self.show_plan(plan)
        return True

    def open_revision(self, *_):
        """An older state is shown as a change of the latest one: saving it adds a revision, nothing is lost."""
        number, latest = self.revision.currentData(), self.revision.itemData(0)
        if number is None or not self.leave():
            self._choose(self.revision, self.plan["revision"])
            return
        plan = self.service.get_plan(self.plan["id"], number)
        if plan is None:
            self.message = ("plan_missing", {})
            self.render_status()
            return
        self.show_plan({**plan, "revision": latest})
        if number != latest:
            self.dirty, self.message = True, ("revision_opened", {"number": number})
            self.render_status()

    def save(self):
        answer = self.service.save_plan(self.plan)
        if answer["refused"]:
            self.message = ("refused", answer)
            self.render_status()
            return False
        self.plan, self.dirty = answer["plan"], False
        self.message = ("saved" if self.service.storage.persistent else "saved_session", {"number": self.plan["revision"]})
        self.refresh()
        return True

    def copy_text(self):
        QGuiApplication.clipboard().setText(self.service.brief(self.plan, self.words))
        self.message = ("copied", {})
        self.render_status()

    # ------------------------------------------------------------ checks and the combined mod
    def check(self):
        self.outputs = self.panel.mods()
        self.checked = self.service.check(self.plan, self.panel.known, self.panel.places)
        self.render_report()

    def combine(self):
        plan, game, known = deepcopy(self.plan), self.panel.game(), self.panel.known
        self.preview = self.saved_id = None
        self.check()
        self.panel.start(lambda: self.service.combine(plan, game=game, known=known), self.combined_ready)

    def combined_ready(self, answer):
        self.preview = answer
        self.render_combined()

    def save_combined(self):
        """approved_write into the app's own saved copies, only from this button and only the previewed result."""
        plan, game, known, digest = deepcopy(self.plan), self.panel.game(), self.panel.known, self.preview["plan"]["digest"]
        self.panel.start(lambda: self.service.save_combined(plan, digest, game=game, known=known), self.combined_saved)

    def combined_saved(self, answer):
        if answer["refused"]:
            self.preview = answer
        else:
            self.saved_id = answer["workspace_id"]
        self.outputs = self.panel.mods()
        self.render()

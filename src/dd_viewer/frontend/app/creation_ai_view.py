"""AI tab of System & Overhaul Creation: write a request, paste the answer, decide on each candidate.

The program sends nothing. The person copies the text shown here, or opens the request so that a
connected program may read it.
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QGridLayout, QGroupBox, QHeaderView, QListWidget, QListWidgetItem, QPlainTextEdit, QTableWidgetItem, QVBoxLayout, QWidget

from dd_viewer.frontend.app.creation_plan_view import NoteField, table
from dd_viewer.frontend.components.primitives import ChoiceField, ReadOnlyText
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.creation import AI_KINDS, RECIPE_BY_ID

COLUMNS = ("ai.what", "ai.content", "ai.decision", "ai.found")
MAX_SHOWN = 400


class AiView(QWidget):
    def __init__(self, panel):
        super().__init__()
        from dd_viewer.frontend.app.creation_panel import Form, local_time
        self.panel, self.service, self.words = panel, panel.service, panel.words
        self.form = f = Form(panel.words)
        self.local_time = local_time
        self.request = None                 # the request on screen, as last saved
        self.reviewed = {"items": [], "missing": []}
        self.message = None
        root = QVBoxLayout(self)
        root.addWidget(f.label("ai.intro"))
        box = self._box(root, "ai.box_request")
        self.kind = f.select("ai.kind", "creationAiKind", lambda *_: self.render(), AI_KINDS, "ai.kind.")
        self.recipe = f.select("recipe", "creationAiRecipe", None, tuple(RECIPE_BY_ID), "recipe.")
        f.row(box, self.kind, self.recipe)
        box.addWidget(f.label("ai.targets_hint"))
        self.targets = QListWidget()
        self.targets.setObjectName("creationAiTargets")
        self.targets.setFixedHeight(130)
        f.bind(self.targets.setAccessibleName, "ai.targets")
        box.addWidget(self.targets)
        self.instruction, self.terms = NoteField("creationAiInstruction", lambda: None), NoteField("creationAiTerms", lambda: None)
        grid = QGridLayout()
        for i, (key, widget) in enumerate((("ai.instruction", self.instruction), ("ai.terms", self.terms))):
            f.bind(widget.setAccessibleName, key)
            grid.addWidget(f.label(key, False), i, 0)
            grid.addWidget(widget, i, 1)
        f.bind(self.terms.setPlaceholderText, "ai.terms_hint")
        grid.setColumnStretch(1, 1)
        box.addLayout(grid)
        self.make_button = f.button("ai.make", "creationAiMake", self.make, "primary")
        f.row(box, self.make_button)
        box = self._box(root, "ai.box_send")
        self.requests = f.select("ai.requests", "creationAiRequests", lambda *_: self.show_request(self.requests.currentData()))
        f.row(box, self.requests, wide=self.requests)
        self.text = ReadOnlyText()
        self.text.setObjectName("creationAiText")
        self.text.setMinimumHeight(170)
        f.bind(self.text.setAccessibleName, "ai.box_send")
        box.addWidget(self.text)
        self.copy_button = f.button("ai.copy", "creationAiCopy", self.copy)
        self.open_box = ChoiceField()
        self.open_box.setObjectName("creationAiOpen")
        f.bind(self.open_box.setText, "ai.open")
        self.open_box.clicked.connect(self.set_open)
        f.row(box, self.copy_button, self.open_box)
        box = self._box(root, "ai.box_reply")
        self.reply = QPlainTextEdit()
        self.reply.setObjectName("creationAiReply")
        self.reply.setTabChangesFocus(True)
        self.reply.setFixedHeight(110)
        f.bind(self.reply.setAccessibleName, "ai.box_reply")
        f.bind(self.reply.setPlaceholderText, "ai.reply_hint")
        box.addWidget(self.reply)
        self.read_button = f.button("ai.read", "creationAiRead", self.read, "primary")
        f.row(box, self.read_button)
        self.status = plain_label()
        self.status.setObjectName("creationAiStatus")
        box.addWidget(self.status)
        box = self._box(root, "ai.box_choose")
        self.items = table("creationAiItems", len(COLUMNS), 190, self.show_item)
        self.items.setWordWrap(False)
        self.items.horizontalHeader().setStretchLastSection(False)
        for column, mode in enumerate(("ResizeToContents", "Stretch", "ResizeToContents", "ResizeToContents")):
            self.items.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode[mode])
        f.bind(self.items.setAccessibleName, "ai.box_choose")
        box.addWidget(self.items)
        self.detail = ReadOnlyText()
        self.detail.setObjectName("creationAiDetail")
        self.detail.setMinimumHeight(110)
        f.bind(self.detail.setAccessibleName, "ai.content")
        box.addWidget(self.detail)
        self.decisions = {d: f.button("ai.do." + d, "creationAi_" + d, lambda d=d: self.decide(d)) for d in ("accepted", "rejected", "held")}
        self.apply_button = f.button("ai.apply", "creationAiApply", self.apply, "primary")
        f.row(box, *self.decisions.values(), self.apply_button)
        root.addStretch(1)

    def _box(self, root, key):
        box = QGroupBox()
        self.form.bind(box.setTitle, key)
        root.addWidget(box)
        return QVBoxLayout(box)

    # ------------------------------------------------------------ drawing
    @property
    def plan(self):
        return self.panel.plan_view.plan

    def translate(self):
        self.form.translate()
        self.items.setHorizontalHeaderLabels([self.words(c) for c in COLUMNS])
        self.plan_changed()

    def plan_changed(self, opened=False):
        """The plan tab changed: the piece list follows, ticks stay. ``opened`` = another plan is shown."""
        if self.request is not None and self.request["plan_id"] != self.plan["id"]:
            self.request = None
        ticked = set() if opened else set(self.ticked())
        self.targets.clear()
        for p in self.plan["pieces"]:
            item = QListWidgetItem(f"{self.words('t.' + p['type'])} · {self.panel.plan_view.label_of(p['key'])}")
            item.setData(Qt.ItemDataRole.UserRole, p["key"])
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable)
            item.setCheckState(Qt.CheckState.Checked if p["key"] in ticked else Qt.CheckState.Unchecked)
            self.targets.addItem(item)
        if opened or self.requests.count() == 0:
            self.list_requests()
        self.render()

    def ticked(self):
        rows = [self.targets.item(i) for i in range(self.targets.count())]
        return [r.data(Qt.ItemDataRole.UserRole) for r in rows if r.checkState() == Qt.CheckState.Checked]

    def list_requests(self):
        found = self.service.ai_requests(self.plan["id"])
        self.requests.clear()
        for r in found:
            self.requests.addItem(f"{self.words('ai.kind.' + r['kind'])} · {self.local_time(r['saved_at'])} · {self.words('ai.replies', count=len(r['replies']))}", r["id"])
        if self.request is None and found:
            self.request = found[0]
        if self.request is not None:
            self.requests.setCurrentIndex(max(0, self.requests.findData(self.request["id"])))

    def candidates(self):
        return self.request["replies"][-1]["items"] if self.request is not None and self.request["replies"] else []

    def content(self, c):
        d = c["data"]
        named = lambda key: self.words("ai.candidate", number=int(key[1:]) + 1) if key.startswith("#") else \
            self.panel.plan_view.label_of(key) if any(p["key"] == key for p in self.plan["pieces"]) else "?"
        if c["kind"] == "piece":
            return f"{self.words('t.' + d['type'])} · {d['name']} · {d['note']}"
        if c["kind"] == "link":
            return f"{named(d['from'])} → {self.words('l.' + d['relation'])} → {named(d['to'])}"
        if c["kind"] == "system":
            return f"{self.words('recipe.' + d['recipe'])} · {self.words('ai.rows', count=len(d['rows']))}"
        return f"{named(d['target'])} · {d.get('text') or d.get('note') or d.get('name')}"

    def render(self):
        self.recipe.setVisible(self.kind.currentData() == "system")
        request, items = self.request, self.candidates()
        self.text.setPlainText(request["text"] if request else "")
        self.open_box.setChecked(bool(request and request["open"]))
        self.reviewed = self.service.review_reply(request, self.plan, self.panel.known, self.panel.samples) if request else {"items": [], "missing": []}
        row = self.items.currentRow()
        self.items.setRowCount(len(items))
        for i, c in enumerate(items):
            worst = [f for f in self.reviewed["items"][i] if f["level"] != "info"]
            decision = "applied" if c["applied"] else c["decision"]
            texts = (self.words("ai.item." + c["kind"]), self.content(c)[:MAX_SHOWN], self.words("ai.state." + decision),
                     self.words("ai.found_count", count=len(worst)) if worst else "")
            for col, value in enumerate(texts):
                self.items.setItem(i, col, QTableWidgetItem(value))
        if items:
            self.items.selectRow(max(0, min(row, len(items) - 1)))
        self.show_item()
        key, values = self.message or (None, {})
        parts = [] if key is None else [self.panel.refusal(values) if key == "refused" else self.words(key, **values)]
        if request is not None and request["replies"]:
            if request["replies"][-1]["dropped"]:
                parts.append(self.words("ai.dropped", items=", ".join(request["replies"][-1]["dropped"][:8])))
            if self.reviewed["missing"]:
                gone = [k for k in self.reviewed["missing"] if any(p["key"] == k for p in self.plan["pieces"])]
                parts.append(self.words("ai.missing", names=", ".join(map(self.panel.plan_view.label_of, gone))))
        self.status.setText(" ".join(parts))
        for w in (self.copy_button, self.open_box, self.read_button):
            w.setEnabled(request is not None)
        self.apply_button.setEnabled(any(c["decision"] == "accepted" and not c["applied"] for c in items))

    def blocked(self):
        return [i for i, found in enumerate(self.reviewed["items"]) if any(f["level"] == "error" for f in found)]

    def show_item(self):
        items, at = self.candidates(), self.items.currentRow()
        there = 0 <= at < len(items) and at < len(self.reviewed["items"])
        for decision, button in self.decisions.items():
            button.setEnabled(there and not items[at]["applied"] and (decision != "accepted" or at not in self.blocked()))
        if not there:
            self.detail.clear()
            return
        c, lines = items[at], []
        for f in self.reviewed["items"][at]:
            text = self.words("ai.f." + f["code"]) if self.words("ai.f." + f["code"]) != "alpha.creation.ai.f." + f["code"] else self.words("b." + f["code"]) if f["code"] else ""
            lines.append(f"[{self.words('level_' + f['level'])}] {text}" + (f" ({f['detail']})" if f["detail"] and text else f["detail"]))
        if c["kind"] == "system":
            spec = RECIPE_BY_ID[c["data"]["recipe"]]
            lines += [f"{self.words('c.' + x.key)}: {c['data']['values'][x.key]}" for x in spec.fields if x.key in c["data"]["values"]]
            lines += [f"{n}. " + ", ".join(f"{self.words('c.' + x.key)} {r[x.key]}" for x in spec.columns if x.key in r) for n, r in enumerate(c["data"]["rows"], 1)]
        else:
            lines.append(self.content(c))
            lines += [f"{k}: {v}" for k, v in c["data"].items() if v and k in ("data_id", "condition", "speaker", "language", "situation")]
        self.detail.setPlainText("\n".join(lines))

    # ------------------------------------------------------------ commands
    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def _save(self, request):
        answer = self.service.save_request(request)
        if answer["refused"]:
            self.message = ("refused", answer)
            self.render()
            return False
        self.request = answer["plan"]
        self.list_requests()
        return True

    def make(self):
        kind, targets = self.kind.currentData(), self.ticked()
        if kind in ("fill", "lines", "review") and not targets:
            self.say("ai.need_targets")
            return
        if self.plan["revision"] == 0:
            self.say("ai.save_plan_first")          # an answer must find its plan again another day
            return
        request = self.service.new_request(self.plan, kind, targets, self.instruction.toPlainText(), self.terms.toPlainText(), self.words,
                                           self.recipe.currentData(), self.panel.samples)
        if self._save(request):
            self.say("ai.made")

    def show_request(self, request_id):
        self.request = next((r for r in self.service.ai_requests(self.plan["id"]) if r["id"] == request_id), None)
        self.say()

    def copy(self):
        QGuiApplication.clipboard().setText(self.request["text"])
        self.say("ai.copied")

    def set_open(self, on):
        if self._save({**self.request, "open": bool(on)}):
            self.say("ai.opened" if on else "ai.closed")

    def read(self):
        answer = self.service.read_reply(self.request, self.reply.toPlainText())
        if answer["refused"]:
            self.say("refused", **answer)
        elif self._save(answer["request"]):
            self.reply.clear()
            self.say("ai.read_done", count=len(self.candidates()))

    def decide(self, decision):
        at = self.items.currentRow()
        if self._save(self.service.decide(self.request, at, decision)):
            self.items.selectRow(min(at + 1, self.items.rowCount() - 1))
            self.say()

    def apply(self):
        """Accepted candidates go into the plan on screen; the person still saves the plan."""
        done = self.service.apply_accepted(self.request, self.plan, self.blocked())
        if not self._save(done["request"]):
            return
        if done["plan"] != self.plan:
            self.panel.plan_view.take(done["plan"])
        for system in done["systems"][:1]:
            self.panel.system_view.open_form(system["recipe"], system["values"], system["rows"])
        self.say("ai.applied_system" if done["systems"] else "ai.applied", count=done["count"])

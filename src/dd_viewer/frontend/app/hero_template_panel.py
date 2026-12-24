"""New hero wizard in Hero Settings (REQ-HERO-SETTING-001 SET-02, dd1://hero.settings?new=hero).

Hero Settings creates and checks the new hero; combining several mods is the Mod Builder's
job and final output is Export's (SET-01). Until the Workspace hand-off exists, "Make" writes
the starting package into a new empty folder (assumed basic export path).

Screen only: every action calls the hero template commands
(mod.hero_template.catalog / plan / check / write). The game folder and mod folders are
only read. "Make" is the approved_write step: it runs only when the user presses the
button here, writes into a new empty folder outside the game, Workshop and app folders,
and never overwrites a file.
"""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.components.primitives import (
    ActionButton,
    ChoiceField,
    ReadOnlyText,
    SelectField,
    TextField,
)
from dd_viewer.frontend.components.primitives import label as plain_label, leave_layout
from dd_viewer.shared.models.hero_template import (
    BASE_HERO_IDS,
    CATALOG,
    COMPONENTS,
    REQUIRED_KEYS,
)

ROUTE = "hero.settings"


class HeroTemplatePanel(QWidget):
    def __init__(self, shell, service):
        super().__init__()
        self.shell, self.service = shell, service
        self.setObjectName("heroTemplatePanel")
        self.last_plan = None
        self.last_output = None
        self.tabs = None
        root = QVBoxLayout(self)  # the shell page already scrolls
        root.setContentsMargins(0, 0, 0, 0)

        self.title = plain_label()
        self.title.setObjectName("heroTemplateTitle")
        root.addWidget(self.title)
        self.intro = plain_label()
        root.addWidget(self.intro)

        # 1. basic info
        self.step1 = plain_label()
        root.addWidget(self.step1)
        row = QHBoxLayout()
        self.id_label = plain_label(wrap=False)
        self.hero_id = TextField()
        self.hero_id.setObjectName("heroTemplateId")
        self.hero_id.setMaxLength(32)
        self.name_label = plain_label(wrap=False)
        self.display_name = TextField()
        self.display_name.setObjectName("heroTemplateName")
        self.mod_label = plain_label(wrap=False)
        self.mod_title = TextField()
        self.mod_title.setObjectName("heroTemplateTitleField")
        for w in (self.id_label, self.hero_id, self.name_label, self.display_name, self.mod_label, self.mod_title):
            row.addWidget(w)
        root.addLayout(row)
        self.id_status = plain_label()
        self.id_status.setObjectName("heroTemplateIdStatus")
        root.addWidget(self.id_status)
        self.hero_id.textChanged.connect(self.id_changed)

        # 2. starting point
        self.step2 = plain_label()
        root.addWidget(self.step2)
        row = QHBoxLayout()
        self.base_label = plain_label(wrap=False)
        self.base = SelectField()
        self.base.setObjectName("heroTemplateBase")
        self.base.addItem("", None)
        for hero in sorted(BASE_HERO_IDS):
            self.base.addItem(hero, hero)
        self.base.currentIndexChanged.connect(self.invalidate)
        row.addWidget(self.base_label)
        row.addWidget(self.base, 1)
        root.addLayout(row)
        row = QHBoxLayout()
        self.game_label = plain_label(wrap=False)
        self.game = TextField()
        self.game.setObjectName("heroTemplateGame")
        self.game.textChanged.connect(self.invalidate)
        self.game_choose = ActionButton()
        self.game_choose.setObjectName("heroTemplateGameChoose")
        self.game_choose.clicked.connect(self.choose_game)
        row.addWidget(self.game_label)
        row.addWidget(self.game, 1)
        row.addWidget(self.game_choose)
        root.addLayout(row)
        self.borrow = ChoiceField()
        self.borrow.setObjectName("heroTemplateBorrow")
        self.borrow.toggled.connect(self.invalidate)
        root.addWidget(self.borrow)

        # 3. components
        self.step3 = plain_label()
        root.addWidget(self.step3)
        self.components = QListWidget()
        self.components.setObjectName("heroTemplateComponents")
        self.components.setMinimumHeight(220)
        defaults = set(REQUIRED_KEYS) | {"skins", "fx", "mode_upgrades"}
        for comp in CATALOG:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, comp.key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if comp.key in defaults else Qt.CheckState.Unchecked)
            item.setToolTip(comp.purpose)
            self.components.addItem(item)
        self.components.itemChanged.connect(self.invalidate)
        root.addWidget(self.components)

        # 4. preview
        row = QHBoxLayout()
        self.preview_button = ActionButton()
        self.preview_button.setObjectName("heroTemplatePreview")
        self.preview_button.clicked.connect(self.preview)
        row.addWidget(self.preview_button)
        row.addStretch(1)
        root.addLayout(row)
        self.findings = ReadOnlyText()
        self.findings.setObjectName("heroTemplateFindings")
        self.findings.setMaximumHeight(140)
        root.addWidget(self.findings)
        self.files = QTableWidget(0, 3)
        self.files.setObjectName("heroTemplateFiles")
        self.files.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.files.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.files.horizontalHeader().setStretchLastSection(True)
        self.files.setMinimumHeight(200)
        root.addWidget(self.files)

        # 5. make
        self.step5 = plain_label()
        root.addWidget(self.step5)
        row = QHBoxLayout()
        self.out_label = plain_label(wrap=False)
        self.output = TextField()
        self.output.setObjectName("heroTemplateOutput")
        self.output.textChanged.connect(self.update_buttons)
        self.out_choose = ActionButton()
        self.out_choose.setObjectName("heroTemplateOutputChoose")
        self.out_choose.clicked.connect(self.choose_output)
        row.addWidget(self.out_label)
        row.addWidget(self.output, 1)
        row.addWidget(self.out_choose)
        root.addLayout(row)
        row = QHBoxLayout()
        self.make_button = ActionButton(role="primary")
        self.make_button.setObjectName("heroTemplateMake")
        self.make_button.clicked.connect(self.make)
        self.check_button = ActionButton()
        self.check_button.setObjectName("heroTemplateCheck")
        self.check_button.clicked.connect(self.check_folder)
        row.addWidget(self.make_button)
        row.addWidget(self.check_button)
        row.addStretch(1)
        root.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("heroTemplateStatus")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self.status)
        root.addStretch(1)
        self.translate()
        self.hide()

    # ------------------------------------------------------------ text
    def ui(self, key, **values):
        text = self.shell.ui(key)
        return text.format(**values) if values else text

    def translate(self):
        u = self.ui
        self.title.setText(u("alpha.herotpl.title"))
        self.intro.setText(u("alpha.herotpl.intro"))
        self.step1.setText(u("alpha.herotpl.step1"))
        self.id_label.setText(u("alpha.herotpl.id"))
        self.hero_id.setPlaceholderText("my_knight")
        self.name_label.setText(u("alpha.herotpl.name"))
        self.mod_label.setText(u("alpha.herotpl.mod_title"))
        self.step2.setText(u("alpha.herotpl.step2"))
        self.base_label.setText(u("alpha.herotpl.base"))
        self.base.setItemText(0, u("alpha.herotpl.skeleton"))
        self.game_label.setText(u("alpha.herotpl.game"))
        self.game_choose.setText(u("alpha.herotpl.browse"))
        self.borrow.setText(u("alpha.herotpl.borrow"))
        self.step3.setText(u("alpha.herotpl.step3"))
        for i in range(self.components.count()):
            item = self.components.item(i)
            comp = COMPONENTS[item.data(Qt.ItemDataRole.UserRole)]
            mark = "★ " if comp.required else ""
            item.setText(f"{mark}{self.ui("alpha.messages.part."+comp.key+".name")} · {int(comp.coverage * 100)}%")
        self.preview_button.setText(u("alpha.herotpl.preview"))
        self.files.setHorizontalHeaderLabels([u("alpha.herotpl.col_file"), u("alpha.herotpl.col_origin"), u("alpha.herotpl.col_component")])
        self.step5.setText(u("alpha.herotpl.step5"))
        self.out_label.setText(u("alpha.herotpl.output"))
        self.out_choose.setText(u("alpha.herotpl.browse"))
        self.make_button.setText(u("alpha.herotpl.make"))
        self.check_button.setText(u("alpha.herotpl.check"))
        self.id_changed()

    # ------------------------------------------------------------ routing
    def embed_in(self, tabs):
        """Become the "new hero" tab of the Hero Settings sections (added last, so existing
        tab indexes stay the same)."""
        self.tabs = tabs
        leave_layout(self)
        self.show()
        tabs.addTab(self, self.ui("alpha.herotpl.tab"))

    def select(self):
        if self.tabs is not None:
            self.tabs.setCurrentWidget(self)

    def show_route(self, route):
        if self.tabs is None:
            self.setVisible(route == ROUTE)
        else:
            self.tabs.setTabText(self.tabs.indexOf(self), self.ui("alpha.herotpl.tab"))
        self.update_buttons()

    def open_params(self, params):
        """dd1://hero.settings?new=hero[&id=..&base=..] — fills the form, never writes."""
        self.select()
        values = dict(params)
        if values.get("id"):
            self.hero_id.setText(values["id"])
        if values.get("base"):
            index = self.base.findData(values["base"])
            if index >= 0:
                self.base.setCurrentIndex(index)

    # ------------------------------------------------------------ inputs
    def selected_components(self):
        return [self.components.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.components.count())
                if self.components.item(i).checkState() == Qt.CheckState.Checked]

    def game_folder(self):
        text = self.game.text().strip()
        return text if text and Path(text).is_dir() else None

    def choose_game(self):
        path = QFileDialog.getExistingDirectory(self, self.game_label.text())
        if path:
            self.game.setText(path)

    def choose_output(self):
        path = QFileDialog.getExistingDirectory(self, self.out_label.text())
        if path:
            self.output.setText(path)

    def id_changed(self, *_):
        hero = self.hero_id.text().strip()
        findings = self.service.check_id(hero) if hero else ()
        self.id_status.setText(" · ".join(self.shell.said(f["message"]) for f in findings) if findings else
                               (self.ui("alpha.herotpl.id_ok") if hero else self.ui("alpha.herotpl.id_rule")))
        self.invalidate()

    def invalidate(self, *_):
        self.last_plan = None
        self.update_buttons()

    def update_buttons(self, *_):
        hero = self.hero_id.text().strip()
        self.preview_button.setEnabled(bool(hero))
        self.make_button.setEnabled(bool(hero) and bool(self.output.text().strip()))
        self.check_button.setEnabled(bool(hero) and self.last_output is not None)
        self.borrow.setEnabled(self.base.currentData() is not None)

    # ------------------------------------------------------------ commands
    def params(self):
        return {"hero_id": self.hero_id.text().strip(), "game": self.game_folder(), "base": self.base.currentData(),
                "components": self.selected_components(), "mod_title": self.mod_title.text().strip() or None,
                "display_name": self.display_name.text().strip() or None}

    def show_findings(self, findings):
        lines = [f"[{self.level_text(f['level'])}] {self.shell.said(f['message'])}" for f in findings]
        self.findings.setPlainText("\n".join(lines) if lines else self.ui("alpha.herotpl.no_findings"))

    def level_text(self, level):
        return self.ui("alpha.herotpl.level_" + level) if level in ("error", "warning", "info") else level

    def preview(self):
        plan = self.service.plan(**self.params(), with_content=True)
        self.last_plan = plan
        self.show_findings(plan["findings"])
        self.files.setRowCount(len(plan["files"]))
        for row, f in enumerate(plan["files"]):
            o = f["origin"]
            origin = self.ui("alpha.herotpl.origin_" + o) if o in ("skeleton", "resource", "guide") else o
            for col, value in enumerate((f["path"], origin, f["component"])):
                self.files.setItem(row, col, QTableWidgetItem(value))
        self.update_buttons()
        report_content(self.shell, plan["files"])
        return plan

    def make(self):
        """approved_write: only from this button press."""
        made = self.service.write(output=self.output.text().strip(),
                                  borrow_art=self.borrow.isChecked() and self.borrow.isEnabled(), **self.params())
        if made["plan"] is not None:
            self.show_findings(made["plan"]["findings"])
        if made["refused"]:
            self.status.setText(self.ui("alpha.herotpl.not_made", reason=self.refusal_text(made["refused"])))
            return None
        result = made["result"]
        self.last_output = result["destination"]
        supply = result["resources_to_supply"]
        self.status.setText(self.ui("alpha.herotpl.made", path=result["destination"], text=len(result["written"]),
                                    art=len(result["borrowed_art"]), supply=len(supply)))
        self.update_buttons()
        return result

    def refusal_text(self, code):
        key = {"protected_overlap": "alpha.herotpl.refused_protected", "destination_not_empty": "alpha.herotpl.refused_not_empty",
               "plan_has_errors": "alpha.herotpl.refused_errors", "unsafe_path": "alpha.herotpl.refused_unsafe"}.get(code)
        return self.ui(key) if key else code

    def check_folder(self):
        if self.last_output is None:
            return None
        report = self.service.check(hero_id=self.hero_id.text().strip(), folder=self.last_output,
                                    game=self.game_folder())
        self.show_findings(report["findings"])
        present = sum(1 for c in report["components"] if c["present"])
        self.status.setText(self.ui("alpha.herotpl.checked", present=present, total=len(report["components"])))
        return report

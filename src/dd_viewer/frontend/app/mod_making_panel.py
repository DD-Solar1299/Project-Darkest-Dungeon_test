"""Tools > Mod Builder (tools.mod_builder): "what do you want to make?" and the page for each answer.

The pages are the panels of their own modules; this one only decides which of them is visible.
Every page keeps the id its menu had (e.g. ``data.dlc_export``), so favorites and shortcuts name one
page. Those ids lead here through ``ScreenModule.moved`` as ``dd1://tools.mod_builder?make=<page>``.
"""
from dataclasses import dataclass

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.components.icons import set_icon, tint
from dd_viewer.frontend.components.primitives import ActionButton, IntentToolButton, titled_card
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models import creation, dlc_package, mod_builder, overwrite_package
from dd_viewer.shared.models.mod_builder import MERGE_ROUTE, ROUTE

COLUMNS = 2


@dataclass(frozen=True, slots=True)
class Page:
    route: str                          # the page's own id, also its name in the menu texts
    inner: str                          # route its panel answers to
    module_id: str | None = None        # module that has the panel; None = built by create()
    params: frozenset = frozenset()     # address parameters its panel reads


PAGES = {
    "merge": Page(MERGE_ROUTE, mod_builder.ROUTE, None, frozenset({"mods"})),
    "system": Page(creation.ROUTE, creation.ROUTE, "creation", frozenset({"view", "plan", "recipe"})),
    "dlc": Page(dlc_package.ROUTE, dlc_package.ROUTE, "dlc"),
    "overwrite": Page(overwrite_package.ROUTE, overwrite_package.ROUTE, "overwrite"),
}


class ModMakingPanel(QWidget):
    def __init__(self, shell, pages):
        """``pages``: {key of PAGES: panel}; only these are offered."""
        super().__init__()
        self.setObjectName("modMakingPanel")
        self.shell, self.pages = shell, pages
        self.page = None                # None = the start page
        self.last = "merge"             # where ?make=last goes back to
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.start = QWidget()
        box = QVBoxLayout(self.start)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        self.heading, self.hint = plain_label(), plain_label()
        self.heading.setProperty("tone", "heading")
        self.hint.setProperty("tone", "muted")
        box.addWidget(self.heading)
        grid = QGridLayout()
        grid.setSpacing(12)
        self.cards = {}
        for at, key in enumerate(pages):
            title, about, note = plain_label(wrap=False), plain_label(), plain_label()
            note.setProperty("tone", "muted")
            button = ActionButton(role="primary")
            button.setObjectName("modMaking_" + key)
            button.clicked.connect(lambda *_, k=key: self.shell.open_address(f"dd1://{ROUTE}?make={k}"))
            card, body = titled_card(title)
            body.addWidget(about)
            body.addWidget(note)
            body.addStretch(1)
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            body.addLayout(row)
            grid.addWidget(card, at // COLUMNS, at % COLUMNS)
            self.cards[key] = (title, about, note, button)
        for column in range(COLUMNS):
            grid.setColumnStretch(column, 1)
        box.addLayout(grid)
        box.addWidget(self.hint)
        root.addWidget(self.start)
        self.bar = QWidget()
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.again = IntentToolButton("", lambda: self.shell.open_address(f"dd1://{ROUTE}"))
        self.again.setObjectName("modMakingAgain")
        set_icon(self.again, "back", size=16, only=False)
        self.name = plain_label(wrap=False)
        self.name.setProperty("tone", "heading")
        row.addWidget(self.again)
        row.addWidget(self.name)
        row.addStretch(1)
        root.addWidget(self.bar)
        for panel in pages.values():
            root.addWidget(panel, 1)
        self.translate()
        self.hide()

    # ------------------------------------------------------------ text
    def words(self, key):
        return self.shell.ui("alpha.modbuild.make_" + key)

    def page_name(self, key):
        return self.shell.route_label(self.shell.state.service.route(PAGES[key].route))

    def translate(self):
        self.heading.setText(self.words("heading"))
        self.hint.setText(self.words("hint"))
        self.again.setText(self.words("again"))
        self.again.setAccessibleName(self.again.text())
        self.again.setToolTip(self.again.text())
        for key, (title, about, note, button) in self.cards.items():
            title.setText(self.page_name(key))
            about.setText(self.words("about_" + key))
            note.setText(self.words("note_" + key))
            button.setText(self.words("open"))
            button.setAccessibleName(f"{title.text()}: {button.text()}")
        for panel in self.pages.values():
            panel.translate()
        self.name.setText(self.page_name(self.page) if self.page else "")

    # ------------------------------------------------------------ routing
    def show_route(self, route):
        here = route == ROUTE
        self.setVisible(here)
        self.start.setVisible(self.page is None)
        self.bar.setVisible(self.page is not None)
        if self.page is not None:
            self.name.setText(self.page_name(self.page))
            tint(self.again, self.shell.colors)
        for key, panel in self.pages.items():
            panel.show_route(PAGES[key].inner if here and key == self.page else None)

    def route_opened(self):
        """The menu was opened by name. Back and forward skip this and find the page that was left."""
        self.page = None

    def page_route(self):
        return PAGES[self.page].route if self.page else None

    def open_params(self, route, params):
        """?make=merge|system|dlc|overwrite|last, with the parameters of that page; ?mods= alone means merge."""
        params = dict(params)
        key = params.pop("make", "merge" if "mods" in params else None)
        key = self.last if key == "last" else key
        if route != ROUTE or key not in self.pages or not set(params) <= PAGES[key].params:
            return False
        self.page = self.last = key
        self.show_route(route)
        self.shell.page_changed()
        return self.pages[key].open_params(PAGES[key].inner, tuple(params.items())) if params else True


def create(shell, bridge):
    """Screen-module entry: the merge page, and the panels of the modules whose page is enabled."""
    from dd_viewer.frontend.app.mod_builder_panel import create as create_merge
    from dd_viewer.modules import load, modules
    panels = {m.module_id: m.panel for m in modules()}
    return ModMakingPanel(shell, {
        key: load(panels[page.module_id])(shell, bridge) if page.module_id else create_merge(shell, bridge)
        for key, page in PAGES.items()
        if page.module_id is None or shell.state.service.resolve_menu(page.route).supported})

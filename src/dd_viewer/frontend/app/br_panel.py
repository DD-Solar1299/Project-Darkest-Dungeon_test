"""Tools > Black Reliquary conversion: which way to choose, the converted copy, and the supplement mod."""
from PySide6.QtWidgets import QHBoxLayout, QTabWidget, QVBoxLayout, QWidget

from dd_viewer.frontend.app.br_convert_panel import BrConvertPanel
from dd_viewer.frontend.app.br_supplement_panel import BrSupplementPanel
from dd_viewer.frontend.components.primitives import ActionButton, titled_card
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models import mod_builder
from dd_viewer.shared.models.br_convert import ROUTE

VIEWS = ("guide", "convert", "supplement")
WAYS = {"compat": f"dd1://{mod_builder.ROUTE}", "convert": f"dd1://{ROUTE}?view=convert", "supplement": f"dd1://{ROUTE}?view=supplement"}


class BrGuide(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        root = QVBoxLayout(self)
        self.intro = plain_label()
        root.addWidget(self.intro)
        self.cards = {}
        for key, address in WAYS.items():
            title, text = plain_label(wrap=False), plain_label()
            button = ActionButton(role="secondary")
            button.setObjectName("brGuide_" + key)
            button.clicked.connect(lambda *_, address=address: self.shell.open_address(address))
            card, body = titled_card(title)
            body.addWidget(text)
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            body.addLayout(row)
            root.addWidget(card)
            self.cards[key] = (title, text, button)
        self.notes = plain_label()
        root.addWidget(self.notes)
        root.addStretch(1)

    def translate(self):
        words = lambda key: self.shell.ui("alpha.brconvert.guide_" + key)  # noqa: E731
        self.intro.setText(words("intro"))
        self.notes.setText(words("notes"))
        for key, (title, text, button) in self.cards.items():
            title.setText(words(key + "_title"))
            text.setText(words(key + "_text"))
            button.setText(words(key + "_open"))
            button.setAccessibleName(button.text())


class BrPanel(QWidget):
    def __init__(self, shell, convert_service, service):
        super().__init__()
        self.setObjectName("brPanel")
        self.shell, self.service = shell, service
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.guide = BrGuide(shell)
        self.convert = BrConvertPanel(shell, convert_service)
        self.supplement = BrSupplementPanel(shell, service, self.convert)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("brTabs")
        for view in VIEWS:
            page = QWidget()
            box = QVBoxLayout(page)
            box.addWidget(getattr(self, view))
            self.tabs.addTab(page, "")
        root.addWidget(self.tabs)
        self.translate()
        self.hide()

    def translate(self):
        for at, view in enumerate(VIEWS):
            self.tabs.setTabText(at, self.shell.ui("alpha.brconvert.tab_" + view))
            getattr(self, view).translate()

    def show_route(self, route):
        self.setVisible(route == ROUTE)
        self.convert.show_route(route)

    def open_params(self, route, params):
        """?view=guide|convert|supplement, or ?mod=<source id> to convert that mod."""
        params = dict(params)
        view = params.pop("view", "convert" if "mod" in params else None)
        if route != ROUTE or view not in VIEWS or params and view != "convert":
            return False
        self.tabs.setCurrentIndex(VIEWS.index(view))
        return self.convert.open_params(route, tuple(params.items())) if params else True

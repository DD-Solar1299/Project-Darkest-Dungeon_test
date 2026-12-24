"""The notice "should this mod also work in Black Reliquary?" above every screen that makes a mod.

Screens tell it what they are making with ``report_content``; the check itself is the command mod.br.check.
It only informs: nothing is changed or blocked here.
"""
from base64 import b64decode

from PySide6.QtCore import QObject, QSignalBlocker, QThreadPool, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models import creation, mod_builder
from dd_viewer.shared.models.br_convert import ROUTE

# Not the DLC and overwrite pages: those results go into a Darkest Dungeon 1 installation.
PAGES = frozenset(("hero.settings", "monster.settings", "curio.settings", "dungeon.settings", "hamlet.settings", "codex.settings",
                   mod_builder.ROUTE, mod_builder.MERGE_ROUTE, creation.ROUTE, mod_builder.EXPORT_ROUTE))
MAX_LINES = 40


def _bytes(row):
    """Content of one planned file, given as an object or a dict; None = the author still has to supply it."""
    get = row.get if isinstance(row, dict) else lambda key: getattr(row, key, None)
    return b64decode(get("data")) if isinstance(row, dict) and "data" in row else get("content")


def report_content(shell, files=None, saved=None, page=None):
    """A screen worked out a mod (``files``: its planned files) or a saved copy (``saved``: its id) is chosen.
    ``page``: for a screen that also redraws while another one is open."""
    bar = getattr(shell, "br_compat", None)
    if bar is None:
        return
    if files is not None:
        rows = {(f["path"] if isinstance(f, dict) else f.path): _bytes(f) for f in files}
        bar.show_content({"files": {p: raw for p, raw in rows.items() if raw is not None}}, page)
    else:
        bar.show_content({"saved": saved} if saved else None, page)


class Worker(QObject):
    """One command at a time off the UI thread; big games take seconds to read."""
    _done = Signal(object, object, object)

    def __init__(self, parent):
        super().__init__(parent)
        self.busy = False
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self._finished)

    def start(self, call, finish):
        """``finish(result, error)`` runs on the UI thread."""
        self.busy = True

        def run():
            try:
                result, error = call(), None
            except Exception as exc:  # shown to the user; a worker must never end silently
                result, error = None, exc
            self._done.emit(finish, result, error)
        self.pool.start(run)

    def _finished(self, finish, result, error):
        self.busy = False
        finish(result, error)


class BrCompatBar(QWidget):
    def __init__(self, shell, panel):
        """``panel``: the Black Reliquary screen, which knows both game folders and has the service."""
        super().__init__()
        self.setObjectName("brCompatBar")
        self.shell, self.panel, self.service = shell, panel, panel.service
        self.contents = {}                         # page -> what it is making
        self.page = self.checked = self.answer = None
        self.worker = Worker(self)
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        self.toggle = ChoiceField()
        self.toggle.setObjectName("brCompatOn")
        self.toggle.setChecked(self.service.enabled())
        self.toggle.toggled.connect(self.switched)
        self.buttons = {}
        row.addWidget(self.toggle)
        row.addStretch(1)
        for key, view in (("supplement", self.open_supplement), ("convert", lambda: self.open("convert")), ("guide", lambda: self.open("guide"))):
            self.buttons[key] = button = ActionButton(role="secondary")
            button.setObjectName("brCompat_" + key)
            button.clicked.connect(lambda *_, view=view: view())
            row.addWidget(button)
        root.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("brCompatStatus")
        root.addWidget(self.status)
        self.details = ReadOnlyText()
        self.details.setObjectName("brCompatDetails")
        self.details.setMaximumHeight(170)
        root.addWidget(self.details)
        self.translate()
        self.hide()

    def words(self, key, **values):
        text = self.shell.ui("alpha.brconvert.compat_" + key)
        return text.format(**values) if values else text

    def translate(self):
        self.toggle.setText(self.words("toggle"))
        self.toggle.setAccessibleName(self.toggle.text())
        for key, button in self.buttons.items():
            button.setText(self.words("open_" + key))
            button.setAccessibleName(button.text())
        self.details.setAccessibleName(self.words("details"))
        self.render()

    # ------------------------------------------------------------ what is checked
    def show_page(self):
        page = self.shell.page_route()
        self.page = page if page in PAGES else None
        self.setVisible(self.page is not None)
        self.check()

    def show_content(self, content, page=None):
        page = page or self.shell.page_route()
        if page in PAGES:
            self.contents[page] = content
            if page == self.page:
                self.check()

    def switched(self, on):
        try:
            self.service.set_enabled(on)
        except (OSError, ValueError):
            pass                                   # stays on for this visit
        self.checked = None
        self.check()

    def wanted(self):
        """(page, content, games) to check now, or None."""
        content = self.contents.get(self.page)
        if not self.toggle.isChecked() or self.page is None or content is None:
            return None
        games = self.panel.convert.find_games()
        return (self.page, content, games) if games["br"] else None

    def check(self):
        ask = self.wanted()
        if ask is not None and ask != self.checked and not self.worker.busy:
            self.checked, self.answer = ask, None
            _, content, games = ask
            self.worker.start(lambda: self.service.check(content, **games), self.done)
        self.render()

    def done(self, result, error):
        self.answer = result if error is None else {"refused": "unreadable", "detail": str(error), "report": None}
        self.check()                               # the content may have changed while this ran

    # ------------------------------------------------------------ result
    def report(self):
        ask = self.wanted()
        return self.answer if ask is not None and ask == self.checked else None

    def render(self):
        on, answer = self.toggle.isChecked(), self.report()
        found = answer["report"] if answer else None
        if not on:
            text = self.words("off")
        elif self.page is not None and not self.panel.convert.find_games()["br"]:
            text = self.words("no_reliquary")
        elif self.contents.get(self.page) is None:
            text = self.words("waiting")
        elif answer is None:
            text = self.words("checking")
        elif found is None:
            text = self.words("failed", reason=self.panel.convert.refusal(answer["refused"], answer.get("detail", "")))
        else:
            text = self.words("fits") if found["fits"] else self.words("problems", count=sum(
                len(found[k]) for k in ("references", "overlap", "programs", "art")))
            if not found["dd1"]:
                text += "\n" + self.words("no_dd1")
        self.status.setText(text)
        lines = list(self.lines(found)) if found else []
        if len(lines) > MAX_LINES:
            lines = [*lines[:MAX_LINES], self.words("more", count=len(lines) - MAX_LINES)]
        with QSignalBlocker(self.details):
            self.details.setPlainText("\n".join(lines))
        self.details.setVisible(bool(lines))
        self.buttons["convert"].setVisible(bool(lines))
        self.buttons["supplement"].setVisible(bool(found and self.picks(found)))

    def lines(self, found):
        convert = self.panel.convert.words
        for r in found["references"]:
            kind = self.words("kind_" + r["kind"]) if r["by"] == "unchecked" else convert("kind_" + r["kind"])
            if r["by"] == "unchecked":
                text = self.words("ref_unchecked")
            elif r["to"] is None:
                text = self.words("ref_none")
            else:
                text = self.words("ref_use", to=convert("any_" + r["to"]) if r["by"] == "any" else r["to"])
            yield f"• {kind} {r['id']}: {text}" + (" " + self.words("ref_supplement") if r["supplement"] else "")
        for key in ("art", "programs", "overlap"):
            if found[key]:
                yield f"• {self.words('found_' + key, count=len(found[key]))}"
                yield from ("    " + p for p in found[key])

    @staticmethod
    def picks(found):
        return [f"{r['kind']} {r['id']}" for r in found["references"] if r["supplement"]] + \
            [f"monster {name}" for name in found["art"] if found["dd1"]]

    # ------------------------------------------------------------ ways on
    def open(self, view):
        self.shell.open_address(f"dd1://{ROUTE}?view={view}")

    def open_supplement(self):
        answer = self.report()
        if answer and answer["report"]:
            self.panel.supplement.want(self.picks(answer["report"]))
        self.open("supplement")

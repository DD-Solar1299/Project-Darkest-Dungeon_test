"""Program language wording: hand out a language file, take one back, or fix single phrases (Settings > Language)."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QListWidget, QListWidgetItem, QPlainTextEdit, QVBoxLayout, QWidget

from dd_viewer.frontend import ui_language
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, TextField, label as plain_label
from dd_viewer.modules import load
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
from dd_viewer.shared.models.ui_words import WordsError, word_problem

P = "alpha.words."
MAX_ROWS = 200


def words_service(shell):
    if getattr(shell, "words_service", None) is None:
        shell.words_service = load("dd_viewer.backend.services.common.ui_words:create")(shell.app_data_root)
    return shell.words_service


def load_user_words(shell):
    """Called once per window, before any text is drawn."""
    found = words_service(shell).load(ui_language.english_words(), ui_language.LANGUAGE_IDS)
    for language in ui_language.LANGUAGE_IDS:
        ui_language.set_user_words(language, found.get(language, {}))


def language_name(language):
    names = {ui_language.ALIASES.get(value, value): name for value, name in UI_LANGUAGE_OPTIONS}
    return names[language]


class WordsSettings(QWidget):
    def __init__(self, shell):
        super().__init__()
        self.shell, self.service = shell, words_service(shell)
        self.setObjectName("wordsSettings")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 12, 0, 0)
        self.heading, self.count, self.hint = plain_label(), plain_label(), plain_label()
        self.heading.setObjectName("homePurposeHeading")
        self.hint.setProperty("tone", "muted")
        for widget in (self.heading, self.count, self.hint):
            root.addWidget(widget)
        row = QHBoxLayout()
        self.save_button, self.open_button, self.clear_button = ActionButton(), ActionButton(), ActionButton()
        for button, name, slot in ((self.save_button, "wordsSave", self.pick_folder), (self.open_button, "wordsOpen", self.pick_file),
                                   (self.clear_button, "wordsClear", self.clear)):
            button.setObjectName(name)
            button.clicked.connect(lambda *_, s=slot: s())
            row.addWidget(button)
        root.addLayout(row)
        self.only_empty = ChoiceField()
        self.only_empty.toggled.connect(lambda *_: self.render())
        root.addWidget(self.only_empty)
        self.filter = TextField()
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(lambda *_: self.render())
        root.addWidget(self.filter)
        self.list = QListWidget()
        self.list.setObjectName("wordsList")
        self.list.setMinimumHeight(180)
        self.list.currentItemChanged.connect(lambda *_: self.show_word())
        root.addWidget(self.list)
        self.english = plain_label()
        self.english.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.text = QPlainTextEdit()
        self.text.setTabChangesFocus(True)
        self.text.setMaximumHeight(80)
        root.addWidget(self.english)
        root.addWidget(self.text)
        row = QHBoxLayout()
        self.keep_button, self.back_button = ActionButton(), ActionButton()
        self.keep_button.clicked.connect(lambda *_: self.keep())
        self.back_button.clicked.connect(lambda *_: self.put_back())
        row.addWidget(self.keep_button)
        row.addWidget(self.back_button)
        root.addLayout(row)
        self.status = plain_label()
        root.addWidget(self.status)

    @property
    def language(self):
        return ui_language.ALIASES.get(self.shell.language, self.shell.language)

    def say(self, key, **values):
        self.status.setText(self.shell.ui(P + key).format(**values))

    # -- presentation -------------------------------------------------
    def translate(self):
        ui = self.shell.ui
        self.heading.setText(ui(P + "heading"))
        self.hint.setText(ui(P + "hint"))
        for widget, key in ((self.save_button, "save_file"), (self.open_button, "open_file"), (self.clear_button, "clear"),
                            (self.only_empty, "only_empty"), (self.keep_button, "keep"), (self.back_button, "put_back")):
            widget.setText(ui(P + key))
            widget.setAccessibleName(ui(P + key))
        self.filter.setPlaceholderText(ui(P + "find"))
        self.filter.setAccessibleName(ui(P + "find"))
        self.list.setAccessibleName(ui(P + "heading"))
        self.text.setAccessibleName(ui(P + "new_text"))
        self.render()

    def rows(self):
        """Keys to show or to hand out, in the order of the English list."""
        english = ui_language.english_words()
        if not self.only_empty.isChecked():
            return list(english)
        done = {**ui_language.shipped_words(self.language), **ui_language.user_words(self.language)}
        return [key for key in english if key not in done]

    def render(self):
        english, language = ui_language.english_words(), self.language
        own = ui_language.user_words(language)
        done = len({*ui_language.shipped_words(language), *own} & set(english))
        self.count.setText(self.shell.ui(P + "count").format(language=language_name(language), done=f"{done:,}",
            total=f"{len(english):,}", percent=done * 100 // len(english), own=f"{len(own):,}"))
        self.clear_button.setEnabled(bool(own))
        needle, chosen = self.filter.text().strip().casefold(), self.key()
        self.list.blockSignals(True)
        self.list.clear()
        found = 0
        for key in self.rows():
            text = ui_language.ui_text(language, key)
            if needle and needle not in text.casefold() and needle not in english[key].casefold():
                continue
            found += 1
            if found > MAX_ROWS:
                continue
            item = QListWidgetItem(("● " if key in own else "") + " ".join(text.split()))
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setToolTip(english[key])
            self.list.addItem(item)
            if key == chosen:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        if found > MAX_ROWS:
            item = QListWidgetItem(self.shell.ui(P + "more").format(count=f"{found - MAX_ROWS:,}"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(item)
        self.show_word()

    def key(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def show_word(self):
        key = self.key()
        self.english.setText("" if key is None else self.shell.ui(P + "original") + " " + ui_language.english_words()[key])
        self.text.setPlainText("" if key is None else ui_language.ui_text(self.language, key))
        self.text.setEnabled(key is not None)
        self.keep_button.setEnabled(key is not None)
        self.back_button.setEnabled(key is not None and key in ui_language.user_words(self.language))

    # -- changes ------------------------------------------------------
    def _store(self, language, words):
        """Save first, then show: the screen never has wording that is lost on the next start."""
        shipped = ui_language.shipped_words(language)
        words = {key: text for key, text in words.items() if shipped.get(key) != text}
        try:
            self.service.save(language, words, ui_language.english_words())
        except (OSError, ValueError):
            self.say("not_saved")
            return False
        ui_language.set_user_words(language, words)
        self.shell.retranslate()
        return True

    def keep(self):
        key, text = self.key(), self.text.toPlainText().strip()
        if key is None:
            return
        problem = word_problem(text, ui_language.english_words()[key])
        if problem:
            self.say("bad_" + problem)
        elif self._store(self.language, {**ui_language.user_words(self.language), key: text}):
            self.say("kept")

    def put_back(self):
        words, key = ui_language.user_words(self.language), self.key()
        if words.pop(key, None) is not None and self._store(self.language, words):
            self.say("kept")

    def clear(self):
        if confirm(self, self.shell.ui("common.confirm"), self.shell.ui(P + "clear_confirm").format(language=language_name(self.language))):
            if self._store(self.language, {}):
                self.say("kept")

    # -- files --------------------------------------------------------
    def pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.shell.ui(P + "save_file"))
        if folder:
            self.save_file(folder)

    def save_file(self, folder):
        """All phrases, or only the empty ones; a phrase without a translation has an empty text to fill."""
        language, english = self.language, ui_language.english_words()
        done = {**ui_language.shipped_words(language), **ui_language.user_words(language)}
        try:
            result = self.service.write_file(Path(folder), language, {key: done.get(key, "") for key in self.rows()}, english)
        except (OSError, ValueError):
            result = {"path": None, "refused": None}
        if result["path"]:
            self.say("file_saved", path=result["path"])
        else:
            self.say("bad_folder" if result["refused"] else "not_saved")

    def pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.shell.ui(P + "open_file"), "", "JSON (*.json)")
        if path:
            self.open_file(path)

    def open_file(self, path):
        try:
            found = self.service.read_file(path, ui_language.english_words(), ui_language.LANGUAGE_IDS)
        except WordsError as error:
            self.say("file_" + error.reason)
            return
        shipped, own = ui_language.shipped_words(found.language), ui_language.user_words(found.language)
        new = {key: text for key, text in found.words.items() if (own.get(key) or shipped.get(key)) != text}
        if self._store(found.language, {**own, **found.words}):
            self.say("file_read", language=language_name(found.language), count=f"{len(new):,}",
                     empty=f"{found.empty:,}", skipped=f"{len(found.skipped):,}")
            if found.skipped:
                shown = ", ".join(key for key, _ in found.skipped[:5])
                self.status.setText(self.status.text() + "\n" + self.shell.ui(P + "skipped").format(keys=shown))

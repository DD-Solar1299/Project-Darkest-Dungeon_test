"""What the text screens use: explanations, made XML, tone guide, AI exchange and rows of the open book."""
from pathlib import Path
from uuid import UUID

from dd_viewer.backend.localization.key_info import AFFLICTIONS, STYLES, VIRTUES, describe, explain, heroes_in
from dd_viewer.backend.services.common.translation import row_status
from dd_viewer.backend.services.texttools import exchange, guide
from dd_viewer.backend.services.texttools.saved_lines import SavedLineService
from dd_viewer.modules import strings
from dd_viewer.shared.models.glossary import TermFinder
from dd_viewer.shared.models.translation import STATUSES, UNTRANSLATED, TranslationPage, TranslationRow

BOOK_ID = UUID(int=0)                        # source of rows that stand only in the book


class TextDesk:
    STYLES, AFFLICTIONS, VIRTUES = STYLES, AFFLICTIONS, VIRTUES

    def __init__(self, resources, books, app_root=None, terms=lambda reference, language: ()):
        """``terms(reference, language)``: the user's glossary as Term."""
        self.lines, self.books, self.guides, self.terms = SavedLineService(resources), books, guide.GuideStorage(app_root), terms

    @staticmethod
    def words(ui_language):
        """The words to write with: a program language, or its table when the caller has more languages than these two."""
        if not isinstance(ui_language, str):
            return ui_language
        return strings("ko" if ui_language == "koreana" else "en")

    def about(self, key, ui_language, others=()):
        """What the text is for. ``others``: ids shown with it, which may name the hero classes of a mod."""
        return describe(explain(key, heroes_in((key, *others))), self.words(ui_language))

    def rules(self, key, target, ui_language):
        """((name, rule), ...) of the tone guide for one text."""
        words = self.words(ui_language)
        return tuple((exchange.rule_name(words, part, name), rule) for part, name, rule in guide.rules_for(self.guides.get(target), explain(key)))

    # -- storing --------------------------------------------------------
    def check_made(self, copy_id, token, made, title=""):
        if made.files:
            return self.books.check_add(copy_id, token, made.files, title)
        return self.lines.check_lines(copy_id, token, made.language, {r.key: r.texts for r in made.lines}, title=title)

    def check_lines(self, copy_id, token, language, asks, chosen, title=""):
        return self.lines.check_lines(copy_id, token, language, exchange.lines_of(asks, chosen), title=title)

    def apply(self, change):
        return self.lines.apply(change)

    # -- tone guide -----------------------------------------------------
    def default_guide(self, language):
        return guide.default(language)

    def rule_name(self, part, name, ui_language):
        return exchange.rule_name(self.words(ui_language), part, name)

    def language(self, language, ui_language):
        return exchange.say_language(self.words(ui_language), language)

    @staticmethod
    def read_guide_file(path):
        """Text of a .md or .txt file, or None."""
        try:
            path = Path(path)
            text = path.read_text(encoding="utf-8-sig") if path.stat().st_size <= guide.MAX_COMMON * 4 else ""
        except (OSError, UnicodeError):
            return None
        return text.strip() if 0 < len(text.strip()) <= guide.MAX_COMMON else None

    # -- AI -------------------------------------------------------------
    @staticmethod
    def asks(rows):
        """Ask list from ``rows``: (TranslationRow, text shown now)."""
        return tuple(exchange.Ask(row.key, row.occurrence, row.source_text, now, tuple(row.siblings)) for row, now in rows if row.source_text.strip())

    def _finder(self, reference, target):
        return TermFinder(self.terms(reference, target), reference)

    batches = staticmethod(exchange.batches)

    def request(self, asks, reference, target, ui_language):
        return exchange.request_text(asks, self.guides.get(target), self._finder(reference, target), self.words(ui_language), reference=reference, target=target)

    def reply(self, asks, reference, target, raw):
        return exchange.read_reply(asks, raw, self._finder(reference, target))

    # -- the texts of the open book as a translation table ----------------
    @staticmethod
    def book_page(texts, reference, target, status="ALL", text="", offset=0, limit=200, label=""):
        """``texts``: {(language, id): texts} of the book."""
        needle, counts, rows = text.strip().casefold(), dict.fromkeys(STATUSES, 0), []
        keys = sorted({key for language, key in texts if language in (reference, target)}, key=lambda k: (k.casefold(), k))   # storing must not move rows
        for key in keys:
            a, b = texts.get((reference, key), ()), texts.get((target, key), ())
            for i in range(max(len(a), len(b))):
                s, t = a[i] if i < len(a) else None, b[i] if i < len(b) else None
                state = row_status(s, t, max(len(a), len(b)) > 1)
                counts[state] += 1
                if status == "UNTRANSLATED" and state not in UNTRANSLATED or status not in ("", "ALL", "UNTRANSLATED", state):
                    continue
                if needle and not any(needle in (v or "").casefold() for v in (key, s, t)):
                    continue
                rows.append(TranslationRow(BOOK_ID, label, key, i, len(a), s or "", t or "", state, "", None, tuple(b) if len(b) > 1 else ()))
        return TranslationPage(reference, target, tuple(rows[offset:offset + limit]), len(rows), tuple((s, n) for s, n in counts.items() if n),
            len(keys), offset, 0, tuple(sorted({language for language, _ in texts})), offset + limit < len(rows))

"""What the text screens use: explanations, made XML, tone guide, AI exchange and rows of the open book."""
from uuid import UUID

from dd_viewer.backend.localization.key_info import AFFLICTIONS, STYLES, VIRTUES, describe, explain, heroes_in
from dd_viewer.backend.services.common.translation import row_status
from dd_viewer.backend.services.texttools import exchange, guide
from dd_viewer.backend.services.texttools.saved_lines import SavedLineService
from dd_viewer.modules import strings
from dd_viewer.shared.models.translation import STATUSES, UNTRANSLATED, TranslationPage, TranslationRow

BOOK_ID = UUID(int=0)                        # source of rows that stand only in the book


class TextDesk:
    STYLES, AFFLICTIONS, VIRTUES = STYLES, AFFLICTIONS, VIRTUES

    def __init__(self, resources, books, app_root=None, terms=lambda language: ()):
        """``terms(language)``: glossary entries (word, wanted, note) for a target language."""
        self.lines, self.books, self.guides, self.terms = SavedLineService(resources), books, guide.GuideStorage(app_root), terms

    @staticmethod
    def words(ui_language):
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

    # -- AI -------------------------------------------------------------
    @staticmethod
    def asks(rows):
        """Ask list from ``rows``: (TranslationRow, text shown now)."""
        return tuple(exchange.Ask(row.key, row.occurrence, row.source_text, now, tuple(row.siblings)) for row, now in rows if row.source_text.strip())

    batches = staticmethod(exchange.batches)
    lines_of = staticmethod(exchange.lines_of)

    def request(self, asks, reference, target, ui_language):
        return exchange.request_text(asks, self.guides.get(target), tuple(self.terms(target)), self.words(ui_language), reference=reference, target=target)

    def reply(self, asks, target, raw):
        return exchange.read_reply(asks, raw, tuple(self.terms(target)))

    # -- the texts of the open book as a translation table ----------------
    @staticmethod
    def book_page(texts, reference, target, status="ALL", text="", offset=0, limit=200, label=""):
        """``texts``: {(language, id): texts} of the book."""
        needle, counts, rows = text.strip().casefold(), dict.fromkeys(STATUSES, 0), []
        keys = [k for k in dict.fromkeys(key for language, key in texts if language in (reference, target))]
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

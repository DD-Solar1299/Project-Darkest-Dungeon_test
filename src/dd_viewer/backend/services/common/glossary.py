"""The user's word list (Resource Manager > texts > word list): keep, import, export, compare.

``GlossaryService(app_root).terms(reference, language)`` is what other features read, e.g. to put the
words into a request for an outside AI. ``GlossaryReads`` looks things up in the registered files.
"""
import csv
from io import StringIO
import re
from dd_viewer.backend.localization.xml_entries import _PROTECTED
from dd_viewer.backend.settings.glossary_storage import GlossaryStorage
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.catalog import CATEGORIES
from dd_viewer.shared.models.glossary import (MAX_FOUND, OfficialNames, Term, TermCheck, TermFinder, TermMismatch)
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

MAX_NAME = 80
CSV_FIELDS = ("source", "target", "fixed", "note")
_YES = ("1", "true", "yes", "y", "o", "고정")


class GlossaryService:
    def __init__(self, app_root=None):
        self._storage = GlossaryStorage(app_root)

    @property
    def load_failed(self):
        return self._storage.load_failed

    def terms(self, reference, language, *, fixed_only=False):
        pair = reference.casefold(), language.casefold()
        return tuple(sorted((t for t in self._storage.load() if t.key[:2] == pair and (t.fixed or not fixed_only)),
            key=lambda t: t.source.casefold()))

    def put(self, term, replaces=None):
        """Add a word or change it. ``replaces``: the word that was edited, when its source text changed."""
        gone = {term.key} | ({replaces.key} if replaces is not None else set())
        self._storage.save((*(t for t in self._storage.load() if t.key not in gone), term))

    def remove(self, terms):
        gone = {t.key for t in terms}
        self._storage.save(t for t in self._storage.load() if t.key not in gone)

    def add_new(self, terms):
        """Add only words the list does not have; what the user wrote is never replaced. Returns the count."""
        have = {t.key for t in self._storage.load()}
        new = {}
        for term in terms:
            if term.key not in have:
                new.setdefault(term.key, term)
        if new:
            self._storage.save((*self._storage.load(), *new.values()))
        return len(new)

    # -- files ----------------------------------------------------------
    def export_csv(self, reference, language):
        """UTF-8 with a mark so that Excel opens it correctly."""
        out = StringIO()
        writer = csv.writer(out, lineterminator="\r\n")
        writer.writerow(CSV_FIELDS)
        for t in self.terms(reference, language):
            writer.writerow((*(self._cell(v) for v in (t.source, t.target)), "1" if t.fixed else "", self._cell(t.note)))
        return out.getvalue().encode("utf-8-sig")

    @staticmethod
    def _cell(value):
        """A spreadsheet must not run a word as a formula."""
        return "'" + value if value[:1] in ("=", "+", "-", "@", "'") else value

    def read_csv(self, raw, reference, language):
        """(terms, unusable rows) of a file with the columns word, translation, [fixed, note]."""
        rows = list(csv.reader(StringIO(raw.decode("utf-8-sig"), newline="")))
        if rows and tuple(c.strip().casefold() for c in rows[0][:2]) == CSV_FIELDS[:2]:
            rows = rows[1:]
        terms, bad = [], 0
        for row in rows:
            cells = [c.strip() for c in row] + [""] * 4
            if not any(cells):
                continue
            source, target, note = (c[1:] if c[:1] == "'" and c[1:2] in ("=", "+", "-", "@", "'") else c
                for c in (cells[0], cells[1], cells[3]))
            try:
                terms.append(Term(reference, language, source, target, cells[2].casefold() in _YES, note))
            except ValueError:
                bad += 1
        return tuple(terms), bad


def _name_patterns():
    keys = {c.name_key for c in CATEGORIES if c.name_key and c.name_key.count("{id}") == 1}
    keys |= {"hero_class_name_{id}", "combat_skill_name_{id}", "camping_skill_name_{id}"}
    return re.compile("|".join(re.escape(a) + ".+" + re.escape(b) for a, b in (k.split("{id}") for k in sorted(keys))))


_NAME = _name_patterns()


class GlossaryReads:
    def __init__(self, store):
        self._store = store

    def _pairs(self, source_id, reference, language):
        """(key, text, translation) of the keys that have one text in each language of a file."""
        left, right = {}, {}
        for path, lang, key, text in self._store.localization_rows(source_id, (reference, language)):
            (left if lang == reference else right).setdefault((path, key), []).append(text)
        for at, texts in left.items():
            other = right.get(at, ())
            if len(texts) == len(other):
                for a, b in zip(texts, other):
                    yield at[1], a, b

    def names(self, query, sources, scopes, cancelled):
        """Names the base game itself translates: heroes, skills, trinkets, monsters and the like."""
        reference, language = str(query.filters.get("reference") or "english").casefold(), (query.language or "").casefold()
        base = {s.ref.source_id for s in scopes if s.ref.source_type is SourceType.BASE_GAME}
        found = {}
        for source_id, _ in sources:
            if source_id not in base:
                continue
            for key, text, translation in self._pairs(source_id, reference, language):
                text, translation = text.strip(), translation.strip()
                if (_NAME.fullmatch(key) and text and translation and text != translation and max(len(text), len(translation)) <= MAX_NAME
                        and "\n" not in text + translation and not _PROTECTED.search(text + translation)):
                    found.setdefault(text.casefold(), {}).setdefault(translation, text)
            if cancelled():
                return Result(ResultStatus.CANCELLED)
        terms = tuple(Term(reference, language, *next((s, t) for t, s in ways.items())) for ways in found.values() if len(ways) == 1)
        return Result(ResultStatus.OK, OfficialNames(terms, sum(len(w) > 1 for w in found.values()), self._store.revision),
            verification=Verification.UNVERIFIED)

    def check(self, query, sources, cancelled):
        """Translated texts that do not use the word list's translation. ``terms``: the Term rows to look for."""
        reference, language = str(query.filters.get("reference") or "english").casefold(), (query.language or "").casefold()
        finder, rows, total, texts = TermFinder(query.filters.get("terms") or (), reference), [], 0, 0
        for source_id, label in sources:
            for key, text, translation in self._pairs(source_id, reference, language):
                if not translation.strip() or text == translation:
                    continue                # not translated yet: the translation table shows those
                texts += 1
                if texts % 2000 == 0 and cancelled():
                    return Result(ResultStatus.CANCELLED)
                for term in finder.missing(text, translation):
                    total += 1
                    if len(rows) < MAX_FOUND:
                        rows.append(TermMismatch(label, key, text, translation, term))
        return Result(ResultStatus.OK, TermCheck(tuple(rows), total, texts, self._store.revision), verification=Verification.UNVERIFIED)

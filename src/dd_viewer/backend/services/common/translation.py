"""Translation tool read service (REQ-LOC-001: LOC-006 compare view, LOC-009 checks, LOC-021
search, LOC-026 viewer links).

Reads committed localization entries only (no filesystem, no UI, no edits). For each selected
source the reference-language and target-language texts of every key in one file are paired by
order of appearance; several occurrences of one key are normal for dialogue and are only marked MULTI.
Checks reuse the existing protected-token signature (%s, %d, %+d, %%, line breaks, colour tags).
Commands ``translation.table`` and ``loc.resolve`` (read).
"""
import re
from collections import defaultdict
from dd_viewer.backend.localization.xml_entries import _protected_signature, _PROTECTED
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode, ErrorCategory, Severity, ErrorInfo
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import CATEGORIES, record_address
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.translation import (STATUSES, MAX_KEYS, MAX_ROWS, MAX_TEXT, ResolvedKey, ResolvedKeys,
    ResolvedText, TranslationLink, TranslationRow, TranslationPage)

COMMANDS = {"translation.table": {"access": "read", "summary": "Side-by-side localization table with checks"},
            "loc.resolve": {"access": "read", "summary": "Texts of exact localization keys"}}
_LETTER = re.compile(r"[^\W\d_]", re.UNICODE)


def failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.LOC, Severity.ERROR, key),))


def _key_patterns():
    """Localization key -> (category, DataID) from the catalog's observed name/description keys."""
    out = []
    for c in CATEGORIES:
        for pattern in (c.name_key, c.description_key):
            if pattern and pattern.count("{id}") == 1:
                head, tail = pattern.split("{id}")
                out.append((re.compile(re.escape(head) + r"(.+)" + re.escape(tail) + r"\Z"), c.category_id))
    out.append((re.compile(r"hero_class_name_(.+)\Z"), "hero"))
    return tuple(out)


_PATTERNS = _key_patterns()


def key_link(key, known):
    """Link only when the DataID exists in the index (``known`` = {category: set(ids)})."""
    for regex, category in _PATTERNS:
        match = regex.match(key)
        if match and match.group(1) in known.get(category, ()):
            data_id = match.group(1)
            address = Address("hero.list", (("q", data_id),)).format() if category == "hero" else record_address(category, data_id)
            return TranslationLink(f"{category}: {data_id}", address)
    return None


def row_status(source, target, multi):
    if source is None:
        return "EXTRA"
    if target is None:
        return "MISSING"
    sa, _, _ = _protected_signature(source)
    sb, _, bad = _protected_signature(target)
    # Same tokens in any order: languages reorder "%s" and colour spans (observed in koreana).
    if sorted(sa) != sorted(sb) or bad:
        return "TOKENS"
    if not target.strip():
        return "EMPTY" if source.strip() else "OK"
    if target == source and _LETTER.search(_PROTECTED.sub("", source)):
        return "SAME"
    return "MULTI" if multi else "OK"


class TranslationService:
    def __init__(self, store):
        self._store = store

    def _known_ids(self):
        known = defaultdict(set)
        for c in CATEGORIES:
            for entity in c.entity_types:
                known[c.category_id].update(r.data_id for r in self._store.list_refs(data_type=entity))
        known["hero"].update(r.data_id for r in self._store.list_refs(data_type="hero_class"))
        return known

    def resolve(self, query, *, sources, cancelled=lambda: False):
        """Exact keys -> texts per source. filters: ``keys`` and optional ``fallback_language``."""
        language = (query.language or "").casefold()
        fallback = query.filters.get("fallback_language")
        keys = query.filters["keys"]
        if not language or len(language) > 64 or not (fallback is None or isinstance(fallback, str) and 0 < len(fallback) <= 64):
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.language_required")
        if (not isinstance(keys, (list, tuple)) or not 0 < len(keys) <= MAX_KEYS
                or any(not isinstance(k, str) or not k or len(k) > 256 for k in keys)):
            return failure(ErrorCode.INVALID_INPUT, "api.bad_keys")
        fallback = fallback.casefold() if fallback else None
        keys, revision = tuple(dict.fromkeys(keys)), self._store.revision

        def look(lang, wanted):
            found = defaultdict(list)
            for source_id, label in sources:
                if cancelled():
                    return None
                for key, texts in self._store.localization_texts(source_id, lang, wanted).items():
                    found[key].append(ResolvedText(source_id, label, lang, texts))
            return found

        exact = look(language, keys)
        left = tuple(k for k in keys if exact is not None and k not in exact)
        spare = look(fallback, left) if left and fallback and fallback != language else {}
        if exact is None or spare is None:
            return Result(ResultStatus.CANCELLED)
        rows = []
        for key in keys:
            if key in exact:
                several = len({t for r in exact[key] for t in r.texts}) > 1
                rows.append(ResolvedKey(key, "SEVERAL" if several else "FOUND", tuple(exact[key])))
            else:
                rows.append(ResolvedKey(key, "FALLBACK" if key in spare else "MISSING", tuple(spare.get(key, ()))))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.translation.revision_changed")
        return Result(ResultStatus.OK, ResolvedKeys(language, fallback, tuple(rows), revision), verification=Verification.UNVERIFIED)

    def table(self, query, *, sources, cancelled=lambda: False):
        """``sources``: ((source_id, label), ...) already scoped by the caller."""
        if "keys" in query.filters:
            return self.resolve(query, sources=sources, cancelled=cancelled)
        target = (query.language or "").casefold()
        reference = str(query.filters.get("source_language") or "english").casefold()
        if not target or len(target) > 64 or len(reference) > 64:
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.language_required")
        if target == reference:
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.distinct_languages")
        text = (query.text or "").strip().casefold()
        if len(text) > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.query_too_long")
        wanted = query.filters.get("status")
        if wanted not in (None, "", "ALL", "UNTRANSLATED", *STATUSES):
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.bad_status")
        offset = query.filters.get("offset") or 0
        limit = query.page_request.limit if query.page_request is not None else 200
        if type(offset) is not int or offset < 0:
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.bad_offset")
        limit = min(limit, MAX_ROWS)
        revision = self._store.revision
        known = self._known_ids()
        counts, matched, languages, keys_total = defaultdict(int), [], set(), 0
        for source_id, label in sources:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            languages.update(self._store.localization_languages(source_id))
            # Paired per file: the same key in two files of one source is two rows, not a repeat.
            left, right = defaultdict(list), defaultdict(list)
            for path, language, key, value in self._store.localization_rows(source_id, (reference, target)):
                (left if language == reference else right)[(path, key)].append(value)
            for path, key in dict.fromkeys((*left, *right)):
                keys_total += 1
                a, b = left.get((path, key), []), right.get((path, key), [])
                n = max(len(a), len(b))
                link = key_link(key, known)
                for i in range(n):
                    s = a[i] if i < len(a) else None
                    t = b[i] if i < len(b) else None
                    status = row_status(s, t, n > 1)
                    counts[status] += 1
                    if wanted == "UNTRANSLATED" and status not in ("MISSING", "EMPTY", "SAME"):
                        continue
                    if wanted not in (None, "", "ALL", "UNTRANSLATED") and status != wanted:
                        continue
                    if text and text not in key.casefold() and text not in (s or "").casefold() and text not in (t or "").casefold():
                        continue
                    matched.append(TranslationRow(source_id, label, key, i, len(a), s or "", t or "", status,
                        path, link, tuple(b) if n > 1 else ()))
        page = TranslationPage(reference, target, tuple(matched[offset:offset + limit]), len(matched),
            tuple((s, counts[s]) for s in STATUSES if counts[s]), keys_total, offset, revision,
            tuple(sorted(languages)), offset + limit < len(matched))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.translation.revision_changed")
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED)

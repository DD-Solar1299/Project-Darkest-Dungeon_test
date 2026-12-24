"""Find why a mod's text shows as a blue id, and write the XML that fixes it (MODULE_READ, read only).

The game shows ``<id>`` in blue when its compiled tables (.loc2) have no text for the id in the chosen
language. Causes this looks for: see ``shared.models.text_tools.PROBLEMS``. The original game is only
used as knowledge, its own gaps are not listed. Load order is not judged: a text in any registered
source counts as present.
"""
from collections import defaultdict
import re
from dd_viewer.backend.localization.loc2 import Loc2Error, _SHARED, key_hash, read_loc2, table_entries
from dd_viewer.backend.localization.loc2_import import UNKNOWN_KEY, colour_names, import_loc2, name_parts, write_table
from dd_viewer.backend.localization.recover_ids import known_ids, tokens_of
from dd_viewer.backend.localization.xml_edit import is_table
from dd_viewer.backend.localization.xml_repair import repair_table
from dd_viewer.backend.parser.colours import is_colours, read as read_colours
from dd_viewer.backend.resources.media import read_media
from dd_viewer.backend.services.common.translation import TranslationService
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.text_tools import (MAKE_SCOPE, MAX_LINES, MAX_SAMPLE, PROBLEMS, SCAN_SCOPE,
    MadeTexts, TextLine, TextProblem, TextScan)

COMMANDS = {
    "texttools.scan": {"access": "read", "summary": "Texts of the mods that the game would show as a blue id"},
    "texttools.make": {"access": "read", "summary": "The XML that fixes one of those problems"},
}
MAX_FILE, MAX_DATA = 32 * 1024 * 1024, 128 * 1024 * 1024
MAX_PREVIEW = 60_000
# The game keeps texts for one platform (``[pc]str_help_town_0``) in tables of their own: localization/pc/koreana.loc2.
_PLATFORM = re.compile(r"\[[^\]]*\]")
_COLOUR = re.compile(r"\{colour_start\|([^{}|]+)\}")
_DATA = (".darkest", ".json", ".csv")
# Data whose name the game shows, with the id pattern of that name.
_NAMED = (("monster", "str_monstername_{id}"), ("trinket", "str_inventory_title_trinket{id}"), ("quirk", "str_quirk_name_{id}"),
    ("disease", "str_quirk_name_{id}"), ("curio", "str_curio_title_{id}"), ("hero_class", "hero_class_name_{id}"))


def failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.LOC, Severity.ERROR, key),))


def in_use(path):
    """Whether a table lies directly in a ``localization`` folder. Mods keep old copies in folders beside or below it."""
    folder = path.casefold().split("/")[-2:-1]
    return folder == ["localization"]


def readable(ident):
    """A stand-in name from an id: ``groping_hands`` -> ``Groping Hands``."""
    return " ".join(w[:1].upper() + w[1:] for w in re.split(r"[_\s]+", ident) if w) or ident


class _Cancelled(Exception):
    pass


class _Source:
    """The texts of one registered source: XML ids as indexed, compiled ids as hashes."""

    def __init__(self, reader, scope, languages, cancelled):
        self.reader, self.scope, self.id = reader, scope, scope.ref.source_id
        self.base = scope.ref.source_type is SourceType.BASE_GAME
        self.entries = [e for e in reader.store.list_inventory(self.id)]
        self.xml = defaultdict(lambda: defaultdict(list))        # language -> path -> [(key, text)]
        for path, language, key, text in reader.store.localization_rows(self.id, languages):
            self.xml[language][path].append((key, text))
        self.compiled = defaultdict(set)                         # language -> hashes
        self.loc2 = []                                           # (path, stem path, language, hashes)
        self.unreadable = []
        for entry in self.entries:
            path = entry.ref.path
            if not path.casefold().endswith(".loc2") or not (parts := name_parts(path)):
                continue
            if cancelled():
                raise _Cancelled
            folder, stem, language = parts
            if self.base and language not in languages:
                continue
            try:
                hashes = frozenset(read_loc2(self.read(entry)))
            except (Loc2Error, OSError, ValueError):
                self.unreadable.append(path)
                continue
            self.compiled[language] |= hashes
            self.loc2.append((path, f"{folder}/{stem or 'texts'}" if folder else stem or "texts", language, hashes))

    def read(self, entry):
        return read_media(self.scope, entry.ref, max_bytes=MAX_FILE)

    def keys(self, language):
        return {key for rows in self.xml[language].values() for key, _ in rows}

    def all_keys(self, language=None):
        return self.reader.store.localization_keys(self.id, language)

    def heroes(self):
        """Hero classes the source brings or changes: defined ones and folders below ``heroes``."""
        found = {r.data_id for r in self.reader.store.list_refs(source_id=self.id, data_type="hero_class")}
        parts = (e.ref.path.split("/") for e in self.entries)
        return found | {p[1] for p in parts if len(p) > 2 and p[0].casefold() == "heroes"}


class TextToolsReader:
    def __init__(self, store):
        self.store = store
        self._translation = TranslationService(store)

    def read(self, query, *, allowed_sources, scopes, cancelled):
        scopes = tuple(s for s in scopes if s.ref.source_id in allowed_sources)
        target, reference = (query.language or "").casefold(), str(query.filters.get("reference") or "english").casefold()
        if not target or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", reference):
            return failure(ErrorCode.INVALID_INPUT, "alpha.translation.language_required")
        try:
            if query.scope == SCAN_SCOPE:
                return self._ok(self._scan(scopes, target, reference, query.source_filter, cancelled)[0])
            if query.scope == MAKE_SCOPE:
                return self._make(query.filters, scopes, target, reference, cancelled)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        return failure(ErrorCode.UNSUPPORTED, "session.unsupported")

    @staticmethod
    def _ok(data):
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    # -- scan -----------------------------------------------------------
    def _scan(self, scopes, target, reference, wanted, cancelled):
        """(TextScan, {(kind, source id, path): lines}, sources)."""
        revision, languages = self.store.revision, tuple(dict.fromkeys((target, reference, "english")))
        sources = [_Source(self, s, languages, cancelled) for s in scopes]
        have = {language: {key_hash(k) for s in sources for k in s.keys(language)}.union(*(s.compiled[language] for s in sources))
            for language in (target, reference)}
        problems, lines = [], {}

        def add(kind, source, path, count, sample=(), languages=(), rows=()):
            problems.append(TextProblem(kind, source.id, path, count, tuple(sample)[:MAX_SAMPLE], tuple(languages)))
            lines[kind, source.id, path] = tuple(rows)[:MAX_LINES]
        for source in sources:
            if source.base or wanted is not None and source.id not in wanted:
                continue
            if cancelled():
                raise _Cancelled
            for path, count, found in self._loc2_only(source):
                add("LOC2_ONLY", source, path, count, languages=found)
            for path in filter(in_use, self.store.localization_error_paths(source.id)):
                add("BROKEN_XML", source, path, 0)
            for path, rows in source.xml[target].items():
                if not in_use(path):
                    continue
                left = [k for k in dict.fromkeys(k for k, _ in rows) if key_hash(k) not in source.compiled[target] and not _PLATFORM.match(k)]
                if left:
                    add("NOT_BUILT", source, path, len(left), left, (target,))
            if target != reference:
                for path, rows in source.xml[reference].items():
                    if not in_use(path):
                        continue
                    texts = defaultdict(list)
                    for key, text in rows:
                        if key_hash(key) not in have[target] and not _PLATFORM.match(key):
                            texts[key].append(text)
                    if texts:
                        add("MISSING", source, path, len(texts), texts, (target,), (TextLine(k, tuple(t)) for k, t in texts.items()))
            nameless = {key: ident for key, ident in self._names(source.id) if not any(key_hash(key) in h for h in have.values())}
            if nameless:
                add("NO_TEXT", source, "", len(nameless), nameless, (target,), (TextLine(k, (readable(i),)) for k, i in nameless.items()))
        problems.sort(key=lambda p: (str(p.source_id), PROBLEMS.index(p.kind), p.path.casefold()))
        checked = sum(not s.base and (wanted is None or s.id in wanted) for s in sources)
        return (TextScan(tuple(problems), reference, target, checked, tuple(p for s in sources for p in s.unreadable), revision,
            any(s.base for s in sources)), lines, sources)

    @staticmethod
    def _loc2_only(source):
        """(path of the XML to make, texts without an XML line, languages) per compiled table."""
        groups = defaultdict(list)
        for _, stem, language, hashes in source.loc2:
            groups[stem].append((language, hashes))
        named = {language: {key_hash(k) for k in source.all_keys(language)} for language in {x[2] for x in source.loc2}}
        for stem, parts in sorted(groups.items()):
            if not in_use(stem):
                continue
            count = max(len(hashes - named[language]) for language, hashes in parts)
            if count:
                yield stem + ".string_table.xml", count, tuple(sorted(language for language, _ in parts))

    def _names(self, source_id):
        for entity, pattern in _NAMED:
            for ref in self.store.list_refs(source_id=source_id, data_type=entity):
                yield pattern.format(id=ref.data_id), ref.data_id

    # -- make -----------------------------------------------------------
    def _make(self, filters, scopes, target, reference, cancelled):
        kind, source_id, path = filters.get("kind"), str(filters.get("source")), filters.get("path") or ""
        scan, lines, sources = self._scan(scopes, target, reference, None, cancelled)
        problem = next((p for p in scan.problems if (p.kind, str(p.source_id), p.path) == (kind, source_id, path)), None)
        if problem is None:
            return failure(ErrorCode.NOT_FOUND, "alpha.texttools.gone")
        source = next(s for s in sources if s.id == problem.source_id)
        if kind in ("MISSING", "NO_TEXT"):
            rows = lines[kind, source.id, path]
            content = write_table({target: [(r.key, t) for r in rows for t in r.texts]})
            return self._ok(MadeTexts(problem, target, (), rows, (), (), self._preview(content)))
        notes, fixes = [], ()
        try:
            if kind == "LOC2_ONLY":
                content, notes = self._import(source, path, sources, cancelled)
            else:
                content = source.read(next(e for e in source.entries if e.ref.path == path))
                if kind == "BROKEN_XML":
                    repair = repair_table(content)
                    content, fixes = repair.content, repair.fixes
                    notes = [("ENTRIES", sum(map(len, repair.tables.values()))), ("FIXES", repair.fixes_total)]
        except (Loc2Error, OSError, ValueError, StopIteration):
            return failure(ErrorCode.UNSUPPORTED, "alpha.texttools.not_made")
        return self._ok(MadeTexts(problem, target, ((path, content),), (), tuple(notes), fixes, self._preview(content)))

    @staticmethod
    def _preview(content):
        text = content.decode("utf-8", errors="replace").lstrip("\ufeff")
        return text if len(text) <= MAX_PREVIEW else text[:MAX_PREVIEW] + "\n…"

    def _import(self, source, path, sources, cancelled):
        known = known_ids(source.all_keys(), (k for s in sources for k in s.all_keys()), *self._tokens(source, cancelled))
        colours = colour_names(self._colour_names(sources))
        tables, unknown, inexact = {}, set(), 0
        for file, stem, language, _ in source.loc2:
            if stem + ".string_table.xml" != path:
                continue
            table = import_loc2(source.read(next(e for e in source.entries if e.ref.path == file)), language, known, colours)
            tables[language] = [(t.key, t.text) for t in table.texts]
            unknown |= {t.key for t in table.texts if t.key.startswith(UNKNOWN_KEY)}
            inexact += sum(not t.exact for t in table.texts)
        content = write_table(tables)
        table_entries(content)                    # what is offered must be readable again
        notes = [("ENTRIES", sum(map(len, tables.values()))), ("UNKNOWN_ID", len(unknown)), ("INEXACT", inexact)]
        return content, [n for n in notes if n[1]]

    def _tokens(self, source, cancelled):
        """What the mod's texts are named after: the words of its data files and folders, its heroes, their states of mind."""
        words, moods, left = set(), set(), MAX_DATA
        for entry in source.entries:
            words |= tokens_of(entry.ref.path.replace("/", " ").encode())
            if not entry.ref.path.casefold().endswith(_DATA) or entry.size_bytes > left:
                continue
            if cancelled():
                raise _Cancelled
            try:
                found = tokens_of(source.read(entry))
            except (OSError, ValueError):
                continue
            words |= found
            if entry.ref.path.casefold().endswith("trait_library.json"):
                moods |= found
            left -= entry.size_bytes
        return words, source.heroes(), moods

    def _colour_names(self, sources):
        names = set(_SHARED)
        for source in sources:
            for rows in (rows for tables in source.xml.values() for rows in tables.values()):
                names |= {n for _, text in rows if "{colour_start|" in text for n in _COLOUR.findall(text)}
            for entry in source.entries:
                if is_colours(entry.ref.path):
                    try:
                        names |= {d.name for d in read_colours(source.read(entry), entry.ref.path)}
                    except (OSError, ValueError):
                        continue
        return names

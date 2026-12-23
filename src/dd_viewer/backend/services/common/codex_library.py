"""Codex library: catalog provider for skills, virtue/affliction, items, narration, journals, media.

Serves the shared catalog screen and the ``catalog.list`` / ``catalog.get`` commands. It reads only
what is already committed in the index (parsed files, records, localization, inventory): no
filesystem access and no writes. Rules shared with CatalogService: one row per source, nothing is
declared the winner, names fall back to another source and say so, values stay as written, and links
are made only from exact IDs.
"""
from collections import namedtuple
from collections.abc import Mapping
import re
from uuid import uuid5
from weakref import WeakKeyDictionary, ref as weak_ref
from dd_viewer.backend.normalization import codex_library as read
from dd_viewer.backend.services.common.catalog import CatalogService, compare_rows, failure, flatten, _pairs, _text
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.catalog import (CatalogDetail, CatalogItem, CatalogLink, CatalogList, CatalogSection,
    category_for_scope, record_address, MAX_ITEMS, MAX_TEXT)
from dd_viewer.shared.models.codex_draft import DRAFT_TYPES, settings_address
from dd_viewer.shared.models.codex_library import CODEX_IDS, ENTITY_PREFIX, label
from dd_viewer.shared.models.identity import RecordRef, SourceType
from dd_viewer.shared.models.resource_browser import PLAYABLE, resource_address
from dd_viewer.shared.models.snapshot import Verification

MAX_LINKS = 40
MAX_ROWS = 80
MAX_NAME = 80
SKILL_ENTITIES = ("combat_skill", "combat_move_skill", "riposte_skill")
_HERO_PATH = re.compile(r"(?:^|/)heroes/([^/]+)/")
_JOURNAL_KEY = re.compile(r"journal_page_(?:title|text)_(\d+)")
_PARSED_ROLES = frozenset(("camping", "trait", "loot", "provision", "item", "extra_stack", "narration", "load_order", "media_info"))

# One definition of one DataID in one file; the same DataID in two files keeps both.
Definition = namedtuple("Definition", "path payload")
_LIBRARIES = WeakKeyDictionary()


def section(name, rows=(), links=(), note=None):
    return CatalogSection("alpha.codex.section." + name, tuple(rows), tuple(links), "alpha.codex.note." + note if note else None)


class Library:
    """Records of one committed store, built per source on first use and dropped on a new revision."""

    def __init__(self, store):
        self._store = store          # weakref.ref: the cache must not keep a closed store alive
        self._revision, self._cache = None, {}

    def _cached(self, key, build):
        if self._revision != self._store().revision:
            self._revision, self._cache = self._store().revision, {}
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def entries(self, sid):
        return self._cached(("entries", sid), lambda: self._store().list_inventory(sid))

    def files(self, sid, role):
        """((path, parsed), ...) for parsed roles, ((path, entry), ...) for media roles."""
        def build():
            out = []
            for entry in self.entries(sid):
                if read.file_role(entry.ref.path) != role:
                    continue
                if role in _PARSED_ROLES:
                    snapshot = self._store().file_snapshot(entry.ref)
                    if snapshot is not None and snapshot.parsed is not None:
                        out.append((entry.ref.path, snapshot.parsed))
                else:
                    out.append((entry.ref.path, entry))
            return tuple(out)
        return self._cached((role, sid), build)

    def source(self, sid):
        """(SourceType, source_mod_id) of a source, from its first indexed file and record."""
        def build():
            entries = self.entries(sid)
            if not entries:
                return None
            refs = self._store().list_refs(source_id=sid)
            return entries[0].ref.source, refs[0].source_mod_id if refs else None
        return self._cached(("source", sid), build)

    def records(self, sid, category_id):
        """{data_id: (Definition, ...)} of one category in one source."""
        def build():
            out = {}
            for data_id, path, payload in getattr(self, "_read_" + category_id)(sid):
                out.setdefault(data_id, []).append(Definition(path, payload))
            return {k: tuple(v) for k, v in out.items()}
        return self._cached(("records", category_id, sid), build)

    def texts(self, sid, language):
        """{key: text} for the prefixes this library lists by key (subtitles, journal pages)."""
        def build():
            out = {}
            for _, _, key, text in self._store().localization_rows(sid, (language,)):
                if key.startswith(("str_vo_", "journal_page_")):
                    out.setdefault(key, text)
            return out
        return self._cached(("texts", sid, language.casefold()), build)

    def _parsed_records(self, sid, *entities):
        for entity in entities:
            for ref in self._store().list_refs(source_id=sid, data_type=entity):
                snapshot = self._store().get(ref)
                if snapshot is not None and isinstance(snapshot.parsed_data, Mapping):
                    yield ref, snapshot

    # -- category readers: (DataID, file path, payload) ----------------
    def _read_skill(self, sid):
        heroes = {}
        for ref, snapshot in self._parsed_records(sid, *SKILL_ENTITIES):
            path = snapshot.related_files[0].path
            match = _HERO_PATH.search(path)
            if match:
                fields = tuple((k, tuple(v)) for k, v in snapshot.parsed_data.get("fields") or ())
                heroes.setdefault((match.group(1), ref.data_id, path), []).append((ref.entity_type, fields))
        for (hero, skill, path), rows in heroes.items():
            rows.sort(key=lambda r: _number(" ".join(dict(r[1]).get("level", ()))))
            yield f"hero:{hero}:{skill}", path, {"hero": hero, "skill": skill, "node": rows[0][0],
                "levels": tuple(fields for _, fields in rows)}
        for path, parsed in self.files(sid, "camping"):
            for data_id, row in read.camping_skills(parsed):
                yield "camp:" + data_id, path, row
        for ref, snapshot in self._parsed_records(sid, "monster"):
            for skill in snapshot.parsed_data.get("skills") or ():
                yield f"monster:{ref.data_id}:{skill['id']}", snapshot.related_files[0].path, skill

    def _read_affliction(self, sid):
        for path, parsed in self.files(sid, "trait"):
            for data_id, row in read.traits(parsed):
                yield data_id, path, row

    def _read_item(self, sid):
        for path, parsed in self.files(sid, "item"):
            for data_id, row in read.items(parsed):
                yield data_id, path, row

    def _read_narration(self, sid):
        lines = {}
        for path, parsed in self.files(sid, "narration"):
            for data_id, row in read.narration_entries(parsed):
                yield "entry:" + data_id, path, row
                for event in read.narration_events(row):
                    lines.setdefault(read.voice_line(event), path)
        for language in self._store().localization_languages(sid):
            for key in self.texts(sid, language):
                found = read.subtitle_line(key)
                if found:
                    lines.setdefault(found[0], None)
        for line, path in lines.items():
            yield "line:" + line, path, {"line": line}

    def _read_journal(self, sid):
        pages = {}
        for language in self._store().localization_languages(sid):
            for key in self.texts(sid, language):
                match = _JOURNAL_KEY.fullmatch(key)
                if match:
                    pages.setdefault(int(match.group(1)))
        for page in sorted(pages):
            yield str(page), None, {"page": page}

    def _read_media(self, sid):
        for role in ("sound", "video"):
            for path, entry in self.files(sid, role):
                yield path, path, {"kind": role, "size": entry.size_bytes, "format": path.rsplit(".", 1)[-1].casefold()}


def library(store):
    found = _LIBRARIES.get(store)
    if found is None:
        found = _LIBRARIES[store] = Library(weak_ref(store))
    return found


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return -1.0


def _flag(value, language):
    return label("yes" if value else "no", language) if isinstance(value, bool) else _text(value)


def _percent(value):
    """JSON fractions (0.25) as 25%; anything else as written."""
    return f"{value * 100:g}%" if type(value) in (int, float) and 0 <= value <= 1 else _text(value)


def _camp_effect(effect):
    """Name in the effect's text key; loot effects have one text per loot table."""
    kind, sub_type = effect.get("type"), effect.get("sub_type")
    return f"{kind}_{sub_type}" if kind == "loot" and sub_type else kind


class CodexLibraryService:
    def __init__(self, store):
        self._store = store
        self._library = library(store)
        self._catalog = None

    # -- shared helpers -------------------------------------------------
    @property
    def _records(self):
        # Created on first use: CatalogService itself creates this provider.
        if self._catalog is None:
            self._catalog = CatalogService(self._store)
        return self._catalog

    def _ref(self, category_id, sid, data_id):
        source, mod_id = self._library.source(sid)
        return RecordRef(ENTITY_PREFIX + category_id, uuid5(sid, category_id + "\n" + data_id), data_id, source, sid,
            mod_id, self._store.revision)

    @staticmethod
    def _source_label(ref):
        return ref.source.value + (" · " + ref.source_mod_id if ref.source_mod_id else "")

    def _allowed(self, allowed):
        """Allowed sources that have indexed files, original game first."""
        known = [(s, self._library.source(s)) for s in allowed]
        return tuple(s for s, info in sorted((k for k in known if k[1] is not None),
            key=lambda k: (k[1][0] is not SourceType.BASE_GAME, str(k[0]))))

    @staticmethod
    def _name_keys(category_id, data_id, payload):
        if category_id == "skill":
            kind, _, rest = data_id.partition(":")
            if kind == "hero":
                return (f"combat_skill_name_{payload['hero']}_{payload['skill']}",)
            return ("camping_skill_name_" + rest,) if kind == "camp" else ("str_monster_skill_" + payload["id"],)
        if category_id == "affliction":
            first, second = ("virtue", "affliction") if payload.get("overstress_type") == "virtue" else ("affliction", "virtue")
            return (f"str_{first}_name_{data_id}", f"str_{second}_name_{data_id}")
        if category_id == "item":
            return ("str_inventory_title_" + payload["type"] + payload.get("id", ""),)
        if category_id == "narration":
            return ("str_" + data_id[5:] + "_0", "str_" + data_id[5:]) if data_id.startswith("line:") else ()
        if category_id == "journal":
            return ("journal_page_title_" + data_id,)
        stem = data_id.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        return ("str_media_" + stem,) if payload["kind"] == "video" else ()

    @staticmethod
    def _plain_name(category_id, data_id):
        """Shown when no localization entry exists: the readable end of the DataID."""
        if category_id in ("skill", "narration"):
            return data_id.rsplit(":", 1)[-1]
        return data_id.rsplit("/", 1)[-1] if category_id == "media" else data_id

    def _texts(self, wanted, language, allowed):
        """{(source, key): (text, status)}: own source first (language, English), then the others."""
        found, languages = {}, tuple(dict.fromkeys(x.casefold() for x in (language, "english") if x))
        for sid, keys in wanted.items():
            for lang in languages:
                for key, values in self._store.localization_texts(sid, lang, keys).items():
                    if (sid, key) not in found and len(values) == 1 and values[0].strip():
                        found[(sid, key)] = (read.readable(values[0]).strip(), "OK")
        for other in allowed:
            for sid, keys in wanted.items():
                pending = [k for k in keys if (sid, k) not in found] if sid != other else ()
                for lang in languages if pending else ():
                    for key, values in self._store.localization_texts(other, lang, pending).items():
                        if (sid, key) not in found and len(values) == 1 and values[0].strip():
                            found[(sid, key)] = (read.readable(values[0]).strip(), "FALLBACK_SOURCE")
        return found

    def _text(self, sid, key, language, allowed):
        return self._texts({sid: (key,)}, language, allowed).get((sid, key), (None, ""))[0]

    def _names(self, category_id, records, language, allowed):
        """{(source, data_id): (name, status)} for [(source, data_id, payload)]."""
        keys, wanted = {}, {}
        for sid, data_id, payload in records:
            keys[(sid, data_id)] = own = self._name_keys(category_id, data_id, payload)
            wanted.setdefault(sid, []).extend(own)
        found = self._texts(wanted, language, allowed)
        out = {}
        for (sid, data_id), own in keys.items():
            hits = [found[(sid, k)] for k in own if (sid, k) in found]
            hit = min(hits, key=lambda h: h[1] != "OK") if hits else None
            if hit is None:
                out[(sid, data_id)] = (self._plain_name(category_id, data_id), "MISSING")
            else:
                name = " ".join(hit[0].split())
                out[(sid, data_id)] = (name if len(name) <= MAX_NAME else name[:MAX_NAME - 1] + "…", hit[1])
        return out

    def _link(self, category_id, data_id, allowed, language, source_id=None):
        if category_id not in CODEX_IDS:
            return self._records._link(category_id, data_id, allowed, language, source_id)
        return next(iter(self._links(category_id, (data_id,), allowed, language, source_id)), None)

    def _links(self, category_id, ids, allowed, language, source_id=None, limit=MAX_LINKS):
        ids = tuple(dict.fromkeys(ids))
        if category_id not in CODEX_IDS:
            return self._records._links(category_id, ids, allowed, language, source_id, limit)
        order = tuple(dict.fromkeys((*((source_id,) if source_id in allowed else ()), *self._allowed(allowed))))
        rows = []
        for data_id in ids:
            sid = next((s for s in order if data_id in self._library.records(s, category_id)), None)
            if sid is not None:
                rows.append((sid, data_id, self._library.records(sid, category_id)[data_id][0].payload))
            if len(rows) == limit:
                break
        names = self._names(category_id, rows, language, allowed)
        out = []
        for sid, data_id, _ in rows:
            name = names[(sid, data_id)][0]
            tail = self._plain_name(category_id, data_id)
            out.append(CatalogLink(name if name == tail else f"{name} ({tail})", record_address(category_id, data_id, sid),
                category_id, data_id))
        return tuple(out)

    # -- list / find ----------------------------------------------------
    def list(self, query, *, allowed_sources):
        category = category_for_scope(getattr(query, "scope", None))
        if category is None or category.category_id not in CODEX_IDS:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.unknown_category")
        text = (query.text or "").strip()
        if len(text) > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.query_too_long")
        revision, category_id = self._store.revision, category.category_id
        allowed = self._allowed(s for s in allowed_sources if query.source_filter is None or s in query.source_filter)
        records = [(sid, data_id, found[0].payload) for sid in allowed
            for data_id, found in self._library.records(sid, category_id).items()]
        names = self._names(category_id, records, query.language, allowed)
        folded, items = text.casefold(), []
        for sid, data_id, payload in records:
            name, status = names[(sid, data_id)]
            summary = self._summary(category_id, data_id, payload, query.language)
            if folded and not any(folded in part.casefold() for part in (name, data_id, summary)):
                continue
            ref = self._ref(category_id, sid, data_id)
            items.append(CatalogItem(category_id, ref, data_id, name, status, summary, self._source_label(ref)))
        items.sort(key=lambda i: (*self._order(category_id, i), i.data_id.casefold(), i.ref.source.value, str(i.ref.source_id)))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, CatalogList(category_id, tuple(items[:MAX_ITEMS]), revision, len(items),
            len(items) > MAX_ITEMS), verification=Verification.UNVERIFIED)

    @staticmethod
    def _order(category_id, item):
        if category_id == "journal":
            return int(item.data_id), ""
        # Hero skills before camping and monster skills; situations before single lines.
        kinds = ("hero", "camp", "monster", "entry", "line")
        kind = item.data_id.split(":", 1)[0]
        return kinds.index(kind) if category_id in ("skill", "narration") else 0, item.name.casefold()

    def find(self, category_id, data_id, *, allowed_sources, source_id=None):
        if category_id not in CODEX_IDS or not isinstance(data_id, str) or not data_id:
            return ()
        return tuple(self._ref(category_id, sid, data_id) for sid in self._allowed(allowed_sources)
            if (source_id is None or str(sid) == str(source_id)) and data_id in self._library.records(sid, category_id))

    def _summary(self, category_id, data_id, payload, language):
        t = lambda key: label(key, language)
        if category_id == "skill":
            kind = data_id.split(":", 1)[0]
            if kind == "hero":
                fields = dict(payload["levels"][0])
                return " · ".join(x for x in (t("kind.hero"), payload["hero"], " ".join(fields.get("type", ()))) if x)
            if kind == "camp":
                return " · ".join(x for x in (t("kind.camp"), f"{t('cost')} {_text(payload['cost'])}" if "cost" in payload else "") if x)
            return " · ".join(x for x in (t("kind.monster"), data_id.split(":")[1], payload.get("type") or "") if x)
        if category_id == "affliction":
            kind = payload.get("overstress_type")
            return t("kind." + kind) if kind in ("virtue", "affliction") else _text(kind)
        if category_id == "item":
            kind = "item." + payload["type"]
            return self._known(kind, payload["type"], language)
        if category_id == "narration":
            if data_id.startswith("line:"):
                return t("kind.line")
            shown = self._known("on." + data_id[6:], "", language)
            return f"{t('kind.entry')} · {shown + ' · ' if shown else ''}{t('lines')} {len(read.narration_events(payload))}"
        if category_id == "journal":
            return f"{t('page')} {data_id}"
        return f"{t('kind.' + payload['kind'])} · {payload['format']} · {_size(payload['size'])}"

    @staticmethod
    def _known(key, fallback, language):
        try:
            return label(key, language)
        except KeyError:
            return fallback

    # -- detail ---------------------------------------------------------
    def detail(self, ref, *, allowed_sources, language, expected_index_revision=None):
        category_id = ref.entity_type.removeprefix(ENTITY_PREFIX) if isinstance(ref, RecordRef) else None
        if category_id not in CODEX_IDS:
            return failure(ErrorCode.UNSUPPORTED, "alpha.catalog.unknown_category")
        if ref.source_id not in tuple(allowed_sources):
            return failure(ErrorCode.ACCESS_DENIED, "alpha.catalog.scope_denied")
        revision = self._store.revision
        # These refs carry the index revision: after a refresh an old list row is stale.
        if ref.record_revision != revision or expected_index_revision not in (None, revision):
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        allowed, sid = self._allowed(allowed_sources), ref.source_id
        found = self._library.records(sid, category_id).get(ref.data_id) if sid in allowed else None
        if found is None or self._ref(category_id, sid, ref.data_id).record_id != ref.record_id:
            return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")
        context = _Context(sid, ref.data_id, allowed, language)
        sections, description, image_path, extra_files = [], None, None, ()
        build = getattr(self, "_detail_" + category_id)
        for index, definition in enumerate(found):
            own, text, image, files = build(definition.payload, context, repeated=index > 0)
            if index:       # the same DataID is defined again in another file of this source
                own = [section("repeated", ((label("file", language), definition.path or ""),), note="repeated"), *own]
            else:
                description, image_path = text, image
            sections.extend(own)
            extra_files += tuple(files)
        comparison = self._compare(ref, found, allowed, language)
        if comparison is not None:
            sections.append(comparison)
        play = resource_address(ref.data_id, sid) if category_id == "media" and ref.data_id.casefold().endswith(PLAYABLE) else None
        if play is not None:
            sections.insert(0, section("play", (), (CatalogLink(label("play", language), play),)))
        make = _make_mod(category_id, ref, language)
        if make is not None:
            sections.append(make)
        name, status = self._names(category_id, ((sid, ref.data_id, found[0].payload),), language, allowed)[(sid, ref.data_id)]
        others = tuple(CatalogLink(self._source_label(r), record_address(category_id, r.data_id, r.source_id), category_id, r.data_id)
            for r in self.find(category_id, ref.data_id, allowed_sources=allowed) if r.source_id != sid)
        files = tuple(dict.fromkeys(p for p in (*(d.path for d in found), *extra_files) if p))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, CatalogDetail(category_id, ref, ref.data_id, name, status, description,
            self._source_label(ref), tuple(sections), files, revision, others, image_path=image_path),
            verification=Verification.UNVERIFIED)

    def _compare(self, ref, found, allowed, language):
        """Original-vs-mod difference of the file values, as in the other catalog categories."""
        if ref.source is SourceType.BASE_GAME:
            return None
        category_id = ref.entity_type.removeprefix(ENTITY_PREFIX)
        base = next((s for s in allowed if self._library.source(s)[0] is SourceType.BASE_GAME
            and ref.data_id in self._library.records(s, category_id)), None)
        if base is None:
            return None
        if category_id in ("journal", "narration") and found[0].path is None or ref.data_id.startswith("line:"):
            # Only text differs for these: compare what the player reads.
            keys = self._text_keys(category_id, ref.data_id, (base, ref.source_id), language)
            own = lambda sid: {k: self._text(sid, k, language, ()) or "" for k in keys}
            rows = compare_rows(own(base), own(ref.source_id))
        else:
            rows = compare_rows(_comparable(self._library.records(base, category_id)[ref.data_id][0].payload),
                _comparable(found[0].payload))
        link = CatalogLink(self._source_label(self._ref(category_id, base, ref.data_id)),
            record_address(category_id, ref.data_id, base), category_id, ref.data_id)
        note = "same_as_base" if not rows else "compare_truncated" if len(rows) > MAX_ROWS else "compare_as_written"
        return CatalogSection("alpha.catalog.section.compare_base", tuple(rows[:MAX_ROWS]), (link,), "alpha.catalog.note." + note)

    def _text_keys(self, category_id, data_id, sources, language):
        if category_id == "journal":
            return "journal_page_title_" + data_id, "journal_page_text_" + data_id
        return tuple(dict.fromkeys(key for sid in sources for _, key in self._subtitle_keys(sid, data_id[5:], language)))

    # skills
    def _detail_skill(self, payload, c, *, repeated):
        return getattr(self, "_skill_" + c.data_id.split(":", 1)[0])(payload, c)

    def _position_rows(self, launch, target, language):
        t = lambda key: label(key, language)
        rows = []
        place = read.position_text(launch) if launch else None
        if place:
            rows.append((t("position"), f"{place[2]} {t('rank')}"))
        aim = read.position_text(target) if target is not None else None
        if aim:
            side, how, ranks = aim
            rows.append((t("target"), t("self") if side == "self" else f"{t(side)} {ranks} {t('rank')} · {t(how)}"))
        return rows

    def _skill_hero(self, payload, c):
        t = lambda key: label(key, c.language)
        levels = [dict(fields) for fields in payload["levels"]]
        first = {k: " ".join(v) for k, v in levels[0].items()}
        rows = [(t("hero"), payload["hero"])] + ([(t("type"), first["type"])] if first.get("type") else [])
        rows += self._position_rows(first.get("launch"), first.get("target"), c.language)
        sections = [section("basic", rows)]
        # A field that is the same on every level is listed once; the rest is shown per level.
        shown = ("id", "level", "type", "effect")
        names = tuple(dict.fromkeys(k for level in levels for k in level if k not in shown))
        fixed = tuple(k for k in names if len({level.get(k) for level in levels}) == 1)
        changing = tuple(k for k in names if k not in fixed)
        if len(levels) > 1 and changing:
            sections.append(section("levels", tuple((f"{t('level')} {' '.join(level.get('level', ('?',)))}",
                " · ".join(f"{k} {' '.join(level[k])}" for k in changing if k in level)) for level in levels), note="as_written"))
        fixed_rows = tuple((k, " ".join(levels[0][k])) for k in fixed)
        if fixed_rows:
            sections.append(section("values", fixed_rows, note="as_written"))
        effects = [(level.get("level", ("?",)), level.get("effect", ())) for level in levels if level.get("effect")]
        ids = [e for level in levels for k, v in level.items() if k == "effect" or k.endswith("_effects") for e in v if e.strip()]
        if ids:
            sections.append(section("effects", tuple((f"{t('level')} {' '.join(n)}", ", ".join(e)) for n, e in effects),
                self._links("effect", ids, c.allowed, c.language, c.source_id)))
        return sections, None, None, ()

    def _skill_camp(self, payload, c):
        t = lambda key: label(key, c.language)
        classes = tuple(x for x in payload.get("hero_classes") or () if isinstance(x, str))
        rows = [(t("cost"), _text(payload.get("cost"))), (t("use_limit"), _text(payload.get("use_limit"))),
            (t("level"), _text(payload.get("level"))), (t("classes"), ", ".join(classes) or t("every_class"))]
        sections = [section("basic", ((k, v) for k, v in rows if v))]
        effects, buffs, keys = [e for e in payload.get("effects") or () if isinstance(e, dict)], [], {}
        for effect in effects:
            keys.update({(kind, name): f"camping_skill_{kind}_{name}" for kind, names in (("selection", (effect.get("selection"),)),
                ("requirement", effect.get("requirements") or ()), ("effect", (_camp_effect(effect),))) for name in names if name})
        texts = self._texts({c.source_id: tuple(keys.values())}, c.language, c.allowed)
        say = lambda kind, name: texts.get((c.source_id, keys.get((kind, name))), (_text(name), ""))[0]
        lines = []
        for number, effect in enumerate(effects, 1):
            chance = effect.get("chance") if isinstance(effect.get("chance"), dict) else {}
            # The game's own sentence when its number can be filled in; the file values otherwise.
            sentence = texts.get((c.source_id, keys.get(("effect", _camp_effect(effect)))), (None, ""))[0]
            sentence = read.camping_effect_text(sentence, effect) if sentence else None
            what = [sentence] if sentence else [t("buff") if effect.get("type") == "buff" else _text(effect.get("type")),
                _text(effect.get("sub_type")), _text(effect.get("amount"))]
            parts = [say("selection", effect.get("selection")).rstrip(" :"), *what, f"{t('chance')} {_percent(chance['amount'])}" if "amount" in chance else "",
                " ".join([t("condition"), *(say("requirement", r) for r in effect["requirements"])]) if effect.get("requirements") else ""]
            lines.append((str(number), " · ".join(p for p in parts if p)))
            if effect.get("type") == "buff" and effect.get("sub_type"):
                buffs.append(effect["sub_type"])
        if lines:
            links = self._links("buff", buffs, c.allowed, c.language, c.source_id)
            sections.append(section("effects", lines, links, "buff_by_name" if links else "as_written"))
        costs = []
        for need in payload.get("upgrade_requirements") or ():
            if isinstance(need, dict):
                costs.append((_text(need.get("code")), ", ".join(f"{_text(x.get('type'))} {_text(x.get('amount'))}"
                    for x in need.get("currency_cost") or () if isinstance(x, dict))))
        if costs:
            sections.append(section("upgrade_cost", costs))
        icon = f"raid/camping/skill_icons/camp_skill_{payload['id']}.png"
        image = min((e.ref.path for e in self._library.entries(c.source_id) if read.in_folder(e.ref.path, icon)), key=len, default=None)
        return sections, None, image, ()

    def _skill_monster(self, payload, c):
        t = lambda key: label(key, c.language)
        monster = c.data_id.split(":")[1]
        link = self._link("monster", monster, c.allowed, c.language, c.source_id)
        rows = [(t("monster"), monster)] + ([(t("type"), payload["type"])] if payload.get("type") else [])
        rows += self._position_rows(payload.get("launch"), payload.get("target"), c.language)
        sections = [section("basic", rows, (link,) if link else ())]
        values = tuple((k, _text(v)) for k, v in payload.items() if k not in ("id", "type", "effects") and _text(v))
        if values:
            sections.append(section("values", values, note="as_written"))
        effects = tuple(e for e in payload.get("effects") or () if e.strip())
        if effects:
            sections.append(section("effects", ((str(i), e) for i, e in enumerate(effects, 1)),
                self._links("effect", effects, c.allowed, c.language, c.source_id)))
        return sections, None, None, ()

    # virtue / affliction
    def _detail_affliction(self, payload, c, *, repeated):
        t = lambda key: label(key, c.language)
        kind = payload.get("overstress_type")
        rows = [(t("type"), self._summary("affliction", c.data_id, payload, c.language))]
        rows += [(t(name), show(payload[key])) for name, key, show in (
            ("generated", "is_generated", lambda v: _flag(v, c.language)),
            ("generate_modifier", "generate_chance_modifier", _text), ("keep_loot", "keep_loot", lambda v: _flag(v, c.language)),
            ("curio_tag", "curio_tag", _text), ("curio_chance", "curio_tag_chance", _percent)) if _text(payload.get(key)) != ""]
        sections = [section("basic", rows)]
        buffs = tuple(b for b in payload.get("buff_ids") or () if isinstance(b, str) and b)
        if buffs:
            sections.append(CatalogSection("alpha.catalog.section.buffs", tuple((str(i), b) for i, b in enumerate(buffs, 1)),
                self._links("buff", buffs, c.allowed, c.language, c.source_id)))
        for key, title in (("combat_start_turn_act_outs", "turn_acts"), ("reaction_act_outs", "reactions")):
            acts, effects = [], []
            for act in payload.get(key) or ():
                if not isinstance(act, dict):
                    continue
                data = act.get("data") if isinstance(act.get("data"), dict) else {}
                parts = [f"{t('chance')} {_text(act.get('chance'))}", *(f"{k} {_text(v)}" for k, v in data.items() if _text(v)),
                    *(f"{k} {_text(v)}" for k, v in act.items() if k not in ("id", "chance", "data") and _text(v))]
                acts.append((_text(act.get("id")), " · ".join(parts)))
                effects += [v for k, v in data.items() if k in ("effect", "string_value") and isinstance(v, str) and v]
            if acts:
                sections.append(section(title, acts, self._links("effect", effects, c.allowed, c.language, c.source_id), "act_chance"))
        tagged = self._tagged_curios(payload.get("curio_tag"), c)
        if tagged:
            sections.append(tagged)
        spoken = self._store.localization_texts(c.source_id, c.language, (f"str_afflicted_{c.data_id}", f"str_virtued_{c.data_id}"))
        lines = [text for values in spoken.values() for text in map(read.readable, values) if text.strip()]
        if lines:
            sections.append(section("barks", ((str(i), line) for i, line in enumerate(lines[:MAX_ROWS], 1))))
        order = ("virtue", "affliction") if kind == "virtue" else ("affliction", "virtue")
        description = next((d for d in (self._text(c.source_id, f"str_{k}_description_{c.data_id}", c.language, c.allowed)
            for k in order) if d), None)
        return sections, description, None, ()

    def _tagged_curios(self, tag, c):
        """Curios that carry the tag this trait or quirk is drawn to (the file's special value "All" is not expanded)."""
        if not isinstance(tag, str) or tag.strip().casefold() in ("", "none"):
            return None
        same = lambda parsed: tag.casefold() in [x.casefold() for x in parsed.get("tags") or ()]
        links, more = self._records._used_by("curio", same, c.allowed, c.language)
        return section("tagged_curios", ((label("curio_tag", c.language), tag),), links, "more_links" if more else None) if links else None

    # items
    def _detail_item(self, payload, c, *, repeated):
        t = lambda key: label(key, c.language)
        names = {"base_stack_limit": "stack", "purchase_gold_value": "buy", "sell_gold_value": "sell"}
        rows = [(t("type"), self._known("item." + payload["type"], payload["type"], c.language))]
        rows += [(t(label_key), payload[key]) for key, label_key in names.items() if payload.get(key)]
        sections = [section("basic", rows)]
        others = tuple((k, v) for k, v in payload.items() if k not in ("type", "id", *names) and v)
        if others:
            sections.append(section("values", others, note="as_written"))
        title = f"{payload['type']}{payload.get('id', '')}"
        description = self._text(c.source_id, "str_inventory_description_" + title, c.language, c.allowed)
        if repeated:
            return sections, description, None, ()
        extra = [(row.get("id", ""), row.get("amount", "")) for sid in c.allowed for _, parsed in self._library.files(sid, "extra_stack")
            for row in read.extra_stacks(parsed) if read.item_id(row.get("item_type", ""), row.get("item_id", "")) == c.data_id]
        if extra:
            sections.append(section("extra_stack", dict.fromkeys(extra)))
        given = []
        for sid in c.allowed:
            for _, parsed in self._library.files(sid, "provision"):
                for name, index, data_id, amount in read.provision_rows(parsed):
                    if data_id == c.data_id:
                        where = t("shop") if name.startswith("default_store") else t("start") if name.startswith("raid_starting") else name
                        given.append((f"{where} · {t('list')} {index + 1}", f"{t('amount')} {_text(amount)}"))
        if given:
            sections.append(section("provision", given[:MAX_ROWS], note="as_written"))
        loot = self._loot_rows(lambda kind, data: kind == "item" and
            read.item_id(_text(data.get("type")), _text(data.get("id"))) == c.data_id, c)
        if loot:
            sections.append(loot)
        # Curio files name the supply by its id only; other item kinds are never guessed from a name.
        used = payload.get("id") if payload["type"] == "supply" else "provision" if payload["type"] == "provision" else None
        if used:
            links, more = self._records._used_by("curio",
                lambda parsed: any(i.get("item") == used for i in parsed.get("items") or ()), c.allowed, c.language)
            if links:
                sections.append(section("used_on_curios", (), links, "more_links" if more else None))
        return sections, description, self._item_icon(payload, c.source_id), ()

    def _item_icon(self, payload, sid):
        """Icon file that exists in this source: exact name, else the first numbered stack picture."""
        kind, stem = payload["type"], f"inv_{payload['type']}+{payload.get('id', '')}"
        pattern = re.compile(r"(?:dlc/(?:.+/)?)?" + re.escape(f"panels/icons_equip/{kind}/{stem}") + r"(?:_(\d+))?\.png", re.IGNORECASE)
        found = [(int(m.group(1) or -1), e.ref.path) for e in self._library.entries(sid) for m in (pattern.fullmatch(e.ref.path),) if m]
        return min(found)[1] if found else None

    def _loot_rows(self, match, c):
        """Loot tables with a matching direct entry. Weights are per table, not final drop rates."""
        t, rows = (lambda key: label(key, c.language)), []
        for sid in c.allowed:
            for _, parsed in self._library.files(sid, "loot"):
                for table in read.loot_tables(parsed):
                    entries = tuple(e for e in table.get("entries") or () if isinstance(e, dict))
                    total = sum(e["chances"] for e in entries if type(e.get("chances")) in (int, float))
                    for entry in entries:
                        data = entry.get("data") if isinstance(entry.get("data"), dict) else {}
                        if match(entry.get("type"), data):
                            where = [table["id"], f"{t('difficulty')} {_text(table['difficulty'])}" if "difficulty" in table else "",
                                f"{t('dungeon')} {table['dungeon']}" if table.get("dungeon") else ""]
                            facts = [f"{t('weight')} {_text(entry.get('chances'))}/{_text(total)}",
                                f"{t('amount')} {_text(data['amount'])}" if "amount" in data else "", self._source_kind(sid)]
                            rows.append((" · ".join(x for x in where if x), " · ".join(x for x in facts if x)))
        rows = tuple(dict.fromkeys(rows))
        if not rows:
            return None
        return section("loot", rows[:MAX_ROWS], note="loot_truncated" if len(rows) > MAX_ROWS else "loot_weight")

    def _source_kind(self, sid):
        return self._library.source(sid)[0].value

    # narration
    def _subtitle_keys(self, sid, line, language):
        """((part number, key), ...) of one voice line in one source and language."""
        found = []
        for key in self._library.texts(sid, language):
            parsed = read.subtitle_line(key)
            if parsed and parsed[0] == line:
                found.append((parsed[1], key))
        return sorted(found)

    def _subtitle(self, line, c):
        for sid in dict.fromkeys((c.source_id, *c.allowed)):
            for language in dict.fromkeys((c.language, "english")):
                texts = self._library.texts(sid, language)
                parts = [read.readable(texts[key]).strip() for _, key in self._subtitle_keys(sid, line, language)]
                if any(parts):
                    return " ".join(p for p in parts if p)
        return ""

    def _detail_narration(self, payload, c, *, repeated):
        t = lambda key: label(key, c.language)
        if c.data_id.startswith("line:"):
            line = c.data_id[5:]
            entries = ["entry:" + data_id for sid in c.allowed for _, parsed in self._library.files(sid, "narration")
                for data_id, row in read.narration_entries(parsed) if line in map(read.voice_line, read.narration_events(row))]
            sections = [section("basic", ((t("event"), line),))]
            when = [(self._known("on." + data_id, data_id, c.language), " · ".join(f"{t(k) if k == 'chance' else k} "
                    + (", ".join(map(_text, v)) if isinstance(v, tuple) else _text(v)) for k, v in facts))
                for sid in c.allowed for _, parsed in self._library.files(sid, "narration")
                for data_id, row in read.narration_entries(parsed) for facts in read.line_conditions(row, line)]
            links = self._links("narration", entries, c.allowed, c.language, c.source_id)
            if links:
                sections.append(section("said_when", tuple(dict.fromkeys(when))[:MAX_ROWS], links, "more_links" if len(set(entries)) > MAX_LINKS else None))
            return sections, self._subtitle(line, c) or None, None, ()
        events = read.narration_events(payload)
        rows = tuple((read.voice_line(event), self._subtitle(read.voice_line(event), c)) for event in events)
        sections = []
        if rows:
            sections.append(section("lines", rows[:MAX_ROWS], self._links("narration", ("line:" + read.voice_line(e) for e in events),
                c.allowed, c.language, c.source_id), "more_links" if len(rows) > MAX_LINKS else None))
        # The settings of each line are shown on the line itself.
        values = tuple((k, _text(v)) for k, v in payload.items() if k not in ("id", "audio_events") and _text(v))
        if values:
            sections.append(section("values", values[:MAX_ROWS], note="as_written"))
        return sections, None, None, ()

    # journals
    def _detail_journal(self, payload, c, *, repeated):
        t, page = (lambda key: label(key, c.language)), payload["page"]
        def covers(kind, data):
            if kind != "journal_page":
                return False
            if type(data.get("specific_page_index")) is int:
                return data["specific_page_index"] == page
            low, high = data.get("min_page_index"), data.get("max_page_index")
            return type(low) is int and type(high) is int and low <= page <= high
        sections = [section("basic", ((t("page"), str(page)),))]
        near = self._links("journal", (str(page - 1), str(page + 1)), c.allowed, c.language, c.source_id)
        if near:
            sections.append(section("near_pages", (), near))
        loot = self._loot_rows(covers, c)
        if loot:
            sections.append(loot)
        return sections, self._text(c.source_id, f"journal_page_text_{page}", c.language, c.allowed), None, ()

    # media
    def _detail_media(self, payload, c, *, repeated):
        t, path = (lambda key: label(key, c.language)), c.data_id
        rows = [(t("type"), t("kind." + payload["kind"])), (t("format"), payload["format"]), (t("size"), _size(payload["size"]))]
        stem = path.rsplit(".", 1)[0].casefold()
        subtitles = tuple(p for p, _ in self._library.files(c.source_id, "subtitle") if p.rsplit(".", 1)[0].casefold() == stem)
        rows += [(t("subtitle"), p) for p in subtitles]
        sections = [section("basic", rows, note="bank_playback" if payload["format"] in ("bank", "fsb") else "no_playback")]
        name = path.casefold().rsplit("/", 1)[-1]
        order = tuple((p, str(i)) for p, parsed in self._library.files(c.source_id, "load_order")
            for i, listed in enumerate(read.load_order(parsed), 1) if listed.casefold().rsplit("/", 1)[-1] == name)
        if order and payload["kind"] == "sound":
            sections.append(section("load_order", order))
        for info_path, parsed in self._library.files(c.source_id, "media_info") if payload["kind"] == "video" else ():
            for video in read.media_videos(parsed):
                listed = _text(video.get("video_name")).casefold().rsplit("/", 1)[-1]
                if listed and listed in (name, name.rsplit(".", 1)[0]):
                    sections.append(section("ancestor_statue", ((k, v) for k, v in flatten(video).items() if v), note="as_written"))
                    subtitles += (info_path,)
        # A video's subtitles are the str_vo_<name>_<n> texts; the .sub file holds only their times.
        spoken = self._subtitle("vo_" + name.rsplit(".", 1)[0], c) if payload["kind"] == "video" else ""
        return sections, spoken or None, None, subtitles


_Context = namedtuple("_Context", "source_id data_id allowed language")


def _comparable(payload):
    if "levels" in payload:
        return {"levels": tuple({k: " ".join(v) for k, v in fields} for fields in payload["levels"])}
    return payload


def _size(count):
    return f"{count} B" if count < 1024 else f"{count / 1024:.1f} KB" if count < 1024 ** 2 else f"{count / 1024 ** 2:.1f} MB"


def _make_mod(category_id, ref, language):
    """Button to Codex Settings for the record types it can make."""
    kind = next((k for k in DRAFT_TYPES if k.category_id == category_id and k.has_list and k.draft_id(ref.data_id) is not None), None)
    if kind is None:
        return None
    return section("make_mod", (), (CatalogLink(label("make_mod", language),
        settings_address(kind.type_id, kind.draft_id(ref.data_id), ref.source_id)),))


def create(store):
    return CodexLibraryService(store)


# -- extra sections of the existing categories ----------------------------
def extra_sections(category_id, ref, snapshot, allowed, language, store):
    """Sections appended to trinket, quirk, disease, buff and effect details."""
    build = _EXTRA.get(category_id)
    if build is None:
        return ()
    service = CodexLibraryService(store)
    context = _Context(ref.source_id, ref.data_id, service._allowed(allowed), language)
    return tuple(s for s in (*build(service, snapshot.parsed_data, context), _make_mod(category_id, ref, language)) if s is not None)


def _capped(service, name, category_id, ids, c):
    ids = tuple(dict.fromkeys(ids))
    links = service._links(category_id, ids, c.allowed, c.language, c.source_id)
    return section(name, (), links, "more_links" if len(ids) > MAX_LINKS else None) if links else None


def _using(service, category_id, uses, c):
    return [data_id for sid in c.allowed for data_id, found in service._library.records(sid, category_id).items()
        if any(uses(data_id, d.payload) for d in found)]


def _trinket_sections(service, parsed, c):
    definition = _pairs(parsed.get("definition"))
    rarity = definition.get("rarity")
    if rarity:
        yield service._loot_rows(lambda kind, data: kind == "trinket" and data.get("rarity") == rarity, c)
    set_id = parsed.get("set_id")
    if set_id:
        links, more = service._records._used_by("trinket", lambda p: p.get("set_id") == set_id, c.allowed, c.language)
        links = tuple(l for l in links if l.data_id != c.data_id)
        yield section("set_members", (), links, "more_links" if more else None) if links else None


def _quirk_sections(service, parsed, c):
    definition = _pairs(parsed.get("definition"))
    shown = ("id", "is_positive", "is_disease", "classification", "keep_loot", "random_chance", "buffs", "incompatible_quirks")
    rows = tuple((k, v) for k, v in flatten({k: v for k, v in definition.items() if k not in shown}).items() if v)
    yield section("values", rows[:MAX_ROWS], note="as_written") if rows else None
    yield service._tagged_curios(definition.get("curio_tag"), c)


def _buff_sections(service, parsed, c):
    yield _capped(service, "used_by_traits", "affliction", _using(service, "affliction",
        lambda _, p: c.data_id in (p.get("buff_ids") or ()), c), c)
    yield _capped(service, "used_by_camping", "skill", _using(service, "skill", lambda i, p: i.startswith("camp:") and any(
        isinstance(e, dict) and e.get("type") == "buff" and e.get("sub_type") == c.data_id for e in p.get("effects") or ()), c), c)


def _effect_sections(service, parsed, c):
    yield _capped(service, "used_by_hero_skills", "skill", _using(service, "skill", lambda i, p: i.startswith("hero:") and any(
        c.data_id in values for fields in p["levels"] for k, values in fields if k == "effect" or k.endswith("_effects")), c), c)
    yield _capped(service, "used_by_traits", "affliction", _using(service, "affliction", lambda _, p: any(
        isinstance(a, dict) and isinstance(a.get("data"), dict) and c.data_id in (a["data"].get("effect"), a["data"].get("string_value"))
        for key in ("combat_start_turn_act_outs", "reaction_act_outs") for a in p.get(key) or ()), c), c)


_EXTRA = {"trinket": _trinket_sections, "quirk": _quirk_sections, "disease": _quirk_sections, "buff": _buff_sections,
    "effect": _effect_sections}

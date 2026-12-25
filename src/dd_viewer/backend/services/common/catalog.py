"""Catalog read service (V1 viewer breadth for non-hero categories).

Reads committed index records only (no filesystem, no UI). One service answers list and
detail for every catalog category and builds the links between them as internal dd1://
addresses, so buttons, the API and MCP can share the same entry points
(commands ``catalog.list`` / ``catalog.get``).

Rules kept from the index contracts:
- every item is one exact record from one source; when a mod repeats a base ID both rows are
  listed with their source (no winner is chosen here);
- display names come from the observed localization key of the category; when the record's
  own source has no entry, other allowed sources are tried and the name is marked
  FALLBACK_SOURCE; otherwise the DataID is shown (MISSING);
- values are shown as written; spawn odds, effective stats and game rules are not computed.
"""
from collections.abc import Mapping
from dataclasses import replace
import re
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode, ErrorCategory, Severity, ErrorInfo
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import (CATEGORY_BY_ID, CATEGORY_BY_ENTITY, CatalogItem, CatalogList,
    CatalogDetail, CatalogSection, CatalogLink, category_for_scope, record_address, search_address, MAX_TEXT, MAX_ITEMS)
from dd_viewer.shared.models.identity import RecordRef, SourceType
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "catalog.list": {"access": "read", "summary": "List records of one catalog category"},
    "catalog.get": {"access": "read", "summary": "Detail of one catalog record with links"},
}


def failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


def _pairs(value):
    """Index JSON projection {"object_pairs": ...} → dict (first key wins), else {}."""
    if isinstance(value, Mapping) and "object_pairs" in value:
        out = {}
        for k, v in value["object_pairs"]:
            out.setdefault(k, v)
        return out
    return {}


def _text(value):
    if isinstance(value, Mapping) and "object_pairs" in value:
        return "{" + ", ".join(f"{k}: {_text(v)}" for k, v in value["object_pairs"]) + "}"
    if isinstance(value, (tuple, list)):
        return ", ".join(_text(v) for v in value)
    if isinstance(value, bool):
        return "true" if value else "false"
    return "" if value is None else str(value)


def _file_title(name, status, snapshot):
    """No localization entry: use a title written in the definition file itself (curio table), if any."""
    if status == "MISSING" and snapshot is not None and isinstance(snapshot.parsed_data, Mapping):
        title = snapshot.parsed_data.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip(), "FILE_TITLE"
    return name, status


COMPARE_SKIP = frozenset(("nodes",))     # monster raw nodes repeat the parsed facts
MAX_COMPARE_ROWS = 80
MAX_LINKS = 40


def flatten(value, prefix=""):
    """Parsed record -> {dotted path: text}. Lists keep their order as [i]; objects by key."""
    out = {}
    if isinstance(value, Mapping) and "object_pairs" in value:
        value = _pairs(value)
    if isinstance(value, Mapping):
        for k, v in value.items():
            if not prefix and k in COMPARE_SKIP:
                continue
            out.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(value, (tuple, list)) and value and all(not isinstance(v, (Mapping, tuple, list)) for v in value):
        out[prefix] = _text(value)
    elif isinstance(value, (tuple, list)):
        for i, v in enumerate(value):
            out.update(flatten(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = _text(value)
    return out


def compare_rows(base, other):
    """Rows (path, "original → mod") for changed, added (∅ → v) and removed (v → ∅) values."""
    a, b = flatten(base), flatten(other)
    rows = []
    for key in list(dict.fromkeys((*a, *b))):
        left, right = a.get(key), b.get(key)
        if left != right:
            rows.append((key, f"{left if left not in (None, '') else '∅'} → {right if right not in (None, '') else '∅'}"))
    return rows


_MARKUP = re.compile(r"\{[^{}]*\}")
WORD_KEYS = {"enemy_type": "enemy_type_name_{}", "rarity": "trinket_rarity_{}", "hero": "hero_class_name_{}",
             "dungeon": "dungeon_name_{}"}


def game_words(store, sources, language, kind, ids):
    """{id: word the game shows for it}, from the first source that names it; an id nobody names is left out."""
    keys, out = {WORD_KEYS[kind].format(i): i for i in ids if i}, {}
    for lang in dict.fromkeys(x.casefold() for x in (language, "english") if x):
        for source in sources:
            missing = [k for k, i in keys.items() if i not in out]
            if not missing:
                return out
            for key, values in store.localization_texts(source, lang, missing).items():
                word = _MARKUP.sub("", values[0]).strip() if values else ""
                if word:
                    out[keys[key]] = word
    return out


class CatalogService:
    def __init__(self, store):
        self._store = store
        # Screen modules (dd_viewer.modules): extra categories served by their own provider,
        # and extra sections for existing categories.
        from dd_viewer.modules import modules, load
        self._providers, self._section_hooks = {}, []
        for m in modules():
            if m.catalog_provider:
                provider = load(m.catalog_provider)(store)
                self._providers.update((d["category_id"], provider) for d in m.categories)
            if m.catalog_sections:
                self._section_hooks.append(load(m.catalog_sections))

    @property
    def store(self):
        return self._store

    # -- helpers ------------------------------------------------------
    def _kept(self, key, build):
        """Values derived from the index, kept until the store is written again.
        A detail with many links used to rebuild whole lists once per linked id."""
        stamp = getattr(self._store, "change_stamp", None)
        if stamp is None:  # stores without a stamp (test doubles): no caching
            return build()
        cache = getattr(self, "_cache", None)
        if cache is None or cache[0] != stamp:
            cache = self._cache = (stamp, {})
        if key not in cache[1]:
            cache[1][key] = build()
        return cache[1][key]

    def _typed(self, entity):
        """All refs of one data type."""
        return self._kept(("refs", entity), lambda: tuple(self._store.list_refs(data_type=entity)))

    def _parsed(self, entity):
        """(ref, parsed_data) of one data type, for "used by" scans."""
        def build():
            rows = []
            for r in self._typed(entity):
                snap = self._store.get(r)
                if snap is not None:
                    rows.append((r, snap.parsed_data))
            return tuple(rows)
        return self._kept(("parsed", entity), build)

    def _refs(self, category, allowed):
        allowed = set(allowed)
        refs = []
        for entity in category.entity_types:
            refs.extend(r for r in self._typed(entity) if r.source_id in allowed)
        return refs

    def _names(self, category, refs, language, allowed):
        """{(source_id, data_id): (text, status)} using one batched lookup per source."""
        wanted = {}
        for ref in refs:
            wanted.setdefault(ref.source_id, set()).add(ref.data_id)
        found = {}
        languages = tuple(dict.fromkeys(x.casefold() for x in (language, "english") if x))
        for sid, ids in wanted.items():
            keys = {category.name_for(i): i for i in ids if category.name_key}
            for lang in languages:
                texts = self._store.localization_texts(sid, lang, keys)
                for key, values in texts.items():
                    if (sid, keys[key]) not in found and len(values) == 1 and values[0].strip():
                        found[(sid, keys[key])] = (values[0], "OK")
        missing = [(sid, i) for sid, ids in wanted.items() for i in ids if (sid, i) not in found]
        if missing and category.name_key:
            for other in allowed:
                pending = [(sid, i) for sid, i in missing if (sid, i) not in found and sid != other]
                if not pending:
                    continue
                keys = {category.name_for(i): i for _, i in pending}
                for lang in languages:
                    texts = self._store.localization_texts(other, lang, keys)
                    for sid, i in pending:
                        values = texts.get(category.name_for(i))
                        if (sid, i) not in found and values and len(values) == 1 and values[0].strip():
                            found[(sid, i)] = (values[0], "FALLBACK_SOURCE")
        return found

    def _one_text(self, sid, language, key, allowed):
        if not key:
            return None
        for source in (sid, *[s for s in allowed if s != sid]):
            for lang in dict.fromkeys(x.casefold() for x in (language, "english") if x):
                values = self._store.localization_texts(source, lang, (key,)).get(key)
                if values and len(values) == 1 and values[0].strip():
                    return values[0]
        return None

    @staticmethod
    def _source_label(ref):
        return ref.source.value + (" · " + ref.source_mod_id if ref.source_mod_id else "")

    # -- list ---------------------------------------------------------
    def list(self, query, *, allowed_sources):
        category = category_for_scope(getattr(query, "scope", None))
        if category is None:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.unknown_category")
        if category.category_id in self._providers:
            return self._providers[category.category_id].list(query, allowed_sources=allowed_sources)
        text = (query.text or "").strip()
        if len(text) > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.query_too_long")
        allowed = tuple(allowed_sources) if query.source_filter is None else tuple(
            s for s in query.source_filter if s in set(allowed_sources))
        revision = self._store.revision
        refs = self._refs(category, allowed)
        # Dungeons span three entity types; one row per (source, dungeon id), dungeon.json first.
        primary = {}
        for ref in sorted(refs, key=lambda r: (category.entity_types.index(r.entity_type), r.data_id)):
            primary.setdefault((ref.source_id, ref.data_id), ref)
        refs = list(primary.values())
        names = self._names(category, refs, query.language, allowed)
        folded = text.casefold()
        items, parsed = [], {}
        for ref in refs:
            name, status = names.get((ref.source_id, ref.data_id), (ref.data_id, "MISSING"))
            snapshot = self._store.get(ref)
            name, status = _file_title(name, status, snapshot)
            summary = self._summary(category.category_id, snapshot.parsed_data if snapshot else {})
            if folded and folded not in name.casefold() and folded not in ref.data_id.casefold() and folded not in summary.casefold():
                continue
            parsed[ref] = snapshot.parsed_data if snapshot is not None and isinstance(snapshot.parsed_data, Mapping) else {}
            items.append(CatalogItem(category.category_id, ref, ref.data_id, name, status, summary, self._source_label(ref)))
        items = self._with_facts(category.category_id, items, parsed, query.language, allowed)
        items.sort(key=lambda i: (i.name.casefold(), i.data_id.casefold(), i.ref.source.value, str(i.ref.source_id)))
        total = len(items)
        data = CatalogList(category.category_id, tuple(items[:MAX_ITEMS]), revision, total, total > MAX_ITEMS)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    def _with_facts(self, category_id, items, parsed, language, allowed):
        """Notes and columns of a list. Words come from the game's own texts; without one the value stays as written."""
        if category_id not in ("monster", "trinket", "quirk", "dungeon"):
            return items
        words = lambda kind, ids: game_words(self._store, allowed, language, kind, {str(i) for i in ids})
        if category_id == "monster":
            types = words("enemy_type", (t for p in parsed.values() for t in p.get("enemy_types") or ()))
            def facts(p):
                stats = p.get("stats") or {}
                return ", ".join(types.get(t, t) for t in p.get("enemy_types") or ()), tuple((k, stats[k]) for k in ("hp", "spd") if k in stats)
        elif category_id == "trinket":
            rarity = lambda p: _text(_pairs(p.get("definition")).get("rarity"))
            named, heroes = words("rarity", map(rarity, parsed.values())), words("hero", (h for p in parsed.values() for h in p.get("class_ids") or ()))
            def facts(p):
                value = rarity(p)
                return ", ".join(heroes.get(h, h) for h in p.get("class_ids") or ()), (("rarity", named.get(value, value)),)
        elif category_id == "quirk":
            facts = lambda p: ("", () if p.get("is_positive") is None else (("quirk", "positive" if p["is_positive"] else "negative"),))
        else:
            facts = lambda p: ("", (("groups", str(len(p["groups"]))),) if isinstance(p.get("groups"), tuple) else ())
        out = []
        for item in items:
            note, columns = facts(parsed[item.ref])
            out.append(replace(item, note=note, facts=columns))
        return out

    def find(self, category_id, data_id, *, allowed_sources, source_id=None):
        """Exact DataID lookup used by addresses (?id=). Several sources → several refs."""
        category = CATEGORY_BY_ID.get(category_id)
        if category is None or not isinstance(data_id, str) or not data_id:
            return ()
        if category_id in self._providers:
            return self._providers[category_id].find(category_id, data_id, allowed_sources=allowed_sources, source_id=source_id)
        refs = [r for r in self._refs(category, allowed_sources) if r.data_id == data_id
            and (source_id is None or str(r.source_id) == str(source_id))]
        refs.sort(key=lambda r: (category.entity_types.index(r.entity_type), r.source is not SourceType.BASE_GAME, str(r.source_id)))
        seen, out = set(), []
        for r in refs:
            if r.source_id not in seen:
                seen.add(r.source_id)
                out.append(r)
        return tuple(out)

    def _summary(self, category_id, parsed):
        if not isinstance(parsed, Mapping):
            return ""
        if category_id == "trinket":
            d = _pairs(parsed.get("definition"))
            parts = [_text(d.get("rarity"))]
            if parsed.get("class_ids"):
                parts.append("/".join(parsed["class_ids"]))
            return " · ".join(p for p in parts if p)
        if category_id == "monster":
            stats = parsed.get("stats") or {}
            parts = [", ".join(parsed.get("enemy_types") or ()), "HP " + stats["hp"] if "hp" in stats else "",
                "SPD " + stats["spd"] if "spd" in stats else ""]
            return " · ".join(p for p in parts if p)
        if category_id in ("quirk", "disease"):
            positive = parsed.get("is_positive")
            return "" if positive is None else ("+" if positive else "−")
        if category_id == "building":
            return ", ".join(parsed.get("activities") or ())
        if category_id == "curio":
            parts = [parsed.get("alignment") or "", ", ".join(parsed.get("tags") or ())]
            return " · ".join(p for p in parts if p)
        if category_id == "effect":
            fields = dict(parsed.get("fields") or ())
            parts = [" ".join(fields.get(k, ())) for k in ("target", "chance") if fields.get(k)]
            kinds = [k for k, _ in parsed.get("fields") or () if k not in ("name", "target", "chance", "on_hit", "on_miss", "queue")]
            return " · ".join(parts + [", ".join(kinds[:4])])
        if category_id == "buff":
            b = _pairs(parsed.get("buff"))
            parts = [_text(b.get("stat_type")), _text(b.get("stat_sub_type")), _text(b.get("amount"))]
            return " · ".join(p for p in parts if p)
        if category_id == "dungeon":
            groups = parsed.get("groups")
            return f"{len(groups)}" if isinstance(groups, tuple) else ""
        return ""

    # -- detail -------------------------------------------------------
    def detail(self, ref, *, allowed_sources, language, expected_index_revision=None):
        if not isinstance(ref, RecordRef) or ref.record_revision is None:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.exact_record_required")
        category = CATEGORY_BY_ENTITY.get(ref.entity_type)
        if category is None:
            return failure(ErrorCode.UNSUPPORTED, "alpha.catalog.unknown_category")
        if category.category_id in self._providers:
            return self._providers[category.category_id].detail(ref, allowed_sources=allowed_sources,
                language=language, expected_index_revision=expected_index_revision)
        allowed = tuple(allowed_sources)
        if ref.source_id not in allowed:
            return failure(ErrorCode.ACCESS_DENIED, "alpha.catalog.scope_denied")
        revision = self._store.revision
        if expected_index_revision is not None and expected_index_revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        snapshot = self._store.get(ref)
        if snapshot is None:
            return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")
        names = self._names(category, (ref,), language, allowed)
        name, status = _file_title(*names.get((ref.source_id, ref.data_id), (ref.data_id, "MISSING")), snapshot)
        description = self._one_text(ref.source_id, language, category.description_for(ref.data_id), allowed)
        files = [f.path for f in snapshot.related_files]
        builder = getattr(self, "_detail_" + category.category_id)
        sections, extra_files = builder(ref, snapshot, allowed, language)
        for hook in self._section_hooks:
            sections.extend(hook(category.category_id, ref, snapshot, allowed, language, self._store) or ())
        files.extend(p for p in extra_files if p not in files)
        comparison = self._compare_with_base(ref, snapshot, allowed)
        if comparison is not None:
            sections.append(comparison)
        others = tuple(CatalogLink(self._source_label(r), record_address(category.category_id, r.data_id, r.source_id),
            category.category_id, r.data_id) for r in self.find(category.category_id, ref.data_id, allowed_sources=allowed)
            if r.source_id != ref.source_id)
        data = CatalogDetail(category.category_id, ref, ref.data_id, name, status, description, self._source_label(ref),
            tuple(sections), tuple(files), revision, others)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    def _compare_with_base(self, ref, snapshot, allowed):
        """Original-vs-mod: when this record is not from the base game and the base game has the
        same entity and DataID, list the parsed values that differ (as written, no rules applied)."""
        if ref.source is SourceType.BASE_GAME:
            return None
        bases = [r for r in self._typed(ref.entity_type) if r.data_id == ref.data_id
            and r.source is SourceType.BASE_GAME and r.source_id in set(allowed)]
        if not bases:
            return None
        base_ref = sorted(bases, key=lambda r: str(r.source_id))[0]
        base = self._store.get(base_ref)
        if base is None:
            return None
        rows = compare_rows(base.parsed_data, snapshot.parsed_data)
        category = CATEGORY_BY_ENTITY[ref.entity_type]
        link = CatalogLink(self._source_label(base_ref), record_address(category.category_id, ref.data_id,
            base_ref.source_id), category.category_id, ref.data_id)
        if not rows:
            return CatalogSection("alpha.catalog.section.compare_base", (), (link,), note_key="alpha.catalog.note.same_as_base")
        note = "alpha.catalog.note.compare_truncated" if len(rows) > MAX_COMPARE_ROWS else "alpha.catalog.note.compare_as_written"
        return CatalogSection("alpha.catalog.section.compare_base", tuple(rows[:MAX_COMPARE_ROWS]), (link,), note_key=note)

    def _link(self, category_id, data_id, allowed, language, source_id=None):
        category = CATEGORY_BY_ID[category_id]
        refs = self.find(category_id, data_id, allowed_sources=allowed, source_id=source_id) or \
            self.find(category_id, data_id, allowed_sources=allowed)
        if not refs:
            return None
        names = self._names(category, refs[:1], language, allowed)
        label = names.get((refs[0].source_id, data_id), (data_id, ""))[0]
        return CatalogLink(label if label == data_id else f"{label} ({data_id})",
            record_address(category_id, data_id, refs[0].source_id), category_id, data_id)

    def _links(self, category_id, ids, allowed, language, source_id=None, limit=MAX_LINKS):
        out = []
        for data_id in dict.fromkeys(ids):
            if len(out) >= limit:
                break
            link = self._link(category_id, data_id, allowed, language, source_id)
            if link is not None and link not in out:
                out.append(link)
        return tuple(out)

    def _buff_section(self, buffs, allowed, language, source_id):
        return CatalogSection("alpha.catalog.section.buffs", tuple((str(i + 1), b) for i, b in enumerate(buffs)),
            self._links("buff", buffs, allowed, language, source_id))

    def _used_by(self, category_id, match, allowed, language, limit=MAX_LINKS):
        """Records of ``category_id`` whose parsed data names the target, as links (capped)."""
        found, allowed_set = [], set(allowed)
        for entity in CATEGORY_BY_ID[category_id].entity_types:
            for r, parsed in self._parsed(entity):
                if r.source_id in allowed_set and match(parsed) and r.data_id not in [d for d, _ in found]:
                    found.append((r.data_id, r.source_id))
        found.sort()
        links = tuple(l for l in (self._link(category_id, d, allowed, language, sid) for d, sid in found[:limit]) if l)
        return links, len(found) > limit

    def _detail_effect(self, ref, snapshot, allowed, language):
        fields = snapshot.parsed_data.get("fields") or ()
        rows = tuple((k, " ".join(v)) for k, v in fields if k != "name")
        sections = [CatalogSection("alpha.catalog.section.effect_fields", rows, note_key="alpha.catalog.note.values_as_written")]
        values = dict(fields)
        buffs = tuple(b for b in values.get("buff_ids", ()) if b.strip())
        if buffs:
            sections.append(self._buff_section(buffs, allowed, language, ref.source_id))
        riposte = tuple(e for e in values.get("riposte_effect", ()) if e.strip())
        if riposte:
            sections.append(CatalogSection("alpha.catalog.section.related", (), self._links("effect", riposte, allowed, language, ref.source_id)))
        monsters, more = self._used_by("monster", lambda p: any(ref.data_id in (s.get("effects") or ()) for s in p.get("skills") or ()),
            allowed, language)
        if monsters:
            sections.append(CatalogSection("alpha.catalog.section.used_by_monsters", (), monsters,
                note_key="alpha.catalog.note.more_links" if more else None))
        return sections, ()

    def _detail_buff(self, ref, snapshot, allowed, language):
        rows = tuple(flatten(snapshot.parsed_data.get("buff")).items())
        sections = [CatalogSection("alpha.catalog.section.buff_fields", tuple((k, v) for k, v in rows if k != "id"),
            note_key="alpha.catalog.note.values_as_written")]
        for category_id, title, match in (
                ("trinket", "alpha.catalog.section.used_by_trinkets", lambda p: ref.data_id in (p.get("buff_ids") or ())),
                ("quirk", "alpha.catalog.section.used_by_quirks", lambda p: ref.data_id in (p.get("buff_ids") or ())),
                ("disease", "alpha.catalog.section.used_by_diseases", lambda p: ref.data_id in (p.get("buff_ids") or ())),
                ("effect", "alpha.catalog.section.used_by_effects",
                 lambda p: ref.data_id in dict(p.get("fields") or ()).get("buff_ids", ()))):
            links, more = self._used_by(category_id, match, allowed, language)
            if links:
                sections.append(CatalogSection(title, (), links, note_key="alpha.catalog.note.more_links" if more else None))
        return sections, ()

    def _detail_trinket(self, ref, snapshot, allowed, language):
        parsed = snapshot.parsed_data
        d = _pairs(parsed.get("definition"))
        rows = tuple((k, _text(d[k])) for k in ("rarity", "price", "limit", "origin_dungeon", "quest_uses", "trigger_limit")
            if k in d and _text(d[k]) != "")
        sections = [CatalogSection("alpha.catalog.section.basic", rows)]
        classes = parsed.get("class_ids") or ()
        if classes:
            sections.append(CatalogSection("alpha.catalog.section.class_requirement", tuple(("hero", c) for c in classes),
                tuple(CatalogLink(c, Address("hero.list", (("q", c),)).format()) for c in classes)))
        buffs = parsed.get("buff_ids") or ()
        if buffs:
            sections.append(self._buff_section(buffs, allowed, language, ref.source_id))
        set_id = parsed.get("set_id")
        if set_id:
            sections.append(CatalogSection("alpha.catalog.section.set", (("set_id", set_id),)))
        extra = tuple((k, _text(v)) for k, v in d.items() if k.endswith("_additional_effects") or k.startswith("transform"))
        if extra:
            sections.append(CatalogSection("alpha.catalog.section.special", extra))
        return sections, ()

    def _detail_quirk(self, ref, snapshot, allowed, language):
        parsed = snapshot.parsed_data
        d = _pairs(parsed.get("definition"))
        rows = tuple((k, _text(d[k])) for k in ("is_positive", "is_disease", "classification", "keep_loot", "random_chance")
            if k in d)
        sections = [CatalogSection("alpha.catalog.section.basic", rows)]
        buffs = parsed.get("buff_ids") or ()
        if buffs:
            sections.append(self._buff_section(buffs, allowed, language, ref.source_id))
        incompatible = parsed.get("incompatible_ids") or ()
        if incompatible:
            links = tuple(l for l in (self._link("quirk", q, allowed, language) or self._link("disease", q, allowed, language)
                for q in incompatible) if l)
            sections.append(CatalogSection("alpha.catalog.section.incompatible", tuple(("id", q) for q in incompatible), links))
        return sections, ()

    _detail_disease = _detail_quirk

    def _detail_monster(self, ref, snapshot, allowed, language):
        parsed = snapshot.parsed_data
        stats = parsed.get("stats") or {}
        basic = [("species", parsed.get("species") or ""), ("size", parsed.get("size") or ""),
            ("enemy_type", ", ".join(parsed.get("enemy_types") or ())), ("brain", parsed.get("brain") or "")]
        sections = [CatalogSection("alpha.catalog.section.basic", tuple((k, v) for k, v in basic if v)),
            CatalogSection("alpha.catalog.section.stats", tuple((k, stats[k]) for k in stats))]
        skills = []
        for skill in parsed.get("skills") or ():
            facts = " · ".join(f"{k} {skill[k]}" for k in ("type", "atk", "dmg", "crit", "launch", "target", "move") if skill.get(k))
            effects = ", ".join(skill.get("effects") or ())
            skills.append((skill["id"], facts + (" | " + effects if effects else "")))
        if skills:
            effect_ids = [e for skill in parsed.get("skills") or () for e in skill.get("effects") or ()]
            sections.append(CatalogSection("alpha.catalog.section.skills", tuple(skills),
                self._links("effect", effect_ids, allowed, language, ref.source_id), note_key="alpha.catalog.note.values_as_written"))
        links = []
        death = parsed.get("death_class")
        if death:
            link = self._link("monster", death, allowed, language, ref.source_id)
            if link:
                links.append(link)
        # Dungeons whose monster groups name this variant or its species (as written in .mash files).
        names = {ref.data_id, parsed.get("species")} - {None}
        dungeons = {}
        for mash in self._refs(CATEGORY_BY_ID["dungeon"], allowed):
            if mash.entity_type != "dungeon_mash":
                continue
            snap = self._store.get(mash)
            groups = snap.parsed_data.get("groups") if snap else ()
            if any(t in names for g in groups or () for t in g["types"]):
                dungeons.setdefault((mash.source_id, mash.data_id), mash)
        dungeon_links = []
        for (sid, did) in sorted(dungeons, key=lambda k: k[1]):
            link = self._link("dungeon", did, allowed, language, sid)
            if link and link not in dungeon_links:
                dungeon_links.append(link)
        if dungeon_links:
            sections.append(CatalogSection("alpha.catalog.section.appears_in", (), tuple(dungeon_links),
                note_key="alpha.catalog.note.mash_as_written"))
        if links:
            sections.append(CatalogSection("alpha.catalog.section.related", (), tuple(links)))
        # Monster art (.art.darkest) of the same variant and source.
        extra = []
        for art in self._store.list_refs(source_id=ref.source_id, data_type="monster_art"):
            if art.data_id == ref.data_id:
                snap = self._store.get(art)
                if snap:
                    extra.extend(f.path for f in snap.related_files)
                    rows = tuple((s["id"], " · ".join(f"{k} {s[k]}" for k in ("anim", "fx") if s.get(k)))
                        for s in snap.parsed_data.get("skills") or ())
                    if rows:
                        sections.append(CatalogSection("alpha.catalog.section.art", rows))
        return sections, tuple(extra)

    def _detail_dungeon(self, ref, snapshot, allowed, language):
        sections, files = [], []
        records = [r for r in self._store.list_refs(source_id=ref.source_id) if r.data_id == ref.data_id
            and r.entity_type in ("dungeon", "dungeon_mash", "dungeon_props")]
        monster_index = {}
        for m in self._refs(CATEGORY_BY_ID["monster"], allowed):
            snap = self._store.get(m)
            species = snap.parsed_data.get("species") if snap else None
            monster_index.setdefault(m.data_id, []).append(m)
            if species:
                monster_index.setdefault(species, []).append(m)
        for record in sorted(records, key=lambda r: (("dungeon", "dungeon_mash", "dungeon_props").index(r.entity_type), r.record_id)):
            snap = self._store.get(record)
            if snap is None:
                continue
            files.extend(f.path for f in snap.related_files)
            parsed = snap.parsed_data
            if record.entity_type == "dungeon":
                sections.append(CatalogSection("alpha.catalog.section.basic", tuple((k, _text(v)) for k, v in parsed.get("fields") or ())))
            elif record.entity_type == "dungeon_mash":
                rows = tuple((f"{g['slot']} ×{g['chance']}" if g["chance"] else g["slot"], " ".join(g["types"]))
                    for g in parsed.get("groups") or ())
                seen, links = set(), []
                for g in parsed.get("groups") or ():
                    for t in g["types"]:
                        if t in seen:
                            continue
                        seen.add(t)
                        targets = monster_index.get(t, [])
                        if any(m.data_id == t for m in targets):
                            link = self._link("monster", t, allowed, language, record.source_id)
                        elif targets:
                            link = CatalogLink(t, search_address("monster", t), "monster", None)
                        else:
                            link = None
                        if link:
                            links.append(link)
                variant = parsed.get("variant")
                sections.append(CatalogSection("alpha.catalog.section.monster_groups" if not variant else "alpha.catalog.section.monster_groups_variant",
                    rows, tuple(links), note_key="alpha.catalog.note.mash_as_written"))
                if variant:
                    sections[-1] = CatalogSection(sections[-1].title_key, (("variant", variant),) + rows, sections[-1].links, sections[-1].note_key)
            else:
                rows = tuple((f"{g['slot']} ×{g['chance']}" if g["chance"] else g["slot"], " ".join(g["types"]))
                    for g in parsed.get("groups") or ())
                props = self._curio_props(allowed)
                seen, links = set(), []
                for g in parsed.get("groups") or ():
                    for t in g["types"]:
                        curio = props.get(t, t)
                        if curio in seen:
                            continue
                        seen.add(curio)
                        link = self._link("curio", curio, allowed, language, record.source_id)
                        if link:
                            links.append(link)
                sections.append(CatalogSection("alpha.catalog.section.curios", rows, tuple(links)))
        return sections, tuple(files)

    def _detail_building(self, ref, snapshot, allowed, language):
        parsed = snapshot.parsed_data
        sections = [CatalogSection("alpha.catalog.section.requirements", tuple((k, _text(v)) for k, v in parsed.get("requirements") or ()))]
        if parsed.get("activities"):
            sections.append(CatalogSection("alpha.catalog.section.activities", tuple(("id", a) for a in parsed["activities"])))
        if parsed.get("upgrade_groups"):
            sections.append(CatalogSection("alpha.catalog.section.upgrade_groups", tuple(("group", g) for g in parsed["upgrade_groups"])))
        if parsed.get("upgrade_trees"):
            sections.append(CatalogSection("alpha.catalog.section.upgrade_trees", tuple(("tree", t) for t in parsed["upgrade_trees"])))
        return sections, ()

    def _curio_props(self, allowed):
        """Dungeon prop name -> curio type (curio_props.csv); base game first, later sources fill gaps."""
        out = {}
        refs = [r for r in self._typed("curio_prop") if r.source_id in set(allowed)]
        refs.sort(key=lambda r: (r.source is not SourceType.BASE_GAME, str(r.source_id)))
        for r in refs:
            snap = self._store.get(r)
            if snap and snap.parsed_data.get("curio_type"):
                out.setdefault(r.data_id, snap.parsed_data["curio_type"])
        return out

    def _detail_curio(self, ref, snapshot, allowed, language):
        parsed = snapshot.parsed_data
        basic = [("title", parsed.get("title") or ""), ("alignment", parsed.get("alignment") or ""),
            ("region", ", ".join(parsed.get("region") or ())), ("full_curio", parsed.get("full_curio") or ""),
            ("tags", ", ".join(parsed.get("tags") or ()))]
        sections = [CatalogSection("alpha.catalog.section.basic", tuple((k, v) for k, v in basic if v))]

        def outcome_text(entry):
            return ", ".join(o["result"] + (f" ({o['chance']})" if o.get("chance") and "<-" not in o["chance"] else
                f" ×{o['weight']}" if o.get("weight") else "") for o in entry.get("outcomes") or ())

        results = tuple((f"{r['type']} {r['chance'] or ('×' + r['weight'])}".strip(), outcome_text(r))
            for r in parsed.get("results") or ())
        if results:
            sections.append(CatalogSection("alpha.catalog.section.curio_results", results,
                note_key="alpha.catalog.note.values_as_written"))
        items = tuple((r["item"], (r["type"] + (": " + outcome_text(r) if r.get("outcomes") else "")))
            for r in parsed.get("items") or ())
        if items:
            sections.append(CatalogSection("alpha.catalog.section.curio_items", items))
        props = self._curio_props(allowed)
        names = {ref.data_id} | {p for p, c in props.items() if c == ref.data_id}
        prop_rows = tuple(("prop", p) for p in sorted(names - {ref.data_id}))
        dungeons = {}
        for record in self._refs(CATEGORY_BY_ID["dungeon"], allowed):
            if record.entity_type != "dungeon_props":
                continue
            snap = self._store.get(record)
            groups = snap.parsed_data.get("groups") if snap else ()
            if any(t in names for g in groups or () for t in g["types"]):
                dungeons.setdefault((record.source_id, record.data_id), record)
        links = []
        for sid, did in sorted(dungeons, key=lambda k: k[1]):
            link = self._link("dungeon", did, allowed, language, sid)
            if link and link not in links:
                links.append(link)
        if links or prop_rows:
            sections.append(CatalogSection("alpha.catalog.section.appears_in", prop_rows, tuple(links),
                note_key="alpha.catalog.note.props_as_written"))
        return sections, ()

"""Reads the chosen records for Document Export (screen module, scopes document.list / document.build).

Heroes come from the hero files, everything else from the shared catalog, so a document says the
same as the screens. Values stay as written; nothing is calculated.
"""
import re
from dd_viewer.backend.resources.catalog_images import attach_icon
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.backend.services.analysis.combat_simulation import index_for
from dd_viewer.backend.services.analysis.relation_explorer import RelationExplorerService, _Cancelled, graph_for
from dd_viewer.backend.services.common.catalog import MAX_LINKS, CatalogService, compare_rows, failure
from dd_viewer.backend.services.common.codex_library import library
from dd_viewer.backend.normalization.codex_library import readable
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID, MAX_ITEMS, MAX_TEXT, CatalogItem, CatalogList
from dd_viewer.shared.models.document_export import (HERO, MAX_ENTRIES, MAX_IMAGE_TOTAL, SCOPE_BUILD, SCOPE_LIST, BuiltEntry,
    DocSection, DocumentData, DocumentType)
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

COMPARE = "alpha.catalog.section.compare_base"
ART = "alpha.catalog.section.art"
WRITTEN = "alpha.catalog.note.values_as_written"
OWN = "alpha.document.section."
SKILL_FIELDS = ("type", "atk", "dmg", "crit", "heal", "launch", "target", "move", "per_battle_limit", "effect")


def _facts(fields, names):
    return " · ".join(f"{k} {' '.join(fields[k])}" for k in names if fields.get(k))


class DocumentService:
    def __init__(self, store):
        self._store = store
        self._catalog = CatalogService(store)
        self._relations = RelationExplorerService(store)

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        allowed = tuple(dict.fromkeys(allowed_sources))
        try:
            if query.scope == SCOPE_LIST:
                return self._list(query, allowed, cancelled)
            if query.scope == SCOPE_BUILD:
                return self._build(query, allowed, scopes, cancelled)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")

    # -- list ----------------------------------------------------------------
    def _list(self, query, allowed, cancelled):
        category = query.filters.get("category")
        text = (query.text or "").strip()
        if len(text) > MAX_TEXT or (category != HERO and category not in CATEGORY_BY_ID):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        if category != HERO:
            return self._catalog.list(Query("catalog." + category, query.language, text=text or None), allowed_sources=allowed)
        graph = graph_for(self._store, allowed, cancelled)
        heroes = index_for(self._store, graph, cancelled).heroes
        names, folded, items = self._relations._names(heroes, query.language, allowed), text.casefold(), []
        for key, entries in heroes.items():
            name = readable(names.get(key, key[2]))
            if folded and folded not in name.casefold() and folded not in key[2].casefold():
                continue
            ref = graph.nodes[key][0]
            items.append(CatalogItem(HERO, ref, key[2], name, "OK" if key in names else "MISSING", "", self._catalog._source_label(ref)))
        items.sort(key=lambda i: (i.name.casefold(), i.data_id, i.ref.source is not SourceType.BASE_GAME, str(i.ref.source_id)))
        return Result(ResultStatus.OK, CatalogList(HERO, tuple(items[:MAX_ITEMS]), self._store.revision, len(items), len(items) > MAX_ITEMS),
            verification=Verification.UNVERIFIED)

    # -- build ---------------------------------------------------------------
    def _build(self, query, allowed, scopes, cancelled):
        category, chosen = query.filters.get("category"), query.filters.get("records") or ()
        try:
            kind = DocumentType(query.filters.get("type"))
            chosen = tuple((str(source), str(data_id)) for source, data_id in chosen)
        except (TypeError, ValueError):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        if not chosen or len(chosen) > MAX_ENTRIES or (category != HERO and category not in CATEGORY_BY_ID):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        revision, budget = self._store.revision, MAX_IMAGE_TOTAL
        heroes = index_for(self._store, graph_for(self._store, allowed, cancelled), cancelled).heroes if category == HERO else {}
        names = self._relations._names(heroes, query.language, allowed) if heroes else {}
        entries, sources, skipped, left_out = [], [], 0, 0
        for source_id, data_id in chosen:
            if cancelled():
                raise _Cancelled
            if category == HERO:
                key = next((k for k in heroes if str(k[0]) == source_id and k[2] == data_id), None)
                entry = self._hero(key, heroes, names, kind, query.language, allowed, scopes) if key else None
            else:
                entry = self._record(category, data_id, source_id, query.language, allowed, scopes)
            if entry is None:
                return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")
            if entry.source_label not in sources:
                sources.append(entry.source_label)
            entry = self._shape(entry, kind)
            if entry is None:
                skipped += 1
                continue
            if entry.image is not None:
                if len(entry.image) > budget:
                    left_out += 1
                    entry = BuiltEntry(entry.name, entry.name_status, entry.data_id, entry.source_label, entry.description,
                        entry.sections, entry.files, None, "LIMIT")
                else:
                    budget -= len(entry.image)
            entries.append(entry)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, DocumentData(category, kind, tuple(entries), tuple(sources), revision, skipped, left_out),
            verification=Verification.UNVERIFIED)

    @staticmethod
    def _shape(entry, kind):
        """The part of one record that belongs in this document type, or None."""
        sections, files, image, description = entry.sections, entry.files, entry.image, entry.description
        if kind is DocumentType.GUIDE:
            sections, files = tuple(s for s in sections if s.title not in (COMPARE, ART)), ()
        elif kind is DocumentType.COMPARE:
            sections = tuple(s for s in sections if s.title == COMPARE and s.rows)
            if not sections:
                return None
            description, files = "", ()
        elif kind is DocumentType.CHECK:
            if entry.name_status == "OK" and entry.image_status in ("", "PNG_READY"):
                return None
            sections, image, description = (), None, ""
        return BuiltEntry(entry.name, entry.name_status, entry.data_id, entry.source_label, description, sections, files, image,
            entry.image_status)

    def _record(self, category, data_id, source_id, language, allowed, scopes):
        refs = self._catalog.find(category, data_id, allowed_sources=allowed, source_id=source_id)
        result = self._catalog.detail(refs[0], allowed_sources=allowed, language=language) if refs else None
        if result is None or result.data is None:
            return None
        detail = attach_icon(result.data, store=self._store, scopes=scopes)
        sections = []
        for s in detail.sections:
            rows = tuple((str(a), str(b)) for a, b in s.rows)
            if not rows:            # lists of other records; buttons to screens have no category
                rows = tuple(("", link.label) for link in s.links[:MAX_LINKS] if link.category_id)
            if rows and not (s.title_key == COMPARE and not s.rows):
                sections.append(DocSection(s.title_key, rows, note=s.note_key or ""))
        return BuiltEntry(readable(detail.name), detail.name_status, detail.data_id, detail.source_label, readable(detail.description or ""),
            tuple(sections), detail.files, detail.image.png if detail.image else None, detail.image.status if detail.image else "")

    # -- heroes --------------------------------------------------------------
    def _hero(self, key, heroes, names, kind, language, allowed, scopes):
        hero = heroes[key][0]
        ref = next(r for r in self._store.list_refs(source_id=key[0], data_type="hero_class") if r.data_id == key[2])
        files = tuple(f.path for f in self._store.get(ref).related_files)
        sections = []
        stats = tuple((label, " ".join(values)) for label, _, values, _, status in hero["parsed"].get("stat_fields") or () if values)
        if stats:
            sections.append(DocSection(OWN + "hero_stats", stats, note=WRITTEN))
        for part, fields in (("weapon", ("atk", "dmg", "crit", "spd")), ("armour", ("def", "prot", "hp", "spd"))):
            rows = tuple((str(step + 1), _facts(values, fields)) for step, values in hero[part])
            if rows:
                sections.append(DocSection(OWN + part, rows))
        texts = self._catalog._one_text
        rows = []
        for skill in hero["skills"].values():
            name = texts(key[0], language, f"combat_skill_name_{key[2]}_{skill.skill_id}", allowed) or skill.skill_id
            shown = skill.levels if kind is DocumentType.DETAIL else skill.levels[-1:]
            for fields in shown:
                level = " ".join(fields.get("level", ()))
                rows.append((readable(name) + (f" (Lv {int(level) + 1})" if level.isdigit() else ""), _facts(fields, SKILL_FIELDS)))
        if rows:
            sections.append(DocSection(OWN + "combat_skills", tuple(rows), note=WRITTEN))
        camp = []
        for data_id, found in library(self._store).records(key[0], "skill").items():
            row = found[0].payload
            if data_id.startswith("camp:") and key[2] in (row.get("hero_classes") or ()):
                skill = data_id[5:]
                facts = {k: (str(row[k]),) for k in ("cost", "use_limit") if row.get(k) is not None}
                camp.append((readable(texts(key[0], language, "camping_skill_name_" + skill, allowed) or skill), _facts(facts, facts)))
        if camp:
            sections.append(DocSection(OWN + "camping_skills", tuple(camp)))
        base = next((k for k in heroes if k[2] == key[2] and k != key and ref.source is not SourceType.BASE_GAME
            and self._source_type(k[0]) is SourceType.BASE_GAME), None)
        if base:
            rows = compare_rows(self._plain(heroes[base][0]), self._plain(hero))
            if rows:
                sections.append(DocSection(COMPARE, tuple(rows), note="alpha.catalog.note.compare_as_written"))
        image = self._portrait(key, files, scopes)
        return BuiltEntry(readable(names.get(key, key[2])), "OK" if key in names else "MISSING", key[2], self._catalog._source_label(ref), "",
            tuple(sections), files, image.png if image else None, image.status if image else "MISSING")

    def _source_type(self, source_id):
        refs = self._store.list_refs(source_id=source_id, data_type="hero_class")
        return refs[0].source if refs else None

    @staticmethod
    def _plain(hero):
        """The written values of one hero, keyed so that two sources can be compared."""
        out = {label: " ".join(values) for label, _, values, _, _ in hero["parsed"].get("stat_fields") or ()}
        for part in ("weapon", "armour"):
            for step, fields in hero[part]:
                out[f"{part} {step + 1}"] = _facts(fields, [k for k in fields if k not in ("name", "icon")])
        for skill in hero["skills"].values():
            for n, fields in enumerate(skill.levels, 1):
                out[f"{skill.skill_id} Lv {n}"] = _facts(fields, [k for k in fields if k not in ("id", "level", "icon")])
        return out

    def _portrait(self, key, files, scopes):
        """First roster portrait found in the hero's own folder (skins A to Z)."""
        scope = next((s for s in scopes if s.ref.source_id == key[0]), None)
        folder = next((m[1] for m in (re.fullmatch(r"(.*/)[^/]+\.info\.darkest", f) for f in files) if m), None)
        if scope is None or folder is None:
            return None
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            found = self._store.resource_entry(key[0], f"{folder}{key[2]}_{letter}/{key[2]}_portrait_roster.png")
            if found:
                entry, observed = found
                return exact_png(scope, entry.ref, observed, role="ROSTER_PORTRAIT", budget=[MAX_IMAGE_BYTES], size_bytes=entry.size_bytes)
        return None

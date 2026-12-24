"""Reads the chosen records for Document Export (screen module, scopes document.list / document.build).

Heroes come from the hero files, everything else from the shared catalog, so a document says the
same as the screens. Values stay as written; nothing is calculated.
"""
from dataclasses import replace
import re
from dd_viewer.backend.parser.animations import MAX_ART, equipment_icons, skill_icons
from dd_viewer.backend.resources.catalog_images import attach_icon
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.backend.resources.media import read_media
from dd_viewer.backend.services.analysis.combat_simulation import index_for
from dd_viewer.backend.services.analysis.relation_explorer import RelationExplorerService, _Cancelled, graph_for
from dd_viewer.backend.services.common.catalog import MAX_LINKS, CatalogService, compare_rows, failure
from dd_viewer.backend.services.common.codex_library import library
from dd_viewer.backend.services.common.document_pages import HAMLET_KINDS, PageBuilder
from dd_viewer.backend.services.common.dungeon import DungeonService
from dd_viewer.backend.services.common.monster import MonsterService
from dd_viewer.backend.services.hamlet.service import HamletService
from dd_viewer.backend.normalization.codex_library import readable
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID, MAX_ITEMS, MAX_TEXT
from dd_viewer.shared.models.document_export import (CHOICES, HERO, MAX_ENTRIES, MAX_IMAGE_TOTAL, SCOPE_BUILD, SCOPE_LIST, TOWN_KINDS,
    BuiltEntry, DocSection, DocumentData, DocumentItem, DocumentList, DocumentType, pictures)
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

TOWN_COMPARE = "alpha.hamlet.section.compare"
COMPARE = "alpha.catalog.section.compare_base"
SCREEN_BUTTONS = ("alpha.dungeon.open_in", "alpha.monster.open_pages")     # buttons, not content
ART = "alpha.catalog.section.art"
WRITTEN = "alpha.catalog.note.values_as_written"
OWN = "alpha.document.section."
TAG = re.compile(rb'^[ \t]*tag:[ \t]*\.id[ \t]+"?([\w-]+)"?', re.M)
LISTS = ("effect", "buffs")          # fields that hold several names
RESISTS = ("Stun", "Blight", "Bleed", "Disease", "Move", "Debuff", "Deathblow", "Trap")
SKILL_FIELDS = ("type", "atk", "dmg", "crit", "heal", "launch", "target", "move", "per_battle_limit", "effect")


def _facts(fields, names):
    return " · ".join(f"{k} {(', ' if k in LISTS else ' ').join(fields[k])}" for k in names if fields.get(k))


class DocumentService:
    def __init__(self, store):
        self._store = store
        self._catalog = CatalogService(store)
        self._relations = RelationExplorerService(store)
        self._screens = {"monster": MonsterService(store), "dungeon": DungeonService(store), "hamlet": HamletService(store)}

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        allowed = tuple(dict.fromkeys(allowed_sources))
        try:
            if query.scope == SCOPE_LIST:
                return self._list(query, allowed, scopes, cancelled)
            if query.scope == SCOPE_BUILD:
                return self._build(query, allowed, scopes, cancelled)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")

    # -- list ----------------------------------------------------------------
    def _list(self, query, allowed, scopes, cancelled):
        category = query.filters.get("category")
        text = (query.text or "").strip()
        if len(text) > MAX_TEXT or category not in (*CHOICES, *CATEGORY_BY_ID):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        if category in TOWN_KINDS:
            result = self._screens["hamlet"].read(Query("hamlet.viewer", query.language, text=text or None, filters={"kind": category}),
                allowed_sources=allowed, scopes=scopes, cancelled=cancelled)
            if result.data is None:
                return result
            # A town record of one ID can stand in several folders of one source; the first one opens on its screen.
            found = {(i.source_id, i.data_id): DocumentItem(i.source_id, i.data_id, i.name, i.source_label) for i in reversed(result.data.items)}
            return self._listed(category, tuple(reversed(found.values())))
        if category != HERO:
            result = self._catalog.list(Query("catalog." + category, query.language, text=text or None), allowed_sources=allowed)
            if result.data is None:
                return result
            return self._listed(category, tuple(DocumentItem(str(i.ref.source_id), i.data_id, i.name, i.source_label) for i in result.data.items),
                result.data.total)
        graph = graph_for(self._store, allowed, cancelled)
        heroes = index_for(self._store, graph, cancelled).heroes
        names, folded, items = self._relations._names(heroes, query.language, allowed), text.casefold(), []
        for key, entries in heroes.items():
            name = readable(names.get(key, key[2]))
            if folded and folded not in name.casefold() and folded not in key[2].casefold():
                continue
            ref = graph.nodes[key][0]
            items.append((ref.source is not SourceType.BASE_GAME, DocumentItem(str(ref.source_id), key[2], name, self._catalog._source_label(ref))))
        items.sort(key=lambda i: (i[1].name.casefold(), i[1].data_id, i[0], i[1].source_id))
        return self._listed(HERO, tuple(i for _, i in items[:MAX_ITEMS]), len(items))

    @staticmethod
    def _listed(category, items, total=None):
        return Result(ResultStatus.OK, DocumentList(category, items, len(items) if total is None else total), verification=Verification.UNVERIFIED)

    # -- build ---------------------------------------------------------------
    def _build(self, query, allowed, scopes, cancelled):
        category, chosen = query.filters.get("category"), query.filters.get("records") or ()
        try:
            kind = DocumentType(query.filters.get("type"))
            chosen = tuple((str(source), str(data_id)) for source, data_id in chosen)
        except (TypeError, ValueError):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        if not chosen or len(chosen) > MAX_ENTRIES or category not in (*CHOICES, *CATEGORY_BY_ID):
            return failure(ErrorCode.INVALID_INPUT, "alpha.document.error.request")
        revision, budget = self._store.revision, MAX_IMAGE_TOTAL
        heroes = index_for(self._store, graph_for(self._store, allowed, cancelled), cancelled).heroes if category == HERO else {}
        names = self._relations._names(heroes, query.language, allowed) if heroes else {}
        entries, sources, skipped, left_out = [], [], 0, 0

        def ask(name, one):
            result = self._screens[name].read(one, allowed_sources=allowed, scopes=scopes, cancelled=cancelled)
            if result.status is ResultStatus.CANCELLED:
                raise _Cancelled
            return result.data
        pages = PageBuilder(ask, query.language)
        for source_id, data_id in chosen:
            if cancelled():
                raise _Cancelled
            if category == HERO:
                key = next((k for k in heroes if str(k[0]) == source_id and k[2] == data_id), None)
                entry = self._hero(key, heroes, names, kind, query.language, allowed, scopes) if key else None
            else:
                entry = self._paged(pages, category, data_id, source_id, kind)
                if entry is None and category not in TOWN_KINDS:
                    entry = self._record(category, data_id, source_id, query.language, allowed, scopes)
            if entry is None:
                return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")
            if (entry.source_label, source_id) not in sources:
                sources.append((entry.source_label, source_id))
            entry = self._shape(replace(entry, source_id=source_id, origin=entry.files[0] if entry.files else ""), kind)
            if entry is None:
                skipped += 1
                continue
            if entry.image is not None:
                if len(entry.image) > budget:
                    left_out += 1
                    entry = replace(entry, image=None, image_status="LIMIT")
                else:
                    budget -= len(entry.image)
            icons = sum(len(p) for s in entry.sections for i in s.icons for p in pictures(i))
            if icons > budget:
                left_out += sum(len(pictures(i)) for s in entry.sections for i in s.icons)
                entry = replace(entry, sections=tuple(replace(s, icons=()) for s in entry.sections))
            else:
                budget -= icons
            entries.append(entry)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, DocumentData(category, kind, tuple(entries), tuple(sources), revision, skipped, left_out),
            verification=Verification.UNVERIFIED)

    @staticmethod
    def _paged(pages, category, data_id, source_id, kind):
        """The record in its own page template, or None when the shared catalog should describe it."""
        if category in HAMLET_KINDS:
            entry = pages.hamlet(category, data_id, source_id, kind)
            return entry and replace(entry, sections=tuple(replace(s, title=COMPARE) if s.title == TOWN_COMPARE else s for s in entry.sections))
        if kind in (DocumentType.GUIDE, DocumentType.DETAIL) and category in ("monster", "dungeon"):
            return getattr(pages, category)(data_id, source_id, kind)
        return None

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
        return replace(entry, description=description, sections=sections, files=files, image=image)

    def _record(self, category, data_id, source_id, language, allowed, scopes):
        refs = self._catalog.find(category, data_id, allowed_sources=allowed, source_id=source_id)
        result = self._catalog.detail(refs[0], allowed_sources=allowed, language=language) if refs else None
        if result is None or result.data is None:
            return None
        detail = attach_icon(result.data, store=self._store, scopes=scopes)
        sections = []
        for s in detail.sections:
            if s.title_key in SCREEN_BUTTONS:
                continue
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
        for title, part in (("hero_stats", [r for r in stats if r[0] not in RESISTS]), ("hero_resists", [r for r in stats if r[0] in RESISTS])):
            if part:
                sections.append(DocSection(OWN + title, tuple(part), note=WRITTEN, page=1))
        tags, art = self._own_files(key, files, scopes)
        if tags:
            sections.insert(0, DocSection(OWN + "hero_basic", (("tag", ", ".join(tags)),), page=1))
        equipment = self._equipment(key, hero, art, scopes)
        if equipment:
            sections.append(equipment)
        texts = self._catalog._one_text
        rows, icons, codes, found = [], [], [], self._skill_icons(key, art, scopes)
        for skill in hero["skills"].values():
            name = texts(key[0], language, f"combat_skill_name_{key[2]}_{skill.skill_id}", allowed) or skill.skill_id
            shown = skill.levels if kind is DocumentType.DETAIL else skill.levels[-1:]
            for fields in shown:
                level = " ".join(fields.get("level", ()))
                rows.append((readable(name) + (f" (Lv {int(level) + 1})" if level.isdigit() else ""), _facts(fields, SKILL_FIELDS)))
                icons.append(found.get(skill.skill_id))
                codes.append(skill.skill_id)
        if rows:
            sections.append(DocSection(OWN + "combat_skills", tuple(rows), note=WRITTEN, page=2, icons=tuple(icons) if any(icons) else (),
                codes=tuple(codes)))
        camp, codes = [], []
        for data_id, found in library(self._store).records(key[0], "skill").items():
            row = found[0].payload
            if data_id.startswith("camp:") and key[2] in (row.get("hero_classes") or ()):
                skill = data_id[5:]
                facts = {k: (str(row[k]),) for k in ("cost", "use_limit") if row.get(k) is not None}
                codes.append(skill)
                effects = self._camp_effects(data_id, key[0], language, allowed)
                camp.append((readable(texts(key[0], language, "camping_skill_name_" + skill, allowed) or skill),
                    " · ".join(x for x in (_facts(facts, facts), "effect " + effects if effects else "") if x)))
        if camp:
            sections.append(DocSection(OWN + "camping_skills", tuple(camp), page=2, codes=tuple(codes)))
        if kind is DocumentType.DETAIL:
            effects = self._effects(key, hero, allowed)
            if effects:
                sections.append(DocSection(OWN + "effects", effects, note=WRITTEN, page=2))
        special = tuple((label, ", ".join(value for _, value, _ in tokens))
            for label, _, tokens in hero["parsed"].get("declared_references") or () if tokens)
        if special:
            sections.append(DocSection(OWN + "hero_special", special, page=3))
        trinkets = self._trinkets(key, ref, language, allowed)
        if trinkets:
            sections.append(DocSection(OWN + "own_trinkets", tuple(row for row, _ in trinkets), page=3, codes=tuple(code for _, code in trinkets)))
        base = next((k for k in heroes if k[2] == key[2] and k != key and ref.source is not SourceType.BASE_GAME
            and self._source_type(k[0]) is SourceType.BASE_GAME), None)
        if base:
            rows = compare_rows(self._plain(heroes[base][0]), self._plain(hero))
            if rows:
                sections.append(DocSection(COMPARE, tuple(rows), note="alpha.catalog.note.compare_as_written", page=3))
        image = self._portrait(key, files, scopes)
        return BuiltEntry(readable(names.get(key, key[2])), "OK" if key in names else "MISSING", key[2], self._catalog._source_label(ref), "",
            tuple(sections), files, image.png if image else None, image.status if image else "MISSING")

    def _camp_effects(self, data_id, source_id, language, allowed):
        """What a camping skill does, in the words of its codex page."""
        refs = self._catalog.find("skill", data_id, allowed_sources=allowed, source_id=str(source_id))
        detail = self._catalog.detail(refs[0], allowed_sources=allowed, language=language).data if refs else None
        rows = next((s.rows for s in detail.sections if s.title_key == "alpha.codex.section.effects"), ()) if detail else ()
        return " / ".join(readable(str(text)).replace(" · ", ", ") for _, text in rows)

    def _effects(self, key, hero, allowed):
        """Definitions of the effects its skills name: the hero's own source first, then the others."""
        wanted = dict.fromkeys(e for skill in hero["skills"].values() for fields in skill.levels for e in fields.get("effect") or ())
        found = {}
        for r in sorted((r for r in self._store.list_refs(data_type="effect") if r.data_id in wanted and r.source_id in allowed),
                key=lambda r: (r.source_id != key[0], r.source is not SourceType.BASE_GAME)):
            if r.data_id not in found:
                found[r.data_id] = " · ".join(f"{k} {' '.join(v)}"
                    for k, v in self._store.get(r).parsed_data.get("fields") or () if k != "name")
        return tuple((e, found[e]) for e in wanted if found.get(e))

    def _own_files(self, key, files, scopes):
        """(tags the hero file gives, (hero folder, bytes of its art file))."""
        scope = next((s for s in scopes if s.ref.source_id == key[0]), None)
        info = next((f for f in files if f.endswith(".info.darkest")), None)
        if scope is None or info is None:
            return (), ("", b"")
        wanted = (info, info[:-len(".info.darkest")] + ".art.darkest")
        raw = dict.fromkeys(wanted, b"")
        for e in library(self._store).entries(key[0]):
            if e.ref.path in raw:
                try:
                    raw[e.ref.path] = read_media(scope, e.ref, max_bytes=MAX_ART)
                except (OSError, ValueError):
                    pass
        tags = tuple(dict.fromkeys(t.decode("ascii") for t in TAG.findall(raw[info])))
        return tags, (info.rpartition("/")[0], raw[wanted[1]])

    def _icon(self, key, path, scopes):
        scope, found = next(s for s in scopes if s.ref.source_id == key[0]), self._store.resource_entry(key[0], path)
        image = exact_png(scope, found[0].ref, found[1], role="ICON", budget=[MAX_IMAGE_BYTES], size_bytes=found[0].size_bytes) if found else None
        return image.png if image is not None and image.png else None

    def _skill_icons(self, key, art, scopes):
        """{skill id: PNG}: the picture the hero's art file names for each skill."""
        folder, raw = art
        try:
            found = {skill: self._icon(key, f"{folder}/{key[2]}.ability.{name}.png", scopes) for skill, name in skill_icons(raw).items()}
        except ValueError:
            return {}
        return {skill: icon for skill, icon in found.items() if icon}

    def _equipment(self, key, hero, art, scopes):
        """Weapon and armour of one step on one line, with both pictures."""
        folder, raw = art
        try:
            names = equipment_icons(raw)
        except ValueError:
            names = {}
        steps, icons = {}, {}
        for part, fields in (("weapon", ("atk", "dmg", "crit", "spd")), ("armour", ("def", "prot", "hp", "armour_spd"))):
            for step, values in hero[part]:
                if part == "armour" and any(v.strip("0") for v in values.get("spd") or ()):     # both have a speed; armour is almost always 0
                    values = {**values, "armour_spd": values["spd"]}
                steps.setdefault(step, []).append(_facts(values, fields))
                name = names.get(part, {}).get(step)
                icons.setdefault(step, []).append(self._icon(key, f"{folder}/icons_equip/{name}", scopes) if name else None)
        rows = tuple((str(step + 1), " · ".join(x for x in steps[step] if x)) for step in sorted(steps))
        icons = tuple(tuple(filter(None, icons[step])) or None for step in sorted(steps))
        return DocSection(OWN + "equipment", rows, page=3, icons=icons if any(icons) else ()) if rows else None

    def _trinkets(self, key, ref, language, allowed):
        """Trinkets that name this hero, from the hero's own source and the original game."""
        found = {}
        refs = [r for r in self._store.list_refs(data_type="trinket") if r.source_id in allowed
            and (r.source_id == key[0] or r.source is SourceType.BASE_GAME)]
        for r in sorted(refs, key=lambda r: r.source_id != key[0]):
            parsed = self._store.get(r).parsed_data
            if r.data_id not in found and key[2] in (parsed.get("hero_class_requirements") or ()):
                name = self._catalog._one_text(key[0], language, CATEGORY_BY_ID["trinket"].name_for(r.data_id), allowed) or r.data_id
                facts = {"rarity": (str(parsed.get("rarity") or ""),), "buffs": tuple(map(str, parsed.get("buffs") or ()))}
                found[r.data_id] = ((readable(name), _facts({k: v for k, v in facts.items() if any(v)}, facts)), r.data_id)
        return tuple(sorted(found.values()))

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

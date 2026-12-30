"""Curio read service behind the curio screen module (``ReadOperation.MODULE_READ``).

Scopes (``Query.scope``):

- ``curio.list``     every curio with facts to filter by. Filters: kind, item, tag, region,
                     alignment, dungeon (exact values as written); ``Query.text`` searches names.
- ``curio.viewer`` / ``curio.codex``  one curio with results, texts and confirmed relations.
- ``curio.skin``     the prop art files of one curio.
- ``curio.source``   the block and known ids that the curio mod planner needs.

One curio is named by filters ``id`` and optionally ``source``.

Reads committed index records; only ``curio.skin`` reads image bytes, bounded and checked
against the committed fingerprint. Definitions of the same ID in several sources are all
kept; no winner is chosen. A relation is listed only when one file names the other.
"""
from collections.abc import Mapping
from dataclasses import replace
import re

from dd_viewer.backend.resources.curio_images import declared_pages, sheet
from dd_viewer.backend.services.common.catalog import CatalogService, _pairs, _text, game_words
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models import curio as m
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID, record_address
from dd_viewer.shared.models.hero_images import MAX_PAGE_BYTES
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import JsonObject
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "curio.list": {"access": "read", "summary": "List curios with result, item, tag and place filters"},
    "curio.viewer": {"access": "read", "summary": "One curio: results, items, texts and relations"},
    "curio.codex": {"access": "read", "summary": "One curio: results, items, texts and relations"},
    "curio.skin": {"access": "read", "summary": "Prop art files of one curio"},
    "curio.source": {"access": "read", "summary": "Source block and known ids for the curio mod planner"},
}
FILTERS = ("kind", "item", "tag", "region", "alignment", "dungeon")
MAX_TEXT = 128
MAX_LOOT_TABLES = 60
ITEM_TYPES = ("supply", "quest_item", "provision", "gem", "heirloom", "estate")   # str_inventory_title_<type><id>
_LOOT = re.compile(r"(?:^|/|\.)loot\.json$")       # loot/loot.json and loot/<name>.loot.json
_ART = re.compile(r"(?:^|/)props/[^/]+/curios/([^/]+)/[^/]+$")


def failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


def create(store):
    return CurioService(store)


def _object(value):
    return dict(value.pairs) if isinstance(value, JsonObject) else {}


def _json_text(value):
    if isinstance(value, JsonObject):
        return ", ".join(f"{k}: {_json_text(v)}" for k, v in value.pairs)
    return _text(value)


def _base_first(ref):
    return ref.source is not SourceType.BASE_GAME, str(ref.source_id)


class CurioService:
    def __init__(self, store):
        self._store = store
        self._catalog = CatalogService(store)
        self._cache, self._cache_revision = {}, None

    # -- cached index facts -------------------------------------------
    def _cached(self, key, build):
        if self._cache_revision != self._store.revision:
            self._cache, self._cache_revision = {}, self._store.revision
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def _records(self, entity, allowed):
        """{data_id: (refs, base game first)} of the allowed sources."""
        def build():
            out = {}
            for ref in sorted((r for r in self._store.list_refs(data_type=entity) if r.source_id in allowed), key=_base_first):
                out.setdefault(ref.data_id, []).append(ref)
            return out
        return self._cached(("records", entity, allowed), build)

    def _blocks(self, allowed):
        """[(ref, snapshot, CurioBlock)] of every curio record."""
        def build():
            out = []
            for refs in self._records("curio", allowed).values():
                for ref in refs:
                    snapshot = self._store.get(ref)
                    if snapshot is not None:
                        out.append((ref, snapshot, self._block(snapshot)))
            return out
        return self._cached(("blocks", allowed), build)

    @staticmethod
    def _block(snapshot):
        parsed = snapshot.parsed_data
        start = [""] * m.COLUMNS
        start[m.NUMBER], start[m.LABEL], start[m.KIND] = parsed["number"], parsed["title"], parsed["alignment"]
        return m.read_block((tuple(start), *snapshot.raw_data["fields"]))

    def _props(self, allowed):
        """[(ref, parsed)] of curio_props.csv rows, base game first."""
        def build():
            out = []
            for refs in self._records("curio_prop", allowed).values():
                for ref in refs:
                    snapshot = self._store.get(ref)
                    if snapshot is not None:
                        out.append((ref, snapshot.parsed_data))
            return sorted(out, key=lambda x: (x[0].data_id, _base_first(x[0])))
        return self._cached(("props", allowed), build)

    def _prop_names(self, curio_id, allowed):
        """Names a dungeon file may use for this curio: its own id and the props that point at it."""
        return {curio_id, *(ref.data_id for ref, p in self._props(allowed) if p.get("curio_type") == curio_id)}

    def _placements(self, allowed):
        """{prop or curio name: {(source_id, dungeon id)}} from *.props.darkest groups."""
        def build():
            out = {}
            for did, refs in self._records("dungeon_props", allowed).items():
                for ref in refs:
                    snapshot = self._store.get(ref)
                    for group in (snapshot.parsed_data.get("groups") if snapshot else ()) or ():
                        for name in group["types"]:
                            out.setdefault(name, set()).add((ref.source_id, did))
            return out
        return self._cached(("placements", allowed), build)

    def _loot(self, allowed):
        """{table id: [table facts]} from every loot file."""
        def build():
            out = {}
            for sid in allowed:
                for entry in self._store.list_inventory(sid):
                    if entry.kind is not FileKind.JSON or not _LOOT.search(entry.ref.path.casefold()):
                        continue
                    snapshot = self._store.file_snapshot(entry.ref)
                    tables = _object(snapshot.parsed.structured if snapshot and snapshot.parsed else None).get("loot_tables")
                    for table in tables if isinstance(tables, tuple) else ():
                        table = _object(table)
                        if not isinstance(table.get("id"), str):
                            continue
                        rows, nested = [], []
                        for item in table.get("entries") if isinstance(table.get("entries"), tuple) else ():
                            item = _object(item)
                            data = _object(item.get("data"))
                            if isinstance(data.get("table"), str):
                                nested.append(data["table"])
                            rows.append((_text(item.get("type")), ", ".join(f"{k}: {_json_text(v)}" for k, v in data.items()),
                                _text(item.get("chances"))))
                        out.setdefault(table["id"], []).append((_text(table.get("difficulty")), _text(table.get("dungeon")),
                            entry.ref, tuple(rows), tuple(nested)))
            return out
        return self._cached(("loot", allowed), build)

    def _tagged(self, allowed):
        """[(ref, category id, tag, chance)] of quirks and diseases with a curio_tag."""
        def build():
            out = []
            for entity in ("quirk", "disease"):
                for refs in self._records(entity, allowed).values():
                    for ref in refs:
                        snapshot = self._store.get(ref)
                        definition = _pairs(snapshot.parsed_data.get("definition")) if snapshot else {}
                        tag = definition.get("curio_tag")
                        if isinstance(tag, str) and tag.strip():
                            out.append((ref, entity, tag, _text(definition.get("curio_tag_chance"))))
            return out
        return self._cached(("tagged", allowed), build)

    # -- names and links ----------------------------------------------
    def _text_for(self, keys, sid, language, allowed):
        """{key: text} from the record's own source first, then the other allowed sources."""
        found = {}
        for source in (sid, *(s for s in allowed if s != sid)):
            for lang in dict.fromkeys(x.casefold() for x in (language, "english")):
                pending = [k for k in keys if k not in found]
                if not pending:
                    return found
                for key, values in self._store.localization_texts(source, lang, pending).items():
                    if len(values) == 1 and values[0].strip():
                        found[key] = values[0]
        return found

    def _curio_names(self, records, language, allowed):
        """{(source, id): (name, status)}: title key, then the prop's UI string title, then the file title."""
        names = dict(self._catalog._names(CATEGORY_BY_ID["curio"], [r for r, _ in records], language, allowed))
        missing = [(r, b) for r, b in records if (r.source_id, r.data_id) not in names]
        if missing:
            ui = {}
            for _, p in self._props(allowed):
                if p.get("ui_string"):
                    ui.setdefault(p.get("curio_type"), p["ui_string"])
            wanted = {r.data_id: "str_curio_title_" + ui[r.data_id] for r, _ in missing if ui.get(r.data_id)}
            texts = self._text_for(tuple(dict.fromkeys(wanted.values())), missing[0][0].source_id, language, allowed)
            for ref, block in missing:
                text = texts.get(wanted.get(ref.data_id))
                names[(ref.source_id, ref.data_id)] = ((text, "UI_STRING") if text else
                    (block.title, "FILE_TITLE") if block.title else (ref.data_id, "MISSING"))
        return names

    def _links(self, category_id, ids, language, allowed, source_id=None):
        """{id: CurioLink} for ids that exist in an allowed source (own source first)."""
        category = CATEGORY_BY_ID.get(category_id)
        if category is None:
            return {}
        chosen = {}
        for data_id in ids:
            refs = [r for e in category.entity_types for r in self._records(e, allowed).get(data_id, ())]
            if refs:
                chosen[data_id] = next((r for r in refs if r.source_id == source_id), refs[0])
        names = self._catalog._names(category, tuple(chosen.values()), language, allowed) if category.name_key else {}
        out = {}
        for data_id, ref in chosen.items():
            name = names.get((ref.source_id, data_id), (data_id, ""))[0]
            out[data_id] = m.CurioLink(name if name == data_id else f"{name} ({data_id})",
                record_address(category_id, data_id, ref.source_id))
        return out

    def _curio_link(self, ref, name):
        return m.CurioLink(name if name == ref.data_id else f"{name} ({ref.data_id})",
            f"dd1://{m.VIEWER}?" + record_address("curio", ref.data_id, ref.source_id).split("?", 1)[1])

    # -- entry point ---------------------------------------------------
    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        allowed = tuple(allowed_sources)
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in set(query.source_filter))
        if len(query.text or "") > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.query_too_long")
        revision = self._store.revision
        if query.scope == "curio.list":
            data = self._list(query, allowed)
        elif query.scope in COMMANDS:
            ref = self._find(query.filters.get("id"), query.filters.get("source"), allowed)
            if ref is None:
                return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")
            data = {"curio.viewer": self._detail, "curio.codex": self._detail, "curio.skin": self._skins,
                "curio.source": self._source}[query.scope](ref, query.language, allowed, scopes, cancelled)
        else:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.unknown_category")
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    def _find(self, data_id, source_id, allowed):
        refs = self._records("curio", allowed).get(data_id, ()) if isinstance(data_id, str) else ()
        return next((r for r in refs if source_id is None or str(r.source_id) == str(source_id)), None)

    # -- list ----------------------------------------------------------
    def _list(self, query, allowed):
        blocks = self._blocks(allowed)
        names = self._curio_names([(r, b) for r, _, b in blocks], query.language, allowed)
        placements = self._placements(allowed)
        text = (query.text or "").strip().casefold()
        wanted = {k: query.filters[k] for k in FILTERS if query.filters.get(k)}
        cards, facets, seen = [], {k: set() for k in FILTERS}, set()
        for ref, _, block in blocks:
            # The same block twice in one source (a folder copied into itself) is one curio.
            same = (ref.source_id, ref.data_id, block.rows[1:])
            if same in seen:
                continue
            seen.add(same)
            name, status = names[(ref.source_id, ref.data_id)]
            dungeons = {d for n in self._prop_names(ref.data_id, allowed) for _, d in placements.get(n, ())}
            facts = {
                "kind": tuple(dict.fromkeys(r.kind for r in (*block.results, *block.items))),
                "item": tuple(dict.fromkeys(r.item for r in block.items)),
                "tag": block.tags, "region": block.regions,
                "alignment": (block.alignment,) if block.alignment else (), "dungeon": tuple(sorted(dungeons))}
            for key, values in facts.items():
                facets[key].update(values)
            if any(value not in facts[key] for key, value in wanted.items()):
                continue
            if text and not any(text in v.casefold() for v in (name, ref.data_id, block.title)):
                continue
            cards.append(m.CurioCard(ref, ref.data_id, name, status, block.alignment, block.regions, block.tags,
                facts["kind"], facts["item"], facts["dungeon"], CatalogService._source_label(ref)))
        named = game_words(self._store, allowed, query.language, "dungeon", {p for c in cards for p in (*c.dungeons, *c.regions)})
        cards = [replace(c, places=tuple(named.get(p, p) for p in c.dungeons or c.regions)) for c in cards]
        cards.sort(key=lambda c: (c.name.casefold(), c.data_id.casefold(), *_base_first(c.ref)))
        return m.CurioList(tuple(cards), self._store.revision, len(seen),
            tuple((k, tuple(sorted(v))) for k, v in facets.items()))

    # -- viewer and codex ----------------------------------------------
    def _detail(self, ref, language, allowed, scopes, cancelled):
        snapshot = self._store.get(ref)
        block, sid, cid = self._block(snapshot), ref.source_id, ref.data_id
        name, status = self._curio_names([(ref, block)], language, allowed)[(sid, cid)]
        rows = (*block.results, *block.items)
        named = {kind: tuple(dict.fromkeys(o[0] for r in rows if r.kind == kind for o in r.outcomes)) for kind in m.RESULT_KINDS}
        links = {"Quirk": self._links("quirk", named["Quirk"], language, allowed, sid),
            "Disease": self._links("disease", named["Disease"], language, allowed, sid),
            "Effect": self._links("effect", named["Effect"], language, allowed, sid)}
        known_effects, loot = self._records("effect", allowed), self._loot(allowed)
        # A "Disease" can name an effect instead (Crimson Court's curio_curse).
        by_effect = tuple(d for d in named["Disease"] if d not in links["Disease"] and d in known_effects)
        links["Disease"] = {**self._links("effect", by_effect, language, allowed, sid), **links["Disease"]}

        # Texts: exact keys built from the observed patterns only.
        def result_keys(row):
            stem = f"str_curio_{cid}_" + (row.item + "_" if row.item else "")
            return tuple(stem + word for word in ((row.kind.casefold(), "scout") if row.kind == "Scouting" else (row.kind.casefold(),)))
        general = (f"str_curio_content_{cid}", f"str_curio_tooltip_investigate_{cid}", f"curio_tooltip_investigate_{cid}",
            f"curio_tooltip_item_slot_{cid}", f"str_curio_nothing_{cid}")
        item_ids = tuple(dict.fromkeys(r.item for r in block.items))
        item_keys = {f"str_inventory_title_{t}{i}": i for i in item_ids for t in ITEM_TYPES}
        texts = self._text_for((*general, *(k for r in rows for k in result_keys(r)), *item_keys), sid, language, allowed)
        item_names = {}
        for key, item in item_keys.items():
            if key in texts:
                item_names.setdefault(item, texts[key])

        def outcome(kind, entry, weights):
            result, weight, chance = entry
            words = {"Quirk": m.QUIRK_WORDS, "Disease": m.DISEASE_WORDS, "Loot": m.LOOT_WORDS,
                "Purge": m.QUIRK_WORDS}.get(kind, ())
            link = links.get(kind, {}).get(result)
            found = (all(t in loot for t in m.loot_table_ids(result)) if kind == "Loot" else
                kind == "Effect" and result in known_effects)
            state = ("SPECIAL" if result in words else "FOUND" if link or found else
                "NOT_FOUND" if kind in ("Quirk", "Disease", "Effect", "Loot") else "AS_WRITTEN")
            # Loot numbers are draw counts, so they have no share.
            return m.CurioOutcome(result, weight, chance, None if kind == "Loot" else m.share(weight, weights), link, state)

        all_weights = [r.weight for r in block.results if r.weight]

        def result(row):
            computed = m.share(row.weight, all_weights) if row.weight else None
            key = next((k for k in result_keys(row) if k in texts), None)
            return m.CurioResult(row.kind, row.weight, row.chance, computed, m.chance_status(row.chance, computed),
                tuple(outcome(row.kind, o, [x[1] for x in row.outcomes]) for o in row.outcomes),
                texts[key] if key else row.text, "LOCALIZATION" if key else "FILE" if row.text else "", row.tracker,
                row.item, item_names.get(row.item))

        dungeon_links = []
        for did in sorted({d for n in self._prop_names(cid, allowed) for _, d in self._placements(allowed).get(n, ())}):
            link = self._links("dungeon", (did,), language, allowed, sid).get(did)
            if link:
                dungeon_links.append(link)
        others = [r for r in self._records("curio", allowed)[cid] if r.source_id != sid]
        compared = self._catalog._compare_with_base(ref, snapshot, allowed)
        return m.CurioDetail(ref, cid, name, status, CatalogService._source_label(ref), block.alignment, block.regions,
            block.full, block.tags, tuple(result(r) for r in block.results), tuple(result(r) for r in block.items),
            tuple((k, texts[k]) for k in general if k in texts),
            tuple(dict.fromkeys((r.data_id, p.get("sprite") or "") for r, p in self._props(allowed) if p.get("curio_type") == cid)),
            tuple(dungeon_links), self._loot_tables(named["Loot"], ref, language, allowed),
            tuple(self._effects((*named["Effect"], *by_effect), allowed)), self._quirks(block.tags, language, allowed),
            None if compared is None else compared.rows,
            tuple(m.CurioLink(CatalogService._source_label(r), self._curio_link(r, cid).address) for r in others),
            tuple(f.path for f in snapshot.related_files), self._store.revision)

    def _loot_tables(self, table_ids, ref, language, allowed):
        """Every definition of the named tables and of the tables they name, nearest first."""
        tables = self._loot(allowed)
        users = {}
        for other, _, block in self._blocks(allowed):
            if other.data_id != ref.data_id:
                for row in (*block.results, *block.items):
                    if row.kind == "Loot":
                        for table_id in (t for entry in row.outcomes for t in m.loot_table_ids(entry[0])):
                            users.setdefault(table_id, {}).setdefault(other.data_id, (other, block))
        out, queue, seen = [], [t for name in table_ids for t in m.loot_table_ids(name)], set()
        while queue and len(out) < MAX_LOOT_TABLES:
            table_id = queue.pop(0)
            if table_id in seen:
                continue
            seen.add(table_id)
            records = list(users.get(table_id, {}).values())
            names = self._curio_names(records, language, allowed) if records else {}
            shared = tuple(self._curio_link(r, names[(r.source_id, r.data_id)][0]) for r, _ in records)
            for difficulty, dungeon, file, rows, nested in tables.get(table_id, ()):
                label = file.source.value
                out.append(m.CurioLoot(table_id, difficulty, dungeon, label, file.path, rows, shared))
                queue.extend(nested)
        return tuple(out)

    def _effects(self, names, allowed):
        for name in names:
            for ref in self._records("effect", allowed).get(name, ()):
                snapshot = self._store.get(ref)
                if snapshot is not None and isinstance(snapshot.parsed_data, Mapping):
                    yield m.CurioEffect(name, CatalogService._source_label(ref), snapshot.related_files[0].path,
                        tuple((k, " ".join(v)) for k, v in snapshot.parsed_data.get("fields") or () if k != "name"))

    def _quirks(self, tags, language, allowed):
        hits = [row for row in self._tagged(allowed) if row[2] in tags]
        links = {e: self._links(e, tuple(dict.fromkeys(r.data_id for r, x, _, _ in hits if x == e)), language, allowed)
            for e in ("quirk", "disease")}
        return tuple(m.CurioQuirk(ref.data_id, tag, chance,
            m.CurioLink(links[entity][ref.data_id].label, record_address(entity, ref.data_id, ref.source_id)),
            CatalogService._source_label(ref)) for ref, entity, tag, chance in hits)

    # -- skin ----------------------------------------------------------
    def _art(self, allowed):
        """{sprite: {(source_id, folder): [file entries]}} under props/<area>/curios/<sprite>/."""
        def build():
            out = {}
            for sid in allowed:
                for entry in self._store.list_inventory(sid):
                    match = _ART.search(entry.ref.path)
                    if match:
                        folder = entry.ref.path.rsplit("/", 1)[0]
                        out.setdefault(match.group(1), {}).setdefault((sid, folder), []).append(entry)
            return out
        return self._cached(("art", allowed), build)

    def _skins(self, ref, language, allowed, scopes, cancelled):
        name = self._curio_names([(ref, self._block(self._store.get(ref)))], language, allowed)[(ref.source_id, ref.data_id)][0]
        by_source, budget, images = {s.ref.source_id: s for s in scopes}, [MAX_PAGE_BYTES], []
        pairs = dict.fromkeys((r.data_id, p.get("sprite") or "") for r, p in self._props(allowed) if p.get("curio_type") == ref.data_id)
        for prop, sprite in pairs:
            folders = self._art(allowed).get(sprite, {}) if sprite else {}
            if not folders:
                images.append(m.CurioImage(prop, sprite, "", "", (), ()))
            for (sid, folder), entries in folders.items():
                if cancelled():
                    break
                files = {e.ref.path.rsplit("/", 1)[1]: e for e in entries}
                scope = by_source.get(sid)
                pages = declared_pages(files, scope)
                image = sheet(files, pages, scope, self._store, budget)
                suffixes = {n.rsplit(".", 1)[-1].casefold() for n in files}
                complete = {"atlas", "png", "skel"} <= suffixes and all(found for _, found in pages)
                label = entries[0].ref.source.value
                images.append(m.CurioImage(prop, sprite, label, folder, tuple(sorted(files)), pages, image,
                    "COMPLETE" if complete else "PARTIAL"))
        return m.CurioSkins(ref, ref.data_id, name, CatalogService._source_label(ref), tuple(images), self._store.revision)

    # -- settings input ------------------------------------------------
    def _source(self, ref, language, allowed, scopes, cancelled):
        snapshot = self._store.get(ref)
        library = self._store.file_snapshot(snapshot.related_files[0])
        rows = library.parsed.structured if library is not None and library.parsed is not None else ()
        prologue, blocks = m.split_library(rows)
        block = next((b for b in map(m.read_block, blocks) if b.curio_id == ref.data_id), None) or self._block(snapshot)
        props = [(r, p) for r, p in self._props(allowed) if p.get("curio_type") == ref.data_id]
        props.sort(key=lambda x: (x[0].source_id != ref.source_id, x[0].data_id != ref.data_id))
        header, prop = (), ()
        if props:
            own = self._store.get(props[0][0])
            prop = tuple(own.raw_data["fields"])
            file = self._store.file_snapshot(own.related_files[0])
            first = file.parsed.structured[0] if file is not None and file.parsed is not None and file.parsed.structured else ()
            header = first if m.cell(first, 0).casefold().startswith("curio prop") else ()
        everything = [b for _, _, b in self._blocks(allowed)]
        ids = lambda entity: tuple(sorted(self._records(entity, allowed)))
        return m.CurioSource(ref, ref.data_id, CatalogService._source_label(ref), prologue, block, header, prop, ids("curio"),
            ids("curio_prop"), ids("quirk"), ids("disease"), ids("effect"), tuple(sorted(self._loot(allowed))),
            tuple(sorted({r.item for b in everything for r in b.items})), tuple(sorted({t for b in everything for t in b.tags})),
            tuple(sorted({p["sprite"] for _, p in self._props(allowed) if p.get("sprite")})),
            tuple(str(s.root) for s in scopes), self._store.revision)

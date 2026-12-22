"""Read side of Codex Settings (MODULE_READ, scope ``codex.*``): which records can be started
from, one record as text, and the known IDs for the reference check. Index reads only."""
import json
from dd_viewer.backend.normalization import codex_library as read
from dd_viewer.backend.services.common.catalog import CatalogService, failure, _pairs
from dd_viewer.backend.services.modding.codex_template import darkest_line, format_key
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, DraftBase, DraftChoice, DraftChoices

LANGUAGES = ("koreana", "english")


class CodexDraftService:
    def __init__(self, store):
        self._store = store
        self._catalog = CatalogService(store)
        self._known = (None, None)

    def read(self, query, *, allowed_sources, scopes, cancelled):
        kind = DRAFT_BY_ID.get(query.filters.get("type"))
        if kind is None or query.scope not in ("codex.choices", "codex.record"):
            return failure(ErrorCode.UNSUPPORTED, "alpha.catalog.unknown_category")
        if query.scope == "codex.choices":
            return self._choices(kind, query, allowed_sources, scopes)
        return self._record(kind, query.filters.get("id"), query.filters.get("source"), allowed_sources)

    def _choices(self, kind, query, allowed, scopes):
        result = self._catalog.list(Query("catalog." + kind.category_id, query.language, text=query.text), allowed_sources=allowed)
        if result.status is not ResultStatus.OK:
            return result
        prefix = "camp:" if kind.type_id == "camping" else ""
        items = tuple(DraftChoice(i.data_id.removeprefix(prefix), i.name, i.source_label, str(i.ref.source_id))
            for i in result.data.items if i.data_id.startswith(prefix))
        return Result(ResultStatus.OK, DraftChoices(kind.type_id, items, self._known_ids(allowed), tuple(str(s.root) for s in scopes)))

    def _known_ids(self, allowed):
        key = (self._store.revision, tuple(allowed))
        if self._known[0] != key:
            self._known = key, self._read_known(set(allowed))
        return self._known[1]

    def _read_known(self, allowed):
        def records(*entities):
            for entity in entities:
                for ref in self._store.list_refs(data_type=entity):
                    if ref.source_id in allowed:
                        snapshot = self._store.get(ref)
                        if snapshot is not None:
                            yield ref.data_id, snapshot.parsed_data
        ids = lambda *entities: frozenset(r.data_id for e in entities for r in self._store.list_refs(data_type=e) if r.source_id in allowed)
        buffs = [_pairs(data.get("buff")) for _, data in records("buff")]
        listed = lambda category: frozenset(i.data_id for i in self._catalog.list(Query("catalog." + category, "english"),
            allowed_sources=tuple(allowed)).data.items)
        known = {"buff": ids("buff"), "effect": ids("effect"), "trinket": ids("trinket"), "hero": ids("hero_class"),
            "quirk": ids("quirk", "disease"), "item": listed("item"), "affliction": listed("affliction"),
            "camping": frozenset(i.removeprefix("camp:") for i in listed("skill") if i.startswith("camp:")),
            "rarity": frozenset(str(_pairs(d.get("definition")).get("rarity")) for _, d in records("trinket")),
            "curio_tag": frozenset(t for _, d in records("curio") for t in d.get("tags") or ()),
            "stat_type": frozenset(str(b.get("stat_type")) for b in buffs), "rule_type": frozenset(str(b.get("rule_type")) for b in buffs)}
        return tuple((kind, tuple(sorted(found))) for kind, found in known.items())

    def _record(self, kind, data_id, source, allowed):
        # Same order as the codex: the asked source, else the original game first.
        sources = [s for s in self._catalog._providers["skill"]._allowed(allowed) if source is None or str(s) == str(source)]
        for sid in sources:
            # Later files of one source win in the game, so start from the last definition.
            for entry in reversed(self._store.list_inventory(sid)):
                if not entry.ref.path.casefold().endswith(kind.suffix):
                    continue
                snapshot = self._store.file_snapshot(entry.ref)
                text = self._find(kind, snapshot.parsed if snapshot else None, data_id)
                if text is not None:
                    return Result(ResultStatus.OK, DraftBase(kind.type_id, data_id, text, entry.ref.path, self._names(kind, text, sid)))
        return failure(ErrorCode.NOT_FOUND, "alpha.catalog.record_missing")

    @staticmethod
    def _find(kind, parsed, data_id):
        if parsed is None or parsed.status not in read.READABLE:
            return None
        if kind.is_json:
            return next((json.dumps(row, ensure_ascii=False, indent=2) for row in reversed(read._objects(parsed, kind.container)) if row.get(kind.id_field) == data_id), None)
        for node in reversed(parsed.nodes):
            if node.name == kind.container:
                values = {f.name: " ".join(v.value for v in f.values) for f in node.fields}
                found = values.get(kind.id_field, "")
                if (read.item_id(values.get("type", ""), found) if kind.type_id == "item" else found) == data_id:
                    return darkest_line(node)
        return None

    def _names(self, kind, text, sid):
        """Current name and description in the record's own source, so an edit starts from them."""
        out = []
        for language in LANGUAGES:
            keys = [format_key(kind, p, text) if p else "" for p in (kind.name_key, kind.description_key)]
            found = self._store.localization_texts(sid, language, keys)
            out.append((language, *((found.get(k) or ("",))[0] for k in keys)))
        return tuple(out)


def create(store):
    return CodexDraftService(store)

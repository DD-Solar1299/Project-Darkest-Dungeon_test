"""Monster read service (REQ-MON-001 MON-001~005): list, viewer, build, codex, skin, settings.

``read(query, allowed_sources=…, scopes=…, cancelled=…)`` answers every ``monster.*`` query
scope, so the screens, the API and MCP share one entry point. Records come from the committed
index; files are opened only through the read-only source boundary (images, AI brains and the
text the settings screen copies). Nothing is written.

Rules:
- one row per exact record; a mod that repeats a base id gives a second row (no winner chosen);
- relations come from files that name the monster (mash groups, class ids), never from guesses;
- boss = ``tag: .id "boss"`` in the definition and/or a ``boss:`` group in a mash file;
- the share of a group is weight / sum of the same slot in the same file. Conditions, torch
  level and mod order are not applied, so it is not the final spawn chance.
"""
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation

from dd_viewer.backend.parser.formats import parse_json
from dd_viewer.backend.resources.exact_file import exact_bytes
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import CatalogLink, CatalogSection
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.monster import (
    CORE_STATS, MAX_TEXT, RESISTS, SKILL_FIELDS, CodexGroup, DraftResource, Encounter, MonsterBuild,
    MonsterCodex, MonsterDetail, MonsterDraftSource, MonsterEffect, MonsterFacets, MonsterImage,
    MonsterLink, MonsterList, MonsterRow, MonsterSkill, MonsterSkin, SkinFile, monster_address, read_ranks,
)
from dd_viewer.shared.models.parsed import JsonObject
from dd_viewer.shared.models.resource_metadata import MetadataStatus
from dd_viewer.shared.models.snapshot import Verification

PREFIX = "monster."
COMMANDS = {
    "monster.list": {"access": "read", "summary": "Monsters with species, type, dungeon and boss filters"},
    "monster.viewer": {"access": "read", "summary": "One monster: stats, skills, effects, AI, links, files"},
    "monster.build": {"access": "read", "summary": "Compare variants and list the groups a monster appears in"},
    "monster.codex": {"access": "read", "summary": "Monsters grouped by species, dungeon or type"},
    "monster.skin": {"access": "read", "summary": "Image, atlas and skeleton files of a monster"},
    "monster.image": {"access": "read", "summary": "One PNG of a monster folder"},
    "monster.settings": {"access": "read", "summary": "Definition text to start a monster mod from"},
}
SHOWN_ELSEWHERE = frozenset(("display", "enemy_type", "stats", "skill", "monster_brain"))
MONSTER_FIELDS = frozenset(("monster_class_id", "base_class", "captor_empty_monster_class",
    "captor_full_monster_class", "performing_monster_captor_base_class", "target_base_class_id",
    "monster_class_ids", "base_class_ids"))
RESOURCE_KINDS = {".png": "PNG", ".atlas": "ATLAS", ".skel": "SKEL"}
MAX_COMPARE = 6
MAX_AI_ROWS = 200
MAX_AI_BYTES = 8 * 1024 * 1024
MAX_DEFINITION_BYTES = 1024 * 1024
MAX_BORROW_BYTES = 48 * 1024 * 1024
NAME_KEY = "str_monstername_{}"
SKILL_KEY = "str_monster_skill_{}"


def _fail(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


class _Refused(ValueError):
    def __init__(self, code, key):
        super().__init__(key)
        self.code, self.key = code, key


def _folder_after(path, name):
    parts = path.split("/")
    folded = [p.casefold() for p in parts]
    if name not in folded[:-1]:
        return ""
    i = len(folded) - 1 - folded[::-1].index(name)
    return parts[i + 1] if i + 1 < len(parts) - 1 else ""


def _mode(path):
    return _folder_after(path, "modes")


def _line(name, fields):
    return name + ": " + " ".join("." + key + (" " + " ".join(values) if values else "") for key, values in fields)


def _tag_boss(parsed):
    return any(name == "tag" and any(key == "id" and "boss" in values for key, values in fields)
               for name, fields in parsed.get("nodes") or ())


def _number(text):
    try:
        value = Decimal(text)
    except (InvalidOperation, TypeError):
        return None
    return value if value.is_finite() and value >= 0 else None


def _flatten(value, prefix=""):
    if isinstance(value, JsonObject):
        for key, child in value.pairs:
            yield from _flatten(child, f"{prefix}.{key}" if prefix else key)
    elif isinstance(value, tuple) and any(isinstance(v, (JsonObject, tuple)) for v in value):
        for i, child in enumerate(value, 1):
            yield from _flatten(child, f"{prefix}[{i}]")
    elif isinstance(value, tuple):
        yield prefix, ", ".join(map(str, value))
    else:
        yield prefix, "true" if value is True else "false" if value is False else "" if value is None else str(value)


def _find_object(value, wanted):
    if isinstance(value, JsonObject):
        if any(k == "id" and v == wanted for k, v in value.pairs):
            return value
        value = tuple(v for _, v in value.pairs)
    if isinstance(value, tuple):
        for child in value:
            found = _find_object(child, wanted)
            if found is not None:
                return found
    return None


class _Data:
    """Records of the allowed sources, loaded once per request."""

    def __init__(self, store, allowed, language, cancelled):
        self.store, self.allowed, self.language = store, tuple(allowed), language
        self.revision = store.revision
        self.monsters = []            # (ref, parsed, path)
        for ref in store.list_refs(data_type="monster"):
            if ref.source_id in self.allowed:
                self._check(cancelled)
                snapshot = store.get(ref)
                self.monsters.append((ref, snapshot.parsed_data, snapshot.related_files[0]))
        self.groups = []              # (dungeon, file name, conditional, ref, group)
        for ref in store.list_refs(data_type="dungeon_mash"):
            if ref.source_id in self.allowed:
                self._check(cancelled)
                snapshot = store.get(ref)
                path = snapshot.related_files[0].path
                name = path.rsplit("/", 1)[-1].removesuffix(".mash.darkest")
                dungeon = _folder_after(path, "dungeons") or ref.data_id
                for group in snapshot.parsed_data.get("groups") or ():
                    self.groups.append((dungeon, name, "conditional" in name.split("."), ref, group))
        self.in_dungeon, self.in_boss_group = {}, set()
        for dungeon, _, _, _, group in self.groups:
            for name in group["types"]:
                self.in_dungeon.setdefault(name, {})[dungeon] = None
                if group["slot"] == "boss":
                    self.in_boss_group.add(name)
        self.names = self._names()

    @staticmethod
    def _check(cancelled):
        if cancelled():
            raise InterruptedError()

    def _names(self):
        languages = tuple(dict.fromkeys(x.casefold() for x in (self.language, "english")))
        keys = {NAME_KEY.format(ref.data_id): ref.data_id for ref, _, _ in self.monsters}
        texts = {}
        for source in self.allowed:
            for language in languages:
                for key, values in self.store.localization_texts(source, language, keys).items():
                    if len(values) == 1 and values[0].strip():
                        texts.setdefault((source, keys[key]), values[0])
        return texts

    def name(self, ref):
        own = self.names.get((ref.source_id, ref.data_id))
        if own is not None:
            return own, "OK"
        for source in self.allowed:
            other = self.names.get((source, ref.data_id))
            if other is not None:
                return other, "FALLBACK_SOURCE"
        return ref.data_id, "MISSING"

    def dungeon_name(self, dungeon):
        key = "dungeon_name_" + dungeon
        for source in self.allowed:
            for language in dict.fromkeys(x.casefold() for x in (self.language, "english")):
                values = self.store.localization_texts(source, language, (key,)).get(key)
                if values and len(values) == 1 and values[0].strip():
                    return f"{values[0]} ({dungeon})"
        return dungeon

    @staticmethod
    def label(ref):
        return ref.source.value + (" · " + ref.source_mod_id if ref.source_mod_id else "")

    def row(self, entry):
        ref, parsed, file = entry
        name, status = self.name(ref)
        species = parsed.get("species") or ""
        stats = parsed.get("stats") or {}
        # Mash files name exact variants; a bare species name is also accepted when written.
        dungeons = tuple(sorted({*self.in_dungeon.get(ref.data_id, {}), *self.in_dungeon.get(species, {})}))
        boss = "+".join(label for label, yes in (("tag", _tag_boss(parsed)),
            ("mash", ref.data_id in self.in_boss_group or species in self.in_boss_group)) if yes)
        return MonsterRow(ref, ref.data_id, name, status, species, parsed.get("size") or "",
            tuple(parsed.get("enemy_types") or ()), boss, tuple((k, stats[k]) for k in stats),
            dungeons, self.label(ref), _mode(file.path))

    def find(self, data_id, source=None):
        if not isinstance(data_id, str) or not data_id:
            raise _Refused(ErrorCode.INVALID_INPUT, "alpha.monster.pick_one")
        found = [m for m in self.monsters if m[0].data_id == data_id
                 and (source is None or str(m[0].source_id) == str(source))]
        # Base game first, then the plain definition before a game-mode one.
        found.sort(key=lambda m: (m[0].source is not SourceType.BASE_GAME, str(m[0].source_id), bool(_mode(m[2].path)), m[2].path))
        if not found:
            raise _Refused(ErrorCode.NOT_FOUND, "alpha.monster.not_found")
        return found

    def link(self, route, entry):
        ref = entry[0]
        name, _ = self.name(ref)
        return MonsterLink(ref.data_id if name == ref.data_id else f"{name} ({ref.data_id})",
            monster_address(route, ref.data_id, ref.source_id))


class MonsterService:
    def __init__(self, store):
        self._store = store
        self._handlers = {"list": self._list, "viewer": self._viewer, "build": self._build,
            "codex": self._codex, "skin": self._skin, "image": self._image, "settings": self._settings}

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        scope = getattr(query, "scope", "")
        handler = self._handlers.get(scope.removeprefix(PREFIX)) if scope.startswith(PREFIX) else None
        if handler is None:
            return _fail(ErrorCode.UNSUPPORTED, "alpha.monster.unsupported")
        if len(query.text or "") > MAX_TEXT:
            return _fail(ErrorCode.INVALID_INPUT, "alpha.monster.query_too_long")
        allowed = tuple(allowed_sources)
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in query.source_filter)
        try:
            data = _Data(self._store, allowed, query.language, cancelled)
            result = handler(query, data, {s.ref.source_id: s for s in scopes if s.ref.source_id in allowed}, cancelled)
        except InterruptedError:
            return Result(ResultStatus.CANCELLED)
        except _Refused as refused:
            return _fail(refused.code, refused.key)
        if self._store.revision != data.revision:
            return _fail(ErrorCode.STALE_REVISION, "alpha.monster.revision_changed")
        return Result(ResultStatus.OK, result, verification=Verification.UNVERIFIED)

    # -- list and codex --------------------------------------------------
    @staticmethod
    def _filtered(query, data):
        rows = [data.row(m) for m in data.monsters]
        facets = MonsterFacets(*(tuple(sorted(values)) for values in (
            {r.species for r in rows if r.species}, {t for r in rows for t in r.enemy_types},
            {d for r in rows for d in r.dungeons})))
        f = query.filters
        text = (query.text or "").strip().casefold()
        rows = [r for r in rows if (not text or any(text in v.casefold() for v in (r.name, r.data_id, r.species)))
                and (not f.get("species") or r.species == f["species"])
                and (not f.get("enemy_type") or f["enemy_type"] in r.enemy_types)
                and (not f.get("dungeon") or f["dungeon"] in r.dungeons)
                and (f.get("boss") not in ("yes", "no") or bool(r.boss) == (f["boss"] == "yes"))]
        rows.sort(key=lambda r: (r.name.casefold(), r.data_id, r.ref.source.value, str(r.ref.source_id), r.mode))
        return rows, facets

    def _list(self, query, data, scopes, cancelled):
        rows, facets = self._filtered(query, data)
        return MonsterList(tuple(rows), facets, len(data.monsters), data.revision)

    def _codex(self, query, data, scopes, cancelled):
        by = query.filters.get("group") or "species"
        keys = {"species": lambda r: (r.species,) if r.species else (), "dungeon": lambda r: r.dungeons,
                "enemy_type": lambda r: r.enemy_types}.get(by)
        if keys is None:
            raise _Refused(ErrorCode.INVALID_INPUT, "alpha.monster.unsupported")
        rows, _ = self._filtered(query, data)
        groups, ungrouped = {}, 0
        for row in rows:
            found = keys(row)
            ungrouped += not found
            for key in dict.fromkeys(found):
                groups.setdefault(key, []).append(row)
        return MonsterCodex(by, tuple(CodexGroup(k, tuple(sorted(groups[k], key=lambda r: (r.data_id, r.source_label))))
            for k in sorted(groups, key=str.casefold)), ungrouped, len(rows), data.revision)

    # -- viewer ----------------------------------------------------------
    def _effects(self, data, ids, prefer):
        """Definitions of the named effects; the monster's own source first, then base."""
        wanted, found = set(ids), {}
        if not wanted:
            return found
        refs = [r for r in self._store.list_refs(data_type="effect") if r.data_id in wanted and r.source_id in data.allowed]
        refs.sort(key=lambda r: (r.source_id != prefer, r.source is not SourceType.BASE_GAME, str(r.source_id)))
        for ref in refs:
            if ref.data_id not in found:
                fields = self._store.get(ref).parsed_data.get("fields") or ()
                found[ref.data_id] = MonsterEffect(ref.data_id, True,
                    tuple((k, " ".join(v)) for k, v in fields if k != "name"), data.label(ref))
        return found

    def _art(self, ref, file):
        """Art definition written beside this exact info file."""
        path = file.path[:-len(".info.darkest")] + ".art.darkest"
        for art in self._store.list_refs(source_id=ref.source_id, data_type="monster_art"):
            if art.data_id == ref.data_id:
                snapshot = self._store.get(art)
                if snapshot.related_files[0].path.casefold() == path.casefold():
                    return snapshot
        return None

    def _ai(self, data, scopes, ref, brain, cancelled):
        if not brain:
            return (), "NONE"
        budget, unread = MAX_AI_BYTES, False
        order = sorted(scopes, key=lambda s: (s != ref.source_id, scopes[s].ref.source_type is not SourceType.BASE_GAME, str(s)))
        for source in order:
            for entry in self._store.list_inventory(source):
                if not entry.ref.path.casefold().endswith(".monster_brains.json"):
                    continue
                if cancelled():
                    raise InterruptedError()
                if entry.size_bytes > budget:
                    unread = True
                    continue
                try:
                    raw = exact_bytes(scopes[source], entry.ref, max_bytes=budget)
                    budget -= len(raw)
                    found = _find_object(parse_json(raw.decode("utf-8-sig")), brain)
                except (OSError, ValueError, RecursionError):
                    unread = True
                    continue
                if found is not None:
                    rows = [(k, v) for k, v in _flatten(found) if k != "id"]
                    return tuple(rows[:MAX_AI_ROWS]), "OK"
        return (), "NOT_READ" if unread or not scopes else "NOT_FOUND"

    def _skill_names(self, data, source, ids, language):
        """The monster's own source first, then the others; the chosen language before English."""
        found = {}
        for lang in dict.fromkeys(x.casefold() for x in (language, "english")):
            for sid in sorted(data.allowed, key=lambda s: (s != source, str(s))):
                keys = {SKILL_KEY.format(i): i for i in ids if i not in found}
                for key, values in (self._store.localization_texts(sid, lang, keys).items() if keys else ()):
                    if len(values) == 1 and values[0].strip():
                        found[keys[key]] = values[0]
        return found

    def _viewer(self, query, data, scopes, cancelled):
        found = data.find(query.filters.get("id"), query.filters.get("source"))
        entry = found[0]
        ref, parsed, file = entry
        row = data.row(entry)
        art = self._art(ref, file)
        art_rows = {s["id"]: tuple((k, s[k]) for k in ("anim", "fx", "targchestfx") if s.get(k))
                    for s in (art.parsed_data.get("skills") if art else ()) or ()}
        effects = self._effects(data, [e for s in parsed.get("skills") or () for e in s.get("effects") or ()], ref.source_id)
        skill_names = self._skill_names(data, ref.source_id, [s["id"] for s in parsed.get("skills") or ()], query.language)
        skills = tuple(MonsterSkill(s["id"], tuple((k, s[k]) for k in SKILL_FIELDS if s.get(k)),
            read_ranks(s.get("launch")), read_ranks(s.get("target")),
            tuple(effects.get(e) or MonsterEffect(e, False) for e in s.get("effects") or ()),
            art_rows.get(s["id"], ()), skill_names.get(s["id"], "")) for s in parsed.get("skills") or ())
        nodes = parsed.get("nodes") or ()
        traits = tuple((name, _line(name, fields).partition(": ")[2]) for name, fields in nodes if name not in SHOWN_ELSEWHERE)
        by_name = {}
        for other in data.monsters:
            for name in (other[0].data_id, other[1].get("species")):
                if name:
                    by_name.setdefault(name, []).append(other)
        links = {}
        for _, fields in nodes:
            for key, values in fields:
                if key in MONSTER_FIELDS:
                    for value in values:
                        for other in by_name.get(value, ()):
                            if other[0].data_id != ref.data_id:
                                links.setdefault(other[0].data_id, data.link("monster.viewer", other))
        siblings = {}
        for other in by_name.get(row.species, ()):
            if other[0].data_id != ref.data_id and other[0].source_id == ref.source_id:
                siblings.setdefault(other[0].data_id, data.link("monster.viewer", other))
        ai, ai_status = self._ai(data, scopes, ref, parsed.get("brain"), cancelled)
        names = []
        for language in dict.fromkeys(x.casefold() for x in (query.language, "english")):
            values = self._store.localization_texts(ref.source_id, language, (NAME_KEY.format(ref.data_id),))
            names += [(language, v) for v in values.get(NAME_KEY.format(ref.data_id), ())]
        images = [i for i in self._resources(ref, file) if i[1] == "PNG" and i[2] == "variant"]
        image = max(images, key=lambda i: (i[3] or (0, 0))[0] * (i[3] or (0, 0))[1], default=None)
        return MonsterDetail(row, tuple(names), skills, traits, parsed.get("brain") or "", ai, ai_status,
            tuple(links.values()),
            tuple(MonsterLink(data.dungeon_name(d), Address("dungeon.list", (("id", d),)).format()) for d in row.dungeons),
            tuple(siblings[k] for k in sorted(siblings)),
            tuple(MonsterLink(data.label(o[0]) + (" · " + _mode(o[2].path) if _mode(o[2].path) else ""),
                monster_address("monster.viewer", o[0].data_id, o[0].source_id))
                for o in data.find(ref.data_id) if o[0].source_id != ref.source_id),
            (file.path, *((art.related_files[0].path,) if art else ())),
            tuple(_line(name, fields) for name, fields in nodes),
            MonsterImage(image[0].ref, image[3]) if image else None, data.revision)

    # -- build -----------------------------------------------------------
    def _build(self, query, data, scopes, cancelled):
        entry = data.find(query.filters.get("id"), query.filters.get("source"))[0]
        ref, parsed, _ = entry
        columns = [entry]
        wanted = query.filters.get("compare") or ()
        if wanted:
            columns += [data.find(other)[0] for other in wanted if other != ref.data_id]
        else:
            species = parsed.get("species")
            columns += sorted((m for m in data.monsters if species and m[1].get("species") == species
                and m[0].source_id == ref.source_id and m[0].record_id != ref.record_id), key=lambda m: (m[0].data_id, m[2].path))
        columns = columns[:MAX_COMPARE]
        stat_maps = [m[1].get("stats") or {} for m in columns]
        keys = [k for k in (*CORE_STATS, *RESISTS) if any(k in s for s in stat_maps)]
        keys += [k for s in stat_maps for k in s if k not in keys]
        stats = [("size", tuple(m[1].get("size") or "" for m in columns)),
                 ("enemy_type", tuple(", ".join(m[1].get("enemy_types") or ()) for m in columns))]
        stats += [(k, tuple(s.get(k, "") for s in stat_maps)) for k in dict.fromkeys(keys)]
        skill_maps = [{s["id"]: s for s in m[1].get("skills") or ()} for m in columns]
        skills = tuple((sid, tuple(self._skill_facts(m[sid]) if sid in m else "" for m in skill_maps))
            for sid in dict.fromkeys(s for m in skill_maps for s in m))
        own = parsed.get("skills") or ()
        launch, target = [read_ranks(s.get("launch")) for s in own], [read_ranks(s.get("target")) for s in own]
        names = {ref.data_id, parsed.get("species")} - {None, ""}
        sums = {}
        for _, name, _, mash, group in data.groups:
            weight = _number(group["chance"])
            key = (mash.record_id, group["slot"])
            sums[key] = None if weight is None or sums.get(key, Decimal(0)) is None else sums.get(key, Decimal(0)) + weight
        encounters, companions = [], {}
        for dungeon, name, conditional, mash, group in data.groups:
            if not names.intersection(group["types"]):
                continue
            total = sums[(mash.record_id, group["slot"])]
            share = "" if conditional or not total else f"{_number(group['chance']) / total * 100:.1f}%"
            encounters.append(Encounter(dungeon, name, group["slot"], group["chance"], share, tuple(group["types"]),
                conditional, data.label(mash)))
            for other in dict.fromkeys(group["types"]):
                if other not in names:
                    companions[other] = companions.get(other, 0) + 1
        encounters.sort(key=lambda e: (e.dungeon, e.source_label, e.conditional, e.file, e.slot))
        return MonsterBuild(data.row(entry), tuple(data.row(m) for m in columns), tuple(stats), skills,
            tuple(sum(r in x.ranks for x in launch) for r in (1, 2, 3, 4)),
            tuple(sum(r in x.ranks and not x.own_side for x in target) for r in (1, 2, 3, 4)),
            tuple(encounters), tuple(sorted(companions.items(), key=lambda c: (-c[1], c[0]))), data.revision)

    @staticmethod
    def _skill_facts(skill):
        facts = " · ".join(f"{k} {skill[k]}" for k in SKILL_FIELDS if skill.get(k))
        effects = ", ".join(skill.get("effects") or ())
        return facts + (" | " + effects if effects else "")

    # -- files -----------------------------------------------------------
    def _resources(self, ref, file):
        """(entry, kind, place, dimensions, observation) of the species folder of this definition."""
        variant = file.path.rsplit("/", 1)[0] + "/"
        species = variant[:-1].rsplit("/", 1)[0] + "/"
        rows = []
        if species.casefold().rsplit("/", 2)[-2] == "monsters":   # monsters/<id>/ without a variant folder
            species = variant
        for entry in self._store.list_inventory(ref.source_id):
            path = entry.ref.path
            kind = RESOURCE_KINDS.get("." + path.rsplit(".", 1)[-1].casefold())
            if kind is None or not path.startswith(species):
                continue
            inner = path[len(species):].split("/")[0].casefold()
            name = ref.data_id.casefold()
            stem = species[:-1].rsplit("/", 1)[-1].casefold()
            place = "variant" if path.startswith(variant) else \
                "other_variant" if inner != name and inner.startswith(stem + "_") and "/" in path[len(species):] else "shared"
            observed = self._store.resource_observation(entry.ref)
            observed = observed[0] if observed is not None and not observed[2] else None
            ready = observed is not None and observed.status is MetadataStatus.READY
            dimensions = tuple(observed.metadata["dimensions"]) if ready and kind == "PNG" else None
            rows.append((entry, kind, place, dimensions, observed))
        return rows

    def _skin(self, query, data, scopes, cancelled):
        entry = data.find(query.filters.get("id"), query.filters.get("source"))[0]
        ref, _, file = entry
        found = self._resources(ref, file)
        sizes = {}
        for e, kind, _, dimensions, _ in found:
            if kind == "PNG":
                sizes.setdefault(e.ref.path.rsplit("/", 1)[-1].casefold(), set()).add(dimensions)
        labels = {m[0].source_id: data.label(m[0]) for m in data.monsters}
        paths = {source: {e.ref.path for e in self._store.list_inventory(source)} for source in data.allowed if source != ref.source_id}
        files = []
        for e, kind, place, dimensions, observed in found:
            detail = "" if dimensions is None else f"{dimensions[0]}×{dimensions[1]}"
            if kind == "SKEL" and observed is not None:
                detail = "Spine " + str(observed.metadata.get("header_version") or "?")
            elif kind == "ATLAS" and observed is not None and observed.status is MetadataStatus.READY:
                detail = ", ".join(f"{p['name']} {p['size'][0]}×{p['size'][1]}" + self._page_mark(p, sizes)
                                   for p in observed.metadata.get("pages") or () if isinstance(p, Mapping))
            files.append(SkinFile(e.ref, kind, place, detail,
                tuple(labels.get(s, str(s)[:8]) for s, held in paths.items() if e.ref.path in held)))
        order = {"variant": 0, "shared": 1, "other_variant": 2}
        files.sort(key=lambda f: (order[f.place], f.kind != "PNG", f.file.path))
        return MonsterSkin(data.row(entry), tuple(files), data.revision)

    @staticmethod
    def _page_mark(page, sizes):
        """Page size the atlas declares against same-named PNGs: ∅ none found, ≠ other size."""
        found = sizes.get(str(page["name"]).casefold())
        if not found:
            return " (PNG ∅)"
        return "" if tuple(page["size"]) in found else " (PNG ≠)"

    def _image(self, query, data, scopes, cancelled):
        entry = data.find(query.filters.get("id"), query.filters.get("source"))[0]
        ref, _, file = entry
        for e, kind, _, _, observed in self._resources(ref, file):
            if kind == "PNG" and e.ref.path == query.filters.get("path"):
                if ref.source_id not in scopes:
                    raise _Refused(ErrorCode.ACCESS_DENIED, "alpha.monster.source_closed")
                return exact_png(scopes[ref.source_id], e.ref, observed, role="RAW_TEXTURE",
                    budget=[MAX_IMAGE_BYTES], size_bytes=e.size_bytes)
        raise _Refused(ErrorCode.NOT_FOUND, "alpha.monster.no_image")

    # -- settings --------------------------------------------------------
    def _settings(self, query, data, scopes, cancelled):
        entry = data.find(query.filters.get("id"), query.filters.get("source"))[0]
        ref, parsed, file = entry
        scope = scopes.get(ref.source_id)
        if scope is None:
            raise _Refused(ErrorCode.ACCESS_DENIED, "alpha.monster.source_closed")
        art = self._art(ref, file)
        art_file = art.related_files[0] if art else None
        try:
            info_text = exact_bytes(scope, file, max_bytes=MAX_DEFINITION_BYTES).decode("utf-8-sig")
            art_text = exact_bytes(scope, art_file, max_bytes=MAX_DEFINITION_BYTES).decode("utf-8-sig") if art_file else ""
        except (OSError, ValueError):
            raise _Refused(ErrorCode.IO_ERROR, "alpha.monster.unreadable") from None
        resources, note = [], ""
        if query.filters.get("borrow") is True:
            found = [r for r in self._resources(ref, file) if r[2] in ("variant", "shared")]
            if sum(r[0].size_bytes for r in found) > MAX_BORROW_BYTES:
                note = "too_large"
            else:
                try:
                    for r in found:
                        if cancelled():
                            raise InterruptedError()
                        resources.append(DraftResource(r[0].ref.path, exact_bytes(scope, r[0].ref, max_bytes=MAX_BORROW_BYTES)))
                except (OSError, ValueError) as error:
                    if isinstance(error, InterruptedError):
                        raise
                    resources, note = [], "unreadable"
        known = {m[0].data_id for m in data.monsters} | {m[1].get("species") for m in data.monsters} - {None}
        dungeons = {r.data_id for r in self._store.list_refs(data_type="dungeon") if r.source_id in data.allowed}
        dungeons |= {d for found in data.in_dungeon.values() for d in found}      # a mash folder is evidence too
        return MonsterDraftSource(data.row(entry), data.name(ref)[0], file.path, info_text,
            art_file.path if art_file else "", art_text, frozenset(known), tuple(sorted(dungeons)),
            tuple(resources), note, tuple(str(s.root) for s in scopes.values()), data.revision)


def catalog_sections(category_id, ref, snapshot, allowed, language, store):
    """Shared monster list detail: buttons to this monster in the monster screens."""
    if category_id != "monster":
        return ()
    names = {"viewer": ("뷰어", "Viewer"), "build": ("구성", "Build"), "skin": ("스킨", "Skins"), "settings": ("설정", "Settings")}
    return (CatalogSection("alpha.monster.open_pages", links=tuple(
        CatalogLink(ko if language == "koreana" else en, monster_address("monster." + page, ref.data_id, ref.source_id))
        for page, (ko, en) in names.items())),)

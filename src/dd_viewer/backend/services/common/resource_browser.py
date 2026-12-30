"""Resource browser read service (CR-V2-RES-001 S01/S02): every committed file, its origin and references.

Reads the committed index only (no UI, no edits); the PNG preview and playback read one file each. Shown relations are limited to
what files state or what their location states:
- atlas -> texture pages by the page names written in the atlas, and the reverse;
- skeleton <-> atlas with the same file name stem;
- file -> records parsed from it, and the hero/monster/dungeon/building folder that holds it;
- the same path, or the same content (SHA-256), in other registered sources.
Which same-path file the game uses depends on the in-game mod list, so no winner is chosen here.
Commands ``resource.list`` / ``resource.get`` (read).
"""
from collections import defaultdict
from dataclasses import dataclass, replace
from dd_viewer.backend.resources.media import MediaChanged, read_media
from dd_viewer.backend.services.common.resources import ResourceService
from dd_viewer.backend.services.common.game_animations import list_animations, set_files
from dd_viewer.backend.services.common.game_fonts import GameFontService
from dd_viewer.backend.services.common.game_layouts import GameLayoutService
from dd_viewer.backend.services.common.game_media import GameMediaService
from dd_viewer.backend.services.common.glossary import GlossaryReads
from dd_viewer.backend.services.common.resource_gallery import ResourceGalleryService
from dd_viewer.backend.services.common.text_colours import TextColourService
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode, ErrorCategory, Severity, ErrorInfo
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import (CATEGORIES, CATEGORY_BY_ENTITY, CatalogLink, CatalogSection,
    record_address, search_address)
from dd_viewer.shared.models.game_animations import ANIMATIONS_SCOPE, SET_FILES_SCOPE
from dd_viewer.shared.models.game_fonts import FONTS_SCOPE, SAMPLE_SCOPE
from dd_viewer.shared.models.game_layouts import LAYOUTS_SCOPE
from dd_viewer.shared.models.game_media import BANK_SCOPE, MEDIA_LIST_SCOPE
from dd_viewer.shared.models.glossary import CHECK_SCOPE, NAMES_SCOPE
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.resource_browser import (AREAS, CATEGORIES as MENUS, DETAIL_SCOPE, FILES_SCOPE, GROUPS, LIST_SCOPE, MAX_LINKS,
    MAX_MEDIA_BYTES, MAX_PICKED, MAX_PICKED_BYTES, MAX_ROWS, MAX_TEXT, MEDIA_SCOPE, PLAYABLE, ROUTE, ResourceDetail, ResourceFiles,
    ResourceMedia, ResourcePage, ResourceRow, category_of, group_of, in_area, resource_address, support_of, top_folder)
from dd_viewer.shared.models.resource_gallery import GALLERY_SCOPE, PICTURES_SCOPE
from dd_viewer.shared.models.resource_metadata import MetadataStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.text_colours import COLOURS_SCOPE, USES_SCOPE

COMMANDS = {
    "resource.list": {"access": "read", "summary": "List files of the registered sources with type and issues"},
    "resource.get": {"access": "read", "summary": "Origin, references and duplicates of one file"},
    "resource.gallery": {"access": "read", "summary": "Pictures by menu and owner, with every version found"},
}
_ISSUE_STATUS = {MetadataStatus.INVALID: "UNREADABLE", MetadataStatus.UNKNOWN: "UNREADABLE",
    MetadataStatus.UNSUPPORTED: "UNSUPPORTED_VERSION"}


def failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


@dataclass(frozen=True, slots=True)
class _File:
    source_id: object
    label: str
    base: bool
    entry: object
    observation: object

    @property
    def path(self):
        return self.entry.ref.path


class _Inventory:
    """Committed files of the sources in scope with lookups by path, name and content."""

    def __init__(self, store, sources, cancelled):
        self.files = []
        self.by_path = defaultdict(list)      # folded path -> files
        self.by_name = defaultdict(list)      # folded file name -> files
        self.by_digest = defaultdict(list)
        for source_id, label in sources:
            observed = {o.ref.path: o for o in store.resource_observations(source_id)}
            for i, entry in enumerate(store.list_inventory(source_id)):
                if i % 512 == 0 and cancelled():
                    raise InterruptedError
                item = _File(source_id, label, entry.ref.source is SourceType.BASE_GAME, entry, observed.get(entry.ref.path))
                self.files.append(item)
                folded = item.path.casefold()
                self.by_path[folded].append(item)
                self.by_name[folded.rsplit("/", 1)[-1]].append(item)
                self.by_digest[entry.ref.fingerprint.digest].append(item)
        self.files.sort(key=lambda f: (f.path.casefold(), not f.base, f.label, str(f.source_id)))
        self.users = defaultdict(list)        # id(texture) -> atlases that name it
        self.rows = []
        for i, item in enumerate(self.files):
            if i % 512 == 0 and cancelled():
                raise InterruptedError
            self.rows.append(self._row(item))

    def pages(self, atlas):
        o = atlas.observation
        if o is None or o.status is not MetadataStatus.READY:
            return ()
        return tuple(p["name"] for p in o.metadata.get("pages", ()))

    def find_page(self, atlas, page):
        """Files matching one atlas page: beside the atlas, else inside the same actor folder.

        Hero textures are kept per palette (heroes/<id>/<id>_A/anim/x.png) while the atlas is in
        heroes/<id>/anim/, so the folder above the atlas folder is searched too. The atlas's own
        source is preferred; other sources in scope come next (a mod may rely on base files).
        """
        folder = atlas.path.casefold().rpartition("/")[0]
        exact = self.by_path.get((folder + "/" if folder else "") + page.casefold(), ())
        parent = folder.rpartition("/")[0]
        near = [f for f in self.by_name.get(page.casefold(), ()) if parent and f.path.casefold().startswith(parent + "/")]
        for candidates in (exact, near):
            own = [f for f in candidates if f.source_id == atlas.source_id]
            if own:
                return own
        return list(exact) or near

    def partner(self, item):
        """Same-stem skeleton/atlas partner files (own source first)."""
        path = item.path.casefold()
        for a, b in ((".skel", ".atlas"), (".atlas", ".skel")):
            if path.endswith(a):
                found = self.by_path.get(path[:-len(a)] + b, ())
                return [f for f in found if f.source_id == item.source_id] or list(found)
        return []

    def _row(self, item):
        o, path = item.observation, item.path.casefold()
        issue = _ISSUE_STATUS.get(o.status) if o is not None else None
        if issue == "UNSUPPORTED_VERSION" and str(o.metadata.get("header_version")).startswith("2.1."):
            issue = None                      # working Workshop mods ship 2.1.08 beside the game's own 2.1.27
        if path.endswith(".atlas"):
            for page in self.pages(item):
                found = self.find_page(item, page)
                for texture in found:
                    self.users[id(texture)].append(item)
                if not found:
                    issue = issue or "PAGE_NOT_FOUND"
        elif path.endswith(".skel") and not self.partner(item):
            issue = issue or "ATLAS_NOT_FOUND"
        dims = o.metadata.get("dimensions") if o is not None else None
        others = sum(1 for f in self.by_path[path] if f.source_id != item.source_id)
        return ResourceRow(item.source_id, item.label, item.path, group_of(item.path), item.entry.size_bytes,
            tuple(dims) if dims else None, issue, others)


class ResourceBrowserService:
    def __init__(self, store):
        self._store = store
        self._resources = ResourceService()
        self._colours = TextColourService(store)
        self._fonts = GameFontService(store)
        self._words = GlossaryReads(store)
        self._media_files = GameMediaService(store)
        self._layouts = GameLayoutService(store)
        self._gallery = ResourceGalleryService(store)
        self._cache = None                    # (revision, sources) -> _Inventory of the latest request

    def _inventory(self, sources, cancelled):
        key = (self._store.revision, tuple(sources))
        if self._cache is None or self._cache[0] != key:
            self._cache = None
            self._cache = (key, _Inventory(self._store, key[1], cancelled))
        return self._cache[1]

    def read(self, query, *, allowed_sources, scopes, cancelled):
        """Screen-module entry (MODULE_READ): scope ``resource.list``, ``.detail``, ``.media`` or ``.files``.

        ``resource.detail`` takes filters ``path`` and optional ``source``; the PNG preview is
        read bounded and checked against the committed fingerprint. ``resource.media`` takes the same
        filters and gives the bytes of one sound or video to play. ``resource.files`` takes ``files``,
        pairs of source id and path, and gives their bytes to copy into a book (saved_books).
        """
        sources = tuple((s.ref.source_id, s.ref.source_type.value + " · " + str(s.ref.source_id)[:8]) for s in scopes
            if s.ref.source_id in allowed_sources)
        if query.scope == LIST_SCOPE:
            return self.list(query, sources=sources, cancelled=cancelled)
        if query.scope == MEDIA_SCOPE:
            return self._media(query, sources, scopes, cancelled)
        if query.scope == COLOURS_SCOPE:
            return self._colours.colours(query.language, sources, scopes, cancelled)
        if query.scope == USES_SCOPE:
            return self._colours.uses(query.filters.get("name"), query.language, sources, cancelled)
        if query.scope == MEDIA_LIST_SCOPE:
            return self._media_files.list(sources, scopes, cancelled)
        if query.scope in (ANIMATIONS_SCOPE, SET_FILES_SCOPE):
            try:
                inventory = self._inventory(sources, cancelled)
            except InterruptedError:
                return Result(ResultStatus.CANCELLED)
            return set_files(inventory, scopes, query.filters) if query.scope == SET_FILES_SCOPE else \
                list_animations(inventory, scopes, self._store.revision, cancelled)
        if query.scope in (GALLERY_SCOPE, PICTURES_SCOPE):
            try:
                inventory = self._inventory(sources, cancelled)
                return self._gallery.gallery(query, inventory, sources, cancelled) if query.scope == GALLERY_SCOPE else \
                    self._gallery.pictures(query, inventory, scopes, cancelled)
            except InterruptedError:
                return Result(ResultStatus.CANCELLED)
        if query.scope == LAYOUTS_SCOPE:
            return self._layouts.list(sources, scopes, cancelled)
        if query.scope == BANK_SCOPE:
            return self._media_files.bank(query.filters, sources, scopes)
        if query.scope == NAMES_SCOPE:
            return self._words.names(query, sources, scopes, cancelled)
        if query.scope == CHECK_SCOPE:
            return self._words.check(query, sources, cancelled)
        if query.scope == FONTS_SCOPE:
            return self._fonts.fonts(query.language, sources, scopes, cancelled)
        if query.scope == SAMPLE_SCOPE:
            return self._fonts.sample(query.filters, sources, scopes)
        if query.scope == FILES_SCOPE:
            return self._files(query, sources, scopes, cancelled)
        if query.scope != DETAIL_SCOPE:
            return failure(ErrorCode.UNSUPPORTED, "session.unsupported")
        result = self.detail(query.filters.get("path"), sources=sources, source_id=query.filters.get("source"),
            cancelled=cancelled)
        if result.status is not ResultStatus.OK or result.data.support != "PREVIEW":
            return result
        row = result.data.row
        found = self._store.resource_entry(row.source_id, row.path)
        if found is None:
            return result
        scope = next(s for s in scopes if s.ref.source_id == row.source_id)
        return replace(result, data=replace(result.data, image=self._resources.preview_png(scope, *found)))

    def _media(self, query, sources, scopes, cancelled):
        found = self.detail(query.filters.get("path"), sources=sources, source_id=query.filters.get("source"), cancelled=cancelled)
        if found.status is not ResultStatus.OK:
            return found
        row = found.data.row
        if found.data.support != "PLAY":
            return failure(ErrorCode.UNSUPPORTED, "alpha.resource.media_unsupported")
        entry = next(f.entry for f in self._inventory(sources, cancelled).by_path[row.path.casefold()] if f.source_id == row.source_id)
        if entry.size_bytes > MAX_MEDIA_BYTES:
            return failure(ErrorCode.UNSUPPORTED, "alpha.resource.media_limit")
        scope = next(s for s in scopes if s.ref.source_id == row.source_id)
        try:
            data = read_media(scope, entry.ref, max_bytes=MAX_MEDIA_BYTES)
        except MediaChanged:
            return failure(ErrorCode.STALE_REVISION, "alpha.resource.media_unreadable")
        except (OSError, ValueError):
            return failure(ErrorCode.RESOURCE_MISSING, "alpha.resource.media_unreadable")
        return Result(ResultStatus.OK, ResourceMedia(row.source_id, row.path, data), verification=Verification.UNVERIFIED)

    def _files(self, query, sources, scopes, cancelled):
        wanted = query.filters.get("files") or ()
        if not wanted or len(wanted) > MAX_PICKED:
            return failure(ErrorCode.INVALID_INPUT, "alpha.resource.bad_filter")
        try:
            inventory = self._inventory(sources, cancelled)
        except InterruptedError:
            return Result(ResultStatus.CANCELLED)
        by_id = {str(s.ref.source_id): s for s in scopes}
        found, failed = [], []
        for source_id, path in wanted:
            entry = next((f.entry for f in inventory.by_path.get(path.casefold(), ()) if str(f.source_id) == source_id), None)
            if entry is None:
                failed.append(path)
            else:
                found.append((by_id[source_id], entry))
        if sum(entry.size_bytes for _, entry in found) > MAX_PICKED_BYTES:
            return failure(ErrorCode.UNSUPPORTED, "alpha.resource.book.too_much")
        files = []
        for scope, entry in found:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            try:
                files.append((entry.ref.path, read_media(scope, entry.ref, max_bytes=MAX_PICKED_BYTES)))
            except (OSError, ValueError):
                failed.append(entry.ref.path)
        return Result(ResultStatus.OK, ResourceFiles(tuple(files), tuple(failed)), verification=Verification.UNVERIFIED)

    def list(self, query, *, sources, cancelled=lambda: False):
        """``sources``: ((source_id, label), ...) already scoped by the caller.

        Filters: ``area`` (part of the Resource Manager), ``group``, ``category`` (menu the file
        belongs to), ``folder`` (top folder), ``issue`` (True = only files with an issue),
        ``offset``. ``query.text`` matches the path. ``query.source_filter`` narrows the rows but
        same-path and texture lookups still use every source in ``sources``.
        """
        text = (query.text or "").strip().casefold().replace("\\", "/")
        if len(text) > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.resource.query_too_long")
        group = query.filters.get("group") or "ALL"
        folder = query.filters.get("folder")
        category = query.filters.get("category") or ""
        only_issues = query.filters.get("issue") or False
        area = query.filters.get("area") or ""
        offset = query.filters.get("offset") or 0
        if (group != "ALL" and group not in GROUPS) or area not in AREAS or type(offset) is not int or offset < 0 \
                or category not in ("", *MENUS) or type(only_issues) is not bool or (folder is not None and not isinstance(folder, str)):
            return failure(ErrorCode.INVALID_INPUT, "alpha.resource.bad_filter")
        limit = min(query.page_request.limit if query.page_request is not None else 200, MAX_ROWS)
        revision = self._store.revision
        try:
            inventory = self._inventory(sources, cancelled)
        except InterruptedError:
            return Result(ResultStatus.CANCELLED)
        rows = [r for r in inventory.rows if in_area(r.path, r.group, area)] if area else inventory.rows
        if query.source_filter is not None:
            wanted = set(query.source_filter)
            rows = [r for r in rows if r.source_id in wanted]
        counts, menus, folders, issues = defaultdict(int), defaultdict(int), set(), 0
        matched = []
        for row in rows:
            counts[row.group] += 1
            menu = category_of(row.path)
            menus[menu] += 1
            top = top_folder(row.path)
            folders.add(top)
            issues += row.issue is not None
            if (group == "ALL" or row.group == group) and (not category or menu == category) \
                    and (folder is None or top.casefold() == folder.casefold()) \
                    and (not only_issues or row.issue is not None) and (not text or text in row.path.casefold()):
                matched.append(row)
        page = ResourcePage(tuple(matched[offset:offset + limit]), len(matched),
            tuple((g, counts[g]) for g in GROUPS if counts[g]), tuple(sorted(folders, key=str.casefold)),
            tuple((m, menus[m]) for m in MENUS if menus[m]),
            len(rows), issues, offset, revision, offset + limit < len(matched))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.resource.revision_changed")
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED)

    def detail(self, path, *, sources, source_id=None, cancelled=lambda: False):
        """One file by path; without ``source_id`` the base game's file is preferred."""
        if not isinstance(path, str) or not path:
            return failure(ErrorCode.INVALID_INPUT, "alpha.resource.path_required")
        revision = self._store.revision
        try:
            inventory = self._inventory(sources, cancelled)
        except InterruptedError:
            return Result(ResultStatus.CANCELLED)
        same = inventory.by_path.get(path.casefold().replace("\\", "/"), ())
        matches = [f for f in same if source_id is None or str(f.source_id) == str(source_id)]
        if not matches:
            return failure(ErrorCode.NOT_FOUND, "alpha.resource.file_missing")
        item = min(matches, key=lambda f: (not f.base, f.label, str(f.source_id)))
        row = inventory.rows[next(i for i, f in enumerate(inventory.files) if f is item)]
        records = self._store.records_for_file(item.source_id, item.path)
        sections = [self._file_section(item, row)]
        sections += self._reference_sections(inventory, item)
        sections += self._duplicate_sections(inventory, item)
        data = ResourceDetail(row, support_of(item.path, bool(records)), tuple(sections), revision,
            self._screens(item, records, tuple(s for s, _ in sources)))
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.resource.revision_changed")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    @staticmethod
    def _file_section(item, row):
        rows = [("path", item.path), ("source", item.label), ("size", f"{row.size_bytes:,} B")]
        if row.dimensions:
            rows.append(("dimensions", f"{row.dimensions[0]} × {row.dimensions[1]}"))
        if item.observation is not None and item.observation.metadata.get("header_version") is not None:
            rows.append(("spine_version", item.observation.metadata["header_version"] or "?"))
        rows.append(("sha256", item.entry.ref.fingerprint.digest))
        return CatalogSection("alpha.resource.section.file", tuple(rows))

    @staticmethod
    def _file_links(files, item, *, with_path=True):
        links = []
        for f in files[:MAX_LINKS]:
            address = resource_address(f.path, f.source_id)
            if address is not None:
                label = f.path if with_path else f.label
                if with_path and f.source_id != item.source_id:
                    label += " · " + f.label
                links.append(CatalogLink(label, address))
        return tuple(links)

    def _reference_sections(self, inventory, item):
        out, path = [], item.path.casefold()
        if path.endswith(".atlas") and inventory.pages(item):
            rows, targets = [], []
            for page in inventory.pages(item):
                found = inventory.find_page(item, page)
                rows.append((page, str(len(found)) if found else "∅"))
                targets.extend(f for f in found if all(f is not t for t in targets))
            out.append(CatalogSection("alpha.resource.section.pages", tuple(rows), self._file_links(targets, item),
                "alpha.resource.note.pages_missing" if any(v == "∅" for _, v in rows) else None))
        if path.endswith((".skel", ".atlas")):
            partner = inventory.partner(item)
            out.append(CatalogSection("alpha.resource.section.partner", (), self._file_links(partner, item),
                None if partner else "alpha.resource.note.partner_missing"))
        users = inventory.users.get(id(item), ())
        if users:
            out.append(CatalogSection("alpha.resource.section.used_by_atlas", (), self._file_links(users, item)))
        return out

    def _duplicate_sections(self, inventory, item):
        out = []
        same = [f for f in inventory.by_path[item.path.casefold()] if f is not item]
        digest = item.entry.ref.fingerprint.digest
        if same:
            rows = tuple((f.label, "=" if f.entry.ref.fingerprint.digest == digest else "≠") for f in same[:MAX_LINKS])
            out.append(CatalogSection("alpha.resource.section.same_path", rows, self._file_links(same, item, with_path=False),
                "alpha.resource.note.same_path"))
        copies = [f for f in inventory.by_digest[digest] if f is not item and all(f is not s for s in same)]
        if copies:
            out.append(CatalogSection("alpha.resource.section.same_content", (), self._file_links(copies, item)))
        return out

    def _screens(self, item, records, allowed):
        """Buttons to the screens that show this file's records or the folder that holds it."""
        links = {}

        def add(label, address):
            if len(links) < MAX_LINKS:
                links.setdefault(address, CatalogLink(label, address))

        def exists(entity, data_id):
            return any(self._store.resolve(entity, data_id, s).candidates for s in (item.source_id, *allowed))

        for ref in records:
            category = CATEGORY_BY_ENTITY.get(ref.entity_type)
            if category is not None:
                add(ref.data_id, record_address(category.category_id, ref.data_id, ref.source_id))
        parts = item.path.split("/")
        folders = parts[:-1]
        for i, name in enumerate(folders[:-1]):
            owner, folded = folders[i + 1], name.casefold()
            if folded == "heroes" and exists("hero_class", owner):
                add(owner, Address("hero.list", (("q", owner),)).format())
            elif folded == "monsters":
                variant = folders[i + 2] if i + 2 < len(folders) else None
                if variant and exists("monster", variant):
                    add(variant, record_address("monster", variant))
                elif not variant:
                    add(owner, search_address("monster", owner))
            elif folded == "dungeons" and exists("dungeon", owner):
                add(owner, record_address("dungeon", owner))
            elif folded == "buildings" and exists("town_building", owner):
                add(owner, record_address("building", owner))
        for category in CATEGORIES:
            if category.image_path:
                head, tail = category.image_path.split("{id}")
                if item.path.startswith(head) and item.path.endswith(tail):
                    data_id = item.path[len(head):-len(tail)]
                    if any(exists(e, data_id) for e in category.entity_types):
                        add(data_id, record_address(category.category_id, data_id))
        if group_of(item.path) == "TEXT":
            add("", Address(ROUTE, (("area", "text"),)).format())
        return tuple(links.values())

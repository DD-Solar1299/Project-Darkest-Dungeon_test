"""Pictures of the Resource Manager (scopes ``resource.gallery`` and ``resource.pictures``).

``build`` sorts the committed PNG files and animations of an inventory into owners and plates once per index
revision. ``LookPictureService`` makes the shown pictures: a PNG made smaller, or the first frame of an animation.
Finished pictures are kept by the fingerprints of their files, so a read that was interrupted goes on where it stopped.
Files are only read, bounded and checked against the index.
"""
from collections import OrderedDict, defaultdict
from io import BytesIO

from PIL import Image

from dd_viewer.backend.resources.exact_file import exact_bytes
from dd_viewer.backend.resources.hero_pose import standing_png
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.hero_images import HeroImage
from dd_viewer.shared.models.resource_gallery import (LARGE, MAX_LOOKS, MAX_PLATES, SHELVES, SMALL, GalleryPage, Look,
    LookPictures, Owner, Plate, owner_of, picture_key,
    plate_order, section_of, short_name, skin_of)
from dd_viewer.shared.models.snapshot import Verification

MAX_FILE, MAX_PIXELS = 16 * 1024 * 1024, 16 * 1024 * 1024
MAX_KEPT_BYTES = 96 * 1024 * 1024
MAX_FILES = 12                                  # skeleton, atlas and sheets of one animation
_NAMES = {"hero": ("hero_class_name_{}",), "monster": ("str_monstername_{}", "str_monstername_{}_A", "str_monstername_{}_a"),
    "curio": ("str_curio_title_{}",), "dungeon": ("dungeon_name_{}",), "hamlet": ("town_name_{}",)}
_COVERS = ("idle", "combat")


def _bad():
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.VALIDATION, Severity.ERROR,
        "alpha.resource.bad_filter"),))


def _digest(item):
    return item.entry.ref.fingerprint.digest


class Gallery:
    """Plates of one inventory. ``names(category, owners)`` gives {owner: name}."""

    def __init__(self, inventory, names, cancelled):
        self._inventory = inventory
        self.plates = defaultdict(list)          # (menu, owner) → plates
        sheets = self._animations(cancelled)
        self._stills(sheets, cancelled)
        self.owners = []
        by_shelf = defaultdict(list)
        for category, owner in self.plates:
            by_shelf[category].append(owner)
        for category in SHELVES:
            found = names(category, tuple(o for o in by_shelf[category] if o))
            rows = []
            for owner in by_shelf[category]:
                plates = self.plates[category, owner]
                plates.sort(key=plate_order)
                rows.append(Owner(category, owner, found.get(owner, ""), len(plates), self._cover(plates)))
            self.owners += sorted(rows, key=lambda o: (not o.owner, not o.name, (o.name or o.owner).casefold()))

    @staticmethod
    def _cover(plates):
        poses = [p for p in plates if p.section == "POSE"]
        for name in _COVERS:
            for plate in poses:
                if plate.name.casefold() == name:
                    return plate.looks[0]
        return next((p for p in plates if p.section == "PORTRAIT"), (poses or plates)[0]).looks[0]

    @staticmethod
    def _distinct(looks):
        """Base game first. The same picture for the same skin is listed once."""
        kept = {}
        for token, look in sorted(looks, key=lambda row: (not row[1].base, row[1].source_label, row[1].skin, row[1].path)):
            kept.setdefault((look.skin, token), look)
        return tuple(kept.values())

    def _animations(self, cancelled):
        inventory, sheets, groups = self._inventory, set(), {}
        for i, item in enumerate(inventory.files):
            if i % 512 == 0 and cancelled():
                raise InterruptedError
            path = item.path.casefold()
            if path.endswith(".atlas"):
                for name in inventory.pages(item):
                    sheets.update(id(f) for f in self._pages(item, name))
            elif path.endswith(".skel"):
                groups.setdefault(path, []).append(item)
        plates = defaultdict(list)               # (menu, owner, key) → [(token, look)]
        shown = {}
        for path, skeletons in groups.items():
            if cancelled():
                raise InterruptedError
            atlases = inventory.by_path.get(path[:-5] + ".atlas", ())
            if not atlases:
                continue
            category, owner = owner_of(path)
            key = (category, owner, picture_key(path, owner))
            shown.setdefault(key, short_name(skeletons[0].path, owner))
            plates[key] += self._looks(skeletons, atlases, owner)
        for (category, owner, key), looks in plates.items():
            if looks:
                self.plates[category, owner].append(Plate(category, owner, section_of(key), key, shown[category, owner, key], "", self._distinct(looks)))
        return sheets

    def _pages(self, atlas, name):
        """Every file that can be this sheet: beside the atlas or in a skin folder next to the atlas folder."""
        folder = atlas.path.casefold().rpartition("/")[0]
        parent = folder.rpartition("/")[0]
        return [f for f in self._inventory.by_name.get(name.casefold(), ())
            if f.path.casefold().rpartition("/")[0] == folder or parent and f.path.casefold().startswith(parent + "/")]

    def _looks(self, skeletons, atlases, owner):
        """Looks of one animation: each folder of sheets of each source, drawn with that source's skeleton or the base game's."""
        out = []
        def pick(files, source_id):
            return next((f for f in files if f.source_id == source_id), None) or next((f for f in files if f.base), files[0])
        sources = {f.source_id: f for f in (*skeletons, *atlases)}
        folders = defaultdict(dict)              # (source id, folder) → {sheet name: file}
        for atlas in atlases:
            for name in self._inventory.pages(atlas):
                for f in self._pages(atlas, name):
                    folders[f.source_id, f.path.casefold().rpartition("/")[0]][name.casefold()] = f
                    sources.setdefault(f.source_id, f)
        for source_id, some in sources.items():
            skel, atlas = pick(skeletons, source_id), pick(atlases, source_id)
            pages = [p.casefold() for p in self._inventory.pages(atlas)]
            # A source without sheets of its own changes the movement only: show it on the sheets that exist.
            own = [folder for s, folder in folders if s == source_id]
            places = own or dict.fromkeys(folder for _, folder in folders)
            for folder in places:
                def sheet(name):
                    found = [files[name] for (_, where), files in folders.items() if where == folder and name in files]
                    return pick(found, source_id) if found else None
                files = [sheet(name) for name in pages]
                if not files or None in files:
                    continue
                parts = [skel, atlas, *files]
                game = [{_digest(f) for f in rows if f.base} for rows in (skeletons, atlases)]
                copies = [f for f, same in zip((skel, atlas), game) if f.source_id == source_id and _digest(f) not in same]
                copies += [f for f in files if f.source_id == source_id]
                if not copies:
                    continue
                out.append((tuple(map(_digest, parts)), self._look(some, parts, copies, owner, files[0])))
        return out

    @staticmethod
    def _look(source, parts, copies, owner, picture):
        place = lambda files: tuple((str(f.source_id), f.path) for f in files)
        meta = picture.observation.metadata.get("dimensions") if picture.observation is not None else None
        return Look(str(source.source_id), source.label, source.base, skin_of(picture.path, owner), place(parts), place(copies),
            tuple(meta) if meta else None, _digest(picture))

    def _stills(self, sheets, cancelled):
        groups, slots = defaultdict(list), defaultdict(dict)
        for i, item in enumerate(self._inventory.files):
            if i % 512 == 0 and cancelled():
                raise InterruptedError
            if not item.path.casefold().endswith(".png") or id(item) in sheets:
                continue
            category, owner = owner_of(item.path)
            key = (category, owner, picture_key(item.path, owner))
            groups[key].append(((_digest(item),), self._look(item, [item], [item], owner, item)))
            slots[key].setdefault(skin_of(item.path, owner), item.path)
        for (category, owner, key), looks in groups.items():
            looks = self._distinct(looks)
            for skin, path in slots[category, owner, key].items():
                self.plates[category, owner].append(Plate(category, owner, section_of(path), key, short_name(path, owner), skin,
                    tuple(sorted(looks, key=lambda look: look.skin != skin))))

    # -- asked by the screen ---------------------------------------------
    def page(self, category, owner, text, source_ids, revision):
        """``owner`` None lists the owners of the menu; ``text`` searches everywhere below what is chosen."""
        text = text.casefold()
        names = {(o.category, o.owner): o.name for o in self.owners}
        def of_source(plate):
            """The plate with the wanted sources' looks first, or None when it has none."""
            if source_ids is None:
                return plate
            wanted = [look for look in plate.looks if look.source_id in source_ids]
            if not wanted:
                return None
            rest = [look for look in plate.looks if look.source_id not in source_ids]
            return Plate(plate.category, plate.owner, plate.section, plate.key, plate.name, plate.skin, (*wanted, *rest))
        shelves, owners, plates = defaultdict(int), [], []
        for row in self.owners:
            whose = (row.category, row.owner)
            found = [p for p in map(of_source, self.plates[whose]) if p is not None]
            if not found:
                continue
            shelves[row.category] += len(found)
            owners.append(row if source_ids is None else Owner(*whose, row.name, len(found), self._cover(found)))
            here = (not category or row.category == category) and (owner is None or row.owner == owner)
            if text and here:
                all_of_it = text in names[whose].casefold() or text in row.owner
                plates += [p for p in found if all_of_it or text in p.key or text in p.name.casefold()]
            elif here and category and owner is not None:
                plates += found
        return GalleryPage(tuple((s, shelves[s]) for s in SHELVES if shelves[s]), tuple(owners), category, owner,
            tuple(plates[:MAX_PLATES]), len(plates), revision)


def owner_names(store, sources, language):
    """``names`` for Gallery: the first source, base game first, that has a text for the owner."""
    def names(category, owners):
        out, patterns = {}, _NAMES.get(category, ())
        if not owners or not patterns:
            return out
        keys = {p.format(o): o for o in owners for p in patterns}
        for lang in dict.fromkeys((language, "english")):
            for source_id in sources:
                missing = [k for k, o in keys.items() if o not in out]
                if not missing:
                    return out
                found = store.localization_texts(source_id, lang, missing)
                for key in missing:
                    text = next((t.strip() for t in found.get(key, ()) if t.strip()), "")
                    if text:
                        out.setdefault(keys[key], text)
        return out
    return names


class LookPictureService:
    def __init__(self):
        self._kept, self._bytes = OrderedDict(), 0          # (digests, size) → HeroImage or None

    def read(self, query, inventory, scopes, cancelled):
        looks, size = query.filters.get("looks") or (), query.filters.get("size")
        if size not in (SMALL, LARGE) or not 0 < len(looks) <= MAX_LOOKS or any(not 0 < len(look) <= MAX_FILES for look in looks):
            return _bad()
        by_id = {str(s.ref.source_id): s for s in scopes}
        items = []
        for look in looks:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            files = [next((f for f in inventory.by_path.get(path.casefold(), ()) if str(f.source_id) == source_id), None)
                for source_id, path in look]
            ready = all(f is not None and source_id in by_id for f, (source_id, _) in zip(files, look))
            items.append((look, self._picture(files, by_id, size) if ready else None))
        return Result(ResultStatus.OK, LookPictures(tuple(items)), verification=Verification.UNVERIFIED)

    def _picture(self, files, scopes, size):
        token = (tuple(map(_digest, files)), size)
        if token in self._kept:
            self._kept.move_to_end(token)
            return self._kept[token]
        def raw(item):
            if item.entry.size_bytes > MAX_FILE:
                raise ValueError("file is too large")
            return exact_bytes(scopes[str(item.source_id)], item.entry.ref, max_bytes=MAX_FILE)
        try:
            if len(files) == 1:
                data = raw(files[0])
            else:
                name = files[0].path.rpartition("/")[2][:-5].rpartition(".")[2]
                parts = raw(files[0]), raw(files[1]), self._named(files[1], files[2:], raw), name
                data = self._first_frame(parts) or raw(files[2])
            made = self._finished(data, size, files[-1].entry.ref)
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            made = None
        self._keep(token, made)
        return made

    @staticmethod
    def _first_frame(parts):
        """None when nothing is to be seen in it: many effects begin empty, so their sheet is shown instead."""
        for lights in (False, True):            # effects are often made of light alone
            try:
                return standing_png(*parts, lights=lights)[0]
            except ValueError:
                pass
        return None

    @staticmethod
    def _named(atlas, sheets, raw):
        """Sheet bytes under the names the atlas writes, which can differ in capital letters."""
        pages = [p["name"] for p in atlas.observation.metadata.get("pages", ())]
        found = {f.path.rpartition("/")[2].casefold(): f for f in sheets}
        return {name: raw(found[name.casefold()]) for name in pages if name.casefold() in found}

    def _keep(self, token, made):
        self._kept[token] = made
        self._bytes += len(made.png) if made is not None else 0
        while self._bytes > MAX_KEPT_BYTES:
            _, old = self._kept.popitem(last=False)
            self._bytes -= len(old.png) if old is not None else 0

    @staticmethod
    def _finished(raw, size, ref):
        with Image.open(BytesIO(raw), formats=("PNG",)) as opened:
            if opened.width * opened.height > MAX_PIXELS:
                raise ValueError("picture is too large")
            if max(opened.size) <= size:
                return HeroImage("LOOK", "PNG_READY", ref, opened.size, raw)
            picture = opened.convert("RGBA")
        picture.thumbnail((size, size), Image.Resampling.LANCZOS)
        out = BytesIO()
        picture.save(out, "PNG")
        return HeroImage("LOOK", "PNG_READY", ref, picture.size, out.getvalue())


class ResourceGalleryService:
    def __init__(self, store):
        self._store, self._kept, self._pictures = store, None, LookPictureService()

    def gallery(self, query, inventory, sources, cancelled):
        filters, text = query.filters, (query.text or "").strip()
        category, owner = filters.get("category") or "", filters.get("owner")
        if category not in ("", *SHELVES) or not (owner is None or isinstance(owner, str)) or len(text) > 128:
            return _bad()
        key = (id(inventory), self._store.revision, query.language)
        if self._kept is None or self._kept[0] != key:
            base = {f.source_id for f in inventory.files if f.base}
            order = sorted((source_id for source_id, _ in sources), key=lambda s: s not in base)
            self._kept = None
            self._kept = (key, Gallery(inventory, owner_names(self._store, order, query.language), cancelled))
        wanted = {str(s) for s in query.source_filter} if query.source_filter is not None else None
        return Result(ResultStatus.OK, self._kept[1].page(category, owner, text, wanted, self._store.revision),
            verification=Verification.UNVERIFIED)

    def pictures(self, query, inventory, scopes, cancelled):
        return self._pictures.read(query, inventory, scopes, cancelled)

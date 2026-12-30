"""Read service of the small list pictures (``ReadOperation.MODULE_READ``, scope ``pictures``).

``Query.filters["keys"]`` holds ``(kind, source id, data id)`` rows. The picture is taken from
the record's own source first and then from the base game, because a mod often changes only the
values of something the game already draws. Monsters and curios are drawn from the first frame of
their own animation files; the others have a picture file whose name holds the DataID.

A finished picture is kept by the fingerprints of its files, so a read that was interrupted
goes on where it stopped. Files are only read, bounded and checked against the index.
"""
from collections import OrderedDict
from io import BytesIO
import re

from PIL import Image

from dd_viewer.backend.resources.exact_file import exact_bytes
from dd_viewer.backend.resources.hero_pose import standing_png
from dd_viewer.backend.resources.metadata import atlas_pages
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.hero_images import MAX_PIXELS, HeroImage
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.pictures import KINDS, MAX_KEYS, SIZE, PictureKey, Pictures
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {"pictures.list": {"access": "read", "summary": "Small pictures for the rows of a list"}}
MAX_SHEET_BYTES, MAX_SMALL_BYTES = 16 * 1024 * 1024, 4 * 1024 * 1024
MAX_KEPT = 2000
_MONSTER = re.compile(r"(?:^|/)monsters/([^/]+)/(?:([^/]+)/)?([^/]+)$")
_STILL = re.compile(r"(?:.*/)?[^/]+\.sprite\.(?:combat|idle)\.skel$")
_CURIO = re.compile(r"(?:^|/)props/[^/]+/curios/([^/]+)/([^/]+)$")
_DRAWN = re.compile(r"(?:^|/)(?:campaign/town|dungeons|panels/icons_equip)/.+\.png$")


def create(store):
    return PictureService(store)


def _finished(raw):
    """PNG bytes cut to what is visible and made small, with its size."""
    with Image.open(BytesIO(raw), formats=("PNG",)) as opened:
        if opened.width * opened.height > MAX_PIXELS * 2:
            raise ValueError("picture is too large")
        picture = opened.convert("RGBA")
    box = picture.getchannel("A").getbbox()
    if box is None:
        raise ValueError("empty picture")
    picture = picture.crop(box)
    picture.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
    out = BytesIO()
    picture.save(out, "PNG")
    return out.getvalue(), picture.size


class _Files:
    """The files of one source that can hold list pictures. Folder and file names in small letters."""

    def __init__(self, store, source_id):
        self.monsters, self.variants, self.curios, self.drawn, self.sprites = {}, {}, {}, {}, {}
        for entry in store.list_inventory(source_id):
            path = entry.ref.path.casefold()
            if "monsters/" in path:
                species, _, rest = path.rpartition("monsters/")[2].partition("/")
                self.monsters.setdefault(species, {})[rest] = entry
                found = _MONSTER.search(path)
                if found and path.endswith(".info.darkest"):
                    name = found.group(3).removesuffix(".info.darkest")
                    self.variants.setdefault(name, (found.group(1), found.group(2)))
            elif found := _CURIO.search(path):
                self.curios.setdefault(found.group(1), {})[found.group(2)] = entry
            elif _DRAWN.search(path):
                self.drawn[path] = entry
        for ref in store.list_refs(source_id=source_id, data_type="curio_prop"):
            snapshot = store.get(ref)
            row = snapshot.parsed_data if snapshot is not None else {}
            if row.get("curio_type") and row.get("sprite"):
                self.sprites.setdefault(row["curio_type"].casefold(), []).append(row["sprite"].casefold())

    def named(self, pattern):
        """The first picture file, by name, whose whole path fits."""
        fits = re.compile(r"(?:.*/)?" + pattern)
        return next((self.drawn[path] for path in sorted(self.drawn) if fits.fullmatch(path)), None)


class PictureService:
    def __init__(self, store):
        self._store = store
        self._files, self._stamp = {}, None
        self._kept = OrderedDict()          # digests of the files -> (png, size) or None

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        keys = query.filters.get("keys") or ()
        if query.scope != "pictures.list" or len(keys) > MAX_KEYS or any(
                not isinstance(k, (tuple, list)) or len(k) != 3 or k[0] not in KINDS or not all(isinstance(v, str) for v in k)
                for k in keys):
            return Result(ResultStatus.ERROR, errors=(ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.VALIDATION,
                Severity.ERROR, "alpha.pictures.failed"),))
        if self._stamp != self._store.change_stamp:
            self._files, self._stamp = {}, self._store.change_stamp
        by_id = {str(s.ref.source_id): s for s in scopes if s.ref.source_id in set(allowed_sources)}
        base = [s for s in by_id.values() if s.ref.source_type is SourceType.BASE_GAME]
        items = []
        for key in (PictureKey(*k) for k in keys):
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            own = by_id.get(key.source_id)
            layers = [] if own is None else [own, *(s for s in base if s is not own)]
            items.append((key, self._picture(key, layers)))
        return Result(ResultStatus.OK, Pictures(tuple(items), self._store.revision), verification=Verification.UNVERIFIED)

    def _of(self, scope):
        source_id = scope.ref.source_id
        if source_id not in self._files:
            self._files[source_id] = _Files(self._store, source_id)
        return self._files[source_id]

    def _picture(self, key, layers):
        for ways in getattr(self, "_" + key.kind, self._file)(key, layers):
            made = self._make(*ways)
            if made is not None:
                return HeroImage("ICON", "PNG_READY", ways[0][0][1].ref, made[1], made[0])
        return None

    # -- where the picture is --------------------------------------------
    # Each way is ([(scope, entry), ...], animated). An animated one is skeleton, atlas, then the sheets.
    def _file(self, key, layers):
        name = re.escape(key.data_id.casefold())
        if key.kind == "item":
            kind, _, item = key.data_id.casefold().partition(":")
            stem = re.escape(f"panels/icons_equip/{kind}/inv_{kind}+{item}")
            patterns = (stem + r"\.png", stem + r"_\d+\.png")
        else:
            patterns = {
                "trinket": (rf"panels/icons_equip/trinket/inv_trinket\+{name}\.png",),
                "building": (rf"campaign/town/buildings/{name}/{name}\.icon\.png",
                             rf"campaign/town/buildings/{name}/{name}\.town_button\.png",
                             rf"campaign/town/buildings/{name}/{name}\.character\.png"),
                "district": (rf"campaign/town/districts?/(?:[^/]+/)*(?:district\.)?{name}(?:\.icon)?\.png",),
                "event": (rf"campaign/town/town_event/town_event\.image_{name}\.png",),
                "dungeon": (rf"dungeons/{name}/{name}\.entrance_room_wall\.[^/]+\.png",
                            rf"dungeons/{name}/{name}\.room_wall\.[^/]+\.png"),
            }[key.kind]
        for scope in layers:
            for pattern in patterns:
                entry = self._of(scope).named(pattern)
                if entry is not None:
                    yield [(scope, entry)], False

    def _monster(self, key, layers):
        name = key.data_id.casefold()
        species, variant = next((self._of(s).variants[name] for s in layers if name in self._of(s).variants), (None, None))
        if species is None:
            return
        files = {}
        for scope in layers:
            for path, entry in self._of(scope).monsters.get(species, {}).items():
                files.setdefault(path, (scope, entry))
        yield from self._animated(files, (f"{variant}/", "") if variant else ("",),
            sorted((p for p in files if _STILL.match(p) and p.count("/") == 1), key=lambda p: (".combat." not in p, p)))

    def _curio(self, key, layers):
        for sprite in dict.fromkeys(s for scope in layers for s in self._of(scope).sprites.get(key.data_id.casefold(), ())):
            for scope in layers:
                files = {name: (scope, entry) for name, entry in self._of(scope).curios.get(sprite, {}).items()}
                yield from self._animated(files, ("",), sorted(n for n in files if n.endswith(".skel")))

    @staticmethod
    def _animated(files, folders, skeletons):
        """``folders``: where the sheet may be, the record's own look first."""
        for skel in skeletons:
            stem = skel.removesuffix(".skel")
            for folder in folders:
                atlas = next((files[p] for p in (folder + stem + ".atlas", stem + ".atlas") if p in files), None)
                sheets = [entry for path, entry in files.items() if path.rpartition("/")[0] == (folder + stem).rpartition("/")[0]
                          and path.startswith(folder + stem) and path.endswith(".png")]
                if atlas is not None and sheets:
                    yield [files[skel], atlas, *sheets], True

    # -- making it -------------------------------------------------------
    @staticmethod
    def _read(scope, entry, limit):
        if entry.size_bytes is not None and entry.size_bytes > limit:
            raise ValueError("file is too large")
        return exact_bytes(scope, entry.ref, max_bytes=limit)

    def _make(self, parts, animated):
        if any(entry.ref.fingerprint is None for _, entry in parts):
            return None
        token = tuple(entry.ref.fingerprint.digest for _, entry in parts)
        if token in self._kept:
            self._kept.move_to_end(token)
            return self._kept[token]
        try:
            if animated:
                skel, atlas = (self._read(*part, MAX_SMALL_BYTES) for part in parts[:2])
                found = {entry.ref.path.rpartition("/")[2].casefold(): (scope, entry) for scope, entry in parts[2:]}
                pages = [page.name for page in atlas_pages(atlas)]
                raw = standing_png(skel, atlas, {n: self._read(*found[n.casefold()], MAX_SHEET_BYTES)
                    for n in pages if n.casefold() in found})[0]
            else:
                raw = self._read(*parts[0], MAX_SMALL_BYTES)
            made = _finished(raw)
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            made = None
        self._kept[token] = made
        while len(self._kept) > MAX_KEPT:
            self._kept.popitem(last=False)
        return made

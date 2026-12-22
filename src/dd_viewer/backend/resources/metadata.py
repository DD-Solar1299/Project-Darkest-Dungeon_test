"""I07 bounded PNG/Atlas/Spine header inspection, independently implemented."""
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath
import hashlib
import re
import struct
import zlib

from dd_viewer.shared.models.file_ref import FileRef, _relative_path


class ResourceStatus(str, Enum):
    MISSING = "MISSING"
    INCOMPLETE = "INCOMPLETE"
    INVALID = "INVALID"
    UNSUPPORTED_VERSION = "UNSUPPORTED_VERSION"
    METADATA_READY = "METADATA_READY"


@dataclass(frozen=True, slots=True)
class AtlasPage:
    name: str
    size: tuple[int, int]
    properties: tuple[tuple[str, str], ...]
    regions: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]


@dataclass(frozen=True, slots=True)
class RegionBounds:
    name: str
    status: str
    xy: tuple[int, int] | None = None
    size: tuple[int, int] | None = None
    rotated: bool | None = None


@dataclass(frozen=True, slots=True)
class TextureObservation:
    page: str
    declared_size: tuple[int, int]
    actual_size: tuple[int, int]
    size_matches: bool
    region_bounds: tuple[RegionBounds, ...]


@dataclass(frozen=True, slots=True)
class ResourceSet:
    skel_ref: FileRef
    atlas_ref: FileRef
    texture_refs: tuple[FileRef, ...]
    spine_version: str | None
    pages: tuple[AtlasPage, ...]
    status: ResourceStatus
    diagnostics: tuple[str, ...] = ()
    texture_observations: tuple[TextureObservation, ...] = ()
    # Header/static metadata only; no playback_verified or inferred animation names.


def png_size(raw):
    if len(raw) < 33 or raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[8:16] != b"\x00\x00\x00\x0dIHDR":
        raise ValueError("invalid PNG IHDR")
    if zlib.crc32(raw[12:29]) & 0xffffffff != struct.unpack(">I", raw[29:33])[0]:
        raise ValueError("PNG IHDR CRC mismatch")
    width, height = struct.unpack(">II", raw[16:24])
    if not (0 < width <= 32768 and 0 < height <= 32768):
        raise ValueError("PNG dimensions outside inspection limit")
    depth, color, compression, filtering, interlace = raw[24:29]
    allowed_depth = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
    if depth not in allowed_depth.get(color, ()) or compression != 0 or filtering != 0 or interlace not in (0, 1):
        raise ValueError("invalid PNG IHDR format")
    return width, height


def atlas_pages(raw):
    text = raw.decode("utf-8-sig")
    if len(text) > 2_000_000:
        raise ValueError("atlas size limit")
    pages = []
    # Blank lines delimit pages in the observed Spine 2.1 subset.
    groups = [g for g in re.split(r"\r?\n\s*\r?\n", text.strip()) if g.strip()]
    for group in groups:
        lines = [line.strip() for line in group.splitlines() if line.strip()]
        name = lines[0]
        if not _relative_path(name) or "/" in name or not name.casefold().endswith(".png"):
            raise ValueError("unsafe or unsupported page")
        properties, regions = [], []
        current = None
        for line in lines[1:]:
            if ":" not in line:
                if current is not None:
                    regions.append((current[0], tuple(current[1])))
                current = (line, [])
                continue
            key, value = (p.strip() for p in line.split(":", 1))
            if not key or not value:
                raise ValueError("invalid atlas property")
            (properties if current is None else current[1]).append((key, value))
        if current is not None:
            regions.append((current[0], tuple(current[1])))
        sizes = [v for k, v in properties if k == "size"]
        if len(sizes) != 1:
            raise ValueError("page size missing or ambiguous")
        size = tuple(int(x.strip()) for x in sizes[0].split(","))
        if len(size) != 2 or not all(0 < x <= 32768 for x in size):
            raise ValueError("invalid atlas size")
        pages.append(AtlasPage(name, size, tuple(properties), tuple(regions)))
    if not pages or len({p.name.casefold() for p in pages}) != len(pages):
        raise ValueError("missing or duplicate atlas pages")
    return tuple(pages)


def spine_header_version(raw):
    """Read only two Spine length-prefixed UTF-8 strings; not a skeleton decoder."""
    pos = 0
    def string():
        nonlocal pos
        size = 0
        for shift in range(0, 35, 7):
            if pos >= len(raw):
                raise ValueError("truncated skeleton header")
            b = raw[pos]
            pos += 1
            size |= (b & 127) << shift
            if not b & 128:
                break
        else:
            raise ValueError("invalid string length")
        if size <= 1:
            return ""
        size -= 1
        if size > 1024 or pos + size > len(raw):
            raise ValueError("invalid header bounds")
        value = raw[pos:pos + size].decode("utf-8")
        pos += size
        return value
    string()
    return string()


def region_bounds(page, actual_size):
    """Observed rectangle bounds for explicit xy/size/rotate only; no UV/mesh inference."""
    out = []
    for name, properties in page.regions:
        def one(key):
            values = [value for k, value in properties if k == key]
            if len(values) != 1:
                raise ValueError("unknown geometry")
            return values[0]
        try:
            xy = tuple(int(x.strip()) for x in one("xy").split(","))
            size = tuple(int(x.strip()) for x in one("size").split(","))
            rotation = one("rotate").casefold()
            if len(xy) != 2 or len(size) != 2 or rotation not in ("true", "false"):
                raise ValueError("unknown geometry")
        except ValueError:
            out.append(RegionBounds(name, "UNKNOWN"))
            continue
        rotated = rotation == "true"
        width, height = size[::-1] if rotated else size
        valid = min(xy) >= 0 and min(size) > 0
        fits_declared = xy[0] + width <= page.size[0] and xy[1] + height <= page.size[1]
        fits_actual = xy[0] + width <= actual_size[0] and xy[1] + height <= actual_size[1]
        out.append(RegionBounds(name, "IN_BOUNDS" if valid and fits_declared and fits_actual else "OUT_OF_BOUNDS",
            xy, size, rotated))
    return tuple(out)


def _verified(ref, raw):
    ref.require_exact()
    return isinstance(raw, bytes) and ref.exists is True and ref.fingerprint is not None and hashlib.sha256(raw).hexdigest() == ref.fingerprint.digest


def inspect_set(skel_ref, skel, atlas_ref, atlas, textures):
    """All supplied files must be exact, same-source and explicit page matches."""
    textures = tuple(textures)
    refs = tuple(ref for ref, _ in textures)
    version, pages = None, ()
    observations = []
    def result(status, why=()):
        return ResourceSet(skel_ref, atlas_ref, refs, version, pages, status, why, tuple(observations))
    try:
        if skel_ref.source_id != atlas_ref.source_id or skel_ref.source != atlas_ref.source:
            return result(ResourceStatus.INVALID, ("mixed sources",))
        if not skel_ref.path.endswith(".skel") or not atlas_ref.path.endswith(".atlas") or skel_ref.path[:-5] != atlas_ref.path[:-6]:
            return result(ResourceStatus.INVALID, ("unmatched explicit set",))
        if not _verified(skel_ref, skel) or not _verified(atlas_ref, atlas):
            return result(ResourceStatus.INCOMPLETE, ("missing or stale files",))
        version = spine_header_version(skel)
        if version != "2.1.27":
            return result(ResourceStatus.UNSUPPORTED_VERSION, ("header version not verified in this slice",))
        pages = atlas_pages(atlas)
        parent = PurePosixPath(atlas_ref.path).parent
        by_path = {r.path: (r, raw) for r, raw in textures}
        if len(by_path) != len(refs):
            return result(ResourceStatus.INVALID, ("duplicate texture reference",))
        if any(r.source_id != atlas_ref.source_id or r.source != atlas_ref.source for r in refs):
            return result(ResourceStatus.INVALID, ("mixed texture sources",))
        required = {str(parent / page.name) for page in pages}
        if set(by_path) != required:
            return result(ResourceStatus.INCOMPLETE, ("explicit atlas page mapping incomplete",))
        for page in pages:
            ref, raw = by_path[str(parent / page.name)]
            if not _verified(ref, raw):
                return result(ResourceStatus.INCOMPLETE, ("missing or stale texture",))
            actual_size = png_size(raw)
            observations.append(TextureObservation(page.name, page.size, actual_size,
                page.size == actual_size, region_bounds(page, actual_size)))
        notes = []
        if any(not item.size_matches for item in observations):
            notes.append("atlas/PNG size mismatch; engine compatibility unknown")
        if any(b.status == "OUT_OF_BOUNDS" for item in observations for b in item.region_bounds):
            notes.append("explicit rectangle outside declared or actual bounds")
        if notes:
            return result(ResourceStatus.INCOMPLETE, tuple(notes))
        return result(ResourceStatus.METADATA_READY, ("static headers only; playback not verified",))
    except (ValueError, UnicodeError, struct.error):
        return result(ResourceStatus.INVALID, ("invalid or unsupported header/atlas",))


def inspect_scope(scope, skel, atlas, textures):
    from dd_viewer.backend.io_readonly import read_scope
    def read(ref):
        if ref.fingerprint is None:
            return b""
        try:
            return read_scope(scope, ref, max_bytes=32 * 1024 * 1024)
        except (ValueError, OSError):
            return b""
    return inspect_set(skel, read(skel), atlas, read(atlas), tuple((r, read(r)) for r in textures))


def observe_entry(scope, entry):
    """I07 static observation from exact inventory, not an inferred body/FX set."""
    from dd_viewer.backend.io_readonly import read_scope
    from dd_viewer.shared.models.resource_metadata import ResourceFileObservation, MetadataStatus
    ref = entry.ref
    if ref.fingerprint is None:
        return ResourceFileObservation(ref, MetadataStatus.STALE, diagnostics=("fingerprint missing",))
    try:
        raw = read_scope(scope, ref, max_bytes=32 * 1024 * 1024)
    except (ValueError, OSError):
        return ResourceFileObservation(ref, MetadataStatus.UNKNOWN, diagnostics=("bounded read unavailable",))
    if hashlib.sha256(raw).hexdigest() != ref.fingerprint.digest:
        return ResourceFileObservation(ref, MetadataStatus.STALE, diagnostics=("fingerprint changed",))
    return observe_bytes(ref, raw)


def observe_bytes(ref, raw):
    """Observation of bytes the caller has already matched to ``ref.fingerprint``."""
    from dd_viewer.shared.models.resource_metadata import ResourceFileObservation, MetadataStatus
    try:
        path = ref.path.casefold()
        if path.endswith(".png"):
            return ResourceFileObservation(ref, MetadataStatus.READY, {"dimensions": png_size(raw)})
        if path.endswith(".atlas"):
            pages = atlas_pages(raw)
            return ResourceFileObservation(ref, MetadataStatus.READY, {"pages": tuple(
                {"name": p.name, "size": p.size, "properties": p.properties, "regions": p.regions} for p in pages)})
        if path.endswith(".skel"):
            version = spine_header_version(raw)
            return ResourceFileObservation(ref, MetadataStatus.READY if version == "2.1.27" else MetadataStatus.UNSUPPORTED,
                {"header_version": version}, ("header only; playback unknown",))
        return ResourceFileObservation(ref, MetadataStatus.UNSUPPORTED)
    except (ValueError, UnicodeError, struct.error):
        return ResourceFileObservation(ref, MetadataStatus.INVALID, diagnostics=("static header or format rejected",))

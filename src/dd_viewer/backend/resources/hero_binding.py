"""I07 static hero resource candidates; no runtime binding or skin substitution."""
from dataclasses import dataclass
import re

from dd_viewer.backend.resources.metadata import AtlasPage, region_bounds
from dd_viewer.shared.models.file_ref import FileRef, _relative_path
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.resource_metadata import MetadataStatus


@dataclass(frozen=True, slots=True)
class ResourcePageCandidate:
    path: str
    ref: FileRef | None
    declared_size: tuple[int, int]
    actual_size: tuple[int, int] | None
    status: str
    out_of_bounds: int = 0
    unknown_regions: int = 0


@dataclass(frozen=True, slots=True)
class ArtResourceCandidate:
    field: str
    token: str
    raw: str
    span: str
    skel_path: str | None
    atlas_path: str | None
    skel_ref: FileRef | None
    atlas_ref: FileRef | None
    pages: tuple[ResourcePageCandidate, ...]
    status: str


@dataclass(frozen=True, slots=True)
class HeroResourceAudit:
    hero: RecordRef
    skill: RecordRef
    index_revision: int
    slot: str
    art_ref: FileRef | None
    status: str
    candidates: tuple[ArtResourceCandidate, ...] = ()


def resource_candidates(*, root, hero_id, slot, node, lookup):
    """lookup(path) returns exact committed ResourceFileObservation or None.

    The documented layout permits an observed shared anim pair and a selected
    slot texture candidate; compatibility still requires native validation.
    FX candidates stay in the local hero fx folder. No shared FX fallback.
    """
    out = []
    fields = {"anim", "fx", "targfx", "targheadfx", "targchestfx"}
    for field in node.fields:
        if field.name not in fields:
            continue
        for token in field.values:
            def result(status, skel=None, atlas=None, skel_path=None, atlas_path=None, pages=()):
                return ArtResourceCandidate(field.name, token.value, token.raw,
                    f"line:{token.line}:col:{token.column}",skel_path,atlas_path,
                    skel.ref if skel else None,atlas.ref if atlas else None,tuple(pages),status)
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", token.value):
                out.append(result("UNSUPPORTED_TOKEN"))
                continue
            body = field.name == "anim"
            stem = root + ("/anim/" if body else "/fx/") + hero_id + ".sprite." + token.value
            sp, ap = stem + ".skel", stem + ".atlas"
            skel, atlas = lookup(sp), lookup(ap)
            def emit(status, pages=()):
                out.append(result(status,skel,atlas,sp,ap,pages))
            if skel is None or atlas is None:
                emit("LOCAL_SET_NOT_OBSERVED" if not body else "INCOMPLETE")
                continue
            if skel.status is MetadataStatus.UNSUPPORTED:
                emit("UNSUPPORTED_VERSION")
                continue
            if skel.status is not MetadataStatus.READY or atlas.status is not MetadataStatus.READY:
                emit("INVALID_OR_UNAVAILABLE")
                continue
            pages = atlas.metadata.get("pages", ())
            if not pages or len(pages)>128:
                emit("UNAVAILABLE_OR_LIMIT")
                continue
            checks = []
            for page in pages:
                name = page["name"]
                if not _relative_path(name) or "/" in name or not name.casefold().endswith(".png"):
                    emit("INVALID_OR_UNAVAILABLE")
                    break
                path = root + ("/" + hero_id + "_" + slot + "/anim/" if body else "/fx/") + name
                size = tuple(page["size"])
                png = lookup(path)
                if png is None:
                    checks.append(ResourcePageCandidate(path,None,size,None,"NOT_OBSERVED"))
                    continue
                if png.status is not MetadataStatus.READY or "dimensions" not in png.metadata:
                    checks.append(ResourcePageCandidate(path,png.ref,size,None,"INVALID_OR_UNAVAILABLE"))
                    continue
                actual = tuple(png.metadata["dimensions"])
                bounds = region_bounds(AtlasPage(name,size,tuple(page["properties"]),tuple(page["regions"])),actual)
                bad = sum(b.status=="OUT_OF_BOUNDS" for b in bounds)
                unknown = sum(b.status=="UNKNOWN" for b in bounds)
                status = "SIZE_MISMATCH" if actual!=size else "OUT_OF_BOUNDS" if bad else "GEOMETRY_UNKNOWN" if unknown else "STATIC_MATCH"
                checks.append(ResourcePageCandidate(path,png.ref,size,actual,status,bad,unknown))
            else:
                emit("STATIC_CANDIDATE" if all(c.status=="STATIC_MATCH" for c in checks) else "INCOMPLETE",checks)
    return tuple(out)

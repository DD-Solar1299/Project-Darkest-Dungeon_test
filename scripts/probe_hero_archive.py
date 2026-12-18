"""Opt-in local archive probe using the actual package parser/normalizer.
No extraction, no game writes, no raw text/asset paths in output.
Run from the installed project: python scripts/probe_hero_archive.py /path/to/heroes.zip
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from uuid import uuid4
import zipfile

from dd_viewer.backend.parser.formats import parse_bytes, MAX_BYTES
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.normalization.hero_projection import project_hero_files
from dd_viewer.shared.models.file_ref import FileRef, _relative_path
from dd_viewer.shared.models.identity import SourceType, Fingerprint
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus


def probe(path):
    """Report aggregate observations; synthetic SourceID is not persisted."""
    path = Path(path)
    with path.open("rb") as stream:
        before = hashlib.file_digest(stream, "sha256").hexdigest()
    source_id = uuid4()
    counts, entities, components = Counter(), Counter(), Counter()
    parsed = {}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 100_000:
            raise ValueError("archive entry limit")
        selected = [m for m in members if m.filename.endswith((".info.darkest", ".art.darkest")) and not m.is_dir()]
        if len(selected) > 5_000 or sum(m.file_size for m in selected) > 128 * 1024 * 1024:
            raise ValueError("archive input limit")
        if len({m.filename.casefold() for m in selected}) != len(selected):
            raise ValueError("ambiguous member paths")
        for m in selected:
            if not _relative_path(m.filename) or m.file_size > MAX_BYTES:
                counts["rejected_member"] += 1
                continue
            kind = FileKind.HERO_INFO if m.filename.endswith(".info.darkest") else FileKind.HERO_ART
            with archive.open(m, "r") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) != m.file_size or len(raw) > MAX_BYTES:
                counts["rejected_member"] += 1
                continue
            ref = FileRef(m.filename, source=SourceType.USER_CUSTOM, source_id=source_id, exists=True,
                fingerprint=Fingerprint(hashlib.sha256(raw).hexdigest()))
            result = parse_bytes(ref, kind, raw)
            counts[kind.value] += 1
            counts["parse_" + result.status.value] += 1
            counts["nodes"] += len(result.nodes)
            report = normalize(result)
            counts["normalized_complete" if report.complete else "normalized_incomplete"] += 1
            entities.update(c.key.data_type for c in report.candidates)
            parsed[m.filename] = result
        for name, info in parsed.items():
            if info.kind is not FileKind.HERO_INFO:
                continue
            art = parsed.get(name[:-len(".info.darkest")] + ".art.darkest")
            if info.status is not ParseStatus.OK or (art is not None and art.status is not ParseStatus.OK):
                counts["projection_parse_unavailable"] += 1
                continue
            try:
                projection = project_hero_files(info, art)
            except ValueError:
                counts["projection_rejected"] += 1
                continue
            counts["projection_complete" if projection.complete else "projection_incomplete"] += 1
            components.update(c.status for c in projection.components)
    with path.open("rb") as stream:
        after = hashlib.file_digest(stream, "sha256").hexdigest()
    if before != after:
        raise ValueError("archive changed during probe")
    return {"archive_sha256": before, "archive_unchanged": True, "counts": dict(counts),
        "entities": dict(entities), "component_status": dict(components)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(probe(args.archive), ensure_ascii=False, sort_keys=True, indent=2))

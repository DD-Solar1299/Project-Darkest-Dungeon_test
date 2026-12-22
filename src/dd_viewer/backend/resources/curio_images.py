"""Curio prop art: bounded exact PNG read and atlas page check for one art folder. No renderer, no writes."""
import hashlib

from dd_viewer.backend.io_readonly import read_scope
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.backend.resources.metadata import atlas_pages

MAX_ATLAS_BYTES = 2 * 1024 * 1024


def declared_pages(files, scope):
    """((PNG name the atlas declares, is it in the same folder), ...). ``files``: {file name: entry}."""
    out = []
    for name, entry in sorted(files.items()):
        if scope is None or not name.casefold().endswith(".atlas"):
            continue
        try:
            raw = read_scope(scope, entry.ref, max_bytes=MAX_ATLAS_BYTES)
            if entry.ref.fingerprint is None or hashlib.sha256(raw).hexdigest() != entry.ref.fingerprint.digest:
                continue
            out.extend((page.name, page.name in files) for page in atlas_pages(raw))
        except (OSError, ValueError, UnicodeError):
            continue
    return tuple(out)


def sheet(files, pages, scope, store, budget):
    """The first declared PNG of the folder (or its first PNG) as a checked HeroImage, else None."""
    names = [n for n, _ in pages if n in files] or sorted(n for n in files if n.casefold().endswith(".png"))
    if not names or scope is None:
        return None
    entry = files[names[0]]
    observed = store.resource_observation(entry.ref)
    return exact_png(scope, entry.ref, observed[0] if observed and not observed[2] else None,
        role="RAW_TEXTURE", budget=budget, size_bytes=entry.size_bytes)

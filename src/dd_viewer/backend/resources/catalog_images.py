"""Static catalog icon (trinket inventory icon) — bounded exact PNG read, no renderer, no writes.

The icon path comes from the category's observed pattern (base install:
panels/icons_equip/trinket/inv_trinket+<id>.png) inside the record's own source only.
"""
from dataclasses import replace
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID
from dd_viewer.shared.models.hero_images import HeroImage, MAX_IMAGE_BYTES


def attach_icon(detail, *, store, scopes):
    category = CATEGORY_BY_ID.get(detail.category_id)
    path = getattr(detail, "image_path", None)   # a provider may already know the exact icon path
    if not path:
        if category is None or not category.image_path:
            return detail
        path = category.image_path.format(id=detail.data_id)
    scope = next((s for s in scopes if s.ref.source_id == detail.ref.source_id), None)
    found = store.resource_entry(detail.ref.source_id, path)
    if scope is None or found is None:
        return replace(detail, image=HeroImage("ICON", "MISSING", reason="icon not in this source"), image_path=path)
    entry, observation = found
    image = exact_png(scope, entry.ref, observation, role="ICON", budget=[MAX_IMAGE_BYTES], size_bytes=entry.size_bytes)
    return replace(detail, image=image, image_path=path)

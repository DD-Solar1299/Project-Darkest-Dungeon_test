"""도감: skills, virtue/affliction, items, narration, journals and media, plus extra sections
for the existing trinket, quirk, disease, buff and effect details."""
from dd_viewer.modules import ScreenModule
from dd_viewer.shared.models.codex_library import CODEX_CATEGORIES

MODULE = ScreenModule(
    module_id="codex",
    categories=CODEX_CATEGORIES,
    catalog_provider="dd_viewer.backend.services.common.codex_library:create",
    catalog_sections="dd_viewer.backend.services.common.codex_library:extra_sections",
    strings="codex.json",
)

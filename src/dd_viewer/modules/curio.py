"""Curio screens: list, viewer, codex, skin and settings (SDD-V2-CUR-001 family)."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="curio",
    routes=("curio.list", "curio.viewer", "curio.codex", "curio.skin", "curio.settings"),
    panel="dd_viewer.frontend.app.curio_panel:CurioPanel",
    address_params=frozenset({"id", "source", "q", "kind", "item", "tag", "dungeon"}),
    read_scope="curio",
    service="dd_viewer.backend.services.common.curio:create",
    strings="curio.json",
)

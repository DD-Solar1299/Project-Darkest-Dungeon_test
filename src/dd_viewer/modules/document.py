"""Tools > Document Export: heroes, catalog records and reports as PPTX, XLSX, DOCX or TXT files."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="document",
    routes=("tools.document_export",),
    panel="dd_viewer.modules._document_setup:create_panel",
    address_params=frozenset({"category", "id", "source"}),
    read_scope="document",
    service="dd_viewer.backend.services.common.document_build:DocumentService",
    strings="document.json",
)

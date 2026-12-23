"""Composition for Document Export: gives the panel its file service (frontend cannot import backend)."""
from PySide6.QtCore import QStandardPaths

from dd_viewer.backend.services.common.document_files import DocumentFileService, render_txt
from dd_viewer.frontend.app.document_panel import DocumentPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    service = DocumentFileService(context.app_root, _export_guard(context.protected_roots, context.app_root),
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation))
    return DocumentPanel(shell, bridge, service, lambda document: render_txt(document).decode("utf-8").replace("\r\n", "\n"))

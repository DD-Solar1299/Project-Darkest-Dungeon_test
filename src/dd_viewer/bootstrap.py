"""Composition root for the first T03 shell; no source access or real writes."""
import sys
from importlib.metadata import version,PackageNotFoundError
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    app=QApplication([sys.argv[0]])
    try:
        app_version=version("dd-viewer")
    except PackageNotFoundError:
        app_version="unknown"
    window=AppShell(RouteRegistry(),app_version)
    window.show()
    if "--smoke" in args:
        QTimer.singleShot(0,app.quit)
    return app.exec()

"""Composition root: UI and fixed local read-session adapters."""
import sys
import os
from pathlib import Path
from importlib.metadata import version,PackageNotFoundError
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.search import SearchService
from dd_viewer.backend.settings.registration import RegistrationRepository
from dd_viewer.backend.settings.session_storage import SessionRegistrationStorage
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.runtime.read_session import LocalReadSession
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge

READ_ROUTES=("settings","data","data.base","data.local","data.steam","data.custom")


def create_read_session(*, protected_roots=()):
    """Called on the owning worker thread; all settings/index state is volatile."""
    registry=RegistrationRepository(SessionRegistrationStorage())
    source=SourceService(registry,protected_roots=protected_roots)
    store=IndexStore()
    index=IndexService(ScannerService(),ParserService(),store)
    return LocalReadSession(source,registry,index,SearchService(index),store.close,protected_roots=protected_roots)


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    app=QApplication([sys.argv[0]])
    try:
        app_version=version("dd-viewer")
    except PackageNotFoundError:
        app_version="unknown"
    protected=[Path(__file__).absolute().parent,Path(sys.prefix).absolute()]
    local=os.environ.get("LOCALAPPDATA")
    if local and Path(local).is_absolute():
        protected.append(Path(local)/"DDViewer")
    bridge=TaskBridge(lambda:create_read_session(protected_roots=tuple(protected)))
    window=AppShell(RouteRegistry(enabled_routes=READ_ROUTES),app_version,bridge)
    window.show()
    if "--smoke" in args:
        QTimer.singleShot(0,window.close)
    return app.exec()

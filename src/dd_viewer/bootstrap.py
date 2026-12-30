"""Composition root: UI and fixed local read-session adapters."""
import hashlib
import sys
import os
from pathlib import Path
from importlib.metadata import version,PackageNotFoundError
from PySide6.QtCore import QTimer,QLocale
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.search import SearchService
from dd_viewer.backend.services.common.viewer import ViewerService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.settings.registration import RegistrationRepository
from dd_viewer.backend.settings.session_storage import SessionRegistrationStorage
from dd_viewer.backend.index.store import IndexStore,saved_store
from dd_viewer.backend.runtime.read_session import LocalReadSession
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.shared.models.languages import game_language_for,system_ui_language
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.backend.runtime.diagnostic_storage import SessionDiagnosticStorage
from dd_viewer.backend.services.common.diagnostics import DiagnosticService

READ_ROUTES=("settings","data","data.base","data.local","data.steam","data.custom","data.workspace","data.export")
APP_ROUTES=(*READ_ROUTES,'favorites','resume','hero.list','hero.viewer','hero.build','hero.codex','hero.skin','hero.settings',
    'monster.list','dungeon.list','hamlet.list','codex.trinket','codex.quirk','codex.disease','codex.effect','codex.buff','curio.list','tools.translation')


INDEX_FOLDER="index"


def index_key():
    """Names the program that made a saved index. Reading rules may change with any build, so another build reads
    the originals again. A packaged program is told apart by its executable, a source folder by its files."""
    try:
        release=version("dd-viewer")
    except PackageNotFoundError:
        release="unknown"
    if getattr(sys,"frozen",False):
        files=[Path(sys.executable)]
    else:
        package=Path(__file__).parent
        files=sorted(p for part in ("backend","shared") for p in (package/part).rglob("*.py"))
    marks=[(p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in files]
    return release+" "+hashlib.sha256(repr(marks).encode("utf-8")).hexdigest()


def create_read_session(*, protected_roots=(), registration_storage=None, app_root=None):
    """Called on the owning worker thread. With an app data folder and saved registrations the index is kept there."""
    registry=RegistrationRepository(registration_storage if registration_storage is not None else SessionRegistrationStorage())
    from dd_viewer.backend.services.common.mod_drop import FOLDER as USER_MODS
    source=SourceService(registry,protected_roots=protected_roots,
        managed_root=Path(app_root)/USER_MODS if app_root is not None else None)
    store=IndexStore() if app_root is None or registration_storage is None else saved_store(Path(app_root)/INDEX_FOLDER,index_key())
    index=IndexService(ScannerService(),ParserService(),store)
    from dd_viewer.backend.runtime.workspace_session import LocalWorkspaceSession
    from dd_viewer.backend.services.common.localization import LocalizationService
    from dd_viewer.backend.services.common.resources import ResourceService
    from dd_viewer.backend.workspace.transaction import MemoryTransactionStore
    from dd_viewer.backend.runtime.workspace_copy_session import WorkspaceCopySession
    from dd_viewer.backend.io_readonly import read_scope
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    memory = MemoryTransactionStore()
    factory=lambda draft,**callbacks:create_isolated_workspace_service(draft,workspace_store=memory,index_store=store,**callbacks)
    workspace = LocalWorkspaceSession(factory)
    localization=LocalizationService(store)
    from dd_viewer.backend.services.common.catalog import CatalogService
    from dd_viewer.backend.services.common.translation import TranslationService
    return LocalReadSession(source,registry,index,SearchService(index),store.close,protected_roots=protected_roots,
        viewer=ViewerService(index,RelationService(store),localization,ResourceService()),workspace=workspace,localization=localization,catalog=CatalogService(store),translation=TranslationService(store),
        module_services=_module_services(store),default_paths=_default_paths(app_root),
        workspace_copy=WorkspaceCopySession(store,memory,read_scope,editor_factory=factory,
            serializer=LexicalSerializer(classify=classify,parse=parse_bytes),saves=_workspace_saves(app_root),export_root=app_root,
            export_forbidden=lambda:(*_export_guard(protected_roots,app_root),*(s.root for s in source.list_scopes()))))


def _default_paths(app_root):
    from dd_viewer.backend.settings.default_paths import DefaultPathStorage
    try:
        return DefaultPathStorage(app_root)
    except OSError:
        return DefaultPathStorage()


def _module_services(store):
    """read_scope -> service for every screen module that declares one (dd_viewer.modules)."""
    from dd_viewer.modules import modules,load
    return {m.read_scope:load(m.service)(store) for m in modules() if m.service}


def module_routes():
    from dd_viewer.modules import modules
    return tuple(dict.fromkeys((*(r for m in modules() for r in m.route_ids),
        *(d["route_id"] for m in modules() for d in m.categories))))


def _export_guard(protected_roots,app_root):
    """Program folders stay off-limits for export, except the app data folder that holds exports."""
    if app_root is None:
        return tuple(protected_roots)
    home=Path(app_root).resolve()
    return tuple(p for p in protected_roots if not (home==Path(p).resolve() or home.is_relative_to(Path(p).resolve())))


def _workspace_saves(app_root):
    """Saved Workspace copies live in the app data folder; memory only without one."""
    from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage,SessionWorkspaceSaveStorage
    if app_root is None:
        return SessionWorkspaceSaveStorage()
    try:
        return FileWorkspaceSaveStorage(app_root)
    except OSError:
        return SessionWorkspaceSaveStorage()


def create_frozen_validator(workspace_store,index_store):
    """Explicit isolated validation composition; not enabled by app startup."""
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.backend.services.common.validation import FrozenValidationService
    return FrozenValidationService(workspace_store,index_store,LexicalSerializer(classify=classify,parse=parse_bytes))


def create_isolated_workspace_service(draft, *, workspace_store, index_store, session_id,
                                      authorize, confirm_edit, confirm_commit, authorize_autosave,
                                      observe_original=None):
    """Explicit synthetic composition; only the local sample adapter uses it in the UI."""
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.backend.services.common.validation import FrozenValidationService, RULESET_VERSION
    from dd_viewer.backend.services.common.workspace import IsolatedWorkspaceService
    serializer = LexicalSerializer(classify=classify, parse=parse_bytes)
    validator = FrozenValidationService(workspace_store, index_store, serializer)
    return IsolatedWorkspaceService(draft, store=workspace_store, serializer=serializer, validator=validator,
        index_revision=lambda:index_store.revision, ruleset_version=RULESET_VERSION, session_id=session_id,
        authorize=authorize, confirm_edit=confirm_edit, confirm_commit=confirm_commit,
        authorize_autosave=authorize_autosave, observe_original=observe_original)


def create_preferences(navigation,*,ui_language="english",storage=None):
    if storage is None:
        storage=SessionPreferencesStorage(SettingsSnapshot(ui_language=ui_language,game_language=game_language_for(ui_language)))
    routes=["home","settings"]
    for group in navigation.groups():
        routes.append(group.group_id)
        routes.extend(r.route_id for r in group.routes)
    routes.extend(navigation.moved_routes())
    return FavoriteService(storage,menu_routes=tuple(routes)),SettingsService(storage)


def create_ui_layout(app_root=None):
    """SCN-HOME/SCN-QUICK presentation layout; file-backed only inside the app data directory."""
    from dd_viewer.backend.services.common.ui_layout import UiLayoutService
    from dd_viewer.backend.settings.ui_layout_storage import FileUiLayoutStorage
    return UiLayoutService(FileUiLayoutStorage(app_root) if app_root is not None else None)


def create_shortcut_storage(app_root=None):
    """DIR-02 (+) shortcuts and pins; None keeps them for this session only."""
    from dd_viewer.backend.settings.shortcut_storage import FileShortcutStorage
    return FileShortcutStorage(app_root) if app_root is not None else None


def create_resume(app_root=None):
    """SCN-RESUME: read-only Save summary; notes file-backed only inside the app data directory."""
    from dd_viewer.backend.services.common.resume import ResumeService
    from dd_viewer.backend.settings.resume_notes_storage import FileResumeNotesStorage
    return ResumeService(FileResumeNotesStorage(app_root) if app_root is not None else None)


def create_diagnostics():
    return DiagnosticService(SessionDiagnosticStorage())


def create_api_settings(app_root=None):
    from dd_viewer.backend.settings.api_settings_storage import FileApiSettingsStorage,SessionApiSettingsStorage
    return FileApiSettingsStorage(app_root) if app_root is not None else SessionApiSettingsStorage()


def start_api(bridge,app_version,*,name=None,tiers=frozenset({1}),ui_open=None):
    """Local API is off by default; the settings switch or --api opens it for the same user only."""
    from dd_viewer.api.bridge import BackgroundCalls,BridgeExecutor
    from dd_viewer.api.dispatcher import ApiDispatcher
    from dd_viewer.api.server import ApiServer
    dispatcher=ApiDispatcher(BridgeExecutor(bridge),app_version=app_version,ui_open=ui_open,background=BackgroundCalls(bridge))
    server=ApiServer(dispatcher,name=name,parent=bridge,tiers=tiers)
    return server if server.start() else None


def main(argv=None,*,app_root=None):
    args=list(sys.argv[1:] if argv is None else argv)
    app=QApplication([sys.argv[0]])
    app.setStyle("Fusion")  # same drawing base on every Windows version; theme.py styles on top
    from dd_viewer.frontend.components.window_frame import TitleBarColors
    title_bars=TitleBarColors(app)
    app.installEventFilter(title_bars)
    try:
        app_version=version("dd-viewer")
    except PackageNotFoundError:
        app_version="unknown"
    protected=[Path(__file__).absolute().parent,Path(sys.prefix).absolute()]
    local=os.environ.get("LOCALAPPDATA")
    if local and Path(local).is_absolute():
        protected.append(Path(local)/"DDViewer")
    if app_root is not None and Path(app_root).absolute() not in protected:
        protected.append(Path(app_root).absolute())     # Linux and macOS have no LOCALAPPDATA
    diagnostics=create_diagnostics()
    from dd_viewer.modules import modules,set_app_context,AppContext
    set_app_context(AppContext(app_root=app_root,protected_roots=tuple(protected)))
    navigation=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    ui_language=system_ui_language(QLocale.system().uiLanguages())
    game_language=game_language_for(ui_language)
    if app_root is not None:
        from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
        storage=AppPreferencesStorage(app_root,SettingsSnapshot(ui_language=ui_language,game_language=game_language))
        # The worker owns its registration connection; the store opens one connection per operation.
    else:
        storage=None
    bridge=TaskBridge(lambda:create_read_session(protected_roots=tuple(protected),registration_storage=storage,app_root=app_root),diagnostics=diagnostics)
    favorites,settings=create_preferences(navigation,ui_language=ui_language,storage=storage)
    api_settings=create_api_settings(app_root)
    from dd_viewer.backend.services.modding.hero_template_io import HeroTemplateService
    window=AppShell(navigation,app_version,bridge,favorites=favorites,settings_service=settings,app_data_root=app_root,
        ui_layout=create_ui_layout(app_root),resume=create_resume(app_root),api_settings=api_settings,
        hero_template=HeroTemplateService(protected),shortcut_storage=create_shortcut_storage(app_root))
    switch=api_settings.load()
    api=start_api(bridge,app_version,tiers=switch.tiers,ui_open=window.open_address) if switch.enabled or "--api" in args else None
    window.api_running=api is not None
    window.show()
    if "--smoke" in args:
        QTimer.singleShot(0,window.close)
    else:
        window.read_panel.load_sources(defaults=True)
    return app.exec()

"""Screen modules: a new screen registers from its own files, without editing shared files."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
from importlib.resources import files
import pytest
import dd_viewer.modules as registry
from dd_viewer.modules import ScreenModule, ModuleRoute, _collect
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.shared.models.navigation import RouteSupport

SAMPLE = "tests.unit.screen_module_sample"


@pytest.fixture
def sample(monkeypatch):
    found = _collect(SAMPLE)
    monkeypatch.setattr(registry, "modules", lambda: found)
    monkeypatch.setattr(registry, "files", lambda _name: files(SAMPLE))
    registry.strings.cache_clear()
    yield found
    registry.strings.cache_clear()


def test_discovery_strings_and_scope(sample):
    assert [m.module_id for m in sample] == ["sample"]          # other.py has no MODULE
    assert registry.strings("ko") == {"alpha.sample.title": "샘플 화면"}
    assert registry.strings("en") == {"alpha.sample.title": "Sample screen"}
    assert registry.module_for_scope("sample.list").module_id == "sample"
    assert registry.module_for_scope("samples") is None
    from dd_viewer.frontend.ui_language import ui_text
    assert ui_text("koreana", "alpha.sample.title") == "샘플 화면"
    assert ui_text("japanese", "alpha.sample.title") == "Sample screen"   # other languages → English


def test_navigation_extension_adds_group_and_routes(sample):
    base = RouteRegistry()
    nav = RouteRegistry(enabled_routes=("analysis.relations", "codex.narration"), extensions=sample)
    ids = [g.group_id for g in nav.groups()]
    assert ids.index("analysis") == ids.index("codex") + 1
    assert len(nav.groups()) == len(base.groups()) + 1
    assert [r.route_id for r in nav.route("analysis") and next(g for g in nav.groups() if g.group_id == "analysis").routes] == ["analysis.relations", "analysis.systems"]
    assert nav.resolve_menu("analysis.relations").supported
    assert nav.route("analysis.systems").support is RouteSupport.PENDING
    assert nav.route("codex.narration").support is RouteSupport.READY
    assert base.route("analysis.relations") is None and len(base.groups()) == 9      # default registry unchanged
    with pytest.raises(ValueError):
        RouteRegistry(extensions=(ScreenModule("bad", routes=(ModuleRoute("nogroup.x", "x", "x"),)),))


def test_validation_rejects_bad_modules():
    with pytest.raises(ValueError):
        ScreenModule("Bad-Id").validate()
    with pytest.raises(ValueError):
        ScreenModule("ok", read_scope="ok").validate()                 # scope without service
    with pytest.raises(ValueError):
        ScreenModule("ok", panel="no_colon").validate()


def test_module_read_dispatch_and_shell_wiring(sample, tmp_path, monkeypatch):
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, APP_ROUTES, module_routes
    from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
    from dd_viewer.shared.contracts.query import Query
    from dd_viewer.shared.contracts.result import ResultStatus
    from dd_viewer.shared.models.identity import SourceType
    from tests.unit.screen_module_sample import sample_parts

    session = create_read_session(app_root=tmp_path)
    try:
        run = lambda q: session.execute(ReadCommand(R.MODULE_READ, query=q, source_types=(SourceType.LOCAL_MOD,)), lambda: False)
        ok = run(Query(scope="sample.list", language="english"))
        assert ok.status is ResultStatus.OK and ok.data == ("sample.list", 0, 0)
        assert run(Query(scope="nobody.list", language="english")).status is ResultStatus.ERROR
    finally:
        session.close()
    with pytest.raises(ValueError):
        ReadCommand(R.MODULE_READ, query=Query(scope="sample", language="english"), source_types=())

    from PySide6.QtWidgets import QApplication
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.bootstrap import create_preferences
    app = QApplication.instance() or QApplication([])
    assert set(module_routes()) == {"analysis.relations", "analysis.systems", "codex.narration", "curio.list"}
    nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=sample)
    fav, settings = create_preferences(nav, ui_language="koreana")
    bridge = TaskBridge(lambda: create_read_session(app_root=tmp_path), diagnostics=create_diagnostics())
    window = AppShell(nav, "test", bridge, favorites=fav, settings_service=settings)
    try:
        panel = window.module_panels["sample"]
        assert window.route_label(nav.route("analysis.relations")) == "데이터 관계 탐색기"
        assert window.open_address("dd1://analysis.relations?id=crusader&type=hero").supported
        assert sample_parts.OPENED[-1] == ("analysis.relations", (("id", "crusader"), ("type", "hero")))
        assert not panel.isHidden() and panel.text() == "샘플 화면"
        assert not window.open_address("dd1://analysis.relations?q=x").supported      # undeclared parameter
        window.open_route("curio.list")                                                # module wins over catalog
        assert not panel.isHidden() and window.catalog_panel.isHidden()
        assert window.open_address("dd1://hero.list?q=crusader").supported           # hero list search address
        assert window.hero_list_panel.search.text() == "crusader"
        assert not window.open_address("dd1://hero.list?id=crusader").supported
        window.open_route("codex.trinket")
        assert panel.isHidden() and not window.catalog_panel.isHidden()
    finally:
        import time
        end = time.monotonic() + 20
        while bridge.busy and time.monotonic() < end:
            app.processEvents(); time.sleep(0.01)
        window.close()
        assert bridge.shutdown()


def test_shipped_modules_are_valid():
    """Every real module file: valid, unique, strings ko/en with the same keys."""
    for m in registry.modules():
        if m.strings:
            data = json.loads(files("dd_viewer.modules").joinpath(m.strings).read_text(encoding="utf-8"))
            assert set(data.get("ko", {})) == set(data.get("en", {})), m.module_id
    from dd_viewer.frontend.ui_language import _catalog, _delta
    for language in ("ko", "en"):
        keys = set(registry.strings(language))
        assert keys.isdisjoint(_catalog(language)) and keys.isdisjoint(_delta(language))
    RouteRegistry(enabled_routes=tuple(r for m in registry.modules() for r in m.route_ids), extensions=registry.modules())


def test_app_context_gives_saves(tmp_path):
    from dd_viewer.modules import app_context, set_app_context, AppContext
    before = app_context()
    try:
        set_app_context(AppContext(app_root=tmp_path, protected_roots=(tmp_path / "game",)))
        assert app_context().app_root == tmp_path and app_context().workspace_saves() is not None
    finally:
        set_app_context(before)

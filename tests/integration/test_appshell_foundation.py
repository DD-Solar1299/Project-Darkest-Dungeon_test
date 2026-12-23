"""Offscreen Qt component smoke, not Windows DPI/IME or visual acceptance."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.backend.services.common.navigation import RouteRegistry


def test_shell_geometry_navigation_and_language():
    app=QApplication.instance() or QApplication([])
    window=AppShell(RouteRegistry(),"test")
    try:
        window.show()
        app.processEvents()
        assert window.toolbar.height()==56 and window.bottom.height()==36
        assert len(window.groups)==9 and sum(len(g.items) for g in window.groups)==51
        assert window.sidebar.width()==240
        assert not window.search.isEnabled() and not window.favorite.isEnabled()
        window.groups[0].button.click()
        app.processEvents()
        assert window.groups[0].sub.isVisible()
        window.groups[2].button.click()
        app.processEvents()
        assert window.groups[0].sub.isVisible() and window.groups[2].sub.isVisible()
        assert not window.groups[3].items[0][1].isEnabled()
        window.open_route("hero.viewer")
        assert "대기" in window.notice.text() and window.state.active_route=="home"
        window.resize(800,600)
        app.processEvents()
        assert window.sidebar.width()==56 and not window.groups[0].sub.isVisible()
        assert all(not g.button.text() and g.button.accessibleName() for g in window.groups)
        window.resize(1280,800)
        app.processEvents()
        assert window.sidebar.width()==240 and window.groups[0].sub.isVisible()
        window.lang.setCurrentIndex(1)
        assert window.current.text()=="Home" and window.groups[0].button.text()=="Data Files"
        assert "Version" in window.summary.text() and window.home_purpose.status.mods.total.text()=="—"   # nothing asked yet: not zero
    finally:
        window.close()
        app.processEvents()

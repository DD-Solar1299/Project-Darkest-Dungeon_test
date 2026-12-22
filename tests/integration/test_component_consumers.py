"""Common primitives are used by actual AppShell consumers, not only demos."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QCheckBox,QPushButton
from dd_viewer.frontend.components.theme import DARK,LIGHT
from PySide6.QtCore import QTimer
from dd_viewer.bootstrap import create_read_session,create_preferences,create_diagnostics,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.frontend.components.primitives import (CommittedSearchInput,ScrollContainer,SummaryCard,ActionButton,SelectField,DetailTabs)
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.state import ViewStateLabel,DataState,TaskProgress
from dd_viewer.frontend.components.dialogs import MultiSelectDialog
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES


def test_consumer_types_scope_cancel_and_apply():
    app=QApplication.instance() or QApplication([])
    navigation=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites"))
    favorites,settings=create_preferences(navigation,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(navigation,"test",bridge,favorites=favorites,settings_service=settings)
    panel=window.read_panel
    try:
        window.show()
        app.processEvents()
        assert isinstance(window.search,CommittedSearchInput)
        assert isinstance(window.scroll,ScrollContainer) and isinstance(window.home_card,SummaryCard)
        assert isinstance(panel.preview,ActionButton) and isinstance(panel.kind,SelectField)
        assert isinstance(panel.results,ProjectionList) and isinstance(panel.search_status,ViewStateLabel)
        assert isinstance(panel.viewer_preview.tabs,DetailTabs)
        assert isinstance(window.preference_panel.favorite_list,ProjectionList)
        assert isinstance(window.diagnostic_panel.progress,TaskProgress)
        assert panel.selected_types==SOURCE_TYPES
        before=panel.query_epoch
        def choose(apply):
            menu=app.activePopupWidget()
            assert menu is not None
            checks=menu.findChildren(QCheckBox)
            assert len(checks)==4
            for check in checks:check.setChecked(False)
            buttons=menu.findChildren(QPushButton)
            buttons[0 if apply else 1].click()
        QTimer.singleShot(20,lambda:choose(False))
        panel.choose_scope()
        assert panel.selected_types==SOURCE_TYPES and panel.query_epoch==before
        QTimer.singleShot(20,lambda:choose(True))
        panel.choose_scope()
        assert panel.selected_types==() and panel.query_epoch==before+1
        window.search.setText("query")
        assert panel.search_status.presentation.data is DataState.INITIAL
        assert window.search.accessibleName()
        assert panel.results.accessibleName()
        window.preview_theme("light")
        assert LIGHT["bg_app"] in window.styleSheet()
        window.preview_theme("dark")
        assert DARK["bg_app"] in window.styleSheet()
        window.open_route("favorites")
        assert window.home_card.isHidden()
    finally:
        panel.timer.stop()
        window.close()
        assert bridge.shutdown()

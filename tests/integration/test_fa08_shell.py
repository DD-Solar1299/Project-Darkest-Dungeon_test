"""FA-08 source-page-to-service workflow and navigation changes (Qt automation)."""
import os
import time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QEvent,QTimer
from PySide6.QtWidgets import QApplication,QMenu,QCheckBox,QPushButton
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge


def drain(app,bridge):
    deadline=time.monotonic()+10
    while not bridge.accepting:
        app.processEvents();time.sleep(.005)
        assert time.monotonic()<deadline
    app.processEvents()


def test_source_page_registration_paging_and_click_only_navigation(tmp_path):
    app=QApplication.instance() or QApplication([])
    data=tmp_path/'mod'
    for index in range(25):
        key=f'hero_{index:02}'
        folder=data/'heroes'/key;folder.mkdir(parents=True)
        (folder/(key+'.info.darkest')).write_text(f'id_index: .index {index}\n',encoding='utf-8')
    store=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    bridge=TaskBridge(lambda:create_read_session(registration_storage=store))
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,'favorites','hero.list','hero.viewer','hero.build','hero.codex','hero.skin','hero.settings'))
    fav,settings=create_preferences(nav,storage=store)
    shell=AppShell(nav,'test',bridge,favorites=fav,settings_service=settings,app_data_root=store.root)
    shell.show()
    try:
        drain(app,bridge)
        hero_group=next(g for g in shell.groups if g.group.group_id=='hero')
        QApplication.sendEvent(hero_group,QEvent(QEvent.Type.Enter))
        assert not shell.state.expanded('hero')
        shell.open_route('data.local')
        p=shell.read_panel
        assert p.registration.isVisible() and p.kind.currentData()=='local_mod'
        p.path.setText(str(data));p.preview.click();drain(app,bridge)
        assert p.candidate is not None
        p.confirm=lambda _:True
        p.register.click();drain(app,bridge)
        assert p.rows and p.rows[0].scan_state=='READY'
        shell.resize(800,600);app.processEvents()
        assert shell.width()==800 and shell.current.width()==190
        shell.group_clicked(hero_group.group)
        assert shell.state.active_route=='hero.list'
        panel=shell.hero_list_panel
        panel.refresh.click();drain(app,bridge)
        assert len(panel.page.items)==24 and panel.next.isEnabled() and not panel.previous.isEnabled()
        first=tuple(r.record_ref for r in panel.page.items)
        panel.next.click();drain(app,bridge)
        assert len(panel.page.items)==1 and panel.previous.isEnabled() and not panel.next.isEnabled()
        panel.previous.click();drain(app,bridge)
        assert tuple(r.record_ref for r in panel.page.items)==first and not panel.previous.isEnabled()
        panel.page_size.setCurrentIndex(0)
        assert panel.stale and not panel.next.isEnabled()
        panel.refresh.click();drain(app,bridge)
        assert len(panel.page.items)==12
        # Cancel must leave the existing four-source scope intact.
        selected=p.selected_types
        def cancel_scope():
            menu=next(w for w in QApplication.topLevelWidgets() if isinstance(w,QMenu) and w.isVisible())
            checks=menu.findChildren(QCheckBox)
            assert len(checks)==4
            checks[0].setChecked(False)
            menu.findChildren(QPushButton)[-1].click()
        QTimer.singleShot(20,cancel_scope)
        p.choose_scope()
        assert p.selected_types==selected
    finally:
        shell.close();app.processEvents()
        assert bridge.shutdown()

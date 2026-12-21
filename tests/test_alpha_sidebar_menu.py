import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from types import SimpleNamespace
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.models.navigation import RouteSupport

def test_alpha_collapsed_menu_preserves_route_support():
    app=QApplication.instance() or QApplication([])
    from PySide6.QtWidgets import QMainWindow
    class Host(QMainWindow):
        language="english"
        build_group_menu=AppShell.build_group_menu
        route_label=AppShell.route_label
        def reason(self,support):return support.value
        def open_route(self,key):
            self.opened.append(key)
    host=Host()
    host.opened=[]
    group=SimpleNamespace(group_id="hero",label=lambda lang:"Hero",routes=[
        SimpleNamespace(route_id="hero.list",label=lambda lang:"List",support=RouteSupport.READY),
        SimpleNamespace(route_id="hero.future",label=lambda lang:"Future",support=RouteSupport.DEFERRED)])
    menu=host.build_group_menu(group)
    actions=menu.actions()
    assert [a.data() for a in actions]==["hero.list","hero.future"]
    assert actions[0].isEnabled() and not actions[1].isEnabled()
    assert actions[1].toolTip()=='DEFERRED'
    actions[0].trigger()
    assert host.opened==["hero.list"]
    menu.close()
    host.close()
